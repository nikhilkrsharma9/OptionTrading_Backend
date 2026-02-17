from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ...models import TradingUser
from ...serializers import LoginRequestSerializer


class FakeLoginApi(APIView):
    def post(self, request):
        input_serializer = LoginRequestSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        username = input_serializer.validated_data["username"]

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


class FakeLogoutApi(APIView):
    def post(self, request):
        request.session.pop("trading_user_id", None)
        request.session.pop("trading_username", None)
        request.session.flush()

        return Response(
            {
                "status": "SUCCESS",
                "message": "Logged out",
            },
            status=status.HTTP_200_OK,
        )


class SessionInfoApi(APIView):
    def get(self, request):
        user_id = request.session.get("trading_user_id")
        username = request.session.get("trading_username")

        if not user_id:
            return Response(
                {
                    "authenticated": False,
                    "message": "No active session",
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "authenticated": True,
                "user_id": int(user_id),
                "username": username,
            },
            status=status.HTTP_200_OK,
        )
