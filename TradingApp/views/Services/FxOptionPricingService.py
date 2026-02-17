class FxOptionPricingService:
    """Settlement helper for binary options."""

    @staticmethod
    def calculate_profit_on_win(investment_amount: float, admin_charge_percent: float) -> float:
        if investment_amount <= 0:
            raise ValueError("investment_amount must be positive")
        if admin_charge_percent < 0 or admin_charge_percent > 1:
            raise ValueError("admin_charge_percent must be between 0 and 1")
        return (investment_amount * 2 * (1 - admin_charge_percent)) - investment_amount

    @classmethod
    def calculate_credit_on_win(cls, investment_amount: float, admin_charge_percent: float) -> float:
        return investment_amount + cls.calculate_profit_on_win(investment_amount, admin_charge_percent)
