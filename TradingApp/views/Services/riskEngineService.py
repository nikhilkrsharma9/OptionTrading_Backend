class RiskEngineService:
    
    @staticmethod
    def calculate_required_margin(
        option_premium: float,
        lot_size: int,
        quantity: int
    ) -> float:
        return option_premium * lot_size * quantity
    
    @staticmethod
    def check_balance(
        available_balance: float,
        required_margin: float,
        ) -> bool:
        return available_balance >= required_margin
    
    @staticmethod
    def check_max_loss(
        current_open_risk: float,
        new_trade_risk: float,
        max_allowed_loss: float
    ) -> bool:
        total_risk = current_open_risk + new_trade_risk
        return total_risk <= max_allowed_loss
    
    @staticmethod
    def check_quantity_limit(
        quantity: int,
        max_quantity_allowed: int
    ) -> bool:
        return quantity <= max_quantity_allowed