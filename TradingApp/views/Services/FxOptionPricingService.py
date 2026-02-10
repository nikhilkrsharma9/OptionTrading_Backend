import math


class FxOptionPricingService:
    """
    FX Option Pricing Service (SAFE VERSION)

    - Keeps Black–Scholes
    - Adds FX-specific guards
    - Prevents zero / invalid premiums
    """

    @staticmethod
    def _normal_cdf(x: float) -> float:
        return (1.0 + math.erf(x / math.sqrt(2.0))) / 2.0

    @staticmethod
    def _calculate_d1(
        spot_price: float,
        strike_price: float,
        risk_free_rate: float,
        volatility: float,
        time_to_expiry_years: float,
    ) -> float:
        # Guard against invalid math
        if spot_price <= 0 or strike_price <= 0:
            raise ValueError("Invalid spot or strike price")

        numerator = (
            math.log(spot_price / strike_price)
            + (risk_free_rate + (volatility ** 2) / 2) * time_to_expiry_years
        )

        denominator = volatility * math.sqrt(time_to_expiry_years)

        if denominator <= 0:
            raise ValueError("Invalid volatility or expiry")

        return numerator / denominator

    @staticmethod
    def _calculate_d2(
        d1: float,
        volatility: float,
        time_to_expiry_years: float
    ) -> float:
        return d1 - volatility * math.sqrt(time_to_expiry_years)

    @classmethod
    def price_call_option(
        cls,
        spot_price: float,
        strike_price: float,
        days_to_expiry: int,
        risk_free_rate: float,
        volatility: float,
    ) -> float:

        # FX guard: minimum 1 day
        days_to_expiry = max(days_to_expiry, 1)
        time_to_expiry_years = days_to_expiry / 365

        d1 = cls._calculate_d1(
            spot_price,
            strike_price,
            risk_free_rate,
            volatility,
            time_to_expiry_years
        )

        d2 = cls._calculate_d2(
            d1,
            volatility,
            time_to_expiry_years
        )

        call_price = (
            spot_price * cls._normal_cdf(d1)
            - strike_price
            * math.exp(-risk_free_rate * time_to_expiry_years)
            * cls._normal_cdf(d2)
        )

        # FX normalization (CRITICAL)
        return round(max(call_price, 0.0), 6)

    @classmethod
    def price_put_option(
        cls,
        spot_price: float,
        strike_price: float,
        days_to_expiry: int,
        risk_free_rate: float,
        volatility: float,
    ) -> float:

        days_to_expiry = max(days_to_expiry, 1)
        time_to_expiry_years = days_to_expiry / 365

        d1 = cls._calculate_d1(
            spot_price,
            strike_price,
            risk_free_rate,
            volatility,
            time_to_expiry_years
        )

        d2 = cls._calculate_d2(
            d1,
            volatility,
            time_to_expiry_years
        )

        put_price = (
            strike_price
            * math.exp(-risk_free_rate * time_to_expiry_years)
            * cls._normal_cdf(-d2)
            - spot_price * cls._normal_cdf(-d1)
        )

        return round(max(put_price, 0.0), 6)
