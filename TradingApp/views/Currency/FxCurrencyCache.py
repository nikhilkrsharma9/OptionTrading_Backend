import json

from django_redis import get_redis_connection
from django.conf import settings

redis_conn = get_redis_connection("default")

class FxCurrencyCache:
    KEY = "currency:latest"
    PAIR_KEY = "currency:pair:latest"
    TICK_STREAM_KEY_PREFIX = "currency:pair:ticks:"
    MAX_TICKS_PER_PAIR = 2000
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
        cls.set_pair_quote(
            pair=pair,
            mid=float(price),
            bid=None,
            ask=None,
            timestamp=timestamp,
            source="derived_mid",
            raw_payload={},
        )

    @classmethod
    def set_pair_quote(
        cls,
        *,
        pair: str,
        mid: float,
        bid: float | None = None,
        ask: float | None = None,
        timestamp: str | None = None,
        source: str = "tiingo_fx_websocket",
        raw_payload: dict | None = None,
    ):
        pair = pair.upper()
        payload = {
            "mid": float(mid),
            "bid": float(bid) if bid is not None else None,
            "ask": float(ask) if ask is not None else None,
            "timestamp": timestamp,
            "source": source,
            "raw": raw_payload or {},
        }
        redis_conn.hset(cls.PAIR_KEY, pair, json.dumps(payload))
        cls._append_pair_tick(pair=pair, mid=float(mid), bid=bid, ask=ask, timestamp=timestamp, source=source)
        if timestamp:
            redis_conn.hset(cls.PAIR_KEY, f"{pair}:timestamp", timestamp)
        redis_conn.expire(cls.PAIR_KEY, settings.CURRENCY_TTL)

    @classmethod
    def get_pair_price(cls, pair: str):
        value = redis_conn.hget(cls.PAIR_KEY, pair.upper())
        if not value:
            return None
        decoded = value.decode() if isinstance(value, bytes) else str(value)
        try:
            parsed = json.loads(decoded)
            if isinstance(parsed, dict) and parsed.get("mid") is not None:
                return float(parsed["mid"])
        except Exception:
            pass
        try:
            return float(decoded)
        except Exception:
            return None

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
            decoded = v.decode() if isinstance(v, bytes) else str(v)
            try:
                as_json = json.loads(decoded)
                if isinstance(as_json, dict) and as_json.get("mid") is not None:
                    parsed[key] = {
                        "mid": float(as_json.get("mid")),
                        "bid": float(as_json.get("bid")) if as_json.get("bid") is not None else None,
                        "ask": float(as_json.get("ask")) if as_json.get("ask") is not None else None,
                        "timestamp": as_json.get("timestamp"),
                        "source": as_json.get("source") or "tiingo_fx_websocket",
                    }
                    continue
            except Exception:
                pass
            try:
                parsed[key] = float(decoded)
            except Exception:
                continue
        return parsed

    @classmethod
    def _append_pair_tick(
        cls,
        *,
        pair: str,
        mid: float,
        bid: float | None,
        ask: float | None,
        timestamp: str | None,
        source: str,
    ):
        key = f"{cls.TICK_STREAM_KEY_PREFIX}{pair.upper()}"
        tick = {
            "mid": float(mid),
            "bid": float(bid) if bid is not None else None,
            "ask": float(ask) if ask is not None else None,
            "timestamp": timestamp,
            "source": source,
        }
        redis_conn.lpush(key, json.dumps(tick))
        redis_conn.ltrim(key, 0, cls.MAX_TICKS_PER_PAIR - 1)
        redis_conn.expire(key, settings.CURRENCY_TTL)

    @classmethod
    def get_recent_pair_ticks(cls, pair: str, limit: int = 300):
        key = f"{cls.TICK_STREAM_KEY_PREFIX}{pair.upper()}"
        raw = redis_conn.lrange(key, 0, max(0, limit - 1))
        out = []
        for row in reversed(raw):
            decoded = row.decode() if isinstance(row, bytes) else str(row)
            try:
                obj = json.loads(decoded)
            except Exception:
                continue
            if not isinstance(obj, dict):
                continue
            out.append(obj)
        return out
