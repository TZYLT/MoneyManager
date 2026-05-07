from typing import List, Dict
from datetime import datetime, date, timedelta
import calendar

from ..database import Repository


class StatsService:
    def __init__(self, repo: Repository):
        self.repo = repo

    def monthly_summary(self, ledger_id: int, year: int, month: int) -> dict:
        return self.repo.get_monthly_summary(ledger_id, year, month)

    def total_assets(self, ledger_id: int) -> float:
        return self.repo.get_total_assets(ledger_id)

    def current_month_summary(self, ledger_id: int) -> dict:
        today = date.today()
        return self.monthly_summary(ledger_id, today.year, today.month)

    def yearly_summary(self, ledger_id: int, year: int) -> List[dict]:
        result = []
        for month in range(1, 13):
            summary = self.monthly_summary(ledger_id, year, month)
            result.append({
                'month': month,
                'income': summary['total_income'],
                'expense': summary['total_expense'],
                'net': summary['total_income'] - summary['total_expense']
            })
        return result

    def daily_summary(self, ledger_id: int, start_date: str, end_date: str) -> List[dict]:
        return self.repo.get_daily_totals(ledger_id, start_date, end_date)

    def category_breakdown(self, ledger_id: int, start_date: str, end_date: str) -> List[dict]:
        raw = self.repo.get_category_summary(ledger_id, start_date, end_date)
        parents = {}
        children = {}
        for item in raw:
            if item['parent_id'] is None:
                parents[item['id']] = item
            else:
                if item['parent_id'] not in children:
                    children[item['parent_id']] = []
                children[item['parent_id']].append(item)
        result = []
        for pid, parent in parents.items():
            parent_total = parent['total']
            sub = children.get(pid, [])
            for s in sub:
                parent_total += s['total']
            result.append({
                'id': parent['id'],
                'name': parent['name'],
                'type': parent['type'],
                'total': parent_total,
                'children': [
                    {'name': s['name'], 'total': s['total']} for s in sub if s['total'] > 0
                ]
            })
        return result

    def account_balances(self, ledger_id: int) -> List[dict]:
        accounts = self.repo.get_accounts_by_ledger(ledger_id)
        return [
            {'id': a.id, 'name': a.name, 'type': a.type, 'balance': a.current_balance,
             'color': a.color, 'icon': a.icon}
            for a in accounts if not a.is_archived
        ]
