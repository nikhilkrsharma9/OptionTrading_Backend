from datetime import datetime
from decimal import Decimal

from django.conf import settings
from django.utils import timezone
from rest_framework.renderers import JSONRenderer


class LocalizedDateTimeJSONRenderer(JSONRenderer):
    """Render all datetime objects in API responses using project timezone/format.
    Also converts Decimal to float to keep JSON payloads backward-compatible."""

    def render(self, data, accepted_media_type=None, renderer_context=None):
        normalized = self._normalize(data)
        return super().render(normalized, accepted_media_type, renderer_context)

    def _normalize(self, value):
        if isinstance(value, datetime):
            dt = value
            if timezone.is_naive(dt):
                dt = timezone.make_aware(dt, timezone.get_default_timezone())
            dt = timezone.localtime(dt)
            fmt = settings.REST_FRAMEWORK.get("DATETIME_FORMAT", "%Y-%m-%d %H:%M:%S")
            return dt.strftime(fmt)

        if isinstance(value, Decimal):
            return float(value)

        if isinstance(value, dict):
            return {key: self._normalize(val) for key, val in value.items()}

        if isinstance(value, list):
            return [self._normalize(item) for item in value]

        if isinstance(value, tuple):
            return tuple(self._normalize(item) for item in value)

        return value
