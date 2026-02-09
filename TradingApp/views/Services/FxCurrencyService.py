from ...views.Currency.FxCurrencyCache import FxCurrencyCache


class FxCurrencyService:
    """
    FX Currency Service

    Responsibility:
    - Read FX rates from cache
    - Provide clean methods for other engines
    """

    @staticmethod
    def get_all_rates() -> dict | None:
        """
        Returns all FX rates from Redis
        """
        return FxCurrencyCache.get_all()

    @staticmethod
    def get_rate(symbol: str) -> float | None:
        """
        Returns rate for a single currency symbol
        Example: USDINR, EURUSD
        """
        return FxCurrencyCache.get_rate(symbol)

    @staticmethod
    def get_spot_price_map() -> dict:
        """
        Returns FX rates in format required by expiry engine
        Raises error if rates are not ready
        """
        data = FxCurrencyCache.get_all()
        if not data:
            raise Exception("FX rates not available")

        # Remove metadata keys if needed later
        data.pop("base", None)
        data.pop("timestamp", None)

        return data
