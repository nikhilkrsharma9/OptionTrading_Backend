from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from ..Services.FxCurrencyService import FxCurrencyService
from ..Services.FxMarketHoursService import FxMarketHoursService


class FxCurrencyPriceApi(APIView):
    """
    FX Currency Price API
    Read-only endpoint
    """

    def get(self, request):
        if FxMarketHoursService.is_market_closed():
            return Response(
                FxMarketHoursService.market_closed_payload(),
                status=status.HTTP_403_FORBIDDEN,
            )

        data = FxCurrencyService.get_all_rates()
        if not data:
            return Response(
                {"error": "Currency rates not ready yet"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        return Response(
            {
                "source": data.get("source", "cache"),
                "pair_prices": data.get("pair_prices") or data.get("pairs") or data.get("rates") or data,
            },
            status=status.HTTP_200_OK,
        )
