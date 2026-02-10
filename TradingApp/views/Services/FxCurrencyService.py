from ...views.Currency.FxCurrencyCache import FxCurrencyCache


class FxCurrencyService:
    """
    FX Currency Service

    Responsibility:
    - Read FX rates from cache (USD base)
    - Provide clean methods for other engines
    """

    @staticmethod
    def get_all_rates() -> dict | None:
        """
        Returns all FX rates from Redis
        Base currency = USD
        """
        return FxCurrencyCache.get_all()

    @staticmethod
    def get_rate(symbol: str) -> float | None:
        """
        Returns USD-based rate for a single currency symbol

        Examples:
        - USD -> 1.0
        - INR -> 90.70
        - AED -> 3.67
        """
        if symbol == "USD":
            return 1.0
        return FxCurrencyCache.get_rate(symbol)

    @staticmethod
    def get_spot_price_map() -> dict:
        """
        Returns raw USD-based rates
        (used only where single-currency rates are required)
        """
        data = FxCurrencyCache.get_all()
        if not data:
            raise Exception("FX rates not available")

        data.pop("base", None)
        data.pop("timestamp", None)

        return data

    # --------------------------------------------------
    # ✅ ADDITION (REQUIRED BY OPTION SYSTEM)
    # --------------------------------------------------
    @staticmethod
    def get_pair_price(pair: str) -> float:
        """
        Returns FX pair spot price derived from USD-based cache

        Example pairs:
        - AEDUSD
        - USDINR
        - EURINR
        """

        if not pair or len(pair) != 6:
            raise Exception("Invalid currency pair")

        base = pair[:3]
        quote = pair[3:]

        usd_to_base = FxCurrencyService.get_rate(base)
        usd_to_quote = FxCurrencyService.get_rate(quote)

        if usd_to_base is None or usd_to_quote is None:
            raise Exception("Currency rate not available")

        # FX math (IMPORTANT):
        # pair price = (USD -> quote) / (USD -> base)
        return round(usd_to_quote / usd_to_base, 6)
