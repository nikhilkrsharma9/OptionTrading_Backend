from django.db import transaction
from django_redis import get_redis_connection
from django.utils import timezone
import json

from ...models import FxOptionOrder, FxOptionPosition
from .FxAccountLedgerService import AccountLedgerService
from .FxCurrencyService import FxCurrencyService


class FxOptionCloseService:
    """
    Fixed-time binary option close service.

    - CLOSES an OPEN position
    - Uses direction-only settlement
    - Timer-based settlement with direction-only logic
    """

    @staticmethod
    def _is_win(trade_side: str, option_type: str, close_price: float, strike_price: float) -> bool:
        if option_type == "CALL":
            buy_win = close_price > strike_price
        elif option_type == "PUT":
            buy_win = close_price < strike_price
        else:
            raise Exception("Invalid option type")

        if trade_side == "BUY":
            return buy_win
        if trade_side == "SELL":
            return not buy_win and close_price != strike_price
        raise Exception("Invalid trade side")

    @staticmethod
    @transaction.atomic
    def close_position(*, position_id: int):
        position = FxOptionPosition.objects.select_for_update().get(id=position_id)
        if not position.is_open:
            raise Exception("Position already settled")

        now = timezone.now()
        if now < position.expiry_datetime:
            raise Exception("Timer not reached yet")

        matching_order = (
            FxOptionOrder.objects.select_for_update()
            .filter(
                user_id=position.user_id,
                currency_pair=position.currency_pair,
                trade_side=position.trade_side,
                option_type=position.option_type,
                strike_price=position.strike_price,
                investment_amount=position.investment_amount,
                payout_percent=position.payout_percent,
                expiry_duration=position.expiry_duration,
                expiry_seconds=position.expiry_seconds,
                expiry_datetime=position.expiry_datetime,
                status="OPEN",
            )
            .order_by("-created_at")
            .first()
        )
        if not matching_order:
            raise Exception("Order already settled or missing")

        close_price = FxCurrencyService.get_pair_price(position.currency_pair)
        investment_amount = position.investment_amount
        win = FxOptionCloseService._is_win(
            position.trade_side,
            position.option_type,
            close_price,
            position.strike_price,
        )
        payout_profit = investment_amount * position.payout_percent
        premium_paid = investment_amount
        if win:
            credit_amount = investment_amount + payout_profit
            realized_pnl = payout_profit
            result = "WIN"
        else:
            credit_amount = 0.0
            realized_pnl = -investment_amount
            result = "LOSE"

        position.is_open = False
        position.closed_at = timezone.now()
        position.close_price = close_price
        position.realized_pnl = realized_pnl
        position.result = result
        position.save()

        matching_order.status = "CLOSED"
        matching_order.save(update_fields=["status"])

        if credit_amount > 0:
            AccountLedgerService.credit(
                user_id=position.user_id,
                amount=credit_amount,
                reason="FX_OPTION_PAYOUT",
                reference_id=position.id,
            )

        # Real-time trade result event for WebSocket gateway consumers.
        try:
            redis_conn = get_redis_connection("default")
            payload = json.dumps(
                {
                    "position_id": position.id,
                    "user_id": position.user_id,
                    "currency_pair": position.currency_pair,
                    "trade_side": position.trade_side,
                    "result": result,
                    "close_price": close_price,
                    "strike_price": position.strike_price,
                    "credited_amount": credit_amount,
                    "status": "CLOSED",
                }
            )
            redis_conn.publish(
                "fx_option_results",
                payload,
            )
        except Exception:
            pass

        return {
            "position_id": position.id,
            "status": "CLOSED",
            "trade_side": position.trade_side,
            "result": result,
            "close_price": close_price,
            "investment_amount": investment_amount,
            "premium_paid": premium_paid,
            "payout_percent": position.payout_percent,
            "credited_amount": credit_amount,
            "realized_pnl": realized_pnl,
        }
