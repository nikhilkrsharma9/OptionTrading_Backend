from django.db import transaction
from django.utils import timezone

from ...models import FxOptionOrder, FxOptionPosition
from .FxAccountLedgerService import AccountLedgerService


class FxOptionOrderEngineService:
    """
    FX Option Order Engine (BUY ONLY)

    - Creates ONE order
    - Creates ONE position
    - No SELL logic
    - Premium is max loss
    """

    @staticmethod
    @transaction.atomic
    def place_buy_order(
        *,
        user_id: int,
        currency_pair: str,
        option_type: str,
        spot_price: float,
        strike_price: float,
        option_premium: float,
        contract_size: int,
        lot_quantity: int,
        expiry_datetime,
    ):
        # --------------------------------------------------
        # 1️⃣ Required premium (max loss)
        # --------------------------------------------------
        total_premium_paid = option_premium * contract_size * lot_quantity

        if total_premium_paid <= 0:
            raise Exception("Invalid premium calculation")

        # --------------------------------------------------
        # 2️⃣ Create ORDER (BUY)
        # --------------------------------------------------
        order = FxOptionOrder.objects.create(
            user_id=user_id,
            currency_pair=currency_pair,
            option_type=option_type,
            spot_price=spot_price,
            strike_price=strike_price,
            option_premium=option_premium,
            contract_size=contract_size,
            lot_quantity=lot_quantity,
            total_premium_paid=total_premium_paid,
            expiry_datetime=expiry_datetime,
            status="OPEN",
            created_at=timezone.now(),
        )

        # --------------------------------------------------
        # 3️⃣ Create POSITION (OPEN)
        # --------------------------------------------------
        position = FxOptionPosition.objects.create(
            user_id=user_id,
            currency_pair=currency_pair,
            option_type=option_type,
            strike_price=strike_price,
            option_premium=option_premium,
            contract_size=contract_size,
            lot_quantity=lot_quantity,
            total_premium_paid=total_premium_paid,
            expiry_datetime=expiry_datetime,
            is_open=True,
        )

        # --------------------------------------------------
        # 4️⃣ Ledger debit (PREMIUM ONLY)
        # --------------------------------------------------
        AccountLedgerService.debit(
            user_id=user_id,
            amount=total_premium_paid,
            reason="FX_OPTION_PREMIUM",
            reference_id=order.id,
        )

        return order, position
