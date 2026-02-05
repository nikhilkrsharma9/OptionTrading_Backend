import time
import requests
from django.conf import settings
from django.core.management.base import BaseCommand
from TradingApp.views.Currency.FxCurrencyCache import FxCurrencyCache

class Command(BaseCommand):
    help = "Sync currency rates to Redis continuously"
    
    def handle(self, *args, **kwargs):
        base_url = settings.API_BASE_URL
        api_key = settings.API_KEY
        interval = settings.CURRENCY_TTL
        
        while True:
            try:
                url = f"{base_url}/api/latest.json"
                params = {"app_id": api_key}
                res = requests.get(url, params=params, timeout=10)
                if res.status_code == 200:
                    FxCurrencyCache.set_data(res.json())
                    self.stdout.write(self.style.SUCCESS("Rates synched"))
                
                else:
                    self.stdout.write(self.style.ERROR(res.text))
                    
            except Exception as e:
                self.stdout.write(self.style.ERROR(str(e)))
            time.sleep(interval)