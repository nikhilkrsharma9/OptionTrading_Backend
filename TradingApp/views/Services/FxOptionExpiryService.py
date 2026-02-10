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
    def close_expired_positions():
        now = timezone.now()

        # --------------------------------------------------
        # 1️⃣ Fetch expired & open positions
        # --------------------------------------------------
        expired_positions = (
            FxOptionPosition.objects
            .filter(is_open=True, expiry_date__lte=now.date())
            .values_list("id", flat=True)
        )

        # --------------------------------------------------
        # 2️⃣ Close one-by-one safely
        # --------------------------------------------------
        results = {
            "closed": 0,
            "errors": 0,
        }

        for position_id in expired_positions:
            try:
                with transaction.atomic():
                    FxOptionCloseService.close_position(
                        position_id=position_id
                    )
                results["closed"] += 1
            except Exception:
                # Ignore already-closed or transient errors
                results["errors"] += 1

        return results
