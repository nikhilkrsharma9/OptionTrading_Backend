"""
All business-logic services for the FX binary options trading platform.

Sections:
  1. AdminConfigService       – Global admin charge config
  2. AccountLedgerService     – Debit / credit with row-level locking
  3. FxCurrencyService        – FX rate lookups from cache
  4. FxMarketHoursService     – Weekend market close checks
  5. FxBinaryConfigService    – Asset config + expiry resolution
  6. FxOptionPricingService   – Settlement math helpers
  7. FxOptionPnLService       – PnL direction helper
  8. FxRiskEngineService      – Pre-trade risk checks
  9. FxOrderEngineService     – Place order + debit
  10. FxOptionCloseService    – Settle position at expiry
  11. FxOptionExpiryService   – Batch auto-close expired positions
"""
import json
import logging
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django_redis import get_redis_connection

from .models import (
    AccountBalance, AccountLedger, AdminConfig, AssetConfig,
    FxOptionOrder, FxOptionPosition,
)
from .cache import FxCurrencyCache

logger = logging.getLogger(__name__)


def _d(value) -> Decimal:
    """Convert any numeric to Decimal for safe financial math."""
    if isinstance(value, Decimal):
        return value
    if value is None:
        return Decimal("0")
    return Decimal(str(value))


# ═══════════════════════════════════════════════════════════════════
#  1. AdminConfigService
# ═══════════════════════════════════════════════════════════════════
class AdminConfigService:
    @staticmethod
    def get_config() -> AdminConfig:
        config, _ = AdminConfig.objects.get_or_create(
            id=1, defaults={"admin_charge_percent": Decimal("0.1")})
        return config

    @classmethod
    def get_admin_charge_percent(cls) -> Decimal:
        charge = cls.get_config().admin_charge_percent
        if charge < 0 or charge > 1:
            raise ValueError("Configured admin_charge_percent must be between 0 and 1")
        return charge


# ═══════════════════════════════════════════════════════════════════
#  2. AccountLedgerService  (row-level locking on balance)
# ═══════════════════════════════════════════════════════════════════
class AccountLedgerService:
    @staticmethod
    def _get_locked_balance(user_id: int) -> AccountBalance:
        """Get or create balance with SELECT FOR UPDATE row lock."""
        AccountBalance.objects.get_or_create(
            user_id=user_id, defaults={"balance": Decimal("0")})
        return AccountBalance.objects.select_for_update().get(user_id=user_id)

    @staticmethod
    @transaction.atomic
    def debit(user_id: int, amount, reason: str, reference_id):
        amt = _d(amount)
        balance = AccountLedgerService._get_locked_balance(user_id)
        if balance.balance < amt:
            raise ValueError("Insufficient balance")
        balance.balance -= amt
        balance.save(update_fields=["balance", "updated_at"])
        AccountLedger.objects.create(
            user_id=user_id, amount=amt, entry_type="DEBIT",
            reason=reason, reference_id=reference_id, balance_after=balance.balance)
        logger.info("DEBIT user=%s amount=%s reason=%s balance_after=%s",
                     user_id, amt, reason, balance.balance)

    @staticmethod
    @transaction.atomic
    def credit(user_id: int, amount, reason: str, reference_id):
        amt = _d(amount)
        balance = AccountLedgerService._get_locked_balance(user_id)
        balance.balance += amt
        balance.save(update_fields=["balance", "updated_at"])
        AccountLedger.objects.create(
            user_id=user_id, amount=amt, entry_type="CREDIT",
            reason=reason, reference_id=reference_id, balance_after=balance.balance)
        logger.info("CREDIT user=%s amount=%s reason=%s balance_after=%s",
                     user_id, amt, reason, balance.balance)


# ═══════════════════════════════════════════════════════════════════
#  3. FxCurrencyService
# ═══════════════════════════════════════════════════════════════════
class FxCurrencyService:
    """Read FX rates from cache and derive cross-pairs."""

    @staticmethod
    def get_all_rates() -> dict | None:
        pair_map = FxCurrencyCache.get_all_pair_prices()
        if pair_map:
            return {"source": "tiingo_fx_websocket", "pair_prices": pair_map}
        return FxCurrencyCache.get_all()

    @staticmethod
    def get_rate(symbol: str) -> float | None:
        symbol = (symbol or "").upper()
        if symbol == "USD":
            return 1.0
        value = FxCurrencyCache.get_rate(symbol)
        if value is not None:
            return value
        usd_quote = FxCurrencyCache.get_pair_price(f"USD{symbol}")
        if usd_quote is not None:
            return usd_quote
        symbol_usd = FxCurrencyCache.get_pair_price(f"{symbol}USD")
        if symbol_usd:
            return 1 / symbol_usd
        return None

    @staticmethod
    def get_spot_price_map() -> dict:
        data = FxCurrencyService.get_all_rates()
        if not data:
            raise Exception("FX rates not available")
        for key in ("pair_prices", "pairs", "rates"):
            if key in data and isinstance(data[key], dict):
                return data[key]
        normalized = dict(data)
        for k in ("base", "timestamp", "source", "pairs"):
            normalized.pop(k, None)
        return normalized

    @staticmethod
    def get_pair_price(pair: str) -> float:
        if not pair or len(pair) != 6:
            raise Exception("Invalid currency pair")
        base, quote = pair[:3], pair[3:]
        direct = FxCurrencyCache.get_pair_price(pair)
        if direct is not None:
            return round(direct, 6)
        inverse = FxCurrencyCache.get_pair_price(f"{quote}{base}")
        if inverse:
            return round(1 / inverse, 6)
        usd_base = FxCurrencyService.get_rate(base)
        usd_quote = FxCurrencyService.get_rate(quote)
        if usd_base is None or usd_quote is None:
            raise Exception("Currency rate not available")
        return round(usd_quote / usd_base, 6)


# ═══════════════════════════════════════════════════════════════════
#  4. FxMarketHoursService
# ═══════════════════════════════════════════════════════════════════
class FxMarketHoursService:
    @staticmethod
    def is_market_closed(now=None) -> bool:
        return (now or timezone.localtime()).weekday() in (5, 6)

    @staticmethod
    def _next_market_open(now=None):
        current = now or timezone.localtime()
        days = {5: 2, 6: 1}.get(current.weekday(), 0)
        target = (current + timedelta(days=days)).date()
        return current.replace(year=target.year, month=target.month, day=target.day,
                               hour=0, minute=0, second=0, microsecond=0)

    @classmethod
    def market_closed_payload(cls) -> dict:
        now = timezone.localtime()
        reopen_at = cls._next_market_open(now)
        return {
            "error": "Market is closed on Saturday and Sunday",
            "market_closed": True,
            "reopen_at": reopen_at.isoformat(),
            "seconds_to_open": max(0, int((reopen_at - now).total_seconds())),
        }


# ═══════════════════════════════════════════════════════════════════
#  5. FxBinaryConfigService
# ═══════════════════════════════════════════════════════════════════
class FxBinaryConfigService:
    DURATION_MINUTES = {"1m": 1, "5m": 5, "15m": 15, "30m": 30, "1h": 60}

    @classmethod
    def normalize_duration(cls, duration: str) -> str:
        value = (duration or "").strip().lower()
        if value not in cls.DURATION_MINUTES:
            raise ValueError("auto_close_duration must be one of: 1m, 5m, 15m, 30m, 1h")
        return value

    @classmethod
    def get_duration_minutes(cls, duration: str) -> int:
        return cls.DURATION_MINUTES[cls.normalize_duration(duration)]

    @classmethod
    def resolve_expiry(cls, expiry_duration: str | None, expiry_seconds: int | None = None) -> tuple[str, int]:
        raw = (expiry_duration or "").strip().lower()
        if raw.endswith("s") and raw[:-1].isdigit():
            s = int(raw[:-1])
            if s < 10:
                raise ValueError("auto_close_duration seconds must be at least 10s")
            return f"{s}s", s
        if raw.isdigit():
            s = int(raw)
            if s < 10:
                raise ValueError("auto_close_duration seconds must be at least 10")
            return f"{s}s", s
        if expiry_seconds is not None:
            s = int(expiry_seconds)
            if s < 10:
                raise ValueError("expiry_seconds must be at least 10")
            return f"{s}s", s
        d = cls.normalize_duration(expiry_duration or "1m")
        return d, cls.get_duration_minutes(d) * 60

    @staticmethod
    def resolve_admin_charge_percent(config: AssetConfig, requested=None) -> Decimal:
        return AdminConfigService.get_admin_charge_percent()

    @staticmethod
    def get_asset_config(currency_pair: str) -> AssetConfig:
        config, _ = AssetConfig.objects.get_or_create(
            currency_pair=currency_pair,
            defaults={"admin_charge_percent": Decimal("0.1"),
                       "max_pair_imbalance": Decimal("10000"), "is_active": True})
        if not config.is_active:
            raise ValueError("Asset is disabled")
        return config


# ═══════════════════════════════════════════════════════════════════
#  6. FxOptionPricingService
# ═══════════════════════════════════════════════════════════════════
class FxOptionPricingService:
    """Settlement math helpers for binary options."""

    @staticmethod
    def calculate_profit_on_win(investment_amount, admin_charge_percent) -> Decimal:
        inv, acp = _d(investment_amount), _d(admin_charge_percent)
        if inv <= 0:
            raise ValueError("investment_amount must be positive")
        if acp < 0 or acp > 1:
            raise ValueError("admin_charge_percent must be between 0 and 1")
        return (inv * 2 * (1 - acp)) - inv

    @classmethod
    def calculate_credit_on_win(cls, investment_amount, admin_charge_percent) -> Decimal:
        return _d(investment_amount) + cls.calculate_profit_on_win(investment_amount, admin_charge_percent)


# ═══════════════════════════════════════════════════════════════════
#  7. FxOptionPnLService
# ═══════════════════════════════════════════════════════════════════
class FxOptionPnLService:
    """Directional settlement helper for fixed-time binary options."""

    @staticmethod
    def is_win(option_type: str, close_price, strike_price) -> bool:
        cp, sp = _d(close_price), _d(strike_price)
        if option_type == "CALL":
            return cp > sp
        if option_type == "PUT":
            return cp < sp
        raise ValueError("Invalid option_type")

    @classmethod
    def calculate_realized_pnl(cls, *, option_type, close_price, strike_price,
                                investment_amount, admin_charge_percent) -> Decimal:
        inv = _d(investment_amount)
        if cls.is_win(option_type, close_price, strike_price):
            return (inv * 2 * (1 - _d(admin_charge_percent))) - inv
        return -inv


# ═══════════════════════════════════════════════════════════════════
#  8. FxRiskEngineService
# ═══════════════════════════════════════════════════════════════════
class FxOptionRiskEngineService:
    """Pre-trade risk checks for fixed-time binary options."""

    @staticmethod
    def has_sufficient_balance(available_balance, required_amount) -> bool:
        return _d(available_balance) >= _d(required_amount)

    @staticmethod
    def within_loss_limit(current_open_risk, new_trade_risk, max_allowed_loss) -> bool:
        return (_d(current_open_risk) + _d(new_trade_risk)) <= _d(max_allowed_loss)

    @staticmethod
    def within_pair_imbalance_limit(current_call_exposure, current_put_exposure,
                                     new_option_type: str, new_investment_amount,
                                     max_imbalance) -> bool:
        amt = _d(new_investment_amount)
        call_exp = _d(current_call_exposure) + (amt if new_option_type == "CALL" else Decimal("0"))
        put_exp = _d(current_put_exposure) + (amt if new_option_type == "PUT" else Decimal("0"))
        return abs(call_exp - put_exp) <= _d(max_imbalance)


# ═══════════════════════════════════════════════════════════════════
#  9. FxOrderEngineService
# ═══════════════════════════════════════════════════════════════════
class FxOptionOrderEngineService:
    """Fixed-time binary option order engine (CALL/PUT only)."""

    @staticmethod
    @transaction.atomic
    def place_order(*, user_id, currency_pair, option_type, strike_price,
                    investment_amount, admin_charge_percent, expiry_duration,
                    expiry_seconds, expiry_datetime):
        inv = _d(investment_amount)
        acp = _d(admin_charge_percent)
        sp = _d(strike_price)
        if inv <= 0:
            raise Exception("Invalid investment amount")
        if acp < 0 or acp > 1:
            raise Exception("Invalid admin charge percent")

        order = FxOptionOrder.objects.create(
            user_id=user_id, currency_pair=currency_pair, option_type=option_type,
            strike_price=sp, investment_amount=inv, admin_charge_percent=acp,
            expiry_duration=expiry_duration, expiry_seconds=expiry_seconds,
            expiry_datetime=expiry_datetime, status="OPEN")

        position = FxOptionPosition.objects.create(
            user_id=user_id, currency_pair=currency_pair, option_type=option_type,
            strike_price=sp, investment_amount=inv, admin_charge_percent=acp,
            expiry_duration=expiry_duration, expiry_seconds=expiry_seconds,
            expiry_datetime=expiry_datetime, is_open=True)

        AccountLedgerService.debit(
            user_id=user_id, amount=inv,
            reason="FX_OPTION_INVESTMENT", reference_id=order.id)

        logger.info("ORDER user=%s pair=%s type=%s inv=%s pos=%s",
                     user_id, currency_pair, option_type, inv, position.id)
        return order, position


# ═══════════════════════════════════════════════════════════════════
#  10. FxOptionCloseService
# ═══════════════════════════════════════════════════════════════════
class FxOptionCloseService:
    """Fixed-time binary option close / settlement."""

    @staticmethod
    def _is_win(option_type: str, close_price, strike_price) -> bool:
        cp, sp = _d(close_price), _d(strike_price)
        if option_type == "CALL":
            return cp > sp
        elif option_type == "PUT":
            return cp < sp
        raise Exception("Invalid option type")

    @staticmethod
    @transaction.atomic
    def close_position(*, position_id: int):
        if FxMarketHoursService.is_market_closed():
            raise Exception("Market is closed on Saturday and Sunday")

        position = FxOptionPosition.objects.select_for_update().get(id=position_id)
        if not position.is_open:
            raise Exception("Position already settled")
        if timezone.now() < position.expiry_datetime:
            raise Exception("Timer not reached yet")

        matching_order = (
            FxOptionOrder.objects.select_for_update()
            .filter(
                user_id=position.user_id, currency_pair=position.currency_pair,
                option_type=position.option_type, strike_price=position.strike_price,
                investment_amount=position.investment_amount,
                admin_charge_percent=position.admin_charge_percent,
                expiry_duration=position.expiry_duration,
                expiry_seconds=position.expiry_seconds,
                expiry_datetime=position.expiry_datetime, status="OPEN")
            .order_by("-created_at").first()
        )
        if not matching_order:
            raise Exception("Order already settled or missing")

        raw_close = FxCurrencyService.get_pair_price(position.currency_pair)
        close_price = _d(raw_close)
        inv = position.investment_amount  # already Decimal
        acp = position.admin_charge_percent  # already Decimal
        strike = position.strike_price  # already Decimal
        is_tie = round(close_price, 6) == round(strike, 6)
        win = FxOptionCloseService._is_win(position.option_type, close_price, strike)
        gross = inv * 2

        if is_tie:
            admin_charge_amount = inv * acp
            credit_amount = max(inv - admin_charge_amount, Decimal("0"))
            realized_pnl = credit_amount - inv
            result = "REFUND"
        elif win:
            admin_charge_amount = gross * acp
            credit_amount = max(gross - admin_charge_amount, Decimal("0"))
            realized_pnl = credit_amount - inv
            result = "WIN"
        else:
            admin_charge_amount = Decimal("0")
            credit_amount = Decimal("0")
            realized_pnl = -inv
            result = "LOSE"

        position.is_open = False
        position.closed_at = timezone.now()
        position.close_price = close_price
        position.realized_pnl = realized_pnl
        position.result = result
        position.save(update_fields=[
            "is_open", "closed_at", "close_price", "realized_pnl", "result"])

        matching_order.status = "CLOSED"
        matching_order.save(update_fields=["status"])

        if credit_amount > 0:
            AccountLedgerService.credit(
                user_id=position.user_id, amount=credit_amount,
                reason="FX_OPTION_REFUND" if result == "REFUND" else "FX_OPTION_PAYOUT",
                reference_id=position.id)

        logger.info("CLOSE pos=%s result=%s close=%.6f strike=%.6f pnl=%s credit=%s",
                     position.id, result, close_price, strike, realized_pnl, credit_amount)

        # Publish real-time trade result for WebSocket consumers.
        try:
            redis_conn = get_redis_connection("default")
            redis_conn.publish("fx_option_results", json.dumps({
                "position_id": position.id, "user_id": position.user_id,
                "currency_pair": position.currency_pair, "result": result,
                "close_price": float(close_price), "strike_price": float(strike),
                "credited_amount": float(credit_amount), "admin_charge_percent": float(acp),
                "admin_charge_amount": float(admin_charge_amount), "status": "CLOSED",
            }))
        except Exception:
            logger.warning("Failed to publish trade result to Redis for pos=%s", position.id)

        return {
            "position_id": position.id, "status": "CLOSED", "result": result,
            "close_price": close_price, "investment_amount": inv, "premium_paid": inv,
            "admin_charge_percent": acp, "admin_charge_amount": admin_charge_amount,
            "credited_amount": credit_amount, "realized_pnl": realized_pnl,
        }


# ═══════════════════════════════════════════════════════════════════
#  11. FxOptionExpiryService
# ═══════════════════════════════════════════════════════════════════
class FxOptionExpiryService:
    """Batch auto-settlement of timer-reached positions."""

    @staticmethod
    def close_timer_reached_positions(user_id: int | None = None):
        qs = FxOptionPosition.objects.filter(is_open=True, expiry_datetime__lte=timezone.now())
        if user_id is not None:
            qs = qs.filter(user_id=user_id)
        results = {"closed": 0, "errors": 0, "details": []}
        for pid in qs.values_list("id", flat=True):
            try:
                with transaction.atomic():
                    results["details"].append(FxOptionCloseService.close_position(position_id=pid))
                results["closed"] += 1
            except Exception as e:
                results["errors"] += 1
                logger.warning("Auto-close failed for pos=%s: %s", pid, e)
        return results

    @staticmethod
    def close_expired_positions(user_id: int | None = None):
        return FxOptionExpiryService.close_timer_reached_positions(user_id=user_id)
