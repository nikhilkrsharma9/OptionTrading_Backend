from decimal import Decimal
from django.db import models


class TradingUser(models.Model):
    username = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username


class AssetConfig(models.Model):
    currency_pair = models.CharField(max_length=10, unique=True)
    admin_charge_percent = models.DecimalField(max_digits=8, decimal_places=6, default=Decimal("0.1"))
    max_pair_imbalance = models.DecimalField(max_digits=20, decimal_places=6, default=Decimal("10000"))
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.currency_pair} (charge={self.admin_charge_percent})"


class AdminConfig(models.Model):
    admin_charge_percent = models.DecimalField(max_digits=8, decimal_places=6, default=Decimal("0.1"))
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"AdminConfig({self.admin_charge_percent})"


class FxOptionOrder(models.Model):
    ORDER_STATUS = (("OPEN", "OPEN"), ("CLOSED", "CLOSED"))
    user_id = models.IntegerField(db_index=True)
    currency_pair = models.CharField(max_length=10)
    option_type = models.CharField(max_length=4)
    strike_price = models.DecimalField(max_digits=20, decimal_places=6)
    investment_amount = models.DecimalField(max_digits=20, decimal_places=6)
    admin_charge_percent = models.DecimalField(max_digits=8, decimal_places=6)
    expiry_duration = models.CharField(max_length=16, default="1m")
    expiry_seconds = models.IntegerField(default=60)
    expiry_datetime = models.DateTimeField()
    status = models.CharField(max_length=10, choices=ORDER_STATUS, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["user_id", "status"], name="idx_order_user_status"),
        ]

    def __str__(self):
        return f"Order#{self.id} {self.currency_pair} {self.option_type} {self.status}"


class FxOptionPosition(models.Model):
    user_id = models.IntegerField(db_index=True)
    currency_pair = models.CharField(max_length=10)
    option_type = models.CharField(max_length=4)
    strike_price = models.DecimalField(max_digits=20, decimal_places=6)
    investment_amount = models.DecimalField(max_digits=20, decimal_places=6)
    admin_charge_percent = models.DecimalField(max_digits=8, decimal_places=6)
    expiry_duration = models.CharField(max_length=16, default="1m")
    expiry_seconds = models.IntegerField(default=60)
    realized_pnl = models.DecimalField(max_digits=20, decimal_places=6, null=True, blank=True)
    result = models.CharField(max_length=32, null=True, blank=True)
    expiry_datetime = models.DateTimeField()
    close_price = models.DecimalField(max_digits=20, decimal_places=6, null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    is_open = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["user_id", "is_open"], name="idx_pos_user_open"),
            models.Index(fields=["is_open", "expiry_datetime"], name="idx_pos_open_expiry"),
            models.Index(fields=["user_id", "currency_pair", "is_open"], name="idx_pos_user_pair"),
        ]

    def __str__(self):
        return f"Pos#{self.id} {self.currency_pair} {self.option_type} {'OPEN' if self.is_open else 'CLOSED'}"


class AccountBalance(models.Model):
    user_id = models.IntegerField(unique=True)
    balance = models.DecimalField(max_digits=20, decimal_places=6, default=Decimal("0"))
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"User#{self.user_id} balance={self.balance}"


class AccountLedger(models.Model):
    ENTRY_TYPE = (("DEBIT", "DEBIT"), ("CREDIT", "CREDIT"))
    user_id = models.IntegerField(db_index=True)
    amount = models.DecimalField(max_digits=20, decimal_places=6)
    entry_type = models.CharField(max_length=6, choices=ENTRY_TYPE)
    reason = models.CharField(max_length=50)
    reference_id = models.IntegerField(null=True, blank=True)
    balance_after = models.DecimalField(max_digits=20, decimal_places=6)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["user_id", "-created_at"], name="idx_ledger_user_time"),
        ]

    def __str__(self):
        return f"Ledger#{self.id} {self.entry_type} {self.amount}"
