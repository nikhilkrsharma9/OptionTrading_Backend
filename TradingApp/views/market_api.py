"""
Market data API views — Currency price feed, tick chart history/latest, Tiingo ingest.
"""
import logging
import random
from datetime import datetime, timedelta, timezone as dt_tz

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ..cache import FxCurrencyCache
from ..services import FxCurrencyService, FxMarketHoursService

logger = logging.getLogger(__name__)


# ═════════════════════════════════════════════════════════
#  FX Currency Price  (GET /currencyPrice)
# ═════════════════════════════════════════════════════════
class FxCurrencyPriceApi(APIView):
    """FX Currency Price API — read-only endpoint."""
    throttle_scope = "market_data"

    def get(self, request):
        if FxMarketHoursService.is_market_closed():
            return Response(FxMarketHoursService.market_closed_payload(),
                            status=status.HTTP_403_FORBIDDEN)
        data = FxCurrencyService.get_all_rates()
        if not data:
            return Response({"error": "Currency rates not ready yet"},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response({
            "source": data.get("source", "cache"),
            "pair_prices": data.get("pair_prices") or data.get("pairs") or data.get("rates") or data,
        })


# ═════════════════════════════════════════════════════════
#  FX Option Price calculator  (POST /optionPrice)
# ═════════════════════════════════════════════════════════
class FxOptionPriceApi(APIView):
    """Simple settlement calculator for binary options."""
    throttle_scope = "market_data"

    def post(self, request):
        try:
            from ..serializers import FxOptionPriceRequestSerializer
            from ..services import AdminConfigService

            ser = FxOptionPriceRequestSerializer(data=request.data)
            ser.is_valid(raise_exception=True)
            inv = ser.validated_data["investment_amount"]
            acp = float(AdminConfigService.get_admin_charge_percent())
            gross = inv * 2
            admin_amt = gross * acp
            credit = max(gross - admin_amt, 0.0)
            return Response({
                "investment_amount": inv, "admin_charge_percent": acp,
                "gross_win_total": gross, "admin_charge_amount": admin_amt,
                "profit_on_win": credit - inv, "credit_on_win": credit,
                "refund_on_lose": 0.0,
            })
        except Exception as e:
            logger.exception("Option price calc error")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ═════════════════════════════════════════════════════════
#  Tick Chart — History  (GET /reusableFxTickHistory)
# ═════════════════════════════════════════════════════════
class ReusableFxTickHistoryApi(APIView):
    throttle_scope = "market_data"

    def get(self, request):
        pair = (request.GET.get("pair") or "EURUSD").upper().strip()
        limit = self._clamp(request.GET.get("limit"), 240, 20, 1000)
        step_ms = self._clamp(request.GET.get("step_ms"), 1000, 100, 10000)

        if len(pair) != 6 or not pair.isalpha():
            return Response({"error": "Invalid pair. Expected format like EURUSD."},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            base_mid = FxCurrencyService.get_pair_price(pair)
        except Exception as exc:
            return Response({"error": f"Could not resolve pair price for {pair}: {exc}"},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)

        points = self._from_redis(pair, limit, step_ms)
        source = "redis_ticks"
        if not points:
            points = self._synthetic(base_mid, limit, step_ms)
            source = "redis+synthetic_history"
        return Response({"pair": pair, "source": source, "step_ms": step_ms, "points": points})

    @staticmethod
    def _clamp(raw, default, lo, hi):
        try:
            return max(lo, min(hi, int(raw)))
        except Exception:
            return default

    @staticmethod
    def _synthetic(base_mid, limit, step_ms):
        now = datetime.now(dt_tz.utc)
        val = float(base_mid)
        out = []
        for i in range(limit):
            val = max(0.00001, val + random.uniform(-0.00015, 0.00015))
            ts = now - timedelta(milliseconds=(limit - i) * step_ms)
            out.append({"t": int(ts.timestamp() * 1000), "p": round(val, 6)})
        return out

    @staticmethod
    def _from_redis(pair, limit, step_ms):
        rows = FxCurrencyCache.get_recent_pair_ticks(pair, limit=limit)
        if not rows:
            return []
        out = []
        now_ms = int(datetime.now(dt_tz.utc).timestamp() * 1000)
        fb = now_ms - (len(rows) * step_ms)
        for item in rows:
            mid = item.get("mid")
            if mid is None:
                continue
            try:
                p = float(mid)
            except Exception:
                continue
            ts_ms = None
            if isinstance(item.get("timestamp"), str):
                try:
                    ts_ms = int(datetime.fromisoformat(
                        item["timestamp"].replace("Z", "+00:00")).timestamp() * 1000)
                except Exception:
                    pass
            if ts_ms is None:
                ts_ms = fb
                fb += step_ms
            out.append({"t": ts_ms, "p": round(p, 6)})
        return out[-limit:]


# ═════════════════════════════════════════════════════════
#  Tick Chart — Latest  (GET /reusableFxTickLatest)
# ═════════════════════════════════════════════════════════
class ReusableFxTickLatestApi(APIView):
    throttle_scope = "market_data"

    def get(self, request):
        pair = (request.GET.get("pair") or "EURUSD").upper().strip()
        if len(pair) != 6 or not pair.isalpha():
            return Response({"error": "Invalid pair. Expected format like EURUSD."},
                            status=status.HTTP_400_BAD_REQUEST)

        all_pairs = FxCurrencyService.get_spot_price_map() or {}
        row = all_pairs.get(pair)
        if isinstance(row, dict) and row.get("mid") is not None:
            return Response({
                "pair": pair,
                "tick": {
                    "t": int(datetime.now(dt_tz.utc).timestamp() * 1000),
                    "p": float(row["mid"]),
                    "bid": float(row["bid"]) if row.get("bid") is not None else None,
                    "ask": float(row["ask"]) if row.get("ask") is not None else None,
                },
                "source": "redis",
            })

        try:
            mid = FxCurrencyService.get_pair_price(pair)
        except Exception as exc:
            return Response({"error": f"Could not resolve pair price for {pair}: {exc}"},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response({
            "pair": pair,
            "tick": {"t": int(datetime.now(dt_tz.utc).timestamp() * 1000),
                     "p": float(mid), "bid": None, "ask": None},
            "source": "derived",
        })


# ═════════════════════════════════════════════════════════
#  Tiingo Ingest  (POST /tiingoIngest)
# ═════════════════════════════════════════════════════════
class TiingoFxIngestApi(APIView):
    """Ingest Tiingo tick payload and persist in Redis."""
    throttle_scope = "ingest"

    @staticmethod
    def _from_array(payload: list) -> dict | None:
        try:
            if len(payload) < 8 or payload[0] != "Q":
                return None
            ticker = str(payload[1]).upper()
            ts = str(payload[2]) if payload[2] is not None else None
            bid = float(payload[4]) if payload[4] is not None else None
            mid = float(payload[5]) if payload[5] is not None else None
            ask = float(payload[7]) if payload[7] is not None else None
            if mid is None and bid is not None and ask is not None:
                mid = (bid + ask) / 2.0
            if mid is None or mid <= 0:
                return None
            return {"pair": ticker, "bid": bid, "ask": ask, "mid": mid, "timestamp": ts}
        except Exception:
            return None

    @staticmethod
    def _from_object(payload: dict) -> dict | None:
        try:
            pair = str(payload.get("ticker") or payload.get("symbol")
                       or payload.get("pair") or "").upper()
            if not pair:
                return None
            ts = payload.get("date") or payload.get("timestamp")
            bid = payload.get("bidPrice") if payload.get("bidPrice") is not None else payload.get("bid")
            ask = payload.get("askPrice") if payload.get("askPrice") is not None else payload.get("ask")
            mid = payload.get("mid")
            bid = float(bid) if bid is not None else None
            ask = float(ask) if ask is not None else None
            mid = float(mid) if mid is not None else None
            if mid is None and bid is not None and ask is not None:
                mid = (bid + ask) / 2.0
            if mid is None or mid <= 0:
                return None
            return {"pair": pair, "bid": bid, "ask": ask, "mid": mid, "timestamp": ts}
        except Exception:
            return None

    def _extract_quote(self, payload: dict) -> dict | None:
        data = payload.get("data", payload)
        if isinstance(data, list):
            return self._from_array(data)
        if isinstance(data, dict):
            return self._from_object(data)
        return None

    def post(self, request):
        raw = request.data if isinstance(request.data, dict) else {}
        quote = self._extract_quote(raw)
        if not quote:
            return Response({"error": "Invalid Tiingo tick payload"},
                            status=status.HTTP_400_BAD_REQUEST)

        pair, bid, ask, mid, ts = quote["pair"], quote.get("bid"), quote.get("ask"), float(quote["mid"]), quote.get("timestamp")
        FxCurrencyCache.set_pair_quote(pair=pair, mid=mid, bid=bid, ask=ask,
                                        timestamp=ts, source="tiingo_ingest_api", raw_payload=raw)
        if len(pair) == 6 and mid > 0:
            inv_pair = f"{pair[3:]}{pair[:3]}"
            FxCurrencyCache.set_pair_quote(
                pair=inv_pair, mid=1 / mid,
                bid=(1 / ask) if ask else None, ask=(1 / bid) if bid else None,
                timestamp=ts, source="tiingo_ingest_api_inverse", raw_payload=raw)

        return Response({"saved": True, "pair": pair, "mid": mid, "bid": bid,
                         "ask": ask, "timestamp": ts, "store": "redis"},
                        status=status.HTTP_201_CREATED)
