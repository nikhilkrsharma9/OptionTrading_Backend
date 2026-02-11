from django.db import models

# Create your models here.
class FxOptionOrder(models.Model):
    ORDER_STATUS=(
        ("OPEN", "OPEN"),
        ("CLOSED", "CLOSED"),
        ("EXPIRED", "EXPIRED"),
    )
    user_id = models.IntegerField()
    currency_pair = models.CharField(max_length=10)
    option_type = models.CharField(max_length=4)
    spot_price = models.FloatField()
    strike_price = models.FloatField()
    option_premium = models.FloatField()
    contract_size = models.IntegerField()
    lot_quantity = models.IntegerField()
    total_premium_paid = models.FloatField()
    expiry_datetime = models.DateTimeField()
    status = models.CharField(max_length=10, choices=ORDER_STATUS)
    created_at = models.DateTimeField(auto_now_add=True)
    
class FxOptionPosition(models.Model):
    user_id = models.IntegerField()
    currency_pair = models.CharField(max_length=10)
    option_type = models.CharField(max_length=4)
    strike_price = models.FloatField()
    option_premium = models.FloatField()
    realized_pnl = models.FloatField(null=True, blank=True)
    contract_size = models.IntegerField()
    lot_quantity = models.IntegerField()
    total_premium_paid = models.FloatField()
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