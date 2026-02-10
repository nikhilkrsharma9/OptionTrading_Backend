from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from ..Services.FxOptionPnLService import FxOptionPnLService
from ..Services.FxCurrencyService import FxCurrencyService
from ...models import FxOptionPosition


class FxOptionPnLApi(APIView):
    """
    Returns UNREALIZED PnL for an OPEN FX option position
    """

    def get(self, request, position_id: int):
        try:
            # --------------------------------------------------
            # 1️⃣ Fetch OPEN position
            # --------------------------------------------------
            position = FxOptionPosition.objects.get(
                id=position_id,
                is_open=True
            )

            # --------------------------------------------------
            # 2️⃣ Get live FX pair price (SERVER AUTHORITY)
            # --------------------------------------------------
            spot_price = FxCurrencyService.get_pair_price(
                position.currency_pair
            )

            # --------------------------------------------------
            # 3️⃣ Calculate unrealized PnL
            # --------------------------------------------------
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
                "currency_pair": position.currency_pair,
                "option_type": position.option_type,
                "spot_price": spot_price,
                "strike_price": position.strike_price,
                "unrealized_pnl": pnl
            })

        except FxOptionPosition.DoesNotExist:
            return Response(
                {"error": "Position not found or already closed"},
                status=status.HTTP_404_NOT_FOUND
            )

        except Exception as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )
