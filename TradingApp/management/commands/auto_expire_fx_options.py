from django.core.management.base import BaseCommand
import logging
from TradingApp.views.Services.FxOptionExpiryService import FxOptionExpiryService

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Auto-close timer-reached FX option positions and settle PnL"

    def handle(self, *args, **options):
        self.stdout.write("Starting FX option auto-close job...")

        try:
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

            self.stdout.write(
                self.style.SUCCESS(
                    f"FX option auto-close completed. "
                    f"Closed: {results['closed']} | Errors: {results['errors']}"
                )
            )

        except Exception as e:
            logger.exception("FX option auto-close failed")
            self.stderr.write(
                self.style.ERROR(f"Auto-close failed: {str(e)}")
            )
