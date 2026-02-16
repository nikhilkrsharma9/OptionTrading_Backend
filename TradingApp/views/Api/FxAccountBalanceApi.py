from rest_framework.views import APIView
from rest_framework.response import Response
from ...models import AccountBalance
from ._session_user import get_session_user_id

class AccountBalanceApi(APIView):
    def get(self, request):
        user_id = get_session_user_id(request)
        balance, _ = AccountBalance.objects.get_or_create(
            user_id=user_id,
            defaults={"balance": 0.0}
        )
        return Response({
            "user_id": user_id,
            "balance": balance.balance
        })
