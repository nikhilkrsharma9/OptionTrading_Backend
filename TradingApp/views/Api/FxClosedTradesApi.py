from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone

from ...models import FxOptionPosition
from ..Services.FxOptionExpiryService import FxOptionExpiryService
from ._session_user import get_session_user_id


class FxClosedTradesApi(APIView):
    """Returns closed option trades for the logged-in user (latest first)."""

    @staticmethod
    def _format_datetime(value):
        if value is None:
            return None
        return timezone.localtime(value).strftime("%Y-%m-%d %H:%M:%S")

    def get(self, request):
        try:
            user_id = get_session_user_id(request)
            FxOptionExpiryService.close_timer_reached_positions(user_id=user_id)

            limit_raw = request.GET.get("limit", "50")
            try:
                limit = max(1, min(int(limit_raw), 200))
            except ValueError:
                limit = 50

            rows = (
                FxOptionPosition.objects.filter(user_id=user_id, is_open=False)
                .order_by("-closed_at", "-id")[:limit]
            )

            payload = []
            for p in rows:
                payload.append(
                    {
                        "position_id": p.id,
                        "currency_pair": p.currency_pair,
                        "option_type": p.option_type,
                        "result": p.result,
                        "strike_price": p.strike_price,
                        "close_price": p.close_price,
                        "investment_amount": p.investment_amount,
                        "admin_charge_percent": p.admin_charge_percent,
                        "credited_amount": (
                            (p.investment_amount * 2) * (1 - p.admin_charge_percent)
                            if p.result == "WIN"
                            else (p.investment_amount * (1 - p.admin_charge_percent) if p.result == "REFUND" else 0.0)
                        ),
                        "realized_pnl": p.realized_pnl,
                        "auto_close_duration": p.expiry_duration,
                        "auto_close_seconds": p.expiry_seconds,
                        "auto_close_datetime": self._format_datetime(p.expiry_datetime),
                        "closed_at": self._format_datetime(p.closed_at),
                    }
                )

            return Response({"count": len(payload), "trades": payload}, status=status.HTTP_200_OK)
        except Exception as error:
            return Response({"error": str(error)}, status=status.HTTP_400_BAD_REQUEST)
