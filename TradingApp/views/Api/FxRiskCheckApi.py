from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from ..Services.FxRiskEngineService import FxOptionRiskEngineService


class FxRiskEngineApi(APIView):

    def post(self, request):
        try:
            option_premium = float(request.data["option_premium"])
            contract_size = int(request.data["contract_size"])
            lot_quantity = int(request.data["lot_quantity"])

            available_balance = float(request.data["available_balance"])
            current_open_risk = float(request.data["current_open_risk"])
            max_allowed_loss = float(request.data["max_allowed_loss"])
            max_lots_allowed = int(request.data["max_lots_allowed"])

            required_premium = FxOptionRiskEngineService.calculate_required_premium(
                option_premium,
                contract_size,
                lot_quantity
            )

            # 1️⃣ Balance check (premium must be paid)
            if not FxOptionRiskEngineService.has_sufficient_balance(
                available_balance,
                required_premium
            ):
                return Response(
                    {"allowed": False, "reason": "INSUFFICIENT_BALANCE"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # 2️⃣ Lot limit check
            if not FxOptionRiskEngineService.within_lot_limit(
                lot_quantity,
                max_lots_allowed
            ):
                return Response(
                    {"allowed": False, "reason": "LOT_LIMIT_EXCEEDED"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # 3️⃣ Max loss check (FX option buyer risk = premium)
            if not FxOptionRiskEngineService.within_loss_limit(
                current_open_risk,
                required_premium,
                max_allowed_loss
            ):
                return Response(
                    {"allowed": False, "reason": "MAX_LOSS_EXCEEDED"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            return Response(
                {
                    "allowed": True,
                    "required_premium": required_premium
                },
                status=status.HTTP_200_OK
            )

        except Exception as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )
