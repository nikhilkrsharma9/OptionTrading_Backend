from django_redis import get_redis_connection
from django.conf import settings

redis_conn = get_redis_connection("default")

class FxCurrencyCache:
    KEY = "currency:latest"
    PAIR_KEY = "currency:pair:latest"
    @classmethod
    def set_data(cls, data: dict):
        rates = data["rates"]
        
        mapping = {
            "base": data["base"],
            "timestamp": data["timestamp"],
        }
        mapping.update(rates)
        redis_conn.hmset(cls.KEY, mapping)
        redis_conn.expire(cls.KEY, settings.CURRENCY_TTL)
        
    @classmethod
    def get_all(cls):
        raw = redis_conn.hgetall(cls.KEY)
        if not raw:
            pair_raw = redis_conn.hgetall(cls.PAIR_KEY)
            if not pair_raw:
                return None
            parsed_pair = {}
            for k, v in pair_raw.items():
                key = k.decode()
                if key.endswith(":timestamp"):
                    parsed_pair[key] = v.decode()
                else:
                    parsed_pair[key] = float(v)
            return {
                "source": "tiingo_fx_websocket",
                "pairs": parsed_pair,
            }
        
        parsed = {}
        for k, v in raw.items():
            k = k.decode()
            if k in ("base",):
                parsed[k] = v.decode()
            else:
                parsed[k] = float(v)
                
        return parsed
    
    @classmethod
    def get_rate(cls, symbol: str):
        value = redis_conn.hget(cls.KEY, symbol)
        return float(value) if value else None

    @classmethod
    def set_pair_price(cls, pair: str, price: float, timestamp: str | None = None):
        pair = pair.upper()
        redis_conn.hset(cls.PAIR_KEY, pair, price)
        if timestamp:
            redis_conn.hset(cls.PAIR_KEY, f"{pair}:timestamp", timestamp)
        redis_conn.expire(cls.PAIR_KEY, settings.CURRENCY_TTL)

    @classmethod
    def get_pair_price(cls, pair: str):
        value = redis_conn.hget(cls.PAIR_KEY, pair.upper())
        return float(value) if value else None

    @classmethod
    def get_all_pair_prices(cls):
        raw = redis_conn.hgetall(cls.PAIR_KEY)
        if not raw:
            return {}
        parsed = {}
        for k, v in raw.items():
            key = k.decode()
            if key.endswith(":timestamp"):
                continue
            parsed[key] = float(v)
        return parsed
