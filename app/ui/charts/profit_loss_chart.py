from datetime import date
import calendar

import numpy as np
import pyqtgraph as pg

from .base_chart import BaseChart


class ProfitLossChart(BaseChart):
    def __init__(self, repo, parent=None):
        super().__init__(parent)
        self.repo = repo
        self.plot_widget.setTitle('月度收支对比（盈亏柱状图）')

    def render(self, ledger_id: int, start_date: str, end_date: str):
        self.clear()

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

        if not months:
            self.show_empty(True)
            return
        self.show_empty(False)

        incomes = []
        expenses = []
        month_labels = []
        for m in months:
            month_labels.append(f'{m.month}月')
            summary = self.repo.get_monthly_summary(ledger_id, m.year, m.month)
            incomes.append(summary['total_income'])
            expenses.append(summary['total_expense'])

        n = len(months)
        x = np.arange(n)

        self.plot_widget.getAxis('bottom').setTicks([list(enumerate(month_labels))])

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

        legend = pg.LegendItem()
        legend.setParentItem(self.plot_widget.getPlotItem())
        legend.addItem(bg_income, '收入')
        legend.addItem(bg_expense, '支出')
