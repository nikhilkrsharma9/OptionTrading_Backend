from django.db import transaction
from django.utils import timezone

from ...models import FxOptionOrder, FxOptionPosition
from .FxAccountLedgerService import AccountLedgerService


class FxOptionOrderEngineService:
    """
    Fixed-time binary option order engine (CALL/PUT only)

    - Creates one order
    - Creates one position
    - No BUY/SELL logic
    - Investment amount is max loss
    """

    @staticmethod
    @transaction.atomic
    def place_order(
        *,
        user_id: int,
        currency_pair: str,
        option_type: str,
        strike_price: float,
        investment_amount: float,
        admin_charge_percent: float,
        expiry_duration: str,
        expiry_seconds: int,
        expiry_datetime,
    ):
        if investment_amount <= 0:
            raise Exception("Invalid investment amount")
        if admin_charge_percent < 0 or admin_charge_percent > 1:
            raise Exception("Invalid admin charge percent")

        order = FxOptionOrder.objects.create(
            user_id=user_id,
            currency_pair=currency_pair,
            option_type=option_type,
            strike_price=strike_price,
            investment_amount=investment_amount,
            admin_charge_percent=admin_charge_percent,
            expiry_duration=expiry_duration,
            expiry_seconds=expiry_seconds,
            expiry_datetime=expiry_datetime,
            status="OPEN",
            created_at=timezone.now(),
        )

        position = FxOptionPosition.objects.create(
            user_id=user_id,
            currency_pair=currency_pair,
            option_type=option_type,
            strike_price=strike_price,
            investment_amount=investment_amount,
            admin_charge_percent=admin_charge_percent,
            expiry_duration=expiry_duration,
            expiry_seconds=expiry_seconds,
            expiry_datetime=expiry_datetime,
            is_open=True,
        )

        AccountLedgerService.debit(
            user_id=user_id,
            amount=investment_amount,
            reason="FX_OPTION_INVESTMENT",
            reference_id=order.id,
        )

        return order, position
