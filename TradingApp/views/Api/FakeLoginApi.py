from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ...models import TradingUser


class FakeLoginApi(APIView):
    def post(self, request):
        username = (request.data.get("username") or "").strip()
        if not username:
            return Response({"error": "username is required"}, status=status.HTTP_400_BAD_REQUEST)

        user, _ = TradingUser.objects.get_or_create(username=username)
        request.session["trading_user_id"] = user.id
        request.session["trading_username"] = user.username

        return Response(
            {
                "status": "SUCCESS",
                "user_id": user.id,
                "username": user.username,
            },
            status=status.HTTP_200_OK,
        )
