import logging
import os
import threading
import time
from django.apps import AppConfig

logger = logging.getLogger(__name__)


class TradingappConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "TradingApp"

    def ready(self):
        # Check if running via 'runserver' and in the main reloader process
        # This prevents the thread from starting twice or during migrations
        if os.environ.get("RUN_MAIN") == "true":
            self.start_expiry_scheduler()

    def start_expiry_scheduler(self):
        # Import inside method to avoid AppRegistryNotReady errors
        from .views.Services.FxOptionExpiryService import FxOptionExpiryService

        def scheduler():
            print("FX Option Auto-Close background service started.")
            while True:
                try:
                    results = FxOptionExpiryService.close_timer_reached_positions()
                    details = results.get("details", [])
                    if details:
                        header = f"{'ID':<8} | {'Result':<8} | {'Close Price':<12} | {'Invest':<10} | {'Credit':<10} | {'PnL':<10}"
                        print("-" * len(header))
                        print(header)
                        print("-" * len(header))
                        for d in details:
                            row = (
                                f"{d['position_id']:<8} | "
                                f"{d['result']:<8} | "
                                f"{d['close_price']:<12.5f} | "
                                f"{d['investment_amount']:<10.2f} | "
                                f"{d['credited_amount']:<10.2f} | "
                                f"{d['realized_pnl']:<10.2f}"
                            )
                            print(row)
                        print("-" * len(header))
                        msg = f"FX Option Auto-Close: Closed: {results['closed']} | Errors: {results['errors']}"
                        print(msg)
                except Exception as e:
                    print(f"FX Option Auto-Close Error: {e}")
                time.sleep(1)

        thread = threading.Thread(target=scheduler, daemon=True)
        thread.start()
