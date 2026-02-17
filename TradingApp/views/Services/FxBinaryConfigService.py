from ...models import AssetConfig


class FxBinaryConfigService:
    DURATION_MINUTES = {
        "1m": 1,
        "5m": 5,
        "15m": 15,
        "30m": 30,
        "1h": 60,
    }

    @classmethod
    def normalize_duration(cls, duration: str) -> str:
        value = (duration or "").strip().lower()
        if value not in cls.DURATION_MINUTES:
            raise ValueError("auto_close_duration must be one of: 1m, 5m, 15m, 30m, 1h")
        return value

    @classmethod
    def get_duration_minutes(cls, duration: str) -> int:
        return cls.DURATION_MINUTES[cls.normalize_duration(duration)]

    @classmethod
    def resolve_expiry(cls, expiry_duration: str | None, expiry_seconds: int | None = None) -> tuple[str, int]:
        raw_duration = (expiry_duration or "").strip().lower()
        if raw_duration.endswith("s") and raw_duration[:-1].isdigit():
            seconds = int(raw_duration[:-1])
            if seconds < 10:
                raise ValueError("auto_close_duration seconds must be at least 10s")
            return f"{seconds}s", seconds
        if raw_duration.isdigit():
            seconds = int(raw_duration)
            if seconds < 10:
                raise ValueError("auto_close_duration seconds must be at least 10")
            return f"{seconds}s", seconds
        if expiry_seconds is not None:
            seconds = int(expiry_seconds)
            if seconds < 10:
                raise ValueError("expiry_seconds must be at least 10")
            return f"{seconds}s", seconds
        duration = cls.normalize_duration(expiry_duration or "1m")
        return duration, cls.get_duration_minutes(duration) * 60

    @staticmethod
    def resolve_admin_charge_percent(config: AssetConfig, requested_admin_charge_percent) -> float:
        if requested_admin_charge_percent is None:
            charge = float(config.admin_charge_percent)
        else:
            charge = float(requested_admin_charge_percent)
        if charge < 0 or charge > 1:
            raise ValueError("admin_charge_percent must be between 0 and 1")
        return charge

    @staticmethod
    def get_asset_config(currency_pair: str) -> AssetConfig:
        config, _ = AssetConfig.objects.get_or_create(
            currency_pair=currency_pair,
            defaults={
                "admin_charge_percent": 0.1,
                "max_pair_imbalance": 10000.0,
                "is_active": True,
            },
        )
        if not config.is_active:
            raise ValueError("Asset is disabled")
        return config
