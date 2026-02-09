from django.core.management.base import BaseCommand
from django.utils import timezone
import logging
from TradingApp.views.Services.FxOptionExpiryService import FxOptionExpiryService
from django.db import transaction
from TradingApp.views.Services.FxCurrencyService import FxCurrencyService

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = "Auto-expire FX option positions and settle PnL"
    def handle(self, *args, **options):
        self.stdout.write("Starting FX option auto-expiry jon...")
        try: 
            # 1️⃣ Fetch latest FX prices from cache/service
            spot_price_map = FxCurrencyService.get_spot_price_map()
            if not spot_price_map:
                self.stderr.write("FX prices not available. Skipping expiry run.")
                return
            
            # 2️⃣ Settle expired positions (atomic inside service)
            FxOptionExpiryService.settle_expired_positions(spot_price_map=spot_price_map)
            self.stdout.write ( self.style.SUCCESS("FX option auto-expiry completed successfully"))
        except Exception as e:
            logger.exception("FX option auto-expiry failed")
            self.stderr.write (self.style.ERROR(f" Auto-expiry failed: {str(e)}"))