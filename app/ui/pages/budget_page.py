from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QProgressBar,
    QMessageBox, QFrame, QGridLayout, QMenu
)
from PyQt5.QtCore import Qt
from datetime import date

from ..dialogs.budget_dialog import BudgetDialog
from app.models import Budget
from app.services.budget_service import BudgetService


class BudgetCard(QFrame):
    def __init__(self, info: dict, parent=None):
        super().__init__(parent)
        self.info = info
        self.setFixedSize(300, 140)
        self.setStyleSheet("""
            BudgetCard {
                background: white; border-radius: 8px;
                border: 1px solid #E8ECF1; padding: 16px;
            }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        header = QHBoxLayout()
        period_label = QLabel(info['budget'].period_label)
        period_label.setStyleSheet('color: #95A5A6; font-size: 12px; background: white;')
        header.addWidget(period_label)
        header.addStretch(1)

        cat_name = info['budget'].category_id or '总预算'
        cat_label = QLabel(cat_name)
        cat_label.setStyleSheet('font-size: 14px; font-weight: bold; color: #2C3E50; background: white;')
        header.addWidget(cat_label)
        layout.addLayout(header)

        effective = info['effective_amount']
        carry_label = ''
        if info['carry_over'] > 0:
            carry_label = f' (含上期结余¥{info["carry_over"]:,.2f})'
        elif info['carry_over'] < 0:
            carry_label = f' (扣除上期超支¥{abs(info["carry_over"]):,.2f})'
        amount_text = f'预算: ¥{effective:,.2f}{carry_label}'
        amount_label = QLabel(amount_text)
        amount_label.setStyleSheet('color: #000000; font-size: 14px; background: white;  font-weight: bold;')
        layout.addWidget(amount_label)

        progress = info['progress']
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(int(progress))
        bar.setFormat(f'{progress:.0f}%')
        if info['is_over']:
            bar.setStyleSheet("""
                QProgressBar::chunk { background: #E74C3C; border-radius: 4px; }
                QProgressBar { color: #E74C3C; font-weight: bold;  background: white;}
            """)
        elif info['is_warning']:
            bar.setStyleSheet("""
                QProgressBar::chunk { background: #F39C12; border-radius: 4px; }
                QProgressBar { color: #F39C12; font-weight: bold;  background: white;}
            """)
        else:
            bar.setStyleSheet("""
                QProgressBar::chunk { background: #27AE60; border-radius: 4px; }
                QProgressBar { color: #27AE60;  background: white;}
            """)
        layout.addWidget(bar)

        remaining = info['remaining']
        remaining_text = f'剩余: ¥{remaining:,.2f}' if remaining >= 0 else f'超支: ¥{abs(remaining):,.2f}'
        remaining_label = QLabel(remaining_text)
        remaining_label.setStyleSheet(
            'color: #E74C3C; font-weight: bold; background: white;' if remaining < 0 else 'color: #27AE60; font-weight: bold; background: white;'
        )
        layout.addWidget(remaining_label)


class BudgetPage(QWidget):
    def __init__(self, services=None, parent=None):
        super().__init__(parent)
        self.services = services or {}
        self.repo = self.services.get('repo')
        self.budget_svc = self.services.get('budget')
        self.ledger_id = self.services.get('ledger_id', 1)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        header = QHBoxLayout()
        title = QLabel('预算配额')
        title.setStyleSheet('font-size: 22px; font-weight: bold; color: #2C3E50; background: white;')
        header.addWidget(title)
        header.addStretch(1)

        self.add_btn = QPushButton('+ 新增预算')
        self.add_btn.setFixedHeight(36)
        self.add_btn.setStyleSheet("""
            QPushButton {
                background: #4A90D9; color: white; border-radius: 6px;
                padding: 8px 20px; font-size: 14px; font-weight: bold;
            }
            QPushButton:hover { background: #357ABD; }
        """)
        self.add_btn.clicked.connect(self._add_budget)
        header.addWidget(self.add_btn)

        self.refresh_btn = QPushButton('刷新追踪')
        self.refresh_btn.setFixedHeight(36)
        self.refresh_btn.setStyleSheet("""
            QPushButton {
                background: #27AE60; color: white; border-radius: 6px;
                padding: 8px 20px; font-size: 14px;
            }
            QPushButton:hover { background: #219A52; }
        """)
        self.refresh_btn.clicked.connect(self._refresh_tracking)
        header.addWidget(self.refresh_btn)

        layout.addLayout(header)

        self.card_grid = QGridLayout()
        self.card_grid.setSpacing(16)
        layout.addLayout(self.card_grid)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(['周期', '分类', '预算金额', '已用', '剩余', '进度'])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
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
        self.table.doubleClicked.connect(self._edit_budget)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._context_menu)
        layout.addWidget(self.table, 1)

    def _add_budget(self):
        dialog = BudgetDialog(self, services=self.services, ledger_id=self.ledger_id)
        if dialog.exec_() == BudgetDialog.Accepted:
            b = Budget(
                ledger_id=self.ledger_id,
                category_id=dialog.category_id,
                period=dialog.period,
                amount=dialog.amount,
                start_date=dialog.start_date_str,
                end_date=dialog.end_date_str,
                note=dialog.note
            )
            self.repo.create_budget(b)
            self.refresh()

    def _edit_budget(self):
        row = self.table.currentRow()
        if row < 0:
            return
        budget_id = self.table.item(row, 0).data(Qt.UserRole)
        b = self.repo.get_budget(budget_id)
        if not b:
            return
        dialog = BudgetDialog(self, b, self.services, self.ledger_id)
        if dialog.exec_() == BudgetDialog.Accepted:
            b.category_id = dialog.category_id
            b.period = dialog.period
            b.amount = dialog.amount
            b.start_date = dialog.start_date_str
            b.end_date = dialog.end_date_str
            b.note = dialog.note
            self.repo.update_budget(b)
            self.refresh()

    def _refresh_tracking(self):
        results = self.budget_svc.update_all_tracking(self.ledger_id)
        names = [r['budget'].period_label for r in results]
        QMessageBox.information(self, '追踪更新', f'已更新 {len(results)} 个预算进度')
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
            self._edit_budget()
        elif action == del_action:
            self._delete_budget()

    def _delete_budget(self):
        row = self.table.currentRow()
        if row < 0:
            return
        budget_id = self.table.item(row, 0).data(Qt.UserRole)
        b = self.repo.get_budget(budget_id)
        if not b:
            return
        reply = QMessageBox.question(
            self, '确认删除',
            f'确定要删除该预算吗？',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.repo.delete_budget(budget_id)
            self.refresh()

    def refresh(self):
        self.budget_svc.update_all_tracking(self.ledger_id)

        for i in reversed(range(self.card_grid.count())):
            w = self.card_grid.itemAt(i).widget()
            if w:
                w.deleteLater()

        budgets = self.repo.get_budgets_by_ledger(self.ledger_id)
        self.table.setRowCount(len(budgets))

        row_idx = 0
        col_idx = 0
        for i, b in enumerate(budgets):
            info = self.budget_svc.get_budget_with_progress(b)

            card = BudgetCard(info, self)
            self.card_grid.addWidget(card, row_idx, col_idx)
            col_idx += 1
            if col_idx >= 3:
                col_idx = 0
                row_idx += 1

            self.table.setItem(i, 0, QTableWidgetItem(b.period_label))
            self.table.item(i, 0).setData(Qt.UserRole, b.id)

            cat_name = f'#{b.category_id}' if b.category_id else '总预算'
            self.table.setItem(i, 1, QTableWidgetItem(cat_name))
            self.table.setItem(i, 2, QTableWidgetItem(f'¥{info["effective_amount"]:,.2f}'))
            self.table.setItem(i, 3, QTableWidgetItem(f'¥{info["actual"]:,.2f}'))
            self.table.setItem(i, 4, QTableWidgetItem(f'¥{info["remaining"]:,.2f}'))

            progress_item = QTableWidgetItem(f'{info["progress"]:.0f}%')
            progress_item.setForeground(
                Qt.red if info['is_over'] else
                Qt.darkYellow if info['is_warning'] else
                Qt.darkGreen
            )
            self.table.setItem(i, 5, progress_item)
