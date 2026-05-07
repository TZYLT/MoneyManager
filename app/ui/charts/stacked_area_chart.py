from datetime import date, timedelta
import calendar

import numpy as np
import pyqtgraph as pg

from .base_chart import BaseChart


class StackedAreaChart(BaseChart):
    def __init__(self, repo, parent=None):
        super().__init__(parent)
        self.repo = repo
        self.plot_widget.setTitle('月度支出构成（堆积面积图）')

    def render(self, ledger_id: int, start_date: str, end_date: str):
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

        months = []
        d = s.replace(day=1)
        while d <= e:
            months.append(d)
            next_m = d.month + 1
            next_y = d.year + (next_m - 1) // 12
            next_m = ((next_m - 1) % 12) + 1
            d = d.replace(year=next_y, month=next_m)

        cat_names = [c['name'] for c in expense_cats]
        colors = ['#E74C3C', '#F39C12', '#27AE60', '#4A90D9', '#9B59B6',
                  '#1ABC9C', '#E67E22', '#3498DB', '#E91E63', '#00BCD4']

        data = {c['name']: [] for c in expense_cats}
        month_labels = []

        for m in months:
            month_labels.append(f'{m.month}月')
            _, last = calendar.monthrange(m.year, m.month)
            ms = m.strftime('%Y-%m-%d')
            me = m.replace(day=last).strftime('%Y-%m-%d')
            summary = self.repo.get_category_summary(ledger_id, ms, me)
            cat_totals = {s['name']: s['total'] for s in summary if s['parent_id'] is None}

            for cname in cat_names:
                data[cname].append(cat_totals.get(cname, 0))

        n_months = len(months)
        x = np.arange(n_months)

        y_stack = np.zeros(n_months)
        self.plot_widget.getAxis('bottom').setTicks([list(enumerate(month_labels))])

        for i, cname in enumerate(cat_names):
            y_vals = np.array(data[cname])
            color = colors[i % len(colors)]
            curve = self.plot_widget.plot(
                x, y_stack + y_vals,
                pen=pg.mkPen(color, width=1.5),
                name=cname
            )
            lower = pg.PlotCurveItem(x, y_stack, pen=None)
            fill = pg.FillBetweenItem(curve, lower, brush=pg.mkBrush(color + '80'))
            self.plot_widget.addItem(fill)
            y_stack += y_vals

        self.plot_widget.addLegend()
