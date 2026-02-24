from django.db import models

# Create your models here.
class TradingUser(models.Model):
    username = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)


class AssetConfig(models.Model):
    currency_pair = models.CharField(max_length=10, unique=True)
    admin_charge_percent = models.FloatField(default=0.1)
    max_pair_imbalance = models.FloatField(default=10000.0)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

class AdminConfig(models.Model):
    admin_charge_percent = models.FloatField(default=0.1)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"AdminConfig({self.admin_charge_percent})"


class FxOptionOrder(models.Model):
    ORDER_STATUS=(
        ("OPEN", "OPEN"),
        ("CLOSED", "CLOSED"),
    )
    user_id = models.IntegerField()
    currency_pair = models.CharField(max_length=10)
    option_type = models.CharField(max_length=4)
    strike_price = models.FloatField()
    investment_amount = models.FloatField()
    admin_charge_percent = models.FloatField()
    expiry_duration = models.CharField(max_length=16, default="1m")
    expiry_seconds = models.IntegerField(default=60)
    expiry_datetime = models.DateTimeField()
    status = models.CharField(max_length=10, choices=ORDER_STATUS)
    created_at = models.DateTimeField(auto_now_add=True)
    
class FxOptionPosition(models.Model):
    user_id = models.IntegerField()
    currency_pair = models.CharField(max_length=10)
    option_type = models.CharField(max_length=4)
    strike_price = models.FloatField()
    investment_amount = models.FloatField()
    admin_charge_percent = models.FloatField()
    expiry_duration = models.CharField(max_length=16, default="1m")
    expiry_seconds = models.IntegerField(default=60)
    realized_pnl = models.FloatField(null=True, blank=True)
    result = models.CharField(max_length=32, null=True, blank=True)
    expiry_datetime = models.DateTimeField()
    close_price = models.FloatField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    is_open = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
class AccountBalance(models.Model):
    user_id = models.IntegerField(unique=True)
    balance = models.FloatField(default=0.0)
    updated_at = models.DateTimeField(auto_now=True)
    
class AccountLedger(models.Model):
    ENTRY_TYPE = (
        ("DEBIT", "DEBIT"),
        ("CREDIT", "CREDIT"),
    )
    user_id = models.IntegerField()
    amount = models.FloatField()
    entry_type = models.CharField(max_length=6, choices=ENTRY_TYPE)
    reason = models.CharField(max_length=50)
    reference_id = models.IntegerField(null=True, blank=True)
    balance_after = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)


class TiingoFxTick(models.Model):
    pair = models.CharField(max_length=12, db_index=True)
    bid = models.FloatField(null=True, blank=True)
    ask = models.FloatField(null=True, blank=True)
    mid = models.FloatField()
    tick_timestamp = models.DateTimeField(null=True, blank=True)
    source = models.CharField(max_length=64, default="tiingo")
    raw_payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
