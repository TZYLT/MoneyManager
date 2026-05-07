from datetime import date, timedelta
import calendar

import numpy as np
import pyqtgraph as pg
from PyQt5.QtCore import Qt

from .base_chart import BaseChart


class StackedAreaChart(BaseChart):
    def __init__(self, repo, parent=None):
        super().__init__(parent)
        self.repo = repo
        self.plot_widget.setTitle('月度支出构成（堆积面积图）')

    def render(self, ledger_id: int, start_date: str, end_date: str,
               period: str = 'monthly', predicted: list = None):
        self.clear()
        raw = self.repo.get_category_summary(ledger_id, start_date, end_date)
        expense_cats = [r for r in raw if r['type'] == 'expense' and r['parent_id'] is None]

        if not expense_cats:
            self.show_empty(True)
            return
        self.show_empty(False)

        import datetime
        s = datetime.datetime.strptime(start_date, '%Y-%m-%d').date()
        e = datetime.datetime.strptime(end_date, '%Y-%m-%d').date()

        buckets = self._date_buckets(s, e, period)
        bucket_labels = self._bucket_labels(buckets, period)

        cat_names = [c['name'] for c in expense_cats]
        colors = ['#E74C3C', '#F39C12', '#27AE60', '#4A90D9', '#9B59B6',
                  '#1ABC9C', '#E67E22', '#3498DB', '#E91E63', '#00BCD4']

        data = {c['name']: [] for c in expense_cats}
        if predicted:
            for cname in cat_names:
                data.setdefault(cname + '_pred', [])

        for b_start, b_end in buckets:
            bs = b_start.strftime('%Y-%m-%d')
            be = b_end.strftime('%Y-%m-%d')
            summary = self.repo.get_category_summary(ledger_id, bs, be)
            cat_totals = {s['name']: s['total'] for s in summary if s['parent_id'] is None}

            for cname in cat_names:
                real_total = cat_totals.get(cname, 0)
                if predicted:
                    pred_total = sum(
                        p['amount'] for p in predicted
                        if bs <= p['date'] <= be and p['type'] == 'expense'
                        and self._cat_matches(self.repo, p['category_id'], cname)
                    )
                    data.setdefault(cname + '_pred', []).append(pred_total)
                data[cname].append(real_total)

        n = len(buckets)
        x = np.arange(n)

        y_stack = np.zeros(n)
        self.plot_widget.getAxis('bottom').setTicks([list(enumerate(bucket_labels))])

        for i, cname in enumerate(cat_names):
            color = colors[i % len(colors)]
            y_vals = np.array(data[cname])
            curve = self.plot_widget.plot(
                x, y_stack + y_vals,
                pen=pg.mkPen(color, width=1.5),
                name=cname
            )
            lower = pg.PlotCurveItem(x, y_stack, pen=None)
            fill = pg.FillBetweenItem(curve, lower, brush=pg.mkBrush(color + '80'))
            self.plot_widget.addItem(fill)
            y_stack += y_vals

            if predicted and cname + '_pred' in data:
                pred_vals = np.array(data[cname + '_pred'])
                if pred_vals.sum() > 0:
                    pred_color = color + '60'
                    pred_curve = self.plot_widget.plot(
                        x, y_stack + pred_vals,
                        pen=pg.mkPen(color, width=1.5, style=Qt.DashLine),
                        name=f'{cname}(预计)'
                    )
                    pred_lower = pg.PlotCurveItem(x, y_stack, pen=None)
                    pred_fill = pg.FillBetweenItem(pred_curve, pred_lower, brush=pg.mkBrush(pred_color))
                    self.plot_widget.addItem(pred_fill)
                    y_stack += pred_vals

        self.plot_widget.addLegend()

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

    def _cat_matches(self, repo, cat_id, cat_name):
        if cat_id is None:
            return False
        cat = repo.get_category(cat_id)
        if not cat:
            return False
        if cat.name == cat_name:
            return True
        if cat.parent_id:
            parent = repo.get_category(cat.parent_id)
            if parent and parent.name == cat_name:
                return True
        return False
