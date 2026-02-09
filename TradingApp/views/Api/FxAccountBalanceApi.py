from rest_framework.views import APIView
from rest_framework.response import Response
from ...models import AccountBalance

class AccountBalanceApi(APIView):
    def get(self, request, user_id: int):
        balance, _ = AccountBalance.objects.get_or_create(
            user_id=user_id,
            defaults={"balance": 0.0}
        )
        return Response({
            "user_id": user_id,
            "balance": balance.balance
        })
