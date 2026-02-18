from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ...serializers import FxOptionPriceRequestSerializer
from ..Services.AdminConfigService import AdminConfigService


class FxOptionPriceApi(APIView):
    """Simple settlement calculator for binary options."""

    def post(self, request):
        try:
            input_serializer = FxOptionPriceRequestSerializer(data=request.data)
            input_serializer.is_valid(raise_exception=True)
            investment_amount = input_serializer.validated_data["investment_amount"]
            admin_charge_percent = AdminConfigService.get_admin_charge_percent()

            gross_win_total = investment_amount * 2
            admin_charge_amount = gross_win_total * admin_charge_percent
            credit_on_win = max(gross_win_total - admin_charge_amount, 0.0)
            profit = credit_on_win - investment_amount

            return Response(
                {
                    "investment_amount": investment_amount,
                    "admin_charge_percent": admin_charge_percent,
                    "gross_win_total": gross_win_total,
                    "admin_charge_amount": admin_charge_amount,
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
