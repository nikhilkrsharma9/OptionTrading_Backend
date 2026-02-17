from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from ...serializers import CreditRequestSerializer
from ..Services.FxAccountLedgerService import AccountLedgerService
from ._session_user import get_session_user_id


class CreditApi(APIView):
    """
    Admin / System Credit API
    """

    def post(self, request):
        try:
            user_id = get_session_user_id(request)
            input_serializer = CreditRequestSerializer(data=request.data)
            input_serializer.is_valid(raise_exception=True)
            amount = input_serializer.validated_data["amount"]
            reason = input_serializer.validated_data["reason"]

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
