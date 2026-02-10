from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from datetime import datetime
from django.db.models import Sum

from ..Services.FxOderEngineService import FxOptionOrderEngineService
from ..Services.FxRiskEngineService import FxOptionRiskEngineService
from ..Services.FxCurrencyService import FxCurrencyService
from ..Services.FxOptionPricingService import FxOptionPricingService
from ...models import AccountBalance, FxOptionPosition

CONTRACT_SIZE = 10000 # No of units per lot
class FxOptionOrderApi(APIView):
    def post(self, request):
        try:
            # --------------------------------------------------
            # 1️⃣ Read intent (no money from client)
            # --------------------------------------------------
            user_id = int(request.data["user_id"])
            currency_pair = request.data["currency_pair"]
            option_type = request.data["option_type"].upper()
            lot_quantity = int(request.data["lot_quantity"])
            contract_size = CONTRACT_SIZE
            expiry_date = datetime.strptime(
                request.data["expiry_date"], "%Y-%m-%d"
            ).date()

            if option_type not in ("CALL", "PUT"):
                return Response({"error": "Invalid option_type"}, status=400)

            # --------------------------------------------------
            # 2️⃣ Spot price (PAIR PRICE ONLY)
            # --------------------------------------------------
            spot_price = FxCurrencyService.get_pair_price(currency_pair)

            # --------------------------------------------------
            # 3️⃣ ATM enforcement (Olymp-style)
            # --------------------------------------------------
            strike_price = round(spot_price, 6)

            # --------------------------------------------------
            # 4️⃣ Pricing (server authority)
            # --------------------------------------------------
            days_to_expiry = max(
                (expiry_date - datetime.utcnow().date()).days, 1
            )

            RISK_FREE_RATE = 0.05
            VOLATILITY = 0.02

            if option_type == "CALL":
                raw_premium = FxOptionPricingService.price_call_option(
                    spot_price,
                    strike_price,
                    days_to_expiry,
                    RISK_FREE_RATE,
                    VOLATILITY
                )
            else:
                raw_premium = FxOptionPricingService.price_put_option(
                    spot_price,
                    strike_price,
                    days_to_expiry,
                    RISK_FREE_RATE,
                    VOLATILITY
                )

            # --------------------------------------------------
            # 5️⃣ Premium normalization (platform safety)
            # --------------------------------------------------
            MIN_PREMIUM = 0.0005
            MAX_PREMIUM = 0.005

            option_premium = max(
                MIN_PREMIUM,
                min(raw_premium, MAX_PREMIUM)
            )

            # --------------------------------------------------
            # 6️⃣ Required premium (max loss)
            # --------------------------------------------------
            required_premium = option_premium * contract_size * lot_quantity

            # --------------------------------------------------
            # 7️⃣ Load balance & current open risk
            # --------------------------------------------------
            balance = AccountBalance.objects.get(user_id=user_id)
            available_balance = balance.balance

            current_open_risk = (
                FxOptionPosition.objects
                .filter(user_id=user_id, is_open=True)
                .aggregate(sum=Sum("total_premium_paid"))["sum"] or 0
            )

            max_allowed_loss = available_balance * 0.9

            # --------------------------------------------------
            # 8️⃣ Risk checks (unchanged service)
            # --------------------------------------------------
            if not FxOptionRiskEngineService.has_sufficient_balance(
                available_balance,
                required_premium
            ):
                return Response(
                    {"error": "Insufficient balance"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if not FxOptionRiskEngineService.within_loss_limit(
                current_open_risk,
                required_premium,
                max_allowed_loss
            ):
                return Response(
                    {"error": "Max loss exceeded"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # --------------------------------------------------
            # 9️⃣ Place BUY order (no SELL ever)
            # --------------------------------------------------
            order, position = FxOptionOrderEngineService.place_buy_order(
                user_id=user_id,
                currency_pair=currency_pair,
                option_type=option_type,
                spot_price=spot_price,
                strike_price=strike_price,
                option_premium=option_premium,
                contract_size=contract_size,
                lot_quantity=lot_quantity,
                expiry_date=expiry_date,
            )

            return Response(
                {
                    "user_id": user_id,
                    "order_id": order.id,
                    "position_id": position.id,
                    "status": "OPEN",
                    "currency_pair": currency_pair,
                    "option_type": option_type,
                    "strike_price": strike_price,
                    "spot_price": spot_price,
                    "lot": lot_quantity,
                    "option_premium": option_premium,
                    "total_premium_paid": required_premium,
                    "expiry_date": expiry_date
                },
                status=status.HTTP_201_CREATED
            )

        except Exception as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )
