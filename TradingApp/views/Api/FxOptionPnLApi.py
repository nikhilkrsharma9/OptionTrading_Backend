from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ...models import FxOptionPosition
from ...serializers import FxOptionPnLResponseSerializer
from ..Services.FxCurrencyService import FxCurrencyService
from ..Services.FxOptionCloseService import FxOptionCloseService


class FxOptionPnLApi(APIView):
    """Returns a live directional snapshot for an open binary option position."""

    def get(self, request, position_id: int):
        try:
            position = FxOptionPosition.objects.get(id=position_id, is_open=True)

            if position.expiry_datetime <= timezone.now():
                result = FxOptionCloseService.close_position(
                    position_id=position.id,
                    order_status="EXPIRED",
                )
                return Response(
                    {
                        "position_id": position.id,
                        "status": "EXPIRED",
                        "detail": "Position expired and was auto-settled.",
                        "result": result["result"],
                        "close_price": result["close_price"],
                        "credited_amount": result["credited_amount"],
                        "realized_pnl": result["realized_pnl"],
                        "settlement_event_channel": "fx_option_results",
                    },
                    status=status.HTTP_200_OK,
                )

            spot_price = FxCurrencyService.get_pair_price(position.currency_pair)
            if position.option_type == "CALL":
                currently_winning = spot_price > position.strike_price
            else:
                currently_winning = spot_price < position.strike_price

            payload = {
                "position_id": position.id,
                "currency_pair": position.currency_pair,
                "option_type": position.option_type,
                "spot_price": spot_price,
                "strike_price": position.strike_price,
                "expiry_datetime": position.expiry_datetime,
                "investment_amount": position.investment_amount,
                "payout_percent": position.payout_percent,
                "equality_rule": position.equality_rule,
                "expiry_duration": position.expiry_duration,
                "expiry_seconds": position.expiry_seconds,
                "countdown_seconds": max(
                    int((position.expiry_datetime - timezone.now()).total_seconds()),
                    0,
                ),
                "status": "OPEN",
                "direction": "WINNING" if currently_winning else "LOSING",
                "settlement_event_channel": "fx_option_results",
            }
            return Response(FxOptionPnLResponseSerializer(payload).data)

        except FxOptionPosition.DoesNotExist:
            return Response(
                {"error": "Position not found or already closed"},
                status=status.HTTP_404_NOT_FOUND,
            )

        except Exception as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )
