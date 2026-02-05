from datetime import date
from ...models import FxOptionPosition

class FxOptionPnLService:
    @staticmethod
    def calculate_intrinsic_value(
        option_type: str,
        spot_price: float,
        strike_price: float
    ) -> float:
        if option_type == "CALL":
            return max(spot_price - strike_price, 0)
        else:
            return max(strike_price - spot_price, 0)
        
    @staticmethod
    def calculate_position_pnl(
        *,
        option_type: str,
        spot_price: float,
        strike_price: float,
        contract_size: int,
        lot_quantity: int,
        total_premium_paid: float
    ) -> float:
        intrinsic_value = FxOptionPnLService.calculate_intrinsic_value(option_type, spot_price, strike_price)
        gross_payoff = intrinsic_value * contract_size * lot_quantity
        pnl = gross_payoff - total_premium_paid
        
        return round(pnl, 2)