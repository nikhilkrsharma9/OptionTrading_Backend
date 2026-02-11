class FxOptionPricingService:
    """Fixed-payout helper for binary options."""

    @staticmethod
    def calculate_profit_on_win(investment_amount: float, payout_percent: float) -> float:
        if investment_amount <= 0:
            raise ValueError("investment_amount must be positive")
        if payout_percent <= 0:
            raise ValueError("payout_percent must be positive")
        return investment_amount * payout_percent

    @classmethod
    def calculate_credit_on_win(cls, investment_amount: float, payout_percent: float) -> float:
        return investment_amount + cls.calculate_profit_on_win(investment_amount, payout_percent)
