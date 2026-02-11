from datetime import datetime

from django.db.models import Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ...models import AccountBalance, FxOptionPosition
from ..Services.FxCurrencyService import FxCurrencyService
from ..Services.FxOptionExpiryService import FxOptionExpiryService
from ..Services.FxOptionPricingService import FxOptionPricingService
from ..Services.FxRiskEngineService import FxOptionRiskEngineService


class FxRiskEngineApi(APIView):
    """
    Advisory risk check for FX option BUY
    (Server-authoritative, Olymp-style)
    """

    def post(self, request):
        try:
            user_id = int(request.data["user_id"])
            currency_pair = request.data["currency_pair"]
            option_type = request.data["option_type"].upper()
            lot_quantity = int(request.data["lot_quantity"])
            contract_size = int(request.data["contract_size"])

            expiry_raw = request.data["expiry_datetime"]
            expiry_datetime = datetime.fromisoformat(
                expiry_raw.replace("Z", "+00:00")
            )
            if timezone.is_naive(expiry_datetime):
                return Response(
                    {
                        "error": (
                            "expiry_datetime must include timezone offset, "
                            "for example 2026-02-11T17:30:00+05:30"
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if expiry_datetime <= timezone.now():
                return Response(
                    {"allowed": False, "reason": "EXPIRY_IN_PAST"},
                    status=status.HTTP_200_OK,
                )

            spot_price = FxCurrencyService.get_pair_price(currency_pair)
            strike_price = round(spot_price, 6)

            days_to_expiry = max(
                (expiry_datetime.date() - timezone.now().date()).days,
                1,
            )
            risk_free_rate = 0.05
            volatility = 0.02

            if option_type == "CALL":
                option_premium = FxOptionPricingService.price_call_option(
                    spot_price,
                    strike_price,
                    days_to_expiry,
                    risk_free_rate,
                    volatility,
                )
            else:
                option_premium = FxOptionPricingService.price_put_option(
                    spot_price,
                    strike_price,
                    days_to_expiry,
                    risk_free_rate,
                    volatility,
                )

            option_premium = max(0.0005, min(option_premium, 0.005))
            required_premium = option_premium * contract_size * lot_quantity

            FxOptionExpiryService.close_expired_positions(user_id=user_id)

            balance = AccountBalance.objects.get(user_id=user_id)
            available_balance = balance.balance
            current_open_risk = (
                FxOptionPosition.objects.filter(user_id=user_id, is_open=True).aggregate(
                    sum=Sum("total_premium_paid")
                )["sum"]
                or 0
            )
            max_allowed_loss = available_balance * 0.9

            if not FxOptionRiskEngineService.has_sufficient_balance(
                available_balance,
                required_premium,
            ):
                return Response(
                    {"allowed": False, "reason": "INSUFFICIENT_BALANCE"},
                    status=status.HTTP_200_OK,
                )

            if not FxOptionRiskEngineService.within_loss_limit(
                current_open_risk,
                required_premium,
                max_allowed_loss,
            ):
                return Response(
                    {"allowed": False, "reason": "MAX_LOSS_EXCEEDED"},
                    status=status.HTTP_200_OK,
                )

            return Response(
                {
                    "allowed": True,
                    "estimated_premium": required_premium,
                },
                status=status.HTTP_200_OK,
            )

        except Exception as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )
