from datetime import timedelta

from django.db.models import Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ...models import AccountBalance, FxOptionPosition
from ...serializers import FxBinaryTradeRequestSerializer, FxOptionOrderResponseSerializer
from ..Services.FxCurrencyService import FxCurrencyService
from ..Services.FxMarketHoursService import FxMarketHoursService
from ..Services.FxOderEngineService import FxOptionOrderEngineService
from ..Services.FxOptionExpiryService import FxOptionExpiryService
from ..Services.FxRiskEngineService import FxOptionRiskEngineService
from ..Services.FxBinaryConfigService import FxBinaryConfigService
from ._session_user import get_session_user_id


class FxOptionOrderApi(APIView):
    def post(self, request):
        try:
            if FxMarketHoursService.is_market_closed():
                return Response(
                    FxMarketHoursService.market_closed_payload(),
                    status=status.HTTP_403_FORBIDDEN,
                )

            user_id = get_session_user_id(request)
            input_serializer = FxBinaryTradeRequestSerializer(data=request.data)
            input_serializer.is_valid(raise_exception=True)
            payload_data = input_serializer.validated_data
            currency_pair = payload_data["currency_pair"]
            option_type = payload_data["option_type"]
            investment_amount = payload_data["investment_amount"]
            expiry_duration, expiry_seconds = FxBinaryConfigService.resolve_expiry(
                payload_data.get("auto_close_duration")
                or payload_data.get("timer_duration")
                or payload_data.get("expiry_duration"),
            )
            config = FxBinaryConfigService.get_asset_config(currency_pair)
            admin_charge_percent = FxBinaryConfigService.resolve_admin_charge_percent(config)
            expiry_datetime = timezone.now() + timedelta(seconds=expiry_seconds)

            spot_price = FxCurrencyService.get_pair_price(currency_pair)
            strike_price = round(spot_price, 6)

            FxOptionExpiryService.close_timer_reached_positions(user_id=user_id)

            balance = AccountBalance.objects.get(user_id=user_id)
            available_balance = balance.balance

            current_open_risk = (
                FxOptionPosition.objects.filter(user_id=user_id, is_open=True).aggregate(
                    sum=Sum("investment_amount")
                )["sum"]
                or 0
            )
            max_allowed_loss = available_balance * 0.9
            open_pair_positions = FxOptionPosition.objects.filter(
                user_id=user_id,
                currency_pair=currency_pair,
                is_open=True,
            )
            current_call_exposure = (
                open_pair_positions.filter(
                    option_type="CALL",
                ).aggregate(sum=Sum("investment_amount"))["sum"] or 0
            )
            current_put_exposure = (
                open_pair_positions.filter(
                    option_type="PUT",
                ).aggregate(sum=Sum("investment_amount"))["sum"] or 0
            )

            if not FxOptionRiskEngineService.has_sufficient_balance(
                available_balance,
                investment_amount,
            ):
                return Response(
                    {"error": "Insufficient balance"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if not FxOptionRiskEngineService.within_loss_limit(
                current_open_risk,
                investment_amount,
                max_allowed_loss,
            ):
                return Response(
                    {"error": "Max loss exceeded"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if not FxOptionRiskEngineService.within_pair_imbalance_limit(
                current_call_exposure=current_call_exposure,
                current_put_exposure=current_put_exposure,
                new_option_type=option_type,
                new_investment_amount=investment_amount,
                max_imbalance=config.max_pair_imbalance,
            ):
                return Response(
                    {"error": "Pair exposure imbalance exceeded"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            order, position = FxOptionOrderEngineService.place_order(
                user_id=user_id,
                currency_pair=currency_pair,
                option_type=option_type,
                strike_price=strike_price,
                investment_amount=investment_amount,
                admin_charge_percent=admin_charge_percent,
                expiry_duration=expiry_duration,
                expiry_seconds=expiry_seconds,
                expiry_datetime=expiry_datetime,
            )

            payload = {
                "user_id": user_id,
                "order_id": order.id,
                "position_id": position.id,
                "status": "OPEN",
                "currency_pair": currency_pair,
                "option_type": option_type,
                "strike_price": strike_price,
                "spot_price": spot_price,
                "investment_amount": investment_amount,
                "premium_paid": investment_amount,
                "admin_charge_percent": admin_charge_percent,
                "auto_close_duration": expiry_duration,
                "auto_close_seconds": expiry_seconds,
                "auto_close_datetime": expiry_datetime,
                "countdown_seconds": expiry_seconds,
            }
            return Response(
                FxOptionOrderResponseSerializer(payload).data,
                status=status.HTTP_201_CREATED,
            )

        except Exception as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )
