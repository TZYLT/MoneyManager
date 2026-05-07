from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QMessageBox, QMenu
)
from PyQt5.QtCore import Qt
from datetime import date

from ..dialogs.recurring_dialog import RecurringDialog
from app.models import RecurringTransaction


class RecurringPage(QWidget):
    def __init__(self, services=None, parent=None):
        super().__init__(parent)
        self.services = services or {}
        self.repo = self.services.get('repo')
        self.recurring_svc = self.services.get('recurring')
        self.ledger_id = self.services.get('ledger_id', 1)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        header = QHBoxLayout()
        title = QLabel('周期交易')
        title.setStyleSheet('font-size: 22px; font-weight: bold; color: #2C3E50;')
        header.addWidget(title)
        header.addStretch(1)

        self.add_btn = QPushButton('+ 新增周期')
        self.add_btn.setFixedHeight(36)
        self.add_btn.setStyleSheet("""
            QPushButton {
                background: #4A90D9; color: white; border-radius: 6px;
                padding: 8px 20px; font-size: 14px; font-weight: bold;
            }
            QPushButton:hover { background: #357ABD; }
        """)
        self.add_btn.clicked.connect(self._add_recurring)
        header.addWidget(self.add_btn)

        self.check_btn = QPushButton('检查到期')
        self.check_btn.setFixedHeight(36)
        self.check_btn.setStyleSheet("""
            QPushButton {
                background: #27AE60; color: white; border-radius: 6px;
                padding: 8px 20px; font-size: 14px;
            }
            QPushButton:hover { background: #219A52; }
        """)
        self.check_btn.clicked.connect(self._check_due)
        header.addWidget(self.check_btn)

        layout.addLayout(header)

        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels(['描述', '类型', '金额', '频率', '下次日期', '账户', '状态', 'ID'])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setColumnHidden(7, True)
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
        self.table.doubleClicked.connect(self._edit_recurring)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._context_menu)
        layout.addWidget(self.table, 1)

        self.info_label = QLabel('共 0 条周期交易')
        self.info_label.setStyleSheet('color: #95A5A6;')
        layout.addWidget(self.info_label, alignment=Qt.AlignRight)

    def _add_recurring(self):
        dialog = RecurringDialog(self, services=self.services, ledger_id=self.ledger_id)
        if dialog.exec_() == RecurringDialog.Accepted:
            r = RecurringTransaction(
                ledger_id=self.ledger_id,
                account_id=dialog.account_id,
                category_id=dialog.category_id,
                type=dialog.transaction_type,
                amount=dialog.amount,
                frequency=dialog.frequency,
                interval_value=dialog.interval_value,
                start_date=dialog.start_date_str,
                end_date=dialog.end_date_str,
                next_date=dialog.start_date_str,
                description=dialog.description
            )
            self.repo.create_recurring(r)
            self.refresh()

    def _edit_recurring(self):
        row = self.table.currentRow()
        if row < 0:
            return
        rid = int(self.table.item(row, 7).text())
        r = self.repo.get_recurring(rid)
        if not r:
            return
        dialog = RecurringDialog(self, r, self.services, self.ledger_id)
        if dialog.exec_() == RecurringDialog.Accepted:
            r.description = dialog.description
            r.account_id = dialog.account_id
            r.category_id = dialog.category_id
            r.type = dialog.transaction_type
            r.amount = dialog.amount
            r.frequency = dialog.frequency
            r.interval_value = dialog.interval_value
            r.start_date = dialog.start_date_str
            r.next_date = dialog.start_date_str
            r.end_date = dialog.end_date_str
            self.repo.update_recurring(r)
            self.refresh()

    def _context_menu(self, pos):
        item = self.table.itemAt(pos)
        if not item:
            return
        row = self.table.currentRow()
        if row < 0:
            return
        rid = int(self.table.item(row, 7).text())
        r = self.repo.get_recurring(rid)

        menu = QMenu(self)
        if r and r.is_active:
            pause_action = menu.addAction('暂停')
        else:
            pause_action = menu.addAction('启用')

        edit_action = menu.addAction('编辑')
        del_action = menu.addAction('删除')
        exec_action = menu.addAction('立即执行')

        action = menu.exec_(self.table.viewport().mapToGlobal(pos))
        if action == del_action:
            self._delete_recurring(rid)
        elif action == edit_action:
            self._edit_recurring()
        elif action == pause_action and r:
            r.is_active = not r.is_active
            self.repo.update_recurring(r)
            self.refresh()
        elif action == exec_action and r:
            self._execute_now(rid)

    def _delete_recurring(self, rid):
        r = self.repo.get_recurring(rid)
        if not r:
            return
        reply = QMessageBox.question(
            self, '确认删除',
            f'确定要删除周期交易"{r.description}"吗？',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.repo.delete_recurring(rid)
            self.refresh()

    def _execute_now(self, rid):
        self.recurring_svc.check_due()
        self.refresh()

    def _check_due(self):
        try:
            results = self.recurring_svc.check_due()
            if results:
                msg = f'已自动生成 {len(results)} 笔交易记录'
                for r in results:
                    msg += f'\n- {r["recurring"].description}: ¥{r["recurring"].amount:,.2f}'
                QMessageBox.information(self, '周期交易执行', msg)
            else:
                QMessageBox.information(self, '周期交易', '没有到期的周期交易')
            self.refresh()
        except Exception as e:
            QMessageBox.critical(self, '执行失败', str(e))

    def refresh(self):
        recurrings = self.repo.get_recurring_by_ledger(self.ledger_id)
        self.table.setRowCount(len(recurrings))
        for i, r in enumerate(recurrings):
            self.table.setItem(i, 0, QTableWidgetItem(r.description))
            self.table.setItem(i, 1, QTableWidgetItem(r.type_label))
            self.table.setItem(i, 2, QTableWidgetItem(f'¥{r.amount:,.2f}'))
            self.table.setItem(i, 3, QTableWidgetItem(r.frequency_label))
            self.table.setItem(i, 4, QTableWidgetItem(r.next_date or '—'))
            self.table.setItem(i, 5, QTableWidgetItem(r.account_name or ''))

            status_text = '启用' if r.is_active else '暂停'
            status_item = QTableWidgetItem(status_text)
            status_item.setForeground(Qt.darkGreen if r.is_active else Qt.gray)
            self.table.setItem(i, 6, status_item)

            self.table.setItem(i, 7, QTableWidgetItem(str(r.id)))

        self.info_label.setText(f'共 {len(recurrings)} 条周期交易')
