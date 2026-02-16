from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

class FxOptionCloseApi(APIView):
    """Manual close endpoint disabled. Positions are auto-settled when timer ends."""

    def post(self, request):
        return Response(
            {"error": "Manual close removed. Position closes automatically when timer ends."},
            status=status.HTTP_410_GONE,
        )

