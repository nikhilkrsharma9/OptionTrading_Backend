from rest_framework.exceptions import ValidationError


def get_session_user_id(request) -> int:
    user_id = request.session.get("trading_user_id")
    if not user_id:
        raise ValidationError("Login required. Use /login first.")
    return int(user_id)
