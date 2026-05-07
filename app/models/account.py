from dataclasses import dataclass, field
from typing import Optional


ACCOUNT_TYPE_LABELS = {
    'demand_deposit': '银行卡/活期',
    'time_deposit': '定期存款',
    'ewallet': '电子钱包',
    'cash': '现金',
}


@dataclass
class Account:
    id: Optional[int] = None
    ledger_id: int = 0
    name: str = ''
    type: str = 'demand_deposit'
    initial_balance: float = 0.0
    current_balance: float = 0.0
    icon: str = ''
    color: str = '#4A90D9'
    sort_order: int = 0
    is_archived: bool = False
    created_at: str = ''

    @property
    def type_label(self) -> str:
        return ACCOUNT_TYPE_LABELS.get(self.type, self.type)
