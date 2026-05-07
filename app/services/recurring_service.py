from typing import Optional, List
from datetime import datetime, date

from ..database import Repository
from ..models import RecurringTransaction, Transaction
from ..models.recurring import calculate_next_date


class RecurringService:
    def __init__(self, repo: Repository):
        self.repo = repo

    def create_recurring(
        self, ledger_id: int, account_id: int, txn_type: str,
        amount: float, frequency: str, interval_value: int,
        start_date: str, category_id: int = None,
        end_date: str = None, description: str = ''
    ) -> RecurringTransaction:
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        next_d = calculate_next_date(frequency, interval_value, datetime.combine(start, datetime.min.time()))
        r = RecurringTransaction(
            ledger_id=ledger_id, account_id=account_id,
            category_id=category_id, type=txn_type,
            amount=amount, frequency=frequency,
            interval_value=interval_value, start_date=start_date,
            end_date=end_date, next_date=next_d.strftime('%Y-%m-%d'),
            description=description
        )
        return self.repo.create_recurring(r)

    def check_due(self, today: str = None) -> List[dict]:
        if today is None:
            today = date.today().strftime('%Y-%m-%d')
        due_list = self.repo.get_due_recurring(today)
        results = []
        for r in due_list:
            txn = self.repo.create_transaction(Transaction(
                ledger_id=r.ledger_id, account_id=r.account_id,
                category_id=r.category_id, type=r.type,
                amount=r.amount, transaction_date=today,
                description=f"[周期] {r.description}"
            ))
            next_d = calculate_next_date(
                r.frequency, r.interval_value,
                datetime.strptime(r.next_date, '%Y-%m-%d')
            )
            r.next_date = next_d.strftime('%Y-%m-%d')
            self.repo.update_recurring(r)
            results.append({'recurring': r, 'transaction': txn})
        return results

    def get_recurring_list(self, ledger_id: int) -> List[RecurringTransaction]:
        return self.repo.get_recurring_by_ledger(ledger_id)

    def toggle_active(self, recurring_id: int) -> RecurringTransaction:
        r = self.repo.get_recurring(recurring_id)
        if r:
            r.is_active = not r.is_active
            self.repo.update_recurring(r)
        return r

    def delete_recurring(self, recurring_id: int):
        self.repo.delete_recurring(recurring_id)
