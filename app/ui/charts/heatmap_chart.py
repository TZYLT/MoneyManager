import calendar
from datetime import date, timedelta

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QGridLayout
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor


class HeatmapChart(QWidget):
    def __init__(self, repo, parent=None):
        super().__init__(parent)
        self.repo = repo
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)

        self.title = QLabel('月度消费热力图')
        self.title.setStyleSheet('font-size: 14px; font-weight: bold; color: #2C3E50;')
        layout.addWidget(self.title)

        self.grid = QGridLayout()
        self.grid.setSpacing(2)
        layout.addLayout(self.grid)

    def render(self, ledger_id: int, year: int, month: int):
        for i in reversed(range(self.grid.count())):
            w = self.grid.itemAt(i).widget()
            if w:
                w.deleteLater()

        _, last = calendar.monthrange(year, month)
        start = f'{year:04d}-{month:02d}-01'
        end = f'{year:04d}-{month:02d}-{last:02d}'

        daily = self.repo.get_daily_totals(ledger_id, start, end)
        day_map = {d['transaction_date']: d['expense'] for d in daily}

        max_expense = max([d['expense'] for d in daily]) if daily else 1

        days = ['一', '二', '三', '四', '五', '六', '日']
        for i, d in enumerate(days):
            lbl = QLabel(d)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet('font-size: 11px; color: #95A5A6; font-weight: bold;')
            self.grid.addWidget(lbl, 0, i + 1)

        first_weekday = date(year, month, 1).weekday()
        row = 1
        for day in range(1, last + 1):
            d = date(year, month, day)
            date_str = d.strftime('%Y-%m-%d')
            col = d.weekday()

            expense = day_map.get(date_str, 0)
            intensity = min(expense / max_expense, 1) if max_expense > 0 else 0

            r = int(255 - intensity * 200)
            g = int(255 - intensity * 150)
            b = int(255 - intensity * 100)
            bg = f'background: rgb({r},{g},{b}); border-radius: 4px;'

            lbl = QLabel(str(day))
            lbl.setFixedSize(36, 36)
            lbl.setAlignment(Qt.AlignCenter)
            if expense > 0:
                lbl.setToolTip(f'{date_str}: ¥{expense:,.2f}')
                lbl.setStyleSheet(f'{bg} font-size: 12px; color: {"white" if intensity > 0.5 else "#2C3E50"};')
            else:
                lbl.setStyleSheet('background: #F5F6FA; border-radius: 4px; font-size: 12px; color: #BDC3C7;')

            self.grid.addWidget(lbl, row, col + 1)
            if col == 6:
                row += 1

        legend = QLabel('■ 少  ■■■■■ 多')
        legend.setStyleSheet('color: #95A5A6; font-size: 11px; padding: 8px;')
        self.grid.addWidget(legend, row + 1, 1, 1, 7, alignment=Qt.AlignRight)
