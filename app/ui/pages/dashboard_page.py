from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QGridLayout, QFrame, QScrollArea, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView
)
from PyQt5.QtCore import Qt, QDate
from datetime import date


class StatCard(QFrame):
    def __init__(self, title: str, value: str, color: str = '#4A90D9', parent=None):
        super().__init__(parent)
        self.setObjectName('statCard')
        self.setFixedHeight(110)
        self.setStyleSheet(f"""
            StatCard {{
                background: white; border-radius: 8px;
                border-left: 4px solid {color}; padding: 16px;
            }}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet('color: #95A5A6; font-size: 13px;')
        layout.addWidget(self.title_label)

        self.value_label = QLabel(value)
        self.value_label.setStyleSheet(f'color: {color}; font-size: 24px; font-weight: bold;')
        layout.addWidget(self.value_label)


class AccountCard(QFrame):
    def __init__(self, name: str, balance: float, account_type: str, color: str = '#4A90D9', parent=None):
        super().__init__(parent)
        self.setObjectName('accountCard')
        self.setFixedHeight(80)
        self.setStyleSheet(f"""
            AccountCard {{
                background: white; border-radius: 8px;
                border-left: 3px solid {color}; padding: 12px;
            }}
        """)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 8)

        info_layout = QVBoxLayout()
        self.name_label = QLabel(name)
        self.name_label.setStyleSheet('font-size: 14px; font-weight: bold; color: #2C3E50;')
        self.type_label = QLabel(account_type)
        self.type_label.setStyleSheet('color: #95A5A6; font-size: 11px;')
        info_layout.addWidget(self.name_label)
        info_layout.addWidget(self.type_label)
        layout.addLayout(info_layout, 1)

        self.balance_label = QLabel(f'¥{balance:,.2f}')
        self.balance_label.setStyleSheet(f'color: {color}; font-size: 18px; font-weight: bold;')
        self.balance_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        layout.addWidget(self.balance_label)


class DashboardPage(QWidget):
    def __init__(self, services=None, parent=None):
        super().__init__(parent)
        self.services = services or {}
        self.repo = self.services.get('repo')
        self.stats = self.services.get('stats')
        self.ledger_id = self.services.get('ledger_id', 1)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        title = QLabel('仪表盘')
        title.setStyleSheet('font-size: 22px; font-weight: bold; color: #2C3E50;')
        layout.addWidget(title)

        stat_grid = QGridLayout()
        stat_grid.setSpacing(16)
        self.assets_card = StatCard('总资产', '¥0.00', '#4A90D9')
        self.income_card = StatCard('本月收入', '¥0.00', '#27AE60')
        self.expense_card = StatCard('本月支出', '¥0.00', '#E74C3C')
        self.net_card = StatCard('净盈亏', '¥0.00', '#F39C12')
        stat_grid.addWidget(self.assets_card, 0, 0)
        stat_grid.addWidget(self.income_card, 0, 1)
        stat_grid.addWidget(self.expense_card, 0, 2)
        stat_grid.addWidget(self.net_card, 0, 3)
        layout.addLayout(stat_grid)

        self.accounts_label = QLabel('账户余额')
        self.accounts_label.setStyleSheet('font-size: 16px; font-weight: bold; color: #2C3E50;')
        layout.addWidget(self.accounts_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet('QScrollArea { background: transparent; border: none; }')

        self.account_container = QWidget()
        self.account_grid = QGridLayout(self.account_container)
        self.account_grid.setSpacing(12)
        scroll.setWidget(self.account_container)
        layout.addWidget(scroll, stretch=0)
        layout.setStretchFactor(scroll, 0)

        self.recent_label = QLabel('最近交易')
        self.recent_label.setStyleSheet('font-size: 16px; font-weight: bold; color: #2C3E50;')
        layout.addWidget(self.recent_label)

        self.recent_table = QTableWidget()
        self.recent_table.setColumnCount(5)
        self.recent_table.setHorizontalHeaderLabels(['日期', '类型', '分类', '金额', '描述'])
        self.recent_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.recent_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.recent_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.recent_table.verticalHeader().setVisible(False)
        self.recent_table.setMaximumHeight(300)
        self.recent_table.setStyleSheet("""
            QTableWidget {
                background: white; border-radius: 8px; border: 1px solid #E8ECF1;
                gridline-color: #F0F2F5;
            }
            QHeaderView::section {
                background: #F5F6FA; color: #2C3E50; font-weight: bold;
                padding: 6px; border: none; border-bottom: 2px solid #E8ECF1;
            }
            QTableWidget::item { padding: 4px 8px; }
        """)
        layout.addWidget(self.recent_table, 1)

    def refresh(self):
        today = date.today()
        year, month = today.year, today.month

        total_assets = self.repo.get_total_assets(self.ledger_id)
        summary = self.repo.get_monthly_summary(self.ledger_id, year, month)
        monthly_income = summary['total_income']
        monthly_expense = summary['total_expense']
        net = monthly_income - monthly_expense

        self.assets_card.value_label.setText(f'¥{total_assets:,.2f}')
        self.income_card.value_label.setText(f'¥{monthly_income:,.2f}')
        self.expense_card.value_label.setText(f'¥{monthly_expense:,.2f}')

        net_color = '#27AE60' if net >= 0 else '#E74C3C'
        self.net_card.value_label.setStyleSheet(f'color: {net_color}; font-size: 24px; font-weight: bold;')
        self.net_card.value_label.setText(f'+¥{net:,.2f}' if net >= 0 else f'-¥{abs(net):,.2f}')

        self._refresh_account_cards()
        self._refresh_recent_transactions()

    def _refresh_account_cards(self):
        for i in reversed(range(self.account_grid.count())):
            widget = self.account_grid.itemAt(i).widget()
            if widget:
                widget.deleteLater()

        accounts = self.repo.get_accounts_by_ledger(self.ledger_id)
        type_colors = {
            'demand_deposit': '#4A90D9',
            'time_deposit': '#9B59B6',
            'ewallet': '#27AE60',
            'cash': '#F39C12',
        }
        type_labels = {
            'demand_deposit': '银行卡',
            'time_deposit': '定期',
            'ewallet': '电子钱包',
            'cash': '现金',
        }
        for i, a in enumerate(accounts):
            color = type_colors.get(a.type, '#4A90D9')
            card = AccountCard(a.name, a.current_balance, type_labels.get(a.type, a.type), color)
            row, col = divmod(i, 4)
            self.account_grid.addWidget(card, row, col)

    def _refresh_recent_transactions(self):
        txns = self.repo.get_transactions(self.ledger_id, limit=10)
        self.recent_table.setRowCount(len(txns))
        for i, t in enumerate(txns):
            self.recent_table.setItem(i, 0, QTableWidgetItem(t.transaction_date))
            self.recent_table.setItem(i, 1, QTableWidgetItem(t.type_label))
            self.recent_table.setItem(i, 2, QTableWidgetItem(t.category_name or '—'))

            amount_item = QTableWidgetItem(f'¥{t.amount:,.2f}')
            amount_item.setForeground(
                Qt.red if t.type == 'expense' else
                Qt.darkGreen if t.type == 'income' else
                Qt.darkBlue
            )
            self.recent_table.setItem(i, 3, amount_item)
            self.recent_table.setItem(i, 4, QTableWidgetItem(t.description))
