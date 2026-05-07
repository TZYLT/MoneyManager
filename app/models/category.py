from dataclasses import dataclass
from typing import Optional


@dataclass
class Category:
    id: Optional[int] = None
    ledger_id: int = 0
    parent_id: Optional[int] = None
    name: str = ''
    type: str = 'expense'
    icon: str = ''
    color: str = '#999999'
    sort_order: int = 0

    @property
    def type_label(self) -> str:
        return '收入' if self.type == 'income' else '支出'

    @property
    def full_name(self) -> str:
        return f"{self.type_label}/{self.name}"
