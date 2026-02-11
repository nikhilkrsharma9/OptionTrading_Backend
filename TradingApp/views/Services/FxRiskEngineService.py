class FxOptionRiskEngineService:
    """Risk checks for fixed-time binary option positions."""

    @staticmethod
    def has_sufficient_balance(available_balance: float, required_amount: float) -> bool:
        return available_balance >= required_amount

    @staticmethod
    def within_loss_limit(
        current_open_risk: float,
        new_trade_risk: float,
        max_allowed_loss: float,
    ) -> bool:
        total_risk = current_open_risk + new_trade_risk
        return total_risk <= max_allowed_loss

    @staticmethod
    def within_pair_imbalance_limit(
        current_call_exposure: float,
        current_put_exposure: float,
        new_option_type: str,
        new_investment_amount: float,
        max_imbalance: float,
    ) -> bool:
        call_exposure = current_call_exposure + (new_investment_amount if new_option_type == "CALL" else 0.0)
        put_exposure = current_put_exposure + (new_investment_amount if new_option_type == "PUT" else 0.0)
        return abs(call_exposure - put_exposure) <= max_imbalance
