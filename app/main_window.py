import os
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QStackedWidget, QLabel, QStatusBar,
    QFrame, QApplication
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

from .database import DatabaseConnection, Schema, Repository
from .services import TransactionService, RecurringService, BudgetService, StatsService
from .ui.pages import (
    DashboardPage, TransactionPage, RecurringPage,
    BudgetPage, ChartPage, SettingsPage
)
from .ui.dialogs.transaction_dialog import TransactionDialog
from .models import Ledger, Transaction
from .api_server import ApiServer


NAV_ITEMS = [
    ('📊', '仪表盘'),
    ('📝', '记账'),
    ('🔄', '周期'),
    ('🎯', '预算'),
    ('📈', '图表'),
    ('⚙️', '设置'),
]


class NavButton(QPushButton):
    def __init__(self, icon: str, text: str, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setText(f'{icon}  {text}')
        self.setFixedHeight(48)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("""
            NavButton {
                background: transparent;
                border: none;
                border-radius: 8px;
                padding: 0 16px;
                text-align: left;
                font-size: 14px;
                color: #7F8C8D;
            }
            NavButton:hover {
                background: #F0F4F8;
                color: #2C3E50;
            }
            NavButton:checked {
                background: #4A90D9;
                color: white;
                font-weight: bold;
            }
        """)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('MoneyManager')
        self.setMinimumSize(1000, 700)
        self.resize(1280, 900)

        self._init_database()
        self._init_services()
        self._setup_ui()
        self._load_stylesheet()
        self._setup_timers()
        self._start_api_server()

    def _init_database(self):
        db_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'data', 'money_manager.db'
        )
        self.db = DatabaseConnection()
        self.db.connect(db_path)
        Schema.initialize(self.db.conn)
        self.repo = Repository(self.db.conn)
        self._ensure_default_ledger()

    def _ensure_default_ledger(self):
        ledgers = self.repo.get_all_ledgers()
        if not ledgers:
            self.current_ledger = self.repo.create_ledger('我的账本')
            Schema.seed_defaults(self.db.conn, self.current_ledger.id)
        else:
            self.current_ledger = ledgers[0]

    def _init_services(self):
        self.transaction_service = TransactionService(self.repo)
        self.recurring_service = RecurringService(self.repo)
        self.budget_service = BudgetService(self.repo)
        self.stats_service = StatsService(self.repo)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self._setup_sidebar(main_layout)
        self._setup_content(main_layout)
        self._setup_status_bar()

    def _setup_sidebar(self, main_layout):
        sidebar = QFrame()
        sidebar.setFixedWidth(200)
        sidebar.setStyleSheet("""
            QFrame {
                background: white;
                border-right: 1px solid #E8ECF1;
            }
        """)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(12, 20, 12, 12)
        sidebar_layout.setSpacing(4)

        app_title = QLabel('MoneyManager')
        app_title.setStyleSheet('font-size: 18px; font-weight: bold; color: #2C3E50; padding: 8px 12px 20px 12px;')
        sidebar_layout.addWidget(app_title)

        self.nav_buttons = []
        self.btn_group = []
        for icon, text in NAV_ITEMS:
            btn = NavButton(icon, text)
            btn.clicked.connect(lambda checked, idx=len(self.nav_buttons): self._switch_page(idx))
            self.nav_buttons.append(btn)
            sidebar_layout.addWidget(btn)

        sidebar_layout.addStretch(1)

        quick_btn = QPushButton('快速记账')
        quick_btn.setFixedHeight(65)
        quick_btn.setCursor(Qt.PointingHandCursor)
        quick_btn.setStyleSheet("""
            QPushButton {
                background: #4A90D9; color: white; border-radius: 8px;
                font-size: 14px; font-weight: bold; margin: 8px 12px;
            }
            QPushButton:hover { background: #357ABD; }
        """)
        quick_btn.clicked.connect(self._quick_transaction)
        sidebar_layout.addWidget(quick_btn)

        main_layout.addWidget(sidebar)

    def _setup_content(self, main_layout):
        self.content_stack = QStackedWidget()
        self.content_stack.setStyleSheet('background: #F5F6FA;')

        services = {
            'transaction': self.transaction_service,
            'recurring': self.recurring_service,
            'budget': self.budget_service,
            'stats': self.stats_service,
            'repo': self.repo,
            'ledger_id': self.current_ledger.id,
        }

        self.dashboard_page = DashboardPage(services)
        self.transaction_page = TransactionPage(services)
        self.recurring_page = RecurringPage(services)
        self.budget_page = BudgetPage(services)
        self.chart_page = ChartPage(services)
        self.settings_page = SettingsPage(services)

        self.content_stack.addWidget(self.dashboard_page)
        self.content_stack.addWidget(self.transaction_page)
        self.content_stack.addWidget(self.recurring_page)
        self.content_stack.addWidget(self.budget_page)
        self.content_stack.addWidget(self.chart_page)
        self.content_stack.addWidget(self.settings_page)

        main_layout.addWidget(self.content_stack, 1)

        self.nav_buttons[0].setChecked(True)
        self.dashboard_page.refresh()

    def _setup_status_bar(self):
        total = 0.0
        try:
            total = self.stats_service.total_assets(self.current_ledger.id)
        except Exception:
            pass
        self.status_label = QLabel(f'当前账本: {self.current_ledger.name}  |  总资产: ¥{total:,.2f}')
        self.statusBar().addPermanentWidget(self.status_label)

    def _load_stylesheet(self):
        qss_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'app', 'resources', 'styles', 'main.qss'
        )
        if os.path.exists(qss_path):
            with open(qss_path, 'r', encoding='utf-8') as f:
                self.setStyleSheet(f.read())

    def _setup_timers(self):
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self._refresh_all)
        self.refresh_timer.start(60000)

        self.recurring_timer = QTimer(self)
        self.recurring_timer.timeout.connect(self._check_recurring)
        self.recurring_timer.start(3600000)

    def _quick_transaction(self):
        self._switch_page(1)
        dialog = TransactionDialog(self, services={
            'repo': self.repo,
            'ledger_id': self.current_ledger.id,
        }, ledger_id=self.current_ledger.id)
        if dialog.exec_() == TransactionDialog.Accepted:
            txn = Transaction(
                ledger_id=self.current_ledger.id,
                account_id=dialog.account_id,
                to_account_id=dialog.to_account_id,
                category_id=dialog.category_id,
                type=dialog.transaction_type,
                amount=dialog.amount,
                transaction_date=dialog.transaction_date,
                description=dialog.description
            )
            self.repo.create_transaction(txn)
            self._refresh_all()

    def _switch_page(self, index: int):
        for i, btn in enumerate(self.nav_buttons):
            btn.setChecked(i == index)
        self.content_stack.setCurrentIndex(index)
        self._refresh_current()

    def _refresh_current(self):
        idx = self.content_stack.currentIndex()
        pages = [
            self.dashboard_page, self.transaction_page,
            self.recurring_page, self.budget_page,
            self.chart_page, self.settings_page
        ]
        if 0 <= idx < len(pages):
            pages[idx].refresh()

    def _refresh_all(self):
        for page in [
            self.dashboard_page, self.transaction_page,
            self.recurring_page, self.budget_page,
            self.chart_page, self.settings_page
        ]:
            page.refresh()

    def _start_api_server(self):
        try:
            self.api_server = ApiServer(self.repo, self.current_ledger.id)
            self.api_server.start()
            self.statusBar().showMessage(f'API 服务已启动 (127.0.0.1:8712)', 5000)
        except Exception:
            pass

    def _check_recurring(self):
        try:
            results = self.recurring_service.check_due()
            if results:
                self.statusBar().showMessage(f'周期交易: 已自动生成 {len(results)} 笔记录', 5000)
                self._refresh_all()
        except Exception:
            pass
