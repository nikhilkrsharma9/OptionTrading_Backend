from django.db import transaction
from datetime import datetime
from ...models import FxOptionPosition
from .FxOptionPnLService import FxOptionPnLService
from .FxAccountLedgerService import AccountLedgerService
from .FxCurrencyService import FxCurrencyService

class FxOptionCloseService:
    """
        Close an OPEN FX option position using live FX price from Redis
    """
    @staticmethod
    @transaction.atomic
    def close_position(*, position_id: int):
        # 1️⃣ Fetch open position
        position = FxOptionPosition.objects.select_for_update().get(id=position_id, is_open=True)
        
        # 2️⃣ Get live spot price from Redis
        spot_price = FxCurrencyService.get_rate(position.currency_pair)
        if spot_price is None:
            raise Exception("Live FX price not available")
        
        # 3️⃣ Calculate final PnL
        pnl = FxOptionPnLService.calculate_position_pnl(
            option_type=position.option_type,
            spot_price=spot_price,
            strike_price=position.strike_price,
            contract_size=position.contract_size,
            lot_quantity=position.lot_quantity,
            total_premium_paid=position.total_premium_paid
        )
        # 4️⃣ Close position
        position.is_open = False
        position.closed_at = datetime.utcnow()
        position.realized_pnl = pnl
        position.close_price = spot_price
        position.save()
        
        # 5️⃣ Credit profit only (loss already paid as premium)
        if pnl > 0:
            AccountLedgerService.credit(
                user_id=position.user_id,
                amount=pnl,
                reason="FX_OPTION_CLOSE_PNL",
                reference_id=position.id
            )
        return {
            "position_id": position.id,
            "close_price": spot_price,
            "realized_pnl": pnl,
            "status": "CLOSED"
        }