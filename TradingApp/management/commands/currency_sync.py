import json
import time

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils.dateparse import parse_datetime
from django.utils import timezone
from websocket import create_connection

from TradingApp.models import TiingoFxTick
from TradingApp.views.Currency.FxCurrencyCache import FxCurrencyCache
from TradingApp.views.Services.FxMarketHoursService import FxMarketHoursService


class Command(BaseCommand):
    help = "Sync currency rates to Redis continuously"

    def _resolve_ws_url(self, raw_url: str) -> str:
        value = (raw_url or "").strip()
        if not value:
            return "wss://api.tiingo.com/fx"
        if value.startswith("wss://") or value.startswith("ws://"):
            return value
        if value.startswith("https://") or value.startswith("http://"):
            # Keep naming the same (`API_BASE_URL`) but force valid websocket endpoint.
            return "wss://api.tiingo.com/fx"
        return "wss://api.tiingo.com/fx"

    def _extract_quote_from_array(self, payload: list) -> dict | None:
        # Tiingo array quote format:
        # [type, ticker, ts, bid_size, bid, mid, ask_size, ask]
        try:
            if len(payload) >= 8 and payload[0] == "Q":
                ticker = str(payload[1]).lower()
                timestamp = str(payload[2]) if len(payload) > 2 else None
                bid = float(payload[4]) if payload[4] is not None else None
                mid = float(payload[5]) if payload[5] is not None else None
                ask = float(payload[7]) if payload[7] is not None else None
                if mid > 0:
                    return {"ticker": ticker, "mid": mid, "bid": bid, "ask": ask, "timestamp": timestamp}
                if bid is not None and ask is not None:
                    return {"ticker": ticker, "mid": (bid + ask) / 2, "bid": bid, "ask": ask, "timestamp": timestamp}
        except Exception:
            return None
        return None

    def _extract_quote_from_object(self, payload: dict) -> dict | None:
        # Defensive support for object-style quote payloads.
        try:
            ticker = str(
                payload.get("ticker")
                or payload.get("symbol")
                or payload.get("pair")
                or ""
            ).lower()
            if not ticker:
                return None
            timestamp = payload.get("date") or payload.get("timestamp")
            mid = payload.get("mid")
            bid = payload.get("bidPrice") or payload.get("bid")
            ask = payload.get("askPrice") or payload.get("ask")
            if mid is not None:
                price = float(mid)
                if price > 0:
                    return {
                        "ticker": ticker,
                        "mid": price,
                        "bid": float(bid) if bid is not None else None,
                        "ask": float(ask) if ask is not None else None,
                        "timestamp": timestamp,
                    }
            if bid is not None and ask is not None:
                return {
                    "ticker": ticker,
                    "mid": (float(bid) + float(ask)) / 2,
                    "bid": float(bid),
                    "ask": float(ask),
                    "timestamp": timestamp,
                }
        except Exception:
            return None
        return None

    def _extract_quote(self, message: dict) -> dict | None:
        data = message.get("data")
        if isinstance(data, list):
            return self._extract_quote_from_array(data)
        if isinstance(data, dict):
            return self._extract_quote_from_object(data)
        return None

    def _store_pair(self, quote: dict, raw_message: dict):
        ticker = quote["ticker"]
        mid_price = float(quote["mid"])
        bid = quote.get("bid")
        ask = quote.get("ask")
        timestamp = quote.get("timestamp")
        pair = ticker.upper()
        FxCurrencyCache.set_pair_quote(
            pair=pair,
            mid=mid_price,
            bid=float(bid) if bid is not None else None,
            ask=float(ask) if ask is not None else None,
            timestamp=timestamp,
            source="tiingo_fx_websocket",
            raw_payload=raw_message,
        )

        parsed_ts = parse_datetime(timestamp) if timestamp else None
        if parsed_ts and timezone.is_naive(parsed_ts):
            parsed_ts = timezone.make_aware(parsed_ts)
        TiingoFxTick.objects.create(
            pair=pair,
            bid=float(bid) if bid is not None else None,
            ask=float(ask) if ask is not None else None,
            mid=mid_price,
            tick_timestamp=parsed_ts,
            source="tiingo_fx_websocket",
            raw_payload=raw_message,
        )

        # Keep inverse so existing pair requests resolve even if feed sends reverse symbol.
        if mid_price > 0 and len(pair) == 6:
            inverse = f"{pair[3:]}{pair[:3]}"
            inv_bid = (1 / ask) if ask else None
            inv_ask = (1 / bid) if bid else None
            FxCurrencyCache.set_pair_quote(
                pair=inverse,
                mid=1 / mid_price,
                bid=inv_bid,
                ask=inv_ask,
                timestamp=timestamp,
                source="tiingo_fx_websocket_inverse",
                raw_payload=raw_message,
            )

    def handle(self, *args, **kwargs):
        api_key = settings.API_KEY
        ws_url = self._resolve_ws_url(
            getattr(settings, "API_BASE_URL", "wss://api.tiingo.com/fx")
        )
        threshold_level = int(getattr(settings, "FX_THRESHOLD_LEVEL", 5))
        tickers = getattr(settings, "FX_TICKERS", ["*"])
        reconnect_seconds = int(getattr(settings, "FX_WS_RECONNECT_SECONDS", 3))
        market_pause_seconds = int(getattr(settings, "FX_MARKET_CLOSED_POLL_SECONDS", 30))
        market_closed_logged = False

        while True:
            ws = None
            try:
                if FxMarketHoursService.is_market_closed():
                    payload = FxMarketHoursService.market_closed_payload()
                    wait_seconds = max(1, min(int(payload.get("seconds_to_open", 0) or 0), market_pause_seconds))
                    if not market_closed_logged:
                        self.stdout.write(
                            self.style.WARNING(
                                f"Market closed. Currency sync paused until reopen (in ~{payload.get('seconds_to_open', 0)}s)."
                            )
                        )
                        market_closed_logged = True
                    time.sleep(wait_seconds)
                    continue

                ws = create_connection(ws_url, timeout=30)
                subscribe = {
                    "eventName": "subscribe",
                    "authorization": api_key,
                    "eventData": {
                        "thresholdLevel": threshold_level,
                        "tickers": tickers,
                    },
                }
                ws.send(json.dumps(subscribe))
                self.stdout.write(self.style.SUCCESS("Connected to Tiingo FX websocket"))
                market_closed_logged = False

                while True:
                    if FxMarketHoursService.is_market_closed():
                        self.stdout.write(self.style.WARNING("Market closed. Disconnecting currency websocket."))
                        break

                    raw = ws.recv()
                    if not raw:
                        continue

                    message = json.loads(raw)
                    if message.get("messageType") == "H":
                        continue

                    if message.get("messageType") != "A" or message.get("service") != "fx":
                        continue

                    quote = self._extract_quote(message)
                    if not quote:
                        continue
                    self._store_pair(quote, message)

            except Exception as error:
                self.stdout.write(self.style.ERROR(f"WebSocket sync error: {error}"))
                time.sleep(reconnect_seconds)
            finally:
                try:
                    if ws:
                        ws.close()
                except Exception:
                    pass
