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
            raise ValueError("expiry_duration must be one of: 1m, 5m, 15m, 30m, 1h")
        return value

    @classmethod
    def get_duration_minutes(cls, duration: str) -> int:
        return cls.DURATION_MINUTES[cls.normalize_duration(duration)]

    @staticmethod
    def get_asset_config(currency_pair: str) -> AssetConfig:
        config, _ = AssetConfig.objects.get_or_create(
            currency_pair=currency_pair,
            defaults={
                "payout_percent": 0.8,
                "equality_rule": "LOSE",
                "max_pair_imbalance": 10000.0,
                "is_active": True,
            },
        )
        if not config.is_active:
            raise ValueError("Asset is disabled")
        return config
