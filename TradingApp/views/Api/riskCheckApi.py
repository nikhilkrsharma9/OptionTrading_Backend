from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from ..Services.riskEngineService import RiskEngineService

class RiskEngineApi(APIView):
    def post(self, request):
        try:
            option_premium = float(request.data["option_premium"])
            lot_size = int(request.data["lot_size"])
            quantity = int(request.data["quantity"])
            available_balance = float(request.data["current_open_risk"])
            current_open_risk = float(request.data["current_open_risk"])
            max_allowed_loss = float(request.data["max_allowed_loss"])
            max_quantity_allowed  = int(request.data["max_quantity_allowed"])
            
            required_margin = RiskEngineService.calculate_required_margin(option_premium, lot_size, quantity)
            if not RiskEngineService.check_balance(available_balance, required_margin):
                return Response({
                    "allowed":False,
                    "reason": "Insufficient balance"},
                    status=status.HTTP_400_BAD_REQUEST
                    )
            if not RiskEngineService.check_quantity_limit(quantity, max_quantity_allowed):
                return Response({
                    "allowed": False,
                    "reason": "Quantity limit exceeded"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if not RiskEngineService.check_max_loss(current_open_risk, required_margin, max_allowed_loss):
                return Response({
                    "allowed": False,
                    "reason": "Maximum loss exceeded"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            return Response({
                "allowed": True,
                "required_margin": required_margin},
                status = status.HTTP_200_OK
            )
        except Exception as error:
            return Response({
                "error": str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )