from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from ...serializers import DepositRequestSerializer
from ..Services.FxAccountLedgerService import AccountLedgerService
from ._session_user import get_session_user_id


class WithdrawApi(APIView):
    """
    User Withdrawal API
    Removes money from account via ledger (DEBIT)
    """

    def post(self, request):
        try:
            user_id = get_session_user_id(request)
            input_serializer = DepositRequestSerializer(data=request.data)
            input_serializer.is_valid(raise_exception=True)
            amount = input_serializer.validated_data["amount"]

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
