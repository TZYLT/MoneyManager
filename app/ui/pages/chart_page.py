from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QComboBox, QDateEdit, QTabWidget
)
from PyQt5.QtCore import QDate
from datetime import date, timedelta
import calendar

from ..charts.stacked_area_chart import StackedAreaChart
from ..charts.profit_loss_chart import ProfitLossChart
from ..charts.trend_chart import TrendChart
from ..charts.pie_chart import PieChart
from ..charts.heatmap_chart import HeatmapChart


PERIOD_LABELS = {'monthly': '按月', 'weekly': '按周', 'daily': '按日'}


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
        filter_bar.setSpacing(8)

        filter_bar.addWidget(QLabel('从:'))
        self.date_start = QDateEdit()
        self.date_start.setCalendarPopup(True)
        self.date_start.setDate(QDate.currentDate().addMonths(-6))
        self.date_start.setDisplayFormat('yyyy-MM-dd')
        self.date_start.dateChanged.connect(self.refresh)
        filter_bar.addWidget(self.date_start)

        filter_bar.addWidget(QLabel('至:'))
        self.date_end = QDateEdit()
        self.date_end.setCalendarPopup(True)
        self.date_end.setDate(QDate.currentDate())
        self.date_end.setDisplayFormat('yyyy-MM-dd')
        self.date_end.dateChanged.connect(self.refresh)
        filter_bar.addWidget(self.date_end)

        self.btn_today = QPushButton('今日')
        self.btn_today.setFixedHeight(28)
        self.btn_today.setStyleSheet("background: #F0F4F8; color: #2C3E50; padding: 2px 10px; font-size: 12px;")
        self.btn_today.clicked.connect(lambda: self._align_range('daily'))
        filter_bar.addWidget(self.btn_today)

        self.btn_week = QPushButton('本周')
        self.btn_week.setFixedHeight(28)
        self.btn_week.setStyleSheet("background: #F0F4F8; color: #2C3E50; padding: 2px 10px; font-size: 12px;")
        self.btn_week.clicked.connect(lambda: self._align_range('weekly'))
        filter_bar.addWidget(self.btn_week)

        self.btn_month = QPushButton('本月')
        self.btn_month.setFixedHeight(28)
        self.btn_month.setStyleSheet("background: #F0F4F8; color: #2C3E50; padding: 2px 10px; font-size: 12px;")
        self.btn_month.clicked.connect(lambda: self._align_range('monthly'))
        filter_bar.addWidget(self.btn_month)

        filter_bar.addWidget(QLabel('周期:'))
        self.period_combo = QComboBox()
        for key, label in PERIOD_LABELS.items():
            self.period_combo.addItem(label, key)
        self.period_combo.currentIndexChanged.connect(self.refresh)
        filter_bar.addWidget(self.period_combo)

        self.account_filter = QComboBox()
        self.account_filter.addItem('全部账户', None)
        self.account_filter.currentIndexChanged.connect(self.refresh)
        filter_bar.addWidget(self.account_filter)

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

    def _align_range(self, mode):
        today = QDate.currentDate()
        if mode == 'daily':
            self.date_start.setDate(today)
            self.date_end.setDate(today)
        elif mode == 'weekly':
            day_of_week = today.dayOfWeek()
            monday = today.addDays(-(day_of_week - 1))
            sunday = monday.addDays(6)
            self.date_start.setDate(monday)
            self.date_end.setDate(sunday)
        elif mode == 'monthly':
            first = QDate(today.year(), today.month(), 1)
            last_day = calendar.monthrange(today.year(), today.month())[1]
            last = QDate(today.year(), today.month(), last_day)
            self.date_start.setDate(first)
            self.date_end.setDate(last)

    def _load_account_filter(self):
        current = self.account_filter.currentData()
        self.account_filter.blockSignals(True)
        self.account_filter.clear()
        self.account_filter.addItem('全部账户', None)
        accounts = self.repo.get_accounts_by_ledger(self.ledger_id)
        for a in accounts:
            self.account_filter.addItem(a.name, a.id)
        for i in range(self.account_filter.count()):
            if self.account_filter.itemData(i) == current:
                self.account_filter.setCurrentIndex(i)
                break
        self.account_filter.blockSignals(False)

    def _on_tab_change(self, idx):
        self.refresh()

    def _get_predicted_data(self, start_date, end_date):
        recurrings = self.repo.get_recurring_by_ledger(self.ledger_id)
        today = date.today()
        predicted = []
        for r in recurrings:
            if not r.is_active:
                continue
            from app.models.recurring import calculate_next_date
            from datetime import datetime
            d = datetime.strptime(r.next_date, '%Y-%m-%d')
            while d.strftime('%Y-%m-%d') <= end_date:
                ds = d.strftime('%Y-%m-%d')
                if ds >= start_date and ds > today.strftime('%Y-%m-%d'):
                    predicted.append({
                        'date': ds,
                        'type': r.type,
                        'amount': r.amount,
                        'category_id': r.category_id,
                        'description': r.description,
                    })
                if ds >= end_date:
                    break
                d = calculate_next_date(r.frequency, r.interval_value, d)
        return predicted

    def refresh(self):
        start = self.date_start.date().toString('yyyy-MM-dd')
        end = self.date_end.date().toString('yyyy-MM-dd')
        account_id = self.account_filter.currentData()
        period = self.period_combo.currentData()
        idx = self.tab_widget.currentIndex()

        self._load_account_filter()

        predicted = self._get_predicted_data(start, end)

        if idx == 0:
            self.stacked_chart.render(self.ledger_id, start, end, period, predicted)
        elif idx == 1:
            self.pl_chart.render(self.ledger_id, start, end, period, predicted)
        elif idx == 2:
            self.trend_chart.render(self.ledger_id, start, end, account_id, period, predicted)
        elif idx == 3:
            self.pie_chart.render(self.ledger_id, start, end, period, predicted)
        elif idx == 4:
            from datetime import datetime as dt
            s = dt.strptime(start, '%Y-%m-%d')
            self.heatmap_chart.render(self.ledger_id, s.year, s.month)
