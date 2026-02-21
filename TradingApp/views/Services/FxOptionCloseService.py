from django.db import transaction
from django_redis import get_redis_connection
from django.utils import timezone
import json

from ...models import FxOptionOrder, FxOptionPosition
from .FxAccountLedgerService import AccountLedgerService
from .FxCurrencyService import FxCurrencyService
from .FxMarketHoursService import FxMarketHoursService


class FxOptionCloseService:
    """
    Fixed-time binary option close service.

    - CLOSES an OPEN position
    - Uses CALL/PUT direction-only settlement
    - Timer-based settlement
    """

    @staticmethod
    def _is_win(option_type: str, close_price: float, strike_price: float) -> bool:
        if option_type == "CALL":
            return close_price > strike_price
        elif option_type == "PUT":
            return close_price < strike_price
        else:
            raise Exception("Invalid option type")

    @staticmethod
    @transaction.atomic
    def close_position(*, position_id: int):
        if FxMarketHoursService.is_market_closed():
            raise Exception("Market is closed on Saturday and Sunday")

        position = FxOptionPosition.objects.select_for_update().get(id=position_id)
        if not position.is_open:
            raise Exception("Position already settled")

        now = timezone.now()
        if now < position.expiry_datetime:
            raise Exception("Timer not reached yet")

        matching_order = (
            FxOptionOrder.objects.select_for_update()
            .filter(
                user_id=position.user_id,
                currency_pair=position.currency_pair,
                option_type=position.option_type,
                strike_price=position.strike_price,
                investment_amount=position.investment_amount,
                admin_charge_percent=position.admin_charge_percent,
                expiry_duration=position.expiry_duration,
                expiry_seconds=position.expiry_seconds,
                expiry_datetime=position.expiry_datetime,
                status="OPEN",
            )
            .order_by("-created_at")
            .first()
        )
        if not matching_order:
            raise Exception("Order already settled or missing")

        close_price = FxCurrencyService.get_pair_price(position.currency_pair)
        investment_amount = position.investment_amount
        is_tie = round(close_price, 6) == round(position.strike_price, 6)
        win = FxOptionCloseService._is_win(
            position.option_type,
            close_price,
            position.strike_price,
        )
        admin_charge_percent = position.admin_charge_percent
        gross_win_total = investment_amount * 2
        admin_charge_amount = 0.0
        premium_paid = investment_amount
        if is_tie:
            admin_charge_amount = investment_amount * admin_charge_percent
            credit_amount = max(investment_amount - admin_charge_amount, 0.0)
            realized_pnl = credit_amount - investment_amount
            result = "REFUND"
        elif win:
            admin_charge_amount = gross_win_total * admin_charge_percent
            credit_amount = max(gross_win_total - admin_charge_amount, 0.0)
            realized_pnl = credit_amount - investment_amount
            result = "WIN"
        else:
            credit_amount = 0.0
            realized_pnl = -investment_amount
            result = "LOSE"

        position.is_open = False
        position.closed_at = timezone.now()
        position.close_price = close_price
        position.realized_pnl = realized_pnl
        position.result = result
        position.save()

        matching_order.status = "CLOSED"
        matching_order.save(update_fields=["status"])

        if credit_amount > 0:
            AccountLedgerService.credit(
                user_id=position.user_id,
                amount=credit_amount,
                reason="FX_OPTION_REFUND" if result == "REFUND" else "FX_OPTION_PAYOUT",
                reference_id=position.id,
            )

        # Real-time trade result event for WebSocket gateway consumers.
        try:
            redis_conn = get_redis_connection("default")
            payload = json.dumps(
                {
                    "position_id": position.id,
                    "user_id": position.user_id,
                    "currency_pair": position.currency_pair,
                    "result": result,
                    "close_price": close_price,
                    "strike_price": position.strike_price,
                    "credited_amount": credit_amount,
                    "admin_charge_percent": admin_charge_percent,
                    "admin_charge_amount": admin_charge_amount,
                    "status": "CLOSED",
                }
            )
            redis_conn.publish(
                "fx_option_results",
                payload,
            )
        except Exception:
            pass

        return {
            "position_id": position.id,
            "status": "CLOSED",
            "result": result,
            "close_price": close_price,
            "investment_amount": investment_amount,
            "premium_paid": premium_paid,
            "admin_charge_percent": admin_charge_percent,
            "admin_charge_amount": admin_charge_amount,
            "credited_amount": credit_amount,
            "realized_pnl": realized_pnl,
        }
