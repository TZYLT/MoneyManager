from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QComboBox, QDateEdit, QTabWidget
)
from PyQt5.QtCore import QDate

from ..charts.stacked_area_chart import StackedAreaChart
from ..charts.profit_loss_chart import ProfitLossChart
from ..charts.trend_chart import TrendChart
from ..charts.pie_chart import PieChart
from ..charts.heatmap_chart import HeatmapChart


class ChartPage(QWidget):
    def __init__(self, services=None, parent=None):
        super().__init__(parent)
        self.services = services or {}
        self.repo = self.services.get('repo')
        self.ledger_id = self.services.get('ledger_id', 1)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel('图表分析')
        title.setStyleSheet('font-size: 22px; font-weight: bold; color: #2C3E50;')
        layout.addWidget(title)

        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(10)

        filter_bar.addWidget(QLabel('从:'))
        self.date_start = QDateEdit()
        self.date_start.setCalendarPopup(True)
        self.date_start.setDate(QDate.currentDate().addMonths(-6))
        self.date_start.setDisplayFormat('yyyy-MM-dd')
        filter_bar.addWidget(self.date_start)

        filter_bar.addWidget(QLabel('至:'))
        self.date_end = QDateEdit()
        self.date_end.setCalendarPopup(True)
        self.date_end.setDate(QDate.currentDate())
        self.date_end.setDisplayFormat('yyyy-MM-dd')
        filter_bar.addWidget(self.date_end)

        self.account_filter = QComboBox()
        self.account_filter.addItem('全部账户', None)
        filter_bar.addWidget(self.account_filter)

        self.refresh_btn = QPushButton('刷新')
        self.refresh_btn.setFixedHeight(32)
        self.refresh_btn.setStyleSheet("""
            QPushButton {
                background: #4A90D9; color: white; border-radius: 4px;
                padding: 6px 16px;
            }
            QPushButton:hover { background: #357ABD; }
        """)
        self.refresh_btn.clicked.connect(self.refresh)
        filter_bar.addWidget(self.refresh_btn)

        filter_bar.addStretch(1)
        layout.addLayout(filter_bar)

        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("""
            QTabWidget::pane {
                background: white; border-radius: 8px; border: 1px solid #E8ECF1;
            }
            QTabBar::tab {
                padding: 8px 20px; font-size: 13px;
            }
            QTabBar::tab:selected {
                font-weight: bold; border-bottom: 2px solid #4A90D9;
            }
        """)

        self.stacked_chart = StackedAreaChart(self.repo)
        self.tab_widget.addTab(self.stacked_chart, '堆积面积图')

        self.pl_chart = ProfitLossChart(self.repo)
        self.tab_widget.addTab(self.pl_chart, '盈亏柱状图')

        self.trend_chart = TrendChart(self.repo)
        self.tab_widget.addTab(self.trend_chart, '趋势折线图')

        self.pie_chart = PieChart(self.repo)
        self.tab_widget.addTab(self.pie_chart, '分类饼图')

        self.heatmap_chart = HeatmapChart(self.repo)
        self.tab_widget.addTab(self.heatmap_chart, '月度热力图')

        layout.addWidget(self.tab_widget, 1)

        self.tab_widget.currentChanged.connect(self._on_tab_change)

    def _load_account_filter(self):
        self.account_filter.clear()
        self.account_filter.addItem('全部账户', None)
        accounts = self.repo.get_accounts_by_ledger(self.ledger_id)
        for a in accounts:
            self.account_filter.addItem(a.name, a.id)

    def _on_tab_change(self, idx):
        if idx in (0, 1, 2, 3):
            self.refresh()

    def refresh(self):
        start = self.date_start.date().toString('yyyy-MM-dd')
        end = self.date_end.date().toString('yyyy-MM-dd')
        account_id = self.account_filter.currentData()
        idx = self.tab_widget.currentIndex()

        self._load_account_filter()

        if idx == 0:
            self.stacked_chart.render(self.ledger_id, start, end)
        elif idx == 1:
            self.pl_chart.render(self.ledger_id, start, end)
        elif idx == 2:
            self.trend_chart.render(self.ledger_id, start, end, account_id)
        elif idx == 3:
            self.pie_chart.render(self.ledger_id, start, end)
        elif idx == 4:
            from datetime import date
            today = date.today()
            self.heatmap_chart.render(self.ledger_id, today.year, today.month)
