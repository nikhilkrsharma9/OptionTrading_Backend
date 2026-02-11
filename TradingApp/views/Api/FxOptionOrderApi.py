from datetime import datetime

from django.db.models import Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ...models import AccountBalance, FxOptionPosition
from ..Services.FxCurrencyService import FxCurrencyService
from ..Services.FxOderEngineService import FxOptionOrderEngineService
from ..Services.FxOptionExpiryService import FxOptionExpiryService
from ..Services.FxOptionPricingService import FxOptionPricingService
from ..Services.FxRiskEngineService import FxOptionRiskEngineService

CONTRACT_SIZE = 10000


class FxOptionOrderApi(APIView):
    def post(self, request):
        try:
            user_id = int(request.data["user_id"])
            currency_pair = request.data["currency_pair"]
            option_type = request.data["option_type"].upper()
            lot_quantity = int(request.data["lot_quantity"])
            contract_size = CONTRACT_SIZE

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
            if option_type not in ("CALL", "PUT"):
                return Response({"error": "Invalid option_type"}, status=400)
            if expiry_datetime <= timezone.now():
                return Response(
                    {"error": "expiry_datetime must be in the future"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            spot_price = FxCurrencyService.get_pair_price(currency_pair)
            strike_price = round(spot_price, 6)

            days_to_expiry = max(
                (expiry_datetime.date() - timezone.now().date()).days, 1
            )

            risk_free_rate = 0.05
            volatility = 0.02

            if option_type == "CALL":
                raw_premium = FxOptionPricingService.price_call_option(
                    spot_price,
                    strike_price,
                    days_to_expiry,
                    risk_free_rate,
                    volatility,
                )
            else:
                raw_premium = FxOptionPricingService.price_put_option(
                    spot_price,
                    strike_price,
                    days_to_expiry,
                    risk_free_rate,
                    volatility,
                )

            min_premium = 0.0005
            max_premium = 0.005
            option_premium = max(min_premium, min(raw_premium, max_premium))

            required_premium = option_premium * contract_size * lot_quantity

            # Keep state fresh so expired positions are not treated as open.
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
                    {"error": "Insufficient balance"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if not FxOptionRiskEngineService.within_loss_limit(
                current_open_risk,
                required_premium,
                max_allowed_loss,
            ):
                return Response(
                    {"error": "Max loss exceeded"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            order, position = FxOptionOrderEngineService.place_buy_order(
                user_id=user_id,
                currency_pair=currency_pair,
                option_type=option_type,
                spot_price=spot_price,
                strike_price=strike_price,
                option_premium=option_premium,
                contract_size=contract_size,
                lot_quantity=lot_quantity,
                expiry_datetime=expiry_datetime,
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
                    "expiry_datetime": expiry_datetime,
                },
                status=status.HTTP_201_CREATED,
            )

        except Exception as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )
