from datetime import date
from ...models import FxOptionPosition
from .FxOptionPnLService import FxOptionPnLService
from ..Services.FxAccountLedgerService import AccountLedgerService


class FxOptionExpiryService:
    @staticmethod
    def settle_expired_positions(*, spot_price_map: dict):
        """
        spot_price_map example:
        {
            "EURUSD": 1.0925,
            "USDINR": 83.10
        }
        """
        
        today = date.today()
        positions = FxOptionPosition.objects.filter(is_open=True, expiry_date__lte=today)
        for position in positions:
            spot_price = spot_price_map.get(position.currency_pair)
            if not spot_price:
                continue
            pnl = FxOptionPnLService.calculate_position_pnl(
                option_type=position.option_type,
                spot_price=spot_price,
                strike_price=position.strike_price,
                contract_size=position.contract_size,
                lot_quantity=position.lot_quantity,
                total_premium_paid=position.total_premium_paid
            )
            position.is_open = False
            position.realized_pnl = pnl
            position.save()

            if pnl > 0:
                AccountLedgerService.credit(
                    user_id=position.user_id,
                    amount=pnl,
                    reason="FX_OPTION_PNL",
                    reference_id=position.id
                )