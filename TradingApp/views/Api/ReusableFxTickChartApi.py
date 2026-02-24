import random
from datetime import datetime, timedelta, timezone

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ..Currency.FxCurrencyCache import FxCurrencyCache
from ..Services.FxCurrencyService import FxCurrencyService


class ReusableFxTickHistoryApi(APIView):
    """
    Reusable FX Tick Chart History API (GET)
    """

    def get(self, request):
        pair = (request.GET.get("pair") or "EURUSD").upper().strip()
        limit = self._clamp_int(request.GET.get("limit"), default=240, lo=20, hi=1000)
        step_ms = self._clamp_int(request.GET.get("step_ms"), default=1000, lo=100, hi=10000)

        if len(pair) != 6 or not pair.isalpha():
            return Response(
                {"error": "Invalid pair. Expected format like EURUSD."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            base_mid = FxCurrencyService.get_pair_price(pair)
        except Exception as exc:
            return Response(
                {"error": f"Could not resolve pair price for {pair}: {exc}"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        points = self._history_from_redis(pair=pair, limit=limit, step_ms=step_ms)
        source = "redis_ticks"
        if not points:
            points = self._build_history(base_mid=base_mid, limit=limit, step_ms=step_ms)
            source = "redis+synthetic_history"
        return Response(
            {
                "pair": pair,
                "source": source,
                "step_ms": step_ms,
                "points": points,
            },
            status=status.HTTP_200_OK,
        )

    @staticmethod
    def _clamp_int(raw, default, lo, hi):
        try:
            val = int(raw)
        except Exception:
            return default
        return max(lo, min(hi, val))

    @staticmethod
    def _build_history(*, base_mid: float, limit: int, step_ms: int):
        # Smooth synthetic backfill around current spot so the chart can render immediately.
        now = datetime.now(timezone.utc)
        value = float(base_mid)
        out = []
        for idx in range(limit):
            nudge = random.uniform(-0.00015, 0.00015)
            value = max(0.00001, value + nudge)
            ts = now - timedelta(milliseconds=(limit - idx) * step_ms)
            out.append({"t": int(ts.timestamp() * 1000), "p": round(value, 6)})
        return out

    @staticmethod
    def _history_from_redis(*, pair: str, limit: int, step_ms: int):
        rows = FxCurrencyCache.get_recent_pair_ticks(pair, limit=limit)
        if not rows:
            return []
        out = []
        now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        fallback_ts = now_ms - (len(rows) * step_ms)
        for item in rows:
            mid = item.get("mid")
            if mid is None:
                continue
            try:
                p = float(mid)
            except Exception:
                continue
            ts_raw = item.get("timestamp")
            ts_ms = None
            if isinstance(ts_raw, str):
                try:
                    dt = datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
                    ts_ms = int(dt.timestamp() * 1000)
                except Exception:
                    ts_ms = None
            if ts_ms is None:
                ts_ms = fallback_ts
                fallback_ts += step_ms
            out.append({"t": ts_ms, "p": round(p, 6)})
        return out[-limit:]


class ReusableFxTickLatestApi(APIView):
    """
    Reusable FX Tick Chart Latest Tick API (GET)
    """

    def get(self, request):
        pair = (request.GET.get("pair") or "EURUSD").upper().strip()
        if len(pair) != 6 or not pair.isalpha():
            return Response(
                {"error": "Invalid pair. Expected format like EURUSD."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        all_pairs = FxCurrencyService.get_spot_price_map() or {}
        row = all_pairs.get(pair)
        if isinstance(row, dict) and row.get("mid") is not None:
            bid = row.get("bid")
            ask = row.get("ask")
            mid = row.get("mid")
            return Response(
                {
                    "pair": pair,
                    "tick": {
                        "t": int(datetime.now(timezone.utc).timestamp() * 1000),
                        "p": float(mid),
                        "bid": float(bid) if bid is not None else None,
                        "ask": float(ask) if ask is not None else None,
                    },
                    "source": "redis",
                },
                status=status.HTTP_200_OK,
            )

        try:
            mid = FxCurrencyService.get_pair_price(pair)
        except Exception as exc:
            return Response(
                {"error": f"Could not resolve pair price for {pair}: {exc}"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(
            {
                "pair": pair,
                "tick": {
                    "t": int(datetime.now(timezone.utc).timestamp() * 1000),
                    "p": float(mid),
                    "bid": None,
                    "ask": None,
                },
                "source": "derived",
            },
            status=status.HTTP_200_OK,
        )
