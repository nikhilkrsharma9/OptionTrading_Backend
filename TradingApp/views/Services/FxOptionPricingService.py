import math 

"""
🥧 Ingredients (Inputs)
- spot_price → current price of the stock (e.g., ₹100).
- strike_price → the price you agreed to buy/sell in the future (e.g., ₹105).
- days_to_expiry → how many days until the option expires.
- time_to_expiry_years = days_to_expiry / 365
- risk_free_rate → interest rate (like a bank’s safe return).
- volatility → how “wild” the stock price moves (uncertainty).
"""


class FxOptionPricingService:
    @staticmethod
    def _normal_cdf(x: float)-> float:
        return (1.0 + math.erf(x / math.sqrt(2.0))) / 2.0
    
    @staticmethod
    def _calculate_d1(
        spot_price: float,
        strike_price: float,
        risk_free_rate: float,
        volatility: float,
        time_to_expiry_years: float,
    ) -> float:
        
        numerator = math.log(spot_price / strike_price) + (risk_free_rate + (volatility ** 2)/2)* time_to_expiry_years
        denominator = volatility * math.sqrt(time_to_expiry_years)
        return numerator / denominator
    
    @staticmethod
    def _calculate_d2(d1: float, volatility: float, time_to_expiry_years: float) -> float:
        return d1 - volatility * math.sqrt(time_to_expiry_years)
    
    @classmethod
    def price_call_option(
        cls,
        spot_price: float,
        strike_price:float,
        days_to_expiry: int,
        risk_free_rate: float,
        volatility: float,
    ) -> float:
        time_to_expiry_years = days_to_expiry / 365
        
        d1 = cls._calculate_d1(spot_price,strike_price,risk_free_rate,volatility,time_to_expiry_years)
        d2 = cls._calculate_d2(d1, volatility, time_to_expiry_years)
        
        call_price =( spot_price * cls._normal_cdf(d1) - strike_price * math.exp(-risk_free_rate * time_to_expiry_years)* cls._normal_cdf(d2))
        return round(call_price, 6)
    
    @classmethod
    def price_put_option(
        cls,
        spot_price: float,
        strike_price: float,
        days_to_expiry: int,
        risk_free_rate: float,
        volatility: float
        ) -> float:
        
        time_to_expiry_years = days_to_expiry / 365
        d1 = cls._calculate_d1(spot_price, strike_price, risk_free_rate, volatility, time_to_expiry_years)
        d2 = cls._calculate_d2(d1, volatility, time_to_expiry_years)
        put_price = (strike_price * math.exp(-risk_free_rate * time_to_expiry_years)* cls._normal_cdf(-d2) - spot_price * cls._normal_cdf(-d1))
        return round(put_price, 6)