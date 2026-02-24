from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ...models import TiingoFxTick
from ..Currency.FxCurrencyCache import FxCurrencyCache


class TiingoFxIngestApi(APIView):
    """
    Ingest Tiingo tick payload and persist:
    - Redis latest pair quote (mid/bid/ask/timestamp/raw metadata)
    - DB audit row in TiingoFxTick
    """

    @staticmethod
    def _extract_from_array(payload: list) -> dict | None:
        # [type, ticker, ts, bid_size, bid, mid, ask_size, ask]
        try:
            if len(payload) < 8 or payload[0] != "Q":
                return None
            ticker = str(payload[1]).upper()
            timestamp = str(payload[2]) if payload[2] is not None else None
            bid = float(payload[4]) if payload[4] is not None else None
            mid = float(payload[5]) if payload[5] is not None else None
            ask = float(payload[7]) if payload[7] is not None else None
            if mid is None and bid is not None and ask is not None:
                mid = (bid + ask) / 2.0
            if mid is None or mid <= 0:
                return None
            return {"pair": ticker, "bid": bid, "ask": ask, "mid": mid, "timestamp": timestamp}
        except Exception:
            return None

    @staticmethod
    def _extract_from_object(payload: dict) -> dict | None:
        try:
            pair = str(payload.get("ticker") or payload.get("symbol") or payload.get("pair") or "").upper()
            if not pair:
                return None
            timestamp = payload.get("date") or payload.get("timestamp")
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
            return {"pair": pair, "bid": bid, "ask": ask, "mid": mid, "timestamp": timestamp}
        except Exception:
            return None

    def _extract_quote(self, payload: dict) -> dict | None:
        data = payload.get("data", payload)
        if isinstance(data, list):
            return self._extract_from_array(data)
        if isinstance(data, dict):
            return self._extract_from_object(data)
        return None

    def post(self, request):
        raw = request.data if isinstance(request.data, dict) else {}
        quote = self._extract_quote(raw)
        if not quote:
            return Response({"error": "Invalid Tiingo tick payload"}, status=status.HTTP_400_BAD_REQUEST)

        pair = quote["pair"]
        bid = quote.get("bid")
        ask = quote.get("ask")
        mid = float(quote["mid"])
        ts = quote.get("timestamp")

        FxCurrencyCache.set_pair_quote(
            pair=pair,
            mid=mid,
            bid=bid,
            ask=ask,
            timestamp=ts,
            source="tiingo_ingest_api",
            raw_payload=raw,
        )

        if len(pair) == 6 and mid > 0:
            inv_pair = f"{pair[3:]}{pair[:3]}"
            inv_bid = (1 / ask) if ask else None
            inv_ask = (1 / bid) if bid else None
            FxCurrencyCache.set_pair_quote(
                pair=inv_pair,
                mid=1 / mid,
                bid=inv_bid,
                ask=inv_ask,
                timestamp=ts,
                source="tiingo_ingest_api_inverse",
                raw_payload=raw,
            )

        parsed_ts = parse_datetime(ts) if ts else None
        if parsed_ts and timezone.is_naive(parsed_ts):
            parsed_ts = timezone.make_aware(parsed_ts)
        row = TiingoFxTick.objects.create(
            pair=pair,
            bid=bid,
            ask=ask,
            mid=mid,
            tick_timestamp=parsed_ts,
            source="tiingo_ingest_api",
            raw_payload=raw,
        )

        return Response(
            {"saved": True, "id": row.id, "pair": pair, "mid": mid, "bid": bid, "ask": ask, "timestamp": ts},
            status=status.HTTP_201_CREATED,
        )
