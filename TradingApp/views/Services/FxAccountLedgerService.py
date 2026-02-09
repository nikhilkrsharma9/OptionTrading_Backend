from django.db import transaction
from ...models import AccountBalance, AccountLedger

class AccountLedgerService:

    @staticmethod
    @transaction.atomic
    def debit(user_id: int, amount: float, reason: str, reference_id: int):
        balance, _ = AccountBalance.objects.get_or_create(
            user_id=user_id,
            defaults={"balance": 0.0}
        )

        if balance.balance < amount:
            raise ValueError("Insufficient balance")

        balance.balance -= amount
        balance.save()

        AccountLedger.objects.create(
            user_id=user_id,
            amount=amount,
            entry_type="DEBIT",
            reason=reason,
            reference_id=reference_id,
            balance_after=balance.balance
        )

    @staticmethod
    @transaction.atomic
    def credit(user_id: int, amount: float, reason: str, reference_id: int):
        balance, _ = AccountBalance.objects.get_or_create(
            user_id=user_id,
            defaults={"balance": 0.0}
        )

        balance.balance += amount
        balance.save()

        AccountLedger.objects.create(
            user_id=user_id,
            amount=amount,
            entry_type="CREDIT",
            reason=reason,
            reference_id=reference_id,
            balance_after=balance.balance
        )
