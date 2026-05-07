from typing import Optional, List
from datetime import datetime, date, timedelta
import calendar

from ..database import Repository
from ..models import Budget, BudgetTracking


def _get_period_range(period: str, ref_date: date):
    if period == 'daily':
        return ref_date.strftime('%Y-%m-%d'), ref_date.strftime('%Y-%m-%d')
    elif period == 'weekly':
        start = ref_date - timedelta(days=ref_date.weekday())
        end = start + timedelta(days=6)
        return start.strftime('%Y-%m-%d'), end.strftime('%Y-%m-%d')
    elif period == 'monthly':
        start = ref_date.replace(day=1)
        last = calendar.monthrange(ref_date.year, ref_date.month)[1]
        end = ref_date.replace(day=last)
        return start.strftime('%Y-%m-%d'), end.strftime('%Y-%m-%d')
    elif period == 'yearly':
        start = ref_date.replace(month=1, day=1)
        end = ref_date.replace(month=12, day=31)
        return start.strftime('%Y-%m-%d'), end.strftime('%Y-%m-%d')
    return '', ''


def _get_previous_period_range(period: str, ref_date: date):
    if period == 'daily':
        prev = ref_date - timedelta(days=1)
        return prev.strftime('%Y-%m-%d'), prev.strftime('%Y-%m-%d')
    elif period == 'weekly':
        prev_end = ref_date - timedelta(days=ref_date.weekday() + 1)
        prev_start = prev_end - timedelta(days=6)
        return prev_start.strftime('%Y-%m-%d'), prev_end.strftime('%Y-%m-%d')
    elif period == 'monthly':
        first = ref_date.replace(day=1)
        prev_last = first - timedelta(days=1)
        prev_first = prev_last.replace(day=1)
        return prev_first.strftime('%Y-%m-%d'), prev_last.strftime('%Y-%m-%d')
    elif period == 'yearly':
        return f'{ref_date.year - 1}-01-01', f'{ref_date.year - 1}-12-31'
    return '', ''


class BudgetService:
    def __init__(self, repo: Repository):
        self.repo = repo

    def create_budget(
        self, ledger_id: int, period: str, amount: float,
        category_id: int = None, start_date: str = None,
        end_date: str = None, note: str = ''
    ) -> Budget:
        b = Budget(
            ledger_id=ledger_id, category_id=category_id,
            period=period, amount=amount,
            start_date=start_date, end_date=end_date, note=note
        )
        return self.repo.create_budget(b)

    def get_budgets(self, ledger_id: int) -> List[Budget]:
        return self.repo.get_budgets_by_ledger(ledger_id)

    def _get_carry_over(self, budget: Budget, ref_date: date) -> float:
        prev_start, prev_end = _get_previous_period_range(budget.period, ref_date)
        prev_tracking = self.repo.get_budget_tracking(budget.id, prev_start, prev_end)
        if prev_tracking:
            return budget.amount - prev_tracking.actual_amount
        return 0.0

    def update_tracking(self, budget: Budget, ref_date: date = None):
        if ref_date is None:
            ref_date = date.today()
        p_start, p_end = _get_period_range(budget.period, ref_date)

        query = "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE type='expense' AND ledger_id=? AND transaction_date >= ? AND transaction_date <= ?"
        params = [budget.ledger_id, p_start, p_end]
        if budget.category_id:
            query += " AND category_id = ?"
            params.append(budget.category_id)

        row = self.repo.conn.execute(query, params).fetchone()
        actual = row[0] if row else 0.0

        self.repo.upsert_budget_tracking(budget.id, p_start, p_end, actual)
        return actual

    def update_all_tracking(self, ledger_id: int):
        budgets = self.get_budgets(ledger_id)
        results = []
        for b in budgets:
            if b.is_active:
                actual = self.update_tracking(b)
                results.append({'budget': b, 'actual': actual})
        return results

    def get_budget_with_progress(self, budget: Budget, ref_date: date = None) -> dict:
        if ref_date is None:
            ref_date = date.today()
        p_start, p_end = _get_period_range(budget.period, ref_date)
        tracking = self.repo.get_budget_tracking(budget.id, p_start, p_end)
        actual = tracking.actual_amount if tracking else 0.0

        carry_over = self._get_carry_over(budget, ref_date)
        effective_amount = budget.amount + carry_over

        remaining = effective_amount - actual
        progress = (actual / effective_amount * 100) if effective_amount > 0 else 0
        return {
            'budget': budget,
            'period_start': p_start,
            'period_end': p_end,
            'actual': actual,
            'effective_amount': effective_amount,
            'remaining': remaining,
            'carry_over': carry_over,
            'progress': min(progress, 100),
            'is_over': actual > effective_amount,
            'is_warning': progress >= 80 and not actual > effective_amount
        }

    def delete_budget(self, budget_id: int):
        self.repo.delete_budget(budget_id)
