from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ...serializers import FxOptionPriceRequestSerializer


class FxOptionPriceApi(APIView):
    """Simple fixed-payout calculator for binary options."""

    def post(self, request):
        try:
            input_serializer = FxOptionPriceRequestSerializer(data=request.data)
            input_serializer.is_valid(raise_exception=True)
            investment_amount = input_serializer.validated_data["investment_amount"]
            payout_percent = input_serializer.validated_data["payout_percent"]

            profit = investment_amount * payout_percent
            credit_on_win = investment_amount + profit

            return Response(
                {
                    "investment_amount": investment_amount,
                    "payout_percent": payout_percent,
                    "profit_on_win": profit,
                    "credit_on_win": credit_on_win,
                    "refund_on_lose": 0.0,
                }
            )
        except Exception as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )
