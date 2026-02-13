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


class FxRiskEngineApi(APIView):
    """Advisory risk check for fixed-time binary option BUY."""

    def post(self, request):
        try:
            user_id = int(request.data["user_id"])
            currency_pair = request.data["currency_pair"]
            option_type = request.data["option_type"].upper()
            investment_amount = float(request.data["investment_amount"])
            requested_payout_percent = request.data.get("payout_percent")
            requested_equality_rule = request.data.get("equality_rule")
            expiry_duration, expiry_seconds = FxBinaryConfigService.resolve_expiry(
                request.data.get("expiry_duration"),
            )

            if option_type not in ("CALL", "PUT"):
                return Response({"allowed": False, "reason": "INVALID_OPTION_TYPE"}, status=200)

            if investment_amount <= 0:
                return Response({"allowed": False, "reason": "INVALID_INVESTMENT_AMOUNT"}, status=200)

            config = FxBinaryConfigService.get_asset_config(currency_pair)
            payout_percent = FxBinaryConfigService.resolve_payout_percent(
                config, requested_payout_percent
            )
            equality_rule = FxBinaryConfigService.resolve_equality_rule(
                config, requested_equality_rule
            )
            spot_price = FxCurrencyService.get_pair_price(currency_pair)
            strike_price = round(spot_price, 6)
            expiry_datetime = timezone.now() + timedelta(seconds=expiry_seconds)

            FxOptionExpiryService.close_expired_positions(user_id=user_id)

            balance = AccountBalance.objects.get(user_id=user_id)
            available_balance = balance.balance
            current_open_risk = (
                FxOptionPosition.objects.filter(user_id=user_id, is_open=True).aggregate(
                    sum=Sum("investment_amount")
                )["sum"]
                or 0
            )
            open_pair_positions = FxOptionPosition.objects.filter(
                currency_pair=currency_pair,
                is_open=True,
            )
            current_call_exposure = (
                open_pair_positions.filter(option_type="CALL").aggregate(sum=Sum("investment_amount"))["sum"] or 0
            )
            current_put_exposure = (
                open_pair_positions.filter(option_type="PUT").aggregate(sum=Sum("investment_amount"))["sum"] or 0
            )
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
                new_option_type=option_type,
                new_investment_amount=investment_amount,
                max_imbalance=config.max_pair_imbalance,
            ):
                return Response({"allowed": False, "reason": "PAIR_IMBALANCE_EXCEEDED"}, status=200)

            potential_profit = investment_amount * payout_percent
            potential_credit = investment_amount + potential_profit
            payload = {
                "allowed": True,
                "strike_price": strike_price,
                "investment_amount": investment_amount,
                "payout_percent": payout_percent,
                "equality_rule": equality_rule,
                "expiry_duration": expiry_duration,
                "expiry_seconds": expiry_seconds,
                "expiry_datetime": expiry_datetime.isoformat() if hasattr(expiry_datetime, 'isoformat') else expiry_datetime,
                "countdown_seconds": expiry_seconds,
                "potential_profit": potential_profit,
                "potential_credit": potential_credit,
            }
            return Response(
                FxRiskCheckAllowedResponseSerializer(payload).data,
                status=status.HTTP_200_OK,
            )

        except Exception as error:
            return Response({"error": str(error)}, status=status.HTTP_400_BAD_REQUEST)
