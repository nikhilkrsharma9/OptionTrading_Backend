from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .currencyCache import CurrencyCache

class CurrencyPriceApi(APIView):
    def get(self, request):
        data=CurrencyCache.get_all()
        if not data:
            return Response({"error": "Currency rates not ready yet"},status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(data, status=status.HTTP_200_OK)