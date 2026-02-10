from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from ..Services.FxOptionCloseService import FxOptionCloseService
from ...models import FxOptionPosition

class FxOptionCloseApi(APIView):
    """
    Manually close an open FX option position
    """
    def post(self, request):
        try:
            position_id = int(request.data["position_id"])
            result = FxOptionCloseService.close_position(position_id=position_id)
            return Response(result, status=status.HTTP_200_OK)
        except FxOptionPosition.DoesNotExist:
            return Response({"error": "Position not found or already closed"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as error:
            return Response({"error": str(error)}, status=status.HTTP_400_BAD_REQUEST)

