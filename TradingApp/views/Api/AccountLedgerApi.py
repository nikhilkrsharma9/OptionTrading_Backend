from rest_framework.views import APIView
from rest_framework.response import Response
from ...models import AccountLedger
from ...serializers import AccountLedgerEntrySerializer
from ._session_user import get_session_user_id

class AccountLedgerApi(APIView):
    def get(self, request):
        user_id = get_session_user_id(request)
        entries = AccountLedger.objects.filter(
            user_id=user_id
        ).order_by("-created_at", "-id")

        payload = [
            {
                "entry_id": e.id,
                "amount": e.amount,
                "type": e.entry_type,
                "reason": e.reason,
                "balance_after": e.balance_after,
                "time": e.created_at,
            } for e in entries
        ]
        return Response(AccountLedgerEntrySerializer(payload, many=True).data)
