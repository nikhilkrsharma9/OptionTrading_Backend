from datetime import date 
from ...models import FxOptionOrder, FxOptionPosition 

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
    ) -> FxOptionOrder:
        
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
        
        # 2️⃣ Create Position
        FxOptionPosition.objects.create(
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
        
        return order