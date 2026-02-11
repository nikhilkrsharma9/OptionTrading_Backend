from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView


class FxOptionPriceApi(APIView):
    """Simple fixed-payout calculator for binary options."""

    def post(self, request):
        try:
            investment_amount = float(request.data["investment_amount"])
            payout_percent = float(request.data["payout_percent"])

            if investment_amount <= 0:
                return Response(
                    {"error": "investment_amount must be greater than 0"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if payout_percent <= 0:
                return Response(
                    {"error": "payout_percent must be greater than 0"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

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
        except KeyError as error:
            return Response(
                {"error": f"Missing required field: {error}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except ValueError as error:
            return Response(
                {"error": f"Invalid data format: {error}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )
