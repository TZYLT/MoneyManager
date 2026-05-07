import numpy as np
import pyqtgraph as pg

from .base_chart import BaseChart


class TrendChart(BaseChart):
    def __init__(self, repo, parent=None):
        super().__init__(parent)
        self.repo = repo
        self.plot_widget.setTitle('总资产变化趋势')

    def render(self, ledger_id: int, start_date: str, end_date: str, account_id: int = None):
        self.clear()

        daily = self.repo.get_daily_totals(ledger_id, start_date, end_date)
        if not daily:
            self.show_empty(True)
            return
        self.show_empty(False)

        dates = [d['transaction_date'] for d in daily]
        incomes = np.array([d['income'] for d in daily])
        expenses = np.array([d['expense'] for d in daily])

        accounts = self.repo.get_accounts_by_ledger(ledger_id)
        initial_total = sum(a.initial_balance for a in accounts if not a.is_archived)

        net = np.cumsum(incomes - expenses) + initial_total

        x = np.arange(len(dates))

        self.plot_widget.plot(x, net, pen=pg.mkPen('#4A90D9', width=2), name='总资产')
        self.plot_widget.plot(x, incomes, pen=pg.mkPen('#27AE60', width=1.5), name='每日收入')
        self.plot_widget.plot(x, -expenses, pen=pg.mkPen('#E74C3C', width=1.5), name='每日支出')

        if len(dates) > 1:
            step = max(1, len(dates) // 10)
            ticks = [(i, dates[i][-5:]) for i in range(0, len(dates), step)]
            self.plot_widget.getAxis('bottom').setTicks([ticks])

        legend = pg.LegendItem()
        legend.setParentItem(self.plot_widget.getPlotItem())
        for item in self.plot_widget.plotItem.items:
            if hasattr(item, 'opts') and 'name' in item.opts:
                legend.addItem(item, item.opts['name'])
