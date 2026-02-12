from rest_framework import serializers


class AccountLedgerEntrySerializer(serializers.Serializer):
    entry_id = serializers.IntegerField()
    amount = serializers.FloatField()
    type = serializers.CharField()
    reason = serializers.CharField()
    balance_after = serializers.FloatField()
    time = serializers.DateTimeField()


class FxOptionOrderResponseSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()
    order_id = serializers.IntegerField()
    position_id = serializers.IntegerField()
    status = serializers.CharField()
    currency_pair = serializers.CharField()
    option_type = serializers.CharField()
    strike_price = serializers.FloatField()
    spot_price = serializers.FloatField()
    investment_amount = serializers.FloatField()
    payout_percent = serializers.FloatField()
    equality_rule = serializers.CharField()
    expiry_duration = serializers.CharField()
    expiry_seconds = serializers.IntegerField()
    expiry_datetime = serializers.DateTimeField()
    countdown_seconds = serializers.IntegerField()


class FxOptionPnLResponseSerializer(serializers.Serializer):
    position_id = serializers.IntegerField()
    currency_pair = serializers.CharField()
    option_type = serializers.CharField()
    spot_price = serializers.FloatField()
    strike_price = serializers.FloatField()
    expiry_datetime = serializers.DateTimeField()
    investment_amount = serializers.FloatField()
    payout_percent = serializers.FloatField()
    equality_rule = serializers.CharField()
    expiry_duration = serializers.CharField()
    expiry_seconds = serializers.IntegerField()
    countdown_seconds = serializers.IntegerField()
    status = serializers.CharField()
    direction = serializers.CharField()
    settlement_event_channel = serializers.CharField()


class FxRiskCheckAllowedResponseSerializer(serializers.Serializer):
    allowed = serializers.BooleanField()
    strike_price = serializers.FloatField()
    investment_amount = serializers.FloatField()
    payout_percent = serializers.FloatField()
    equality_rule = serializers.CharField()
    expiry_duration = serializers.CharField()
    expiry_seconds = serializers.IntegerField()
    expiry_datetime = serializers.DateTimeField()
    countdown_seconds = serializers.IntegerField()
    potential_profit = serializers.FloatField()
    potential_credit = serializers.FloatField()
