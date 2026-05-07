from typing import Optional, List
from datetime import datetime

from ..database import Repository
from ..models import Transaction


class TransactionService:
    def __init__(self, repo: Repository):
        self.repo = repo

    def create_transaction(
        self, ledger_id: int, account_id: int, txn_type: str,
        amount: float, transaction_date: str,
        category_id: int = None, to_account_id: int = None,
        description: str = ''
    ) -> Transaction:
        t = Transaction(
            ledger_id=ledger_id, account_id=account_id,
            to_account_id=to_account_id, category_id=category_id,
            type=txn_type, amount=amount,
            transaction_date=transaction_date, description=description
        )
        return self.repo.create_transaction(t)

    def get_transaction(self, txn_id: int) -> Optional[Transaction]:
        return self.repo.get_transaction(txn_id)

    def get_transactions(
        self, ledger_id: int,
        start_date: str = None, end_date: str = None,
        account_id: int = None, category_id: int = None,
        txn_type: str = None, search: str = None,
        page: int = 1, page_size: int = 200
    ) -> tuple:
        offset = (page - 1) * page_size
        total = self.repo.get_transaction_count(
            ledger_id, start_date, end_date,
            account_id, category_id, txn_type, search
        )
        items = self.repo.get_transactions(
            ledger_id, start_date, end_date,
            account_id, category_id, txn_type, search,
            page_size, offset
        )
        return items, total

    def update_transaction(self, t: Transaction) -> Transaction:
        return self.repo.update_transaction(t)

    def delete_transaction(self, txn_id: int):
        self.repo.delete_transaction(txn_id)
