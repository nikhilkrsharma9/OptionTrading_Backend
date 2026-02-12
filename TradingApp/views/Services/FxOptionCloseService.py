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
    - Manual close and expiry use the same logic
    """

    @staticmethod
    def _is_win(option_type: str, close_price: float, strike_price: float) -> bool:
        if option_type == "CALL":
            return close_price > strike_price
        if option_type == "PUT":
            return close_price < strike_price
        raise Exception("Invalid option type")

    @staticmethod
    @transaction.atomic
    def close_position(*, position_id: int, order_status: str = "CLOSED"):
        position = FxOptionPosition.objects.select_for_update().get(id=position_id)
        if not position.is_open:
            raise Exception("Position already settled")

        now = timezone.now()
        # Manual close is allowed only before expiry.
        if order_status != "EXPIRED" and now >= position.expiry_datetime:
            raise Exception("Position is expired; cannot be manually closed")
        # Expiry settlement is allowed only at/after expiry.
        if order_status == "EXPIRED" and now < position.expiry_datetime:
            raise Exception("Position is not expired yet")

        matching_order = (
            FxOptionOrder.objects.select_for_update()
            .filter(
                user_id=position.user_id,
                currency_pair=position.currency_pair,
                option_type=position.option_type,
                strike_price=position.strike_price,
                investment_amount=position.investment_amount,
                payout_percent=position.payout_percent,
                equality_rule=position.equality_rule,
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
        # If still open at expiry, always settle as full loss.
        if order_status == "EXPIRED":
            credit_amount = 0.0
            realized_pnl = -investment_amount
            result = "EXPIRED (FULL LOSS)"
        else:
            is_equal = close_price == position.strike_price
            win = FxOptionCloseService._is_win(position.option_type, close_price, position.strike_price)
            payout_profit = investment_amount * position.payout_percent
            if win:
                credit_amount = investment_amount + payout_profit
                realized_pnl = payout_profit
                result = "WIN"
            elif is_equal and position.equality_rule == "DRAW":
                credit_amount = investment_amount
                realized_pnl = 0.0
                result = "DRAW"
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

        matching_order.status = order_status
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
                    "result": result,
                    "close_price": close_price,
                    "strike_price": position.strike_price,
                    "credited_amount": credit_amount,
                    "status": order_status,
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
            "status": order_status,
            "result": result,
            "close_price": close_price,
            "investment_amount": investment_amount,
            "payout_percent": position.payout_percent,
            "equality_rule": position.equality_rule,
            "credited_amount": credit_amount,
            "realized_pnl": realized_pnl,
        }
