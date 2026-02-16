from datetime import timedelta

from django.db.models import Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ...models import AccountBalance, FxOptionPosition
from ...serializers import FxRiskCheckAllowedResponseSerializer
from ..Services.FxCurrencyService import FxCurrencyService
from ..Services.FxOptionExpiryService import FxOptionExpiryService
from ..Services.FxRiskEngineService import FxOptionRiskEngineService
from ..Services.FxBinaryConfigService import FxBinaryConfigService
from ._session_user import get_session_user_id


class FxRiskEngineApi(APIView):
    """Advisory risk check for fixed-time binary option BUY."""

    def post(self, request):
        try:
            user_id = get_session_user_id(request)
            currency_pair = request.data["currency_pair"]
            trade_side = request.data.get("trade_side", "BUY").upper()
            option_type = request.data["option_type"].upper()
            investment_amount = float(request.data["investment_amount"])
            requested_payout_percent = request.data.get("payout_percent")
            expiry_duration, expiry_seconds = FxBinaryConfigService.resolve_expiry(
                request.data.get("auto_close_duration")
                or request.data.get("timer_duration")
                or request.data.get("expiry_duration"),
            )
            if trade_side not in ("BUY", "SELL"):
                return Response({"allowed": False, "reason": "INVALID_TRADE_SIDE"}, status=200)
            if option_type not in ("CALL", "PUT"):
                return Response({"allowed": False, "reason": "INVALID_OPTION_TYPE"}, status=200)

            if investment_amount <= 0:
                return Response({"allowed": False, "reason": "INVALID_INVESTMENT_AMOUNT"}, status=200)

            config = FxBinaryConfigService.get_asset_config(currency_pair)
            payout_percent = FxBinaryConfigService.resolve_payout_percent(
                config, requested_payout_percent
            )
            spot_price = FxCurrencyService.get_pair_price(currency_pair)
            strike_price = round(spot_price, 6)
            expiry_datetime = timezone.now() + timedelta(seconds=expiry_seconds)

            FxOptionExpiryService.close_timer_reached_positions(user_id=user_id)

            balance = AccountBalance.objects.get(user_id=user_id)
            available_balance = balance.balance
            current_open_risk = (
                FxOptionPosition.objects.filter(user_id=user_id, is_open=True).aggregate(
                    sum=Sum("investment_amount")
                )["sum"]
                or 0
            )
            open_pair_positions = FxOptionPosition.objects.filter(
                user_id=user_id,
                currency_pair=currency_pair,
                is_open=True,
            )
            current_call_exposure = (
                open_pair_positions.filter(option_type="CALL", trade_side="BUY").aggregate(sum=Sum("investment_amount"))["sum"] or 0
            ) + (
                open_pair_positions.filter(option_type="PUT", trade_side="SELL").aggregate(sum=Sum("investment_amount"))["sum"] or 0
            )
            current_put_exposure = (
                open_pair_positions.filter(option_type="PUT", trade_side="BUY").aggregate(sum=Sum("investment_amount"))["sum"] or 0
            ) + (
                open_pair_positions.filter(option_type="CALL", trade_side="SELL").aggregate(sum=Sum("investment_amount"))["sum"] or 0
            )
            effective_option_type = option_type if trade_side == "BUY" else ("PUT" if option_type == "CALL" else "CALL")
            max_allowed_loss = available_balance * 0.9

            if not FxOptionRiskEngineService.has_sufficient_balance(
                available_balance,
                investment_amount,
            ):
                return Response({"allowed": False, "reason": "INSUFFICIENT_BALANCE"}, status=200)

            if not FxOptionRiskEngineService.within_loss_limit(
                current_open_risk,
                investment_amount,
                max_allowed_loss,
            ):
                return Response({"allowed": False, "reason": "MAX_LOSS_EXCEEDED"}, status=200)
            if not FxOptionRiskEngineService.within_pair_imbalance_limit(
                current_call_exposure=current_call_exposure,
                current_put_exposure=current_put_exposure,
                new_option_type=effective_option_type,
                new_investment_amount=investment_amount,
                max_imbalance=config.max_pair_imbalance,
            ):
                return Response({"allowed": False, "reason": "PAIR_IMBALANCE_EXCEEDED"}, status=200)

            potential_profit = investment_amount * payout_percent
            potential_credit = investment_amount + potential_profit
            payload = {
                "allowed": True,
                "trade_side": trade_side,
                "strike_price": strike_price,
                "investment_amount": investment_amount,
                "premium_paid": investment_amount,
                "payout_percent": payout_percent,
                "auto_close_duration": expiry_duration,
                "auto_close_seconds": expiry_seconds,
                "auto_close_datetime": expiry_datetime.isoformat() if hasattr(expiry_datetime, 'isoformat') else expiry_datetime,
                "countdown_seconds": expiry_seconds,
                "potential_profit": potential_profit,
                "potential_credit": potential_credit,
                "potential_loss": investment_amount,
            }
            return Response(
                FxRiskCheckAllowedResponseSerializer(payload).data,
                status=status.HTTP_200_OK,
            )

        except Exception as error:
            return Response({"error": str(error)}, status=status.HTTP_400_BAD_REQUEST)
