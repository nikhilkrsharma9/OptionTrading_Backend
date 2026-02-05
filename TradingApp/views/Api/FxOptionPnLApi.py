from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from ..Services.FxOptionPnLService import FxOptionPnLService
from ...models import FxOptionPosition

class FxOptionPnLApi(APIView):
    def get(self, request, position_id: int):
        try:
            spot_price = float(request.query_params["spot_price"])
            position = FxOptionPosition.objects.get(id=position_id, is_open=True)
            pnl = FxOptionPnLService.calculate_position_pnl(
                option_type=position.option_type,
                spot_price=spot_price,
                strike_price=position.strike_price,
                contract_size=position.contract_size,
                lot_quantity=position.lot_quantity,
                total_premium_paid=position.total_premium_paid
            )
            return Response({
                "position_id": position.id,
                "unrealized_pnl": pnl
            })
        except FxOptionPosition.DoesNotExist:
            return Response({"error": "Position not found or closed"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as error:
            return Response({"error": str(error)}, status=status.HTTP_400_BAD_REQUEST)