from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from datetime import datetime

from ..Services.FxOderEngineService import FxOptionOrderEngineService
from ..Services.FxRiskEngineService import FxOptionRiskEngineService

class FxOptionOrderApi(APIView):
    def post(self, request):
        try:
            user_id = int(request.data["user_id"])
            currency_pair = request.data["currency_pair"]
            option_type = request.data["option_type"].upper()
            spot_price = float(request.data["spot_price"])
            strike_price = float(request.data["strike_price"])
            option_premium = float(request.data["option_premium"])
            contract_size = int(request.data["contract_size"])
            lot_quantity = int(request.data["lot_quantity"])
            expiry_date = datetime.strptime(request.data["expiry_date"], "%Y-%m-%d").date()
            available_balance = float(request.data["available_balance"])
            current_open_risk = float(request.data["current_open_risk"])
            max_allowed_loss = float(request.data["max_allowed_loss"])
            
            # 🔐 Required premium (FX BUY option)
            required_premium = option_premium * contract_size * lot_quantity
            
            # 1️⃣ Risk checks
            if not FxOptionRiskEngineService.has_sufficient_balance(available_balance, required_premium):
                return Response({"error": "Insufficient balance"},status=status.HTTP_400_BAD_REQUEST)
            
            if not FxOptionRiskEngineService.within_loss_limit(current_open_risk, required_premium, max_allowed_loss):
                return Response({"error": "Max loss exceeded"},status=status.HTTP_400_BAD_REQUEST)
            
            # 2️⃣ Place order
            order, position = FxOptionOrderEngineService.place_buy_order(
                user_id=user_id,
                currency_pair=currency_pair,
                option_type=option_type,
                spot_price=spot_price,
                strike_price=strike_price,
                option_premium=option_premium,
                contract_size=contract_size,
                lot_quantity=lot_quantity,
                expiry_date=expiry_date,
            )
            return Response({
                "order_id": order.id,
                "position_id": position.id,
                "status": "OPEN",
                "lot_quantity": lot_quantity,
                "total_premium_paid": required_premium
            }, status=status.HTTP_201_CREATED)
            
        except Exception as error:
            return Response({"error": str(error)}, status=status.HTTP_400_BAD_REQUEST)