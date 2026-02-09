from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from ..Services.FxAccountLedgerService import AccountLedgerService


class WithdrawApi(APIView):
    """
    User Withdrawal API
    Removes money from account via ledger (DEBIT)
    """

    def post(self, request):
        try:
            user_id = int(request.data["user_id"])
            amount = float(request.data["amount"])

            if amount <= 0:
                return Response(
                    {"error": "Withdrawal amount must be greater than zero"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            AccountLedgerService.debit(
                user_id=user_id,
                amount=amount,
                reason="USER_WITHDRAWAL",
                reference_id=None
            )

            return Response(
                {
                    "status": "SUCCESS",
                    "message": "Withdrawal successful",
                    "amount": amount
                },
                status=status.HTTP_200_OK
            )

        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
