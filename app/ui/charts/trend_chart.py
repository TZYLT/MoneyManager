from datetime import date, timedelta
import calendar

import numpy as np
import pyqtgraph as pg
from PyQt5.QtCore import Qt

from .base_chart import BaseChart


class TrendChart(BaseChart):
    def __init__(self, repo, parent=None):
        super().__init__(parent)
        self.repo = repo
        self.plot_widget.setTitle('总资产变化趋势')

    def render(self, ledger_id: int, start_date: str, end_date: str,
               account_id: int = None, period: str = 'monthly', predicted: list = None):
        self.clear()

        if account_id:
            raw = self.repo.get_account_balance_history(account_id, start_date, end_date)
            if not raw:
                self.show_empty(True)
                return
            self.show_empty(False)
            dates = [r['transaction_date'] for r in raw]
            deltas = np.array([r['delta'] for r in raw])
            account = self.repo.get_account(account_id)
            initial = account.initial_balance if account else 0
            balance = np.cumsum(deltas) + initial
            self._plot_series(dates, balance, '#4A90D9', '余额')
            return

        daily = self.repo.get_daily_totals(ledger_id, start_date, end_date)
        if not daily and not predicted:
            self.show_empty(True)
            return
        self.show_empty(False)

        import datetime
        s = datetime.datetime.strptime(start_date, '%Y-%m-%d').date()
        e = datetime.datetime.strptime(end_date, '%Y-%m-%d').date()

        buckets = self._date_buckets(s, e, period)
        bucket_labels = self._bucket_labels(buckets, period)
        day_map = {d['transaction_date']: d for d in daily}

        accounts = self.repo.get_accounts_by_ledger(ledger_id)
        initial_total = sum(a.initial_balance for a in accounts if not a.is_archived)

        real_net = []
        pred_net = []
        running = initial_total
        pred_running = initial_total

        display_dates = []

        for b_start, b_end in buckets:
            bs = b_start.strftime('%Y-%m-%d')
            be = b_end.strftime('%Y-%m-%d')
            display_dates.append(bs)

            b_income = sum(day_map.get(d, {}).get('income', 0)
                          for d in [b_start + timedelta(days=x)
                                   for x in range((b_end - b_start).days + 1)]
                          if d.strftime('%Y-%m-%d') in day_map)
            b_expense = sum(day_map.get(d, {}).get('expense', 0)
                           for d in [b_start + timedelta(days=x)
                                    for x in range((b_end - b_start).days + 1)]
                           if d.strftime('%Y-%m-%d') in day_map)

            running += b_income - b_expense
            real_net.append(running)

            if predicted:
                p_income = sum(p['amount'] for p in predicted if bs <= p['date'] <= be and p['type'] == 'income')
                p_expense = sum(p['amount'] for p in predicted if bs <= p['date'] <= be and p['type'] == 'expense')
                pred_running += b_income - b_expense + p_income - p_expense
                pred_net.append(pred_running)
            else:
                pred_running = running
                pred_net.append(running)

        n = len(buckets)
        x = np.arange(n)

        self.plot_widget.plot(x, np.array(real_net), pen=pg.mkPen('#4A90D9', width=2), name='总资产')
        if predicted and pred_net != real_net:
            self.plot_widget.plot(x, np.array(pred_net), pen=pg.mkPen('#4A90D9', width=2, style=Qt.DashLine), name='预计总资产')

        b_income_series = []
        b_expense_series = []
        for b_start, b_end in buckets:
            bs = b_start.strftime('%Y-%m-%d')
            be = b_end.strftime('%Y-%m-%d')
            bi = sum(day_map.get(d, {}).get('income', 0)
                    for d in [b_start + timedelta(days=x)
                             for x in range((b_end - b_start).days + 1)]
                    if d.strftime('%Y-%m-%d') in day_map)
            bexp = sum(day_map.get(d, {}).get('expense', 0)
                     for d in [b_start + timedelta(days=x)
                              for x in range((b_end - b_start).days + 1)]
                     if d.strftime('%Y-%m-%d') in day_map)
            b_income_series.append(bi)
            b_expense_series.append(bexp)

        self.plot_widget.plot(x, np.array(b_income_series), pen=pg.mkPen('#27AE60', width=1.5), name='收入')
        self.plot_widget.plot(x, -np.array(b_expense_series), pen=pg.mkPen('#E74C3C', width=1.5), name='支出')

        self._set_x_ticks(display_dates)
        self.plot_widget.addLegend()

    def _plot_series(self, dates, values, color, name):
        x = np.arange(len(dates))
        self.plot_widget.plot(x, values, pen=pg.mkPen(color, width=2), name=name)
        self._set_x_ticks(dates)

    def _set_x_ticks(self, dates):
        if len(dates) > 1:
            step = max(1, len(dates) // 10)
            ticks = [(i, dates[i][-5:]) for i in range(0, len(dates), step)]
            self.plot_widget.getAxis('bottom').setTicks([ticks])

    def _date_buckets(self, start, end, period):
        buckets = []
        if period == 'daily':
            d = start
            while d <= end:
                buckets.append((d, d))
                d += timedelta(days=1)
        elif period == 'weekly':
            d = start - timedelta(days=start.weekday())
            while d <= end:
                w_end = min(d + timedelta(days=6), end)
                buckets.append((d, w_end))
                d += timedelta(days=7)
        else:
            d = start.replace(day=1)
            while d <= end:
                _, last = calendar.monthrange(d.year, d.month)
                m_end = d.replace(day=last)
                buckets.append((d, min(m_end, end)))
                next_m = d.month + 1
                next_y = d.year + (next_m - 1) // 12
                next_m = ((next_m - 1) % 12) + 1
                d = d.replace(year=next_y, month=next_m)
        return buckets

    def _bucket_labels(self, buckets, period):
        labels = []
        if period == 'daily':
            for b, _ in buckets:
                labels.append(f'{b.month}/{b.day}')
        elif period == 'weekly':
            for b, be in buckets:
                labels.append(f'{b.month}/{b.day}')
        else:
            for b, _ in buckets:
                labels.append(f'{b.month}月')
        return labels
