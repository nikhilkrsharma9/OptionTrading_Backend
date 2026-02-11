from django.db import transaction
from django.utils import timezone

from ...models import FxOptionOrder, FxOptionPosition
from .FxCurrencyService import FxCurrencyService
from .FxOptionPnLService import FxOptionPnLService
from .FxAccountLedgerService import AccountLedgerService


class FxOptionCloseService:
    """
    FX Option Close Service

    - CLOSES an OPEN position
    - Does NOT create SELL orders
    - Credits profit only
    """

    @staticmethod
    @transaction.atomic
    def close_position(*, position_id: int, order_status: str = "CLOSED"):
        # --------------------------------------------------
        # 1️⃣ Lock & load position
        # --------------------------------------------------
        position = (
            FxOptionPosition.objects
            .select_for_update()
            .get(id=position_id, is_open=True)
        )

        # --------------------------------------------------
        # 2️⃣ Get live FX pair price
        # --------------------------------------------------
        close_price = FxCurrencyService.get_pair_price(
            position.currency_pair
        )

        # --------------------------------------------------
        # 3️⃣ Calculate PnL
        # --------------------------------------------------
        realized_pnl = FxOptionPnLService.calculate_position_pnl(
            option_type=position.option_type,
            spot_price=close_price,
            strike_price=position.strike_price,
            contract_size=position.contract_size,
            lot_quantity=position.lot_quantity,
            total_premium_paid=position.total_premium_paid,
        )

        # --------------------------------------------------
        # 4️⃣ Close position
        # --------------------------------------------------
        position.is_open = False
        position.closed_at = timezone.now()
        position.close_price = close_price
        position.realized_pnl = realized_pnl
        position.save()

        # Keep order lifecycle status in sync with the position lifecycle.
        matching_order = FxOptionOrder.objects.filter(
            user_id=position.user_id,
            currency_pair=position.currency_pair,
            option_type=position.option_type,
            strike_price=position.strike_price,
            option_premium=position.option_premium,
            contract_size=position.contract_size,
            lot_quantity=position.lot_quantity,
            total_premium_paid=position.total_premium_paid,
            expiry_datetime=position.expiry_datetime,
            status="OPEN",
        ).order_by("-created_at").first()
        if matching_order:
            matching_order.status = order_status
            matching_order.save(update_fields=["status"])

        # --------------------------------------------------
        # 5️⃣ Credit profit ONLY
        # --------------------------------------------------
        if realized_pnl > 0:
            AccountLedgerService.credit(
                user_id=position.user_id,
                amount=realized_pnl,
                reason="FX_OPTION_PNL",
                reference_id=position.id,
            )

        return {
            "position_id": position.id,
            "status": order_status,
            "close_price": close_price,
            "realized_pnl": realized_pnl,
        }
