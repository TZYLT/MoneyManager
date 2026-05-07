from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QLineEdit, QComboBox, QDateEdit,
    QFrame, QAbstractItemView, QMessageBox, QMenu
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QColor

from ..dialogs.transaction_dialog import TransactionDialog
from app.models import Transaction
from app.models.transaction import TRANSACTION_TYPE_LABELS


class TransactionPage(QWidget):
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

        title = QLabel('记账')
        title.setStyleSheet('font-size: 22px; font-weight: bold; color: #2C3E50;')
        layout.addWidget(title)

        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText('搜索描述...')
        self.search_input.setFixedWidth(160)
        self.search_input.returnPressed.connect(self._apply_filter)
        filter_bar.addWidget(self.search_input)

        filter_bar.addWidget(QLabel('从:'))
        self.date_start = QDateEdit()
        self.date_start.setCalendarPopup(True)
        self.date_start.setDate(QDate.currentDate().addMonths(-1))
        self.date_start.setDisplayFormat('yyyy-MM-dd')
        self.date_start.dateChanged.connect(self._apply_filter)
        filter_bar.addWidget(self.date_start)

        filter_bar.addWidget(QLabel('至:'))
        self.date_end = QDateEdit()
        self.date_end.setCalendarPopup(True)
        self.date_end.setDate(QDate.currentDate())
        self.date_end.setDisplayFormat('yyyy-MM-dd')
        self.date_end.dateChanged.connect(self._apply_filter)
        filter_bar.addWidget(self.date_end)

        self.type_filter = QComboBox()
        self.type_filter.addItem('全部类型', None)
        for key, label in TRANSACTION_TYPE_LABELS.items():
            self.type_filter.addItem(label, key)
        self.type_filter.currentIndexChanged.connect(self._apply_filter)
        filter_bar.addWidget(self.type_filter)

        self.account_filter = QComboBox()
        self.account_filter.addItem('全部账户', None)
        self.account_filter.currentIndexChanged.connect(self._apply_filter)
        filter_bar.addWidget(self.account_filter)

        filter_bar.addStretch(1)

        self.add_btn = QPushButton('+ 新增交易')
        self.add_btn.setFixedHeight(36)
        self.add_btn.setStyleSheet("""
            QPushButton {
                background: #4A90D9; color: white; border-radius: 6px;
                padding: 8px 20px; font-size: 14px; font-weight: bold;
            }
            QPushButton:hover { background: #357ABD; }
        """)
        self.add_btn.clicked.connect(self._add_transaction)
        filter_bar.addWidget(self.add_btn)

        layout.addLayout(filter_bar)

        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(['日期', '类型', '账户', '分类', '金额', '描述', 'ID'])
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setColumnHidden(6, True)
        self.table.setStyleSheet("""
            QTableWidget {
                background: white; border-radius: 8px; border: 1px solid #E8ECF1;
                gridline-color: #F0F2F5;
            }
            QHeaderView::section {
                background: #E8ECF1; color: #2C3E50; font-weight: bold;
                padding: 8px; border: none; border-bottom: 2px solid #D5D8DC;
            }
            QTableWidget::item { padding: 6px 8px; }
        """)
        self.table.doubleClicked.connect(self._edit_transaction)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._context_menu)
        layout.addWidget(self.table, 1)

        bottom = QHBoxLayout()
        self.page_info = QLabel('共 0 条记录')
        self.page_info.setStyleSheet('color: #95A5A6;')
        bottom.addWidget(self.page_info)
        bottom.addStretch(1)
        self.refresh_btn = QPushButton('刷新')
        self.refresh_btn.setFixedHeight(28)
        self.refresh_btn.setStyleSheet('background: #F0F4F8; color: #2C3E50; padding: 4px 16px;')
        self.refresh_btn.clicked.connect(self.refresh)
        bottom.addWidget(self.refresh_btn)
        layout.addLayout(bottom)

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

    def _apply_filter(self, *args):
        self.refresh()

    def _add_transaction(self):
        dialog = TransactionDialog(self, services=self.services, ledger_id=self.ledger_id)
        if dialog.exec_() == TransactionDialog.Accepted:
            txn = Transaction(
                ledger_id=self.ledger_id,
                account_id=dialog.account_id,
                to_account_id=dialog.to_account_id,
                category_id=dialog.category_id,
                type=dialog.transaction_type,
                amount=dialog.amount,
                transaction_date=dialog.transaction_date,
                description=dialog.description
            )
            self.repo.create_transaction(txn)
            self.refresh()

    def _edit_transaction(self):
        row = self.table.currentRow()
        if row < 0:
            return
        txn_id = self.table.item(row, 6).text()
        txn = self.repo.get_transaction(int(txn_id))
        if not txn:
            return
        dialog = TransactionDialog(self, txn, self.services, self.ledger_id)
        if dialog.exec_() == TransactionDialog.Accepted:
            txn.account_id = dialog.account_id
            txn.to_account_id = dialog.to_account_id
            txn.category_id = dialog.category_id
            txn.type = dialog.transaction_type
            txn.amount = dialog.amount
            txn.transaction_date = dialog.transaction_date
            txn.description = dialog.description
            self.repo.update_transaction(txn)
            self.refresh()

    def _context_menu(self, pos):
        item = self.table.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        edit_action = menu.addAction('编辑')
        del_action = menu.addAction('删除')
        action = menu.exec_(self.table.viewport().mapToGlobal(pos))
        if action == edit_action:
            self._edit_transaction()
        elif action == del_action:
            self._delete_transaction()

    def _delete_transaction(self):
        row = self.table.currentRow()
        if row < 0:
            return
        txn_id = int(self.table.item(row, 6).text())
        txn = self.repo.get_transaction(txn_id)
        if not txn:
            return
        reply = QMessageBox.question(
            self, '确认删除',
            f'确定要删除这笔交易吗？\n{txn.transaction_date} {txn.type_label} ¥{txn.amount:,.2f} {txn.description}',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.repo.delete_transaction(txn_id)
            self.refresh()

    def refresh(self):
        self._load_account_filter()

        start = self.date_start.date().toString('yyyy-MM-dd')
        end = self.date_end.date().toString('yyyy-MM-dd')
        txn_type = self.type_filter.currentData()
        account_id = self.account_filter.currentData()
        search = self.search_input.text().strip() or None

        txns = self.repo.get_transactions(
            self.ledger_id, start_date=start, end_date=end,
            account_id=account_id, txn_type=txn_type, search=search
        )
        count = self.repo.get_transaction_count(
            self.ledger_id, start_date=start, end_date=end,
            account_id=account_id, txn_type=txn_type, search=search
        )

        self.table.setRowCount(len(txns))
        for i, t in enumerate(txns):
            self.table.setItem(i, 0, QTableWidgetItem(t.transaction_date))
            self.table.setItem(i, 1, QTableWidgetItem(t.type_label))

            account_display = t.account_name
            if t.type == 'transfer' and t.to_account_name:
                account_display = f'{t.account_name} → {t.to_account_name}'
            self.table.setItem(i, 2, QTableWidgetItem(account_display))

            self.table.setItem(i, 3, QTableWidgetItem(t.category_name or '—'))

            amount_item = QTableWidgetItem(f'¥{t.amount:,.2f}')
            color = '#E74C3C' if t.type == 'expense' else '#27AE60' if t.type == 'income' else '#4A90D9'
            amount_item.setForeground(QColor(color))
            self.table.setItem(i, 4, amount_item)

            self.table.setItem(i, 5, QTableWidgetItem(t.description))
            self.table.setItem(i, 6, QTableWidgetItem(str(t.id)))

        self.page_info.setText(f'共 {count} 条记录')
