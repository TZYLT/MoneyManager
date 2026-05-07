from dataclasses import dataclass
from typing import Optional


PERIOD_LABELS = {
    'daily': '每日',
    'weekly': '每周',
    'monthly': '每月',
    'yearly': '每年',
}


@dataclass
class Budget:
    id: Optional[int] = None
    ledger_id: int = 0
    category_id: Optional[int] = None
    period: str = 'monthly'
    amount: float = 0.0
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    note: str = ''
    is_active: bool = True
    created_at: str = ''

    @property
    def period_label(self) -> str:
        return PERIOD_LABELS.get(self.period, self.period)


@dataclass
class BudgetTracking:
    id: Optional[int] = None
    budget_id: int = 0
    period_start: str = ''
    period_end: str = ''
    actual_amount: float = 0.0
