from datetime import date 
from ...models import FxOptionOrder, FxOptionPosition 
from ..Services.FxAccountLedgerService import AccountLedgerService
"""
    Inputs:
    - user_id: Identifier of the trader placing the order.
    - currency_pair: The FX pair being traded (e.g., "EUR/USD").
    - option_type: "CALL" or "PUT".
    - spot_price: Current market price of the underlying currency pair.
    - strike_price: Agreed exercise price of the option.
    - option_premium: Price paid per unit of the option.
    - contract_size: Number of units per lot.
    - lot_quantity: Number of lots purchased.
    - expiry_date: Date when the option contract expires.

    Outputs:
    - Returns a newly created FxOptionOrder instance.
    - Persists both order and position records in the database.
"""

class FxOptionOrderEngineService:
    @staticmethod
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
        expiry_date: date,
    ) -> tuple[FxOptionOrder, FxOptionPosition]:
        
        total_premium = option_premium * contract_size * lot_quantity
        
        # 1️⃣ Create Order
        order = FxOptionOrder.objects.create(
            user_id=user_id,
            currency_pair=currency_pair,
            option_type=option_type,
            spot_price=spot_price,
            strike_price=strike_price,
            option_premium=option_premium,
            contract_size=contract_size,
            lot_quantity=lot_quantity,
            total_premium_paid=total_premium,
            expiry_date=expiry_date,
            status="OPEN",
            )
        
        # AFTER order is created
        AccountLedgerService.debit(
            user_id=user_id,
            amount=total_premium,
            reason="FX_OPTION_PREMIUM",
            reference_id=order.id
        )
        
        # 2️⃣ Create Position
        position = FxOptionPosition.objects.create(
            user_id=user_id,
            currency_pair=currency_pair,
            option_type=option_type,
            strike_price=strike_price,
            option_premium=option_premium,
            contract_size=contract_size,
            lot_quantity=lot_quantity,
            total_premium_paid=total_premium,
            expiry_date=expiry_date,
            is_open=True,
         )
        
        return order, position