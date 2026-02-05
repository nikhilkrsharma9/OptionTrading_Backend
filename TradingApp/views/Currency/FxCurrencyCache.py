from django.core.cache import cache
from django_redis import get_redis_connection
from django.conf import settings

redis_conn = get_redis_connection("default")

class FxCurrencyCache:
    KEY = "currency:latest"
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
            return None
        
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