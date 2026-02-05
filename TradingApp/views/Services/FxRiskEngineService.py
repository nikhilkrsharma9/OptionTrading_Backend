class FxOptionRiskEngineService:
    """
    FX OPTION RISK ENGINE (BUY SIDE)

    Definitions:
    - option_premium        → price per 1 unit of base currency
    - contract_size         → units per lot (e.g. 100,000 for FX)
    - lot_quantity          → number of lots
    - available_balance     → free account balance (in account currency)
    - required_premium      → total premium to be paid upfront
    - current_open_risk     → total premium already paid on open positions
    - max_allowed_loss      → max risk user/account can take
    """

    @staticmethod
    def calculate_required_premium(
        option_premium: float,
        contract_size: int,
        lot_quantity: int
    ) -> float:
        return option_premium * contract_size * lot_quantity

    @staticmethod
    def has_sufficient_balance(
        available_balance: float,
        required_premium: float
    ) -> bool:
        return available_balance >= required_premium

    @staticmethod
    def within_loss_limit(
        current_open_risk: float,
        new_trade_risk: float,
        max_allowed_loss: float
    ) -> bool:
        total_risk = current_open_risk + new_trade_risk
        return total_risk <= max_allowed_loss

    @staticmethod
    def within_lot_limit(
        lot_quantity: int,
        max_lots_allowed: int
    ) -> bool:
        return lot_quantity <= max_lots_allowed
