from django.core.management.base import BaseCommand
from django.conf import settings
import time
import logging
from TradingApp.views.Services.FxOptionExpiryService import FxOptionExpiryService
from TradingApp.views.Services.FxMarketHoursService import FxMarketHoursService

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Auto-close timer-reached FX option positions continuously and settle PnL"

    def handle(self, *args, **options):
        self.stdout.write("Starting continuous FX option auto-close job...")
        poll_seconds = int(getattr(settings, "FX_AUTO_EXPIRE_POLL_SECONDS", 2))
        market_pause_seconds = int(getattr(settings, "FX_MARKET_CLOSED_POLL_SECONDS", 30))

        while True:
            try:
                if FxMarketHoursService.is_market_closed():
                    payload = FxMarketHoursService.market_closed_payload()
                    wait_seconds = max(1, min(int(payload.get("seconds_to_open", 0) or 0), market_pause_seconds))
                    self.stdout.write(
                        self.style.WARNING(
                            f"Market closed. Auto-close paused. Reopen in ~{payload.get('seconds_to_open', 0)}s"
                        )
                    )
                    time.sleep(wait_seconds)
                    continue

                results = FxOptionExpiryService.close_timer_reached_positions()
                details = results.get("details", [])
                if details:
                    header = f"{'ID':<8} | {'Result':<8} | {'Close Price':<12} | {'Invest':<10} | {'Credit':<10} | {'PnL':<10}"
                    self.stdout.write("-" * len(header))
                    self.stdout.write(header)
                    self.stdout.write("-" * len(header))
                    for d in details:
                        self.stdout.write(
                            f"{d['position_id']:<8} | "
                            f"{d['result']:<8} | "
                            f"{d['close_price']:<12.5f} | "
                            f"{d['investment_amount']:<10.2f} | "
                            f"{d['credited_amount']:<10.2f} | "
                            f"{d['realized_pnl']:<10.2f}"
                        )
                    self.stdout.write("-" * len(header))

                time.sleep(max(1, poll_seconds))
            except KeyboardInterrupt:
                self.stdout.write(self.style.WARNING("Auto-close job stopped by user."))
                return
            except Exception as e:
                logger.exception("FX option auto-close failed")
                self.stderr.write(self.style.ERROR(f"Auto-close failed: {str(e)}"))
                time.sleep(max(1, poll_seconds))
