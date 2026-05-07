from datetime import date, timedelta
import calendar

import numpy as np
import pyqtgraph as pg
from PyQt5.QtCore import Qt

from .base_chart import BaseChart


class ProfitLossChart(BaseChart):
    def __init__(self, repo, parent=None):
        super().__init__(parent)
        self.repo = repo
        self.plot_widget.setTitle('月度收支对比（盈亏柱状图）')

    def render(self, ledger_id: int, start_date: str, end_date: str,
               period: str = 'monthly', predicted: list = None):
        self.clear()

        import datetime
        s = datetime.datetime.strptime(start_date, '%Y-%m-%d').date()
        e = datetime.datetime.strptime(end_date, '%Y-%m-%d').date()

        buckets = self._date_buckets(s, e, period)
        bucket_labels = self._bucket_labels(buckets, period)

        if not buckets:
            self.show_empty(True)
            return
        self.show_empty(False)

        incomes = []
        expenses = []
        pred_incomes = []
        pred_expenses = []
        for b_start, b_end in buckets:
            bs = b_start.strftime('%Y-%m-%d')
            be = b_end.strftime('%Y-%m-%d')
            summary = self.repo.get_monthly_summary(ledger_id, b_start.year, b_start.month)
            if period == 'monthly':
                income = summary['total_income']
                expense = summary['total_expense']
            else:
                daily = self.repo.get_daily_totals(ledger_id, bs, be)
                income = sum(d['income'] for d in daily)
                expense = sum(d['expense'] for d in daily)
            incomes.append(income)
            expenses.append(expense)

            if predicted:
                pi = sum(p['amount'] for p in predicted if bs <= p['date'] <= be and p['type'] == 'income')
                pe = sum(p['amount'] for p in predicted if bs <= p['date'] <= be and p['type'] == 'expense')
                pred_incomes.append(pi)
                pred_expenses.append(pe)

        n = len(buckets)
        x = np.arange(n)

        self.plot_widget.getAxis('bottom').setTicks([list(enumerate(bucket_labels))])

        bg_income = pg.BarGraphItem(
            x=x - 0.2, height=incomes, width=0.35,
            brush=pg.mkBrush('#27AE60'), pen=pg.mkPen('#1E8449')
        )
        bg_expense = pg.BarGraphItem(
            x=x + 0.2, height=expenses, width=0.35,
            brush=pg.mkBrush('#E74C3C'), pen=pg.mkPen('#C0392B')
        )
        self.plot_widget.addItem(bg_income)
        self.plot_widget.addItem(bg_expense)

        if predicted and (sum(pred_incomes) > 0 or sum(pred_expenses) > 0):
            x_pred = x + 0.4
            pred_bar_data = []
            for i in range(n):
                if pred_incomes[i] > 0:
                    pred_bar_data.append((x_pred[i], pred_incomes[i], '#27AE60'))
                if pred_expenses[i] > 0:
                    pred_bar_data.append((x_pred[i], -pred_expenses[i], '#E74C3C'))
            if pred_bar_data:
                pred_x, pred_h, pred_c = zip(*pred_bar_data)
                for px, ph, pc in zip(pred_x, pred_h, pred_c):
                    bar = pg.BarGraphItem(
                        x=[px], height=[ph], width=0.15,
                        brush=pg.mkBrush(pc + '80'),
                        pen=pg.mkPen(pc, style=Qt.DashLine)
                    )
                    self.plot_widget.addItem(bar)

        legend = pg.LegendItem()
        legend.setParentItem(self.plot_widget.getPlotItem())
        legend.addItem(bg_income, '收入')
        legend.addItem(bg_expense, '支出')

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
