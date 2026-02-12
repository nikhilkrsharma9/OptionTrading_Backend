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
        Returns FX market data from Redis.
        Prefers websocket pair-price map.
        """
        pair_map = FxCurrencyCache.get_all_pair_prices()
        if pair_map:
            return {
                "source": "tiingo_fx_websocket",
                "pair_prices": pair_map,
            }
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
        symbol = (symbol or "").upper()
        if symbol == "USD":
            return 1.0
        # Legacy USD map cache path
        value = FxCurrencyCache.get_rate(symbol)
        if value is not None:
            return value

        # Websocket pair cache path
        usd_quote = FxCurrencyCache.get_pair_price(f"USD{symbol}")
        if usd_quote is not None:
            return usd_quote
        symbol_usd = FxCurrencyCache.get_pair_price(f"{symbol}USD")
        if symbol_usd:
            return 1 / symbol_usd
        return None

    @staticmethod
    def get_spot_price_map() -> dict:
        """
        Returns raw spot map.
        Prefers pair-price map from websocket cache.
        """
        data = FxCurrencyService.get_all_rates()
        if not data:
            raise Exception("FX rates not available")

        if "pair_prices" in data and isinstance(data["pair_prices"], dict):
            return data["pair_prices"]
        if "pairs" in data and isinstance(data["pairs"], dict):
            return data["pairs"]
        if "rates" in data and isinstance(data["rates"], dict):
            return data["rates"]

        # Backward compatibility with old flat payload shape.
        normalized = dict(data)
        normalized.pop("base", None)
        normalized.pop("timestamp", None)
        normalized.pop("source", None)
        normalized.pop("pairs", None)
        return normalized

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

        direct_price = FxCurrencyCache.get_pair_price(pair)
        if direct_price is not None:
            return round(direct_price, 6)

        inverse_pair = f"{quote}{base}"
        inverse_price = FxCurrencyCache.get_pair_price(inverse_pair)
        if inverse_price:
            return round(1 / inverse_price, 6)

        usd_to_base = FxCurrencyService.get_rate(base)
        usd_to_quote = FxCurrencyService.get_rate(quote)

        if usd_to_base is None or usd_to_quote is None:
            raise Exception("Currency rate not available")

        # FX math (IMPORTANT):
        # pair price = (USD -> quote) / (USD -> base)
        return round(usd_to_quote / usd_to_base, 6)
