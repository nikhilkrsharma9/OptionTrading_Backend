from rest_framework.exceptions import ValidationError

from ...models import TradingUser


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
