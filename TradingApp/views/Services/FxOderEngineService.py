from django.db import transaction
from django.utils import timezone

from ...models import FxOptionOrder, FxOptionPosition
from .FxAccountLedgerService import AccountLedgerService


class FxOptionOrderEngineService:
    """
    Fixed-time binary option order engine (BUY ONLY)

    - Creates one order
    - Creates one position
    - No SELL logic
    - Investment amount is max loss
    """

    @staticmethod
    @transaction.atomic
    def place_buy_order(
        *,
        user_id: int,
        currency_pair: str,
        option_type: str,
        strike_price: float,
        investment_amount: float,
        payout_percent: float,
        equality_rule: str,
        expiry_duration: str,
        expiry_seconds: int,
        expiry_datetime,
    ):
        if investment_amount <= 0:
            raise Exception("Invalid investment amount")
        if payout_percent <= 0:
            raise Exception("Invalid payout percent")

        order = FxOptionOrder.objects.create(
            user_id=user_id,
            currency_pair=currency_pair,
            option_type=option_type,
            strike_price=strike_price,
            investment_amount=investment_amount,
            payout_percent=payout_percent,
            equality_rule=equality_rule,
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
            payout_percent=payout_percent,
            equality_rule=equality_rule,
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
