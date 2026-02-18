from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ...models import FxOptionPosition
from ...serializers import FxOptionPnLResponseSerializer
from ..Services.FxCurrencyService import FxCurrencyService
from ..Services.FxOptionCloseService import FxOptionCloseService
from ._session_user import get_session_user_id


class FxOptionPnLApi(APIView):
    """Returns a live directional snapshot for an open binary option position."""

    @staticmethod
    def _format_datetime(value):
        if value is None:
            return None
        return timezone.localtime(value).strftime("%Y-%m-%d %H:%M:%S")

    def get(self, request, position_id: int):
        try:
            user_id = None
            try:
                user_id = get_session_user_id(request)
            except ValidationError:
                user_id = None

            if user_id is None:
                position = FxOptionPosition.objects.get(id=position_id)
            else:
                position = FxOptionPosition.objects.get(id=position_id, user_id=user_id)

            if position.is_open and position.expiry_datetime <= timezone.now():
                result = FxOptionCloseService.close_position(
                    position_id=position.id,
                )
                return Response(
                    {
                        "position_id": position.id,
                        "status": "CLOSED",
                        "option_type": position.option_type,
                        "detail": "Timer reached and trade was auto-closed.",
                        "result": result["result"],
                        "close_price": result["close_price"],
                        "credited_amount": result["credited_amount"],
                        "realized_pnl": result["realized_pnl"],
                        "settlement_event_channel": "fx_option_results",
                    },
                    status=status.HTTP_200_OK,
                )

            if not position.is_open:
                return Response(
                    {
                        "position_id": position.id,
                        "status": "CLOSED",
                        "currency_pair": position.currency_pair,
                        "option_type": position.option_type,
                        "strike_price": position.strike_price,
                        "close_price": position.close_price,
                        "investment_amount": position.investment_amount,
                        "premium_paid": position.investment_amount,
                        "admin_charge_percent": position.admin_charge_percent,
                        "auto_close_duration": position.expiry_duration,
                        "auto_close_seconds": position.expiry_seconds,
                        "auto_close_datetime": self._format_datetime(position.expiry_datetime),
                        "countdown_seconds": 0,
                        "result": position.result,
                        "credited_amount": (
                            (position.investment_amount * 2) * (1 - position.admin_charge_percent)
                            if position.result == "WIN"
                            else (position.investment_amount * (1 - position.admin_charge_percent) if position.result == "REFUND" else 0.0)
                        ),
                        "realized_pnl": position.realized_pnl,
                        "closed_at": self._format_datetime(position.closed_at),
                        "settlement_event_channel": "fx_option_results",
                    },
                    status=status.HTTP_200_OK,
                )

            spot_price = FxCurrencyService.get_pair_price(position.currency_pair)
            currently_winning = FxOptionCloseService._is_win(
                position.option_type,
                spot_price,
                position.strike_price,
            )

            payload = {
                "position_id": position.id,
                "currency_pair": position.currency_pair,
                "option_type": position.option_type,
                "spot_price": spot_price,
                "strike_price": position.strike_price,
                "auto_close_datetime": self._format_datetime(position.expiry_datetime),
                "investment_amount": position.investment_amount,
                "premium_paid": position.investment_amount,
                "admin_charge_percent": position.admin_charge_percent,
                "auto_close_duration": position.expiry_duration,
                "auto_close_seconds": position.expiry_seconds,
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
            return Response({"error": "Position not found"}, status=status.HTTP_404_NOT_FOUND)

        except Exception as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )
