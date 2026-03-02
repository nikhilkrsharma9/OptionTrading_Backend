"""
Trading API views — Option orders, risk checks, PnL, open/closed trades.
"""
import logging
from datetime import timedelta
from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import AccountBalance, FxOptionPosition
from ..serializers import (
    FxBinaryTradeRequestSerializer, FxOptionOrderResponseSerializer,
    FxOptionPnLResponseSerializer, FxRiskCheckAllowedResponseSerializer,
)
from ..services import (
    FxBinaryConfigService, FxCurrencyService, FxMarketHoursService,
    FxOptionCloseService, FxOptionExpiryService,
    FxOptionOrderEngineService, FxOptionRiskEngineService,
)
from .account_api import get_session_user_id

logger = logging.getLogger(__name__)


def _format_dt(value):
    if value is None:
        return None
    return timezone.localtime(value).strftime("%Y-%m-%d %H:%M:%S")


# ═════════════════════════════════════════════════════════
#  Risk Engine  (POST /riskEngine)
# ═════════════════════════════════════════════════════════
class FxRiskEngineApi(APIView):
    """Advisory risk check for fixed-time binary option CALL/PUT."""
    throttle_scope = "trading"

    def post(self, request):
        try:
            user_id = get_session_user_id(request)
            ser = FxBinaryTradeRequestSerializer(data=request.data)
            ser.is_valid(raise_exception=True)
            d = ser.validated_data
            currency_pair = d["currency_pair"]
            option_type = d["option_type"]
            investment_amount = d["investment_amount"]
            expiry_duration, expiry_seconds = FxBinaryConfigService.resolve_expiry(
                d.get("auto_close_duration") or d.get("timer_duration") or d.get("expiry_duration"))

            config = FxBinaryConfigService.get_asset_config(currency_pair)
            admin_charge_percent = FxBinaryConfigService.resolve_admin_charge_percent(config)
            spot_price = FxCurrencyService.get_pair_price(currency_pair)
            strike_price = round(spot_price, 6)
            expiry_datetime = timezone.now() + timedelta(seconds=expiry_seconds)

            FxOptionExpiryService.close_timer_reached_positions(user_id=user_id)

            balance = AccountBalance.objects.get(user_id=user_id)
            available = balance.balance
            open_risk = FxOptionPosition.objects.filter(
                user_id=user_id, is_open=True
            ).aggregate(sum=Sum("investment_amount"))["sum"] or 0
            open_pair = FxOptionPosition.objects.filter(
                user_id=user_id, currency_pair=currency_pair, is_open=True)
            call_exp = open_pair.filter(option_type="CALL").aggregate(
                sum=Sum("investment_amount"))["sum"] or 0
            put_exp = open_pair.filter(option_type="PUT").aggregate(
                sum=Sum("investment_amount"))["sum"] or 0

            if not FxOptionRiskEngineService.has_sufficient_balance(available, investment_amount):
                return Response({"allowed": False, "reason": "INSUFFICIENT_BALANCE"}, status=200)
            if not FxOptionRiskEngineService.within_loss_limit(open_risk, investment_amount, available * Decimal("0.9")):
                return Response({"allowed": False, "reason": "MAX_LOSS_EXCEEDED"}, status=200)
            if not FxOptionRiskEngineService.within_pair_imbalance_limit(
                    call_exp, put_exp, option_type, investment_amount, config.max_pair_imbalance):
                return Response({"allowed": False, "reason": "PAIR_IMBALANCE_EXCEEDED"}, status=200)

            potential_credit = (investment_amount * 2) * (1 - float(admin_charge_percent))
            payload = {
                "allowed": True, "strike_price": strike_price,
                "investment_amount": investment_amount, "premium_paid": investment_amount,
                "admin_charge_percent": admin_charge_percent,
                "auto_close_duration": expiry_duration, "auto_close_seconds": expiry_seconds,
                "auto_close_datetime": expiry_datetime, "countdown_seconds": expiry_seconds,
                "potential_profit": potential_credit - investment_amount,
                "potential_credit": potential_credit, "potential_loss": investment_amount,
            }
            return Response(FxRiskCheckAllowedResponseSerializer(payload).data)
        except ValueError as e:
            logger.warning("Risk check validation error: %s", e)
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.exception("Risk check error")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ═════════════════════════════════════════════════════════
#  Option Order  (POST /optionOrder)
# ═════════════════════════════════════════════════════════
class FxOptionOrderApi(APIView):
    throttle_scope = "trading"

    def post(self, request):
        try:
            if FxMarketHoursService.is_market_closed():
                return Response(FxMarketHoursService.market_closed_payload(),
                                status=status.HTTP_403_FORBIDDEN)

            user_id = get_session_user_id(request)
            ser = FxBinaryTradeRequestSerializer(data=request.data)
            ser.is_valid(raise_exception=True)
            d = ser.validated_data
            currency_pair = d["currency_pair"]
            option_type = d["option_type"]
            investment_amount = d["investment_amount"]
            expiry_duration, expiry_seconds = FxBinaryConfigService.resolve_expiry(
                d.get("auto_close_duration") or d.get("timer_duration") or d.get("expiry_duration"))
            config = FxBinaryConfigService.get_asset_config(currency_pair)
            admin_charge_percent = FxBinaryConfigService.resolve_admin_charge_percent(config)
            expiry_datetime = timezone.now() + timedelta(seconds=expiry_seconds)

            spot_price = FxCurrencyService.get_pair_price(currency_pair)
            strike_price = round(spot_price, 6)

            FxOptionExpiryService.close_timer_reached_positions(user_id=user_id)

            balance = AccountBalance.objects.get(user_id=user_id)
            available = balance.balance
            open_risk = FxOptionPosition.objects.filter(
                user_id=user_id, is_open=True
            ).aggregate(sum=Sum("investment_amount"))["sum"] or 0
            open_pair = FxOptionPosition.objects.filter(
                user_id=user_id, currency_pair=currency_pair, is_open=True)
            call_exp = open_pair.filter(option_type="CALL").aggregate(
                sum=Sum("investment_amount"))["sum"] or 0
            put_exp = open_pair.filter(option_type="PUT").aggregate(
                sum=Sum("investment_amount"))["sum"] or 0

            if not FxOptionRiskEngineService.has_sufficient_balance(available, investment_amount):
                return Response({"error": "Insufficient balance"}, status=status.HTTP_400_BAD_REQUEST)
            if not FxOptionRiskEngineService.within_loss_limit(open_risk, investment_amount, available * Decimal("0.9")):
                return Response({"error": "Max loss exceeded"}, status=status.HTTP_400_BAD_REQUEST)
            if not FxOptionRiskEngineService.within_pair_imbalance_limit(
                    call_exp, put_exp, option_type, investment_amount, config.max_pair_imbalance):
                return Response({"error": "Pair exposure imbalance exceeded"}, status=status.HTTP_400_BAD_REQUEST)

            order, position = FxOptionOrderEngineService.place_order(
                user_id=user_id, currency_pair=currency_pair, option_type=option_type,
                strike_price=strike_price, investment_amount=investment_amount,
                admin_charge_percent=admin_charge_percent, expiry_duration=expiry_duration,
                expiry_seconds=expiry_seconds, expiry_datetime=expiry_datetime)

            payload = {
                "user_id": user_id, "order_id": order.id, "position_id": position.id,
                "status": "OPEN", "currency_pair": currency_pair, "option_type": option_type,
                "strike_price": strike_price, "spot_price": spot_price,
                "investment_amount": investment_amount, "premium_paid": investment_amount,
                "admin_charge_percent": admin_charge_percent,
                "auto_close_duration": expiry_duration, "auto_close_seconds": expiry_seconds,
                "auto_close_datetime": expiry_datetime, "countdown_seconds": expiry_seconds,
            }
            return Response(FxOptionOrderResponseSerializer(payload).data,
                            status=status.HTTP_201_CREATED)
        except ValueError as e:
            logger.warning("Order validation error: %s", e)
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.exception("Order error")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ═════════════════════════════════════════════════════════
#  Option PnL  (GET /optionPnL/<id>)
# ═════════════════════════════════════════════════════════
class FxOptionPnLApi(APIView):
    """Live directional snapshot for an open binary option position."""
    throttle_scope = "trading"

    def get(self, request, position_id: int):
        try:
            from rest_framework.exceptions import ValidationError
            try:
                user_id = get_session_user_id(request)
            except ValidationError:
                user_id = None

            if user_id is None:
                position = FxOptionPosition.objects.get(id=position_id)
            else:
                position = FxOptionPosition.objects.get(id=position_id, user_id=user_id)

            if position.is_open and position.expiry_datetime <= timezone.now():
                result = FxOptionCloseService.close_position(position_id=position.id)
                return Response({
                    "position_id": position.id, "status": "CLOSED",
                    "option_type": position.option_type,
                    "detail": "Timer reached and trade was auto-closed.",
                    "result": result["result"], "close_price": result["close_price"],
                    "credited_amount": result["credited_amount"],
                    "realized_pnl": result["realized_pnl"],
                    "settlement_event_channel": "fx_option_results",
                })

            if not position.is_open:
                return Response({
                    "position_id": position.id, "status": "CLOSED",
                    "currency_pair": position.currency_pair,
                    "option_type": position.option_type,
                    "strike_price": position.strike_price,
                    "close_price": position.close_price,
                    "investment_amount": position.investment_amount,
                    "premium_paid": position.investment_amount,
                    "admin_charge_percent": position.admin_charge_percent,
                    "auto_close_duration": position.expiry_duration,
                    "auto_close_seconds": position.expiry_seconds,
                    "auto_close_datetime": _format_dt(position.expiry_datetime),
                    "countdown_seconds": 0,
                    "result": position.result,
                    "credited_amount": (
                        (position.investment_amount * 2) * (1 - position.admin_charge_percent)
                        if position.result == "WIN"
                        else (position.investment_amount * (1 - position.admin_charge_percent)
                              if position.result == "REFUND" else 0.0)
                    ),
                    "realized_pnl": position.realized_pnl,
                    "closed_at": _format_dt(position.closed_at),
                    "settlement_event_channel": "fx_option_results",
                })

            spot = FxCurrencyService.get_pair_price(position.currency_pair)
            winning = FxOptionCloseService._is_win(position.option_type, spot, position.strike_price)
            payload = {
                "position_id": position.id, "currency_pair": position.currency_pair,
                "option_type": position.option_type, "spot_price": spot,
                "strike_price": position.strike_price,
                "auto_close_datetime": _format_dt(position.expiry_datetime),
                "investment_amount": position.investment_amount,
                "premium_paid": position.investment_amount,
                "admin_charge_percent": position.admin_charge_percent,
                "auto_close_duration": position.expiry_duration,
                "auto_close_seconds": position.expiry_seconds,
                "countdown_seconds": max(int((position.expiry_datetime - timezone.now()).total_seconds()), 0),
                "status": "OPEN",
                "direction": "WINNING" if winning else "LOSING",
                "settlement_event_channel": "fx_option_results",
            }
            return Response(FxOptionPnLResponseSerializer(payload).data)
        except FxOptionPosition.DoesNotExist:
            return Response({"error": "Position not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.exception("PnL error for position %s", position_id)
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ═════════════════════════════════════════════════════════
#  Open Trades  (GET /openTrades)
# ═════════════════════════════════════════════════════════
class FxOpenTradesApi(APIView):
    """Open option trades for the logged-in user (latest first)."""
    throttle_scope = "trading"

    def get(self, request):
        try:
            user_id = get_session_user_id(request)
            FxOptionExpiryService.close_timer_reached_positions(user_id=user_id)
            try:
                limit = max(1, min(int(request.GET.get("limit", "50")), 200))
            except ValueError:
                limit = 50
            rows = FxOptionPosition.objects.filter(
                user_id=user_id, is_open=True).order_by("-created_at", "-id")[:limit]
            now = timezone.now()
            payload = []
            for p in rows:
                remaining = max(0, int((p.expiry_datetime - now).total_seconds())) if p.expiry_datetime else 0
                payload.append({
                    "position_id": p.id, "currency_pair": p.currency_pair,
                    "option_type": p.option_type, "strike_price": p.strike_price,
                    "investment_amount": p.investment_amount,
                    "admin_charge_percent": p.admin_charge_percent,
                    "auto_close_duration": p.expiry_duration,
                    "auto_close_seconds": p.expiry_seconds,
                    "remaining_seconds": remaining,
                    "auto_close_datetime": _format_dt(p.expiry_datetime),
                    "created_at": _format_dt(p.created_at),
                })
            return Response({"count": len(payload), "trades": payload})
        except Exception as e:
            logger.exception("Open trades error")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ═════════════════════════════════════════════════════════
#  Closed Trades  (GET /closedTrades)
# ═════════════════════════════════════════════════════════
class FxClosedTradesApi(APIView):
    """Closed option trades for the logged-in user (latest first)."""
    throttle_scope = "trading"

    def get(self, request):
        try:
            user_id = get_session_user_id(request)
            FxOptionExpiryService.close_timer_reached_positions(user_id=user_id)
            try:
                limit = max(1, min(int(request.GET.get("limit", "50")), 200))
            except ValueError:
                limit = 50
            rows = FxOptionPosition.objects.filter(
                user_id=user_id, is_open=False).order_by("-closed_at", "-id")[:limit]
            payload = []
            for p in rows:
                payload.append({
                    "position_id": p.id, "currency_pair": p.currency_pair,
                    "option_type": p.option_type, "result": p.result,
                    "strike_price": p.strike_price, "close_price": p.close_price,
                    "investment_amount": p.investment_amount,
                    "admin_charge_percent": p.admin_charge_percent,
                    "credited_amount": (
                        (p.investment_amount * 2) * (1 - p.admin_charge_percent)
                        if p.result == "WIN"
                        else (p.investment_amount * (1 - p.admin_charge_percent)
                              if p.result == "REFUND" else 0.0)
                    ),
                    "realized_pnl": p.realized_pnl,
                    "auto_close_duration": p.expiry_duration,
                    "auto_close_seconds": p.expiry_seconds,
                    "auto_close_datetime": _format_dt(p.expiry_datetime),
                    "closed_at": _format_dt(p.closed_at),
                })
            return Response({"count": len(payload), "trades": payload})
        except Exception as e:
            logger.exception("Closed trades error")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ═════════════════════════════════════════════════════════
#  Option Close (disabled)
# ═════════════════════════════════════════════════════════
class FxOptionCloseApi(APIView):
    """Manual close endpoint disabled. Positions are auto-settled when timer ends."""

    def post(self, request):
        return Response(
            {"error": "Manual close removed. Position closes automatically when timer ends."},
            status=status.HTTP_410_GONE)
