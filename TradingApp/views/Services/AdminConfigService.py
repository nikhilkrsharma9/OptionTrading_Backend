from ...models import AdminConfig


class AdminConfigService:
    @staticmethod
    def get_config() -> AdminConfig:
        config, _ = AdminConfig.objects.get_or_create(
            id=1,
            defaults={"admin_charge_percent": 0.1},
        )
        return config

    @classmethod
    def get_admin_charge_percent(cls) -> float:
        charge = float(cls.get_config().admin_charge_percent)
        if charge < 0 or charge > 1:
            raise ValueError("Configured admin_charge_percent must be between 0 and 1")
        return charge

