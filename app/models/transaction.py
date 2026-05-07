from dataclasses import dataclass
from typing import Optional
import json


TRANSACTION_TYPE_LABELS = {
    'income': '收入',
    'expense': '支出',
    'transfer': '转账',
}


@dataclass
class Transaction:
    id: Optional[int] = None
    ledger_id: int = 0
    account_id: int = 0
    to_account_id: Optional[int] = None
    category_id: Optional[int] = None
    type: str = 'expense'
    amount: float = 0.0
    transaction_date: str = ''
    description: str = ''
    tags: str = '[]'
    attachment_path: str = ''
    created_at: str = ''
    updated_at: str = ''

    # Joined fields (not stored in DB)
    account_name: str = ''
    to_account_name: str = ''
    category_name: str = ''

    @property
    def type_label(self) -> str:
        return TRANSACTION_TYPE_LABELS.get(self.type, self.type)

    @property
    def tag_list(self) -> list:
        try:
            return json.loads(self.tags) if self.tags else []
        except (json.JSONDecodeError, TypeError):
            return []

    @property
    def display_amount(self) -> str:
        if self.type == 'income':
            return f'+¥{self.amount:,.2f}'
        elif self.type == 'expense':
            return f'-¥{self.amount:,.2f}'
        else:
            return f'¥{self.amount:,.2f}'
