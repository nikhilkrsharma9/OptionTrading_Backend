import logging
import os
import threading
import time

from django.apps import AppConfig
from django.conf import settings

logger = logging.getLogger(__name__)


class TradingappConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "TradingApp"

    def ready(self):
        if os.environ.get("RUN_MAIN") == "true":
            self.start_expiry_scheduler()

    def start_expiry_scheduler(self):
        from .services import FxOptionExpiryService, FxMarketHoursService

        poll_interval = getattr(settings, "FX_AUTO_EXPIRE_POLL_SECONDS", 2)
        market_closed_interval = getattr(settings, "FX_MARKET_CLOSED_POLL_SECONDS", 30)

        def scheduler():
            logger.info("FX Option Auto-Close background service started (poll=%ss)", poll_interval)
            while True:
                try:
                    if FxMarketHoursService.is_market_closed():
                        time.sleep(market_closed_interval)
                        continue

                    results = FxOptionExpiryService.close_timer_reached_positions()
                    closed = results.get("closed", 0)
                    errors = results.get("errors", 0)
                    if closed or errors:
                        logger.info("Auto-close: closed=%d errors=%d", closed, errors)
                        for d in results.get("details", []):
                            logger.info(
                                "  pos=%s result=%s close=%.5f inv=%.2f credit=%.2f pnl=%.2f",
                                d["position_id"], d["result"],
                                float(d["close_price"]), float(d["investment_amount"]),
                                float(d["credited_amount"]), float(d["realized_pnl"]))
                except Exception:
                    logger.exception("FX Option Auto-Close error")
                time.sleep(poll_interval)

        thread = threading.Thread(target=scheduler, daemon=True, name="fx-auto-close")
        thread.start()
