from dataclasses import dataclass
from typing import Optional
from datetime import datetime, timedelta
import calendar


FREQUENCY_LABELS = {
    'daily': '每天',
    'weekly': '每周',
    'monthly': '每月',
    'quarterly': '每季度',
    'yearly': '每年',
}


def calculate_next_date(frequency: str, interval: int, from_date: datetime) -> datetime:
    if frequency == 'daily':
        return from_date + timedelta(days=interval)
    elif frequency == 'weekly':
        return from_date + timedelta(weeks=interval)
    elif frequency == 'monthly':
        month = from_date.month + interval
        year = from_date.year + (month - 1) // 12
        month = ((month - 1) % 12) + 1
        last_day = calendar.monthrange(year, month)[1]
        day = min(from_date.day, last_day)
        return from_date.replace(year=year, month=month, day=day)
    elif frequency == 'quarterly':
        return calculate_next_date('monthly', interval * 3, from_date)
    elif frequency == 'yearly':
        return calculate_next_date('monthly', interval * 12, from_date)
    return from_date


@dataclass
class RecurringTransaction:
    id: Optional[int] = None
    ledger_id: int = 0
    account_id: int = 0
    category_id: Optional[int] = None
    type: str = 'expense'
    amount: float = 0.0
    frequency: str = 'monthly'
    interval_value: int = 1
    start_date: str = ''
    end_date: Optional[str] = None
    next_date: str = ''
    description: str = ''
    is_active: bool = True
    created_at: str = ''

    # Joined fields
    account_name: str = ''
    category_name: str = ''

    @property
    def frequency_label(self) -> str:
        base = FREQUENCY_LABELS.get(self.frequency, self.frequency)
        if self.interval_value > 1:
            return f'每{self.interval_value}{base[1:]}'
        return base

    @property
    def type_label(self) -> str:
        return '收入' if self.type == 'income' else '支出'
