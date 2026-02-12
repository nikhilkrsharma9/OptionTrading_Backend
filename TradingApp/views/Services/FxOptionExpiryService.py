from django.db import transaction
from django.utils import timezone

from ...models import FxOptionPosition
from .FxOptionCloseService import FxOptionCloseService


class FxOptionExpiryService:
    """
    FX Option Expiry Service

    - Auto-closes all expired OPEN positions
    - Uses SAME logic as manual close
    - Safe to run multiple times
    """

    @staticmethod
    def close_expired_positions(user_id: int | None = None):
        now = timezone.now()

        queryset = FxOptionPosition.objects.filter(
            is_open=True,
            expiry_datetime__lte=now,
        )
        if user_id is not None:
            queryset = queryset.filter(user_id=user_id)
        expired_positions = queryset.values_list("id", flat=True)

        results = {
            "expired": 0,
            "errors": 0,
            "details": [],
        }

        for position_id in expired_positions:
            try:
                with transaction.atomic():
                    closed_details = FxOptionCloseService.close_position(
                        position_id=position_id,
                        order_status="EXPIRED",
                    )
                results["expired"] += 1
                results["details"].append(closed_details)
            except Exception:
                results["errors"] += 1

        return results
