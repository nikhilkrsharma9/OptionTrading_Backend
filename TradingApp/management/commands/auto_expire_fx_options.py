from django.core.management.base import BaseCommand
import logging
from TradingApp.views.Services.FxOptionExpiryService import FxOptionExpiryService

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Auto-expire FX option positions and settle PnL"

    def handle(self, *args, **options):
        self.stdout.write("Starting FX option auto-expiry job...")

        try:
            results = FxOptionExpiryService.close_expired_positions()

            self.stdout.write(
                self.style.SUCCESS(
                    f"FX option auto-expiry completed. "
                    f"Closed: {results['closed']} | Errors: {results['errors']}"
                )
            )

        except Exception as e:
            logger.exception("FX option auto-expiry failed")
            self.stderr.write(
                self.style.ERROR(f"Auto-expiry failed: {str(e)}")
            )
