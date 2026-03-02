"""
Account & Auth API views — Login, logout, session, balance, ledger,
deposit, credit, withdraw, admin config.
"""
import logging

from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import AccountBalance, AccountLedger, TradingUser
from ..serializers import (
    AccountLedgerEntrySerializer, AdminConfigUpdateSerializer,
    CreditRequestSerializer, DepositRequestSerializer, LoginRequestSerializer,
)
from ..services import AccountLedgerService, AdminConfigService

logger = logging.getLogger(__name__)


# ═════════════════════════════════════════════════════════
#  Session helper  (shared across all API views)
# ═════════════════════════════════════════════════════════
def get_session_user_id(request) -> int:
    session_user_id = request.session.get("trading_user_id")
    if session_user_id:
        return int(session_user_id)

    request_user_id = (
        request.data.get("user_id")
        or request.query_params.get("user_id")
        or request.headers.get("X-User-Id")
    )
    if request_user_id is not None:
        try:
            request_user_id = int(request_user_id)
        except (TypeError, ValueError):
            raise ValidationError("user_id must be an integer.")
        if request_user_id <= 0:
            raise ValidationError("user_id must be greater than 0.")
        return request_user_id

    request_username = (
        request.data.get("username")
        or request.query_params.get("username")
        or request.headers.get("X-Username")
    )
    if request_username:
        user, _ = TradingUser.objects.get_or_create(username=str(request_username).strip())
        return int(user.id)

    raise ValidationError(
        "Identity required. Provide session login OR user_id/username "
        "in body/query/header (X-User-Id, X-Username)."
    )


def _format_dt(value):
    if value is None:
        return None
    return timezone.localtime(value).strftime("%Y-%m-%d %H:%M:%S")


# ═════════════════════════════════════════════════════════
#  Login / Logout / Session
# ═════════════════════════════════════════════════════════
class FakeLoginApi(APIView):
    throttle_scope = "account"

    def post(self, request):
        ser = LoginRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user, _ = TradingUser.objects.get_or_create(username=ser.validated_data["username"])
        request.session["trading_user_id"] = user.id
        request.session["trading_username"] = user.username
        logger.info("LOGIN user=%s id=%s", user.username, user.id)
        return Response({"status": "SUCCESS", "user_id": user.id, "username": user.username})


class FakeLogoutApi(APIView):
    throttle_scope = "account"

    def post(self, request):
        uid = request.session.get("trading_user_id")
        request.session.pop("trading_user_id", None)
        request.session.pop("trading_username", None)
        request.session.flush()
        logger.info("LOGOUT user_id=%s", uid)
        return Response({"status": "SUCCESS", "message": "Logged out"})


class SessionInfoApi(APIView):
    throttle_scope = "account"

    def get(self, request):
        uid = request.session.get("trading_user_id")
        if not uid:
            return Response({"authenticated": False, "message": "No active session"})
        return Response({
            "authenticated": True,
            "user_id": int(uid),
            "username": request.session.get("trading_username"),
        })


# ═════════════════════════════════════════════════════════
#  Account Balance & Ledger
# ═════════════════════════════════════════════════════════
class AccountBalanceApi(APIView):
    throttle_scope = "account"

    def get(self, request):
        user_id = get_session_user_id(request)
        balance, _ = AccountBalance.objects.get_or_create(
            user_id=user_id, defaults={"balance": 0.0})
        return Response({"user_id": user_id, "balance": balance.balance})


class AccountLedgerApi(APIView):
    throttle_scope = "account"

    def get(self, request):
        user_id = get_session_user_id(request)
        entries = AccountLedger.objects.filter(user_id=user_id).order_by("-created_at", "-id")
        payload = [
            {"entry_id": e.id, "amount": e.amount, "type": e.entry_type,
             "reason": e.reason, "balance_after": e.balance_after, "time": e.created_at}
            for e in entries
        ]
        return Response(AccountLedgerEntrySerializer(payload, many=True).data)


# ═════════════════════════════════════════════════════════
#  Deposit / Credit / Withdraw
# ═════════════════════════════════════════════════════════
class DepositApi(APIView):
    throttle_scope = "account"

    def post(self, request):
        try:
            user_id = get_session_user_id(request)
            ser = DepositRequestSerializer(data=request.data)
            ser.is_valid(raise_exception=True)
            amount = ser.validated_data["amount"]
            AccountLedgerService.credit(user_id=user_id, amount=amount,
                                         reason="USER_DEPOSIT", reference_id=None)
            return Response({"status": "SUCCESS", "message": "Deposit successful", "amount": amount},
                            status=status.HTTP_201_CREATED)
        except ValueError as e:
            logger.warning("Deposit validation error: %s", e)
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.exception("Deposit error")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CreditApi(APIView):
    throttle_scope = "account"

    def post(self, request):
        try:
            user_id = get_session_user_id(request)
            ser = CreditRequestSerializer(data=request.data)
            ser.is_valid(raise_exception=True)
            amount = ser.validated_data["amount"]
            reason = ser.validated_data["reason"]
            AccountLedgerService.credit(user_id=user_id, amount=amount,
                                         reason=reason, reference_id=None)
            return Response({"status": "SUCCESS", "message": "Credit applied",
                             "amount": amount, "reason": reason},
                            status=status.HTTP_201_CREATED)
        except ValueError as e:
            logger.warning("Credit validation error: %s", e)
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.exception("Credit error")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class WithdrawApi(APIView):
    throttle_scope = "account"

    def post(self, request):
        try:
            user_id = get_session_user_id(request)
            ser = DepositRequestSerializer(data=request.data)
            ser.is_valid(raise_exception=True)
            amount = ser.validated_data["amount"]
            AccountLedgerService.debit(user_id=user_id, amount=amount,
                                        reason="USER_WITHDRAWAL", reference_id=None)
            return Response({"status": "SUCCESS", "message": "Withdrawal successful", "amount": amount})
        except ValueError as e:
            logger.warning("Withdraw error: %s", e)
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.exception("Withdraw error")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ═════════════════════════════════════════════════════════
#  Admin Config
# ═════════════════════════════════════════════════════════
class AdminConfigApi(APIView):
    throttle_scope = "account"

    def get(self, request):
        config = AdminConfigService.get_config()
        charge = float(config.admin_charge_percent)
        return Response({
            "admin_charge_percent": charge,
            "admin_charge_percent_display": round(charge * 100, 4),
            "updated_at": _format_dt(config.updated_at),
        })

    def put(self, request):
        try:
            ser = AdminConfigUpdateSerializer(data=request.data)
            ser.is_valid(raise_exception=True)
            config = AdminConfigService.get_config()
            config.admin_charge_percent = ser.validated_data["admin_charge_percent"]
            config.save(update_fields=["admin_charge_percent", "updated_at"])
            logger.info("Admin charge updated to %s", config.admin_charge_percent)
            return Response({
                "message": "Admin charge updated",
                "admin_charge_percent": float(config.admin_charge_percent),
                "admin_charge_percent_display": round(float(config.admin_charge_percent) * 100, 4),
                "updated_at": _format_dt(config.updated_at),
            })
        except Exception as e:
            logger.exception("Admin config update error")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
