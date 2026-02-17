class FxOptionPnLService:
    """Directional settlement helper for fixed-time binary options."""

    @staticmethod
    def is_win(option_type: str, close_price: float, strike_price: float) -> bool:
        if option_type == "CALL":
            return close_price > strike_price
        if option_type == "PUT":
            return close_price < strike_price
        raise ValueError("Invalid option_type")

    @classmethod
    def calculate_realized_pnl(
        cls,
        *,
        option_type: str,
        close_price: float,
        strike_price: float,
        investment_amount: float,
        admin_charge_percent: float,
    ) -> float:
        if cls.is_win(option_type, close_price, strike_price):
            return (investment_amount * 2 * (1 - admin_charge_percent)) - investment_amount
        return -investment_amount
