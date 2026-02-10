from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Sum

from ..Services.FxRiskEngineService import FxOptionRiskEngineService
from ..Services.FxCurrencyService import FxCurrencyService
from ..Services.FxOptionPricingService import FxOptionPricingService
from ...models import AccountBalance, FxOptionPosition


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
            expiry_date = request.data["expiry_date"]

            # 1️⃣ Spot price
            spot_price = FxCurrencyService.get_pair_price(currency_pair)

            # 2️⃣ ATM strike (same as order API)
            strike_price = round(spot_price, 6)

            # 3️⃣ Price option (same logic)
            days_to_expiry = 1  # advisory; exact calc not critical here
            RISK_FREE_RATE = 0.05
            VOLATILITY = 0.02

            if option_type == "CALL":
                option_premium = FxOptionPricingService.price_call_option(
                    spot_price,
                    strike_price,
                    days_to_expiry,
                    RISK_FREE_RATE,
                    VOLATILITY
                )
            else:
                option_premium = FxOptionPricingService.price_put_option(
                    spot_price,
                    strike_price,
                    days_to_expiry,
                    RISK_FREE_RATE,
                    VOLATILITY
                )

            # Normalize (same as order API)
            option_premium = max(0.0005, min(option_premium, 0.005))
            required_premium = option_premium * contract_size * lot_quantity

            # 4️⃣ Balance & risk (SERVER truth)
            balance = AccountBalance.objects.get(user_id=user_id)
            available_balance = balance.balance

            current_open_risk = (
                FxOptionPosition.objects
                .filter(user_id=user_id, is_open=True)
                .aggregate(sum=Sum("total_premium_paid"))["sum"] or 0
            )

            max_allowed_loss = available_balance * 0.9

            # 5️⃣ Risk checks
            if not FxOptionRiskEngineService.has_sufficient_balance(
                available_balance,
                required_premium
            ):
                return Response(
                    {"allowed": False, "reason": "INSUFFICIENT_BALANCE"},
                    status=status.HTTP_200_OK
                )

            if not FxOptionRiskEngineService.within_loss_limit(
                current_open_risk,
                required_premium,
                max_allowed_loss
            ):
                return Response(
                    {"allowed": False, "reason": "MAX_LOSS_EXCEEDED"},
                    status=status.HTTP_200_OK
                )

            return Response(
                {
                    "allowed": True,
                    "estimated_premium": required_premium
                },
                status=status.HTTP_200_OK
            )

        except Exception as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )
