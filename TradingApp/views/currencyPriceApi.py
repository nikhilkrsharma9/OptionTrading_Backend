from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
import requests

class CurrencyPriceApi(APIView):
    """
    API View to fetch currency prices from external provider.
    """
    def get(self, request):
        api_key = settings.API_KEY
        base_url = settings.API_BASE_URL
        if not api_key or not base_url:
            return Response(
                {"error": "API configuration missing"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        url = f"{base_url}/api/latest.json"
        params = {"app_id": api_key}
        headers = {"accept": "application/json"}

        try:
            response = requests.get(url, params=params, headers=headers, timeout=10)
            if response.status_code == 200:
                return Response(response.json(), status=status.HTTP_200_OK)
            return Response({"error": "Failed to fetch data", "details": response.text}, status=response.status_code)
        except requests.exceptions.RequestException as e:
            return Response({"error": "External API request failed", "details": str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
