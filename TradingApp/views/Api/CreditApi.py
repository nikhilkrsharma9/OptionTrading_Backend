from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from ..Services.FxAccountLedgerService import AccountLedgerService
from ._session_user import get_session_user_id


class CreditApi(APIView):
    """
    Admin / System Credit API
    """

    def post(self, request):
        try:
            user_id = get_session_user_id(request)
            amount = float(request.data["amount"])
            reason = request.data.get("reason", "ADMIN_CREDIT")

            if amount <= 0:
                return Response(
                    {"error": "Credit amount must be greater than zero"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            AccountLedgerService.credit(
                user_id=user_id,
                amount=amount,
                reason=reason,
                reference_id=None
            )

            return Response(
                {
                    "status": "SUCCESS",
                    "message": "Credit applied",
                    "amount": amount,
                    "reason": reason
                },
                status=status.HTTP_201_CREATED
            )

        except Exception as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )
