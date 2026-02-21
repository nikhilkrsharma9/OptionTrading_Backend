from datetime import timedelta

from django.utils import timezone


class FxMarketHoursService:
    @staticmethod
    def is_market_closed(now=None) -> bool:
        current = now or timezone.localtime()
        return current.weekday() in (5, 6)  # Saturday, Sunday

    @staticmethod
    def _next_market_open(now=None):
        current = now or timezone.localtime()
        weekday = current.weekday()
        if weekday == 5:  # Saturday
            days_until_monday = 2
        elif weekday == 6:  # Sunday
            days_until_monday = 1
        else:
            days_until_monday = 0
        target_date = (current + timedelta(days=days_until_monday)).date()
        return current.replace(
            year=target_date.year,
            month=target_date.month,
            day=target_date.day,
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )

    @classmethod
    def market_closed_payload(cls) -> dict:
        now = timezone.localtime()
        reopen_at = cls._next_market_open(now)
        seconds_to_open = max(0, int((reopen_at - now).total_seconds()))
        return {
            "error": "Market is closed on Saturday and Sunday",
            "market_closed": True,
            "reopen_at": reopen_at.isoformat(),
            "seconds_to_open": seconds_to_open,
        }
