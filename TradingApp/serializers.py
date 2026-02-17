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
    premium_paid = serializers.FloatField()
    admin_charge_percent = serializers.FloatField()
    auto_close_duration = serializers.CharField()
    auto_close_seconds = serializers.IntegerField()
    auto_close_datetime = serializers.DateTimeField()
    countdown_seconds = serializers.IntegerField()


class FxOptionPnLResponseSerializer(serializers.Serializer):
    position_id = serializers.IntegerField()
    currency_pair = serializers.CharField()
    option_type = serializers.CharField()
    spot_price = serializers.FloatField()
    strike_price = serializers.FloatField()
    auto_close_datetime = serializers.DateTimeField()
    investment_amount = serializers.FloatField()
    premium_paid = serializers.FloatField()
    admin_charge_percent = serializers.FloatField()
    auto_close_duration = serializers.CharField()
    auto_close_seconds = serializers.IntegerField()
    countdown_seconds = serializers.IntegerField()
    status = serializers.CharField()
    direction = serializers.CharField()
    settlement_event_channel = serializers.CharField()


class FxRiskCheckAllowedResponseSerializer(serializers.Serializer):
    allowed = serializers.BooleanField()
    strike_price = serializers.FloatField()
    investment_amount = serializers.FloatField()
    premium_paid = serializers.FloatField()
    admin_charge_percent = serializers.FloatField()
    auto_close_duration = serializers.CharField()
    auto_close_seconds = serializers.IntegerField()
    auto_close_datetime = serializers.DateTimeField()
    countdown_seconds = serializers.IntegerField()
    potential_profit = serializers.FloatField()
    potential_credit = serializers.FloatField()
    potential_loss = serializers.FloatField()


class LoginRequestSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150, trim_whitespace=True)

    def validate_username(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("This field may not be blank.")
        return value


class DepositRequestSerializer(serializers.Serializer):
    amount = serializers.FloatField()

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than 0.")
        return value


class CreditRequestSerializer(DepositRequestSerializer):
    reason = serializers.CharField(required=False, allow_blank=False, default="ADMIN_CREDIT")


class FxOptionPriceRequestSerializer(serializers.Serializer):
    investment_amount = serializers.FloatField()
    admin_charge_percent = serializers.FloatField()

    def validate_investment_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("investment_amount must be greater than 0.")
        return value

    def validate(self, attrs):
        value = attrs.get("admin_charge_percent")
        value = float(value)
        if value < 0:
            raise serializers.ValidationError("admin_charge_percent must be >= 0.")
        if value > 100:
            raise serializers.ValidationError("admin_charge_percent must be <= 100.")
        attrs["admin_charge_percent"] = value / 100.0 if value > 1 else value
        return attrs


class FxBinaryTradeRequestSerializer(serializers.Serializer):
    currency_pair = serializers.CharField(max_length=20)
    option_type = serializers.ChoiceField(choices=["CALL", "PUT"])
    investment_amount = serializers.FloatField()
    admin_charge_percent = serializers.FloatField(required=False)
    auto_close_duration = serializers.CharField(required=False, allow_blank=True)
    timer_duration = serializers.CharField(required=False, allow_blank=True)
    expiry_duration = serializers.CharField(required=False, allow_blank=True)

    def validate_currency_pair(self, value):
        value = value.strip().upper()
        if not value:
            raise serializers.ValidationError("currency_pair is required.")
        return value

    def validate_investment_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("investment_amount must be greater than 0.")
        return value

    def validate(self, attrs):
        value = attrs.get("admin_charge_percent")
        if value is not None:
            value = float(value)
            if value < 0:
                raise serializers.ValidationError("admin_charge_percent must be >= 0.")
            if value > 100:
                raise serializers.ValidationError("admin_charge_percent must be <= 100.")
            attrs["admin_charge_percent"] = value / 100.0 if value > 1 else value
        return attrs
