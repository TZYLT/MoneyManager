from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QListWidget, QListWidgetItem, QStackedWidget,
    QFrame, QGroupBox, QFormLayout, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QTreeWidget, QTreeWidgetItem,
    QMessageBox, QFileDialog
)
from PyQt5.QtCore import Qt

from ..dialogs.ledger_dialog import LedgerDialog
from ..dialogs.account_dialog import AccountDialog
from ..dialogs.category_dialog import CategoryDialog
from ..dialogs.tag_dialog import TagDialog
from app.models import Ledger, Account, Category


class SettingsPage(QWidget):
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

        title = QLabel('设置')
        title.setStyleSheet('font-size: 22px; font-weight: bold; color: #2C3E50;')
        layout.addWidget(title)

        content = QHBoxLayout()
        content.setSpacing(16)

        self.nav_list = QListWidget()
        self.nav_list.setFixedWidth(180)
        items = ['账本管理', '账户管理', '分类管理', '标签管理', '偏好设置', '数据管理']
        for item in items:
            self.nav_list.addItem(item)
        self.nav_list.setStyleSheet("""
            QListWidget {
                background: white; border-radius: 8px; border: 1px solid #E8ECF1; padding: 4px;
            }
            QListWidget::item { padding: 10px 16px; border-radius: 4px; }
            QListWidget::item:selected { background: #4A90D9; color: white; }
            QListWidget::item:hover:!selected { background: #F0F4F8; }
        """)
        content.addWidget(self.nav_list)

        self.stack = QStackedWidget()
        self.stack.setStyleSheet('background: white; border-radius: 8px; border: 1px solid #E8ECF1;')

        self.ledger_panel = self._build_ledger_panel()
        self.account_panel = self._build_account_panel()
        self.category_panel = self._build_category_panel()
        self.tag_panel = self._build_tag_panel()
        self.pref_panel = self._build_pref_panel()
        self.data_panel = self._build_data_panel()

        self.stack.addWidget(self.ledger_panel)
        self.stack.addWidget(self.account_panel)
        self.stack.addWidget(self.category_panel)
        self.stack.addWidget(self.tag_panel)
        self.stack.addWidget(self.pref_panel)
        self.stack.addWidget(self.data_panel)

        content.addWidget(self.stack, 1)
        layout.addLayout(content, 1)

        self.nav_list.currentRowChanged.connect(self.stack.setCurrentIndex)

    # ── 账本管理 ──────────────────────────────────

    def _build_ledger_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(20, 20, 20, 20)

        header = QHBoxLayout()
        header.addWidget(QLabel('<b>账本列表</b>'))
        header.addStretch(1)
        self.ledger_add_btn = QPushButton('+ 新增账本')
        self.ledger_add_btn.setStyleSheet('background: #4A90D9; color: white; padding: 6px 16px;')
        self.ledger_add_btn.clicked.connect(self._add_ledger)
        header.addWidget(self.ledger_add_btn)
        layout.addLayout(header)

        self.ledger_table = QTableWidget()
        self.ledger_table.setColumnCount(4)
        self.ledger_table.setHorizontalHeaderLabels(['名称', '币种', '描述', '操作'])
        self.ledger_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.ledger_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.ledger_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.ledger_table.verticalHeader().setVisible(False)
        layout.addWidget(self.ledger_table, 1)
        return panel

    def _add_ledger(self):
        dialog = LedgerDialog(self)
        if dialog.exec_() == LedgerDialog.Accepted and dialog.ledger_name:
            self.repo.create_ledger(dialog.ledger_name, description=dialog.ledger_description)
            self._refresh_ledgers()

    def _refresh_ledgers(self):
        ledgers = self.repo.get_all_ledgers()
        self.ledger_table.setRowCount(len(ledgers))
        for i, l in enumerate(ledgers):
            self.ledger_table.setItem(i, 0, QTableWidgetItem(l.name))
            self.ledger_table.setItem(i, 1, QTableWidgetItem(l.currency))
            self.ledger_table.setItem(i, 2, QTableWidgetItem(l.description))

            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(4, 2, 4, 2)
            btn_layout.setSpacing(4)

            edit_btn = QPushButton('编辑')
            edit_btn.setFixedSize(50, 28)
            edit_btn.setStyleSheet('background: #F0F4F8; color: #2C3E50; font-size: 11px;')
            edit_btn.clicked.connect(lambda checked, lid=l.id: self._edit_ledger(lid))
            btn_layout.addWidget(edit_btn)

            del_btn = QPushButton('删除')
            del_btn.setFixedSize(50, 28)
            del_btn.setStyleSheet('background: #FDEDEC; color: #E74C3C; font-size: 11px;')
            del_btn.clicked.connect(lambda checked, lid=l.id, n=l.name: self._delete_ledger(lid, n))
            btn_layout.addWidget(del_btn)

            self.ledger_table.setCellWidget(i, 3, btn_widget)

    def _edit_ledger(self, ledger_id):
        ledger = self.repo.get_ledger(ledger_id)
        if not ledger:
            return
        dialog = LedgerDialog(self, ledger)
        if dialog.exec_() == LedgerDialog.Accepted and dialog.ledger_name:
            ledger.name = dialog.ledger_name
            ledger.description = dialog.ledger_description
            self.repo.update_ledger(ledger)
            self._refresh_ledgers()

    def _delete_ledger(self, ledger_id, name):
        reply = QMessageBox.question(
            self, '确认删除', f'确定要删除账本"{name}"吗？\n该账本下的所有数据将被删除。',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.repo.delete_ledger(ledger_id)
            self._refresh_ledgers()

    # ── 账户管理 ──────────────────────────────────

    def _build_account_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(20, 20, 20, 20)

        header = QHBoxLayout()
        header.addWidget(QLabel('<b>账户列表</b>'))
        header.addStretch(1)
        self.acc_add_btn = QPushButton('+ 新增账户')
        self.acc_add_btn.setStyleSheet('background: #4A90D9; color: white; padding: 6px 16px;')
        self.acc_add_btn.clicked.connect(self._add_account)
        header.addWidget(self.acc_add_btn)
        layout.addLayout(header)

        self.acc_table = QTableWidget()
        self.acc_table.setColumnCount(6)
        self.acc_table.setHorizontalHeaderLabels(['名称', '类型', '初始余额', '当前余额', '状态', '操作'])
        self.acc_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.acc_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.acc_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.acc_table.verticalHeader().setVisible(False)
        layout.addWidget(self.acc_table, 1)
        return panel

    def _add_account(self):
        dialog = AccountDialog(self, ledger_id=self.ledger_id)
        if dialog.exec_() == AccountDialog.Accepted and dialog.account_name:
            acc = Account(
                ledger_id=self.ledger_id, name=dialog.account_name,
                type=dialog.account_type, initial_balance=dialog.account_balance
            )
            self.repo.create_account(acc)
            self._refresh_accounts()

    def _refresh_accounts(self):
        accounts = self.repo.get_accounts_by_ledger(self.ledger_id, include_archived=True)
        self.acc_table.setRowCount(len(accounts))
        for i, a in enumerate(accounts):
            self.acc_table.setItem(i, 0, QTableWidgetItem(a.name))
            self.acc_table.setItem(i, 1, QTableWidgetItem(a.type_label))
            self.acc_table.setItem(i, 2, QTableWidgetItem(f'¥{a.initial_balance:,.2f}'))
            self.acc_table.setItem(i, 3, QTableWidgetItem(f'¥{a.current_balance:,.2f}'))
            status = '正常' if not a.is_archived else '已归档'
            self.acc_table.setItem(i, 4, QTableWidgetItem(status))

            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(4, 2, 4, 2)
            btn_layout.setSpacing(4)

            edit_btn = QPushButton('编辑')
            edit_btn.setFixedSize(50, 28)
            edit_btn.setStyleSheet('background: #F0F4F8; color: #2C3E50; font-size: 11px;')
            edit_btn.clicked.connect(lambda checked, aid=a.id: self._edit_account(aid))
            btn_layout.addWidget(edit_btn)

            archive_text = '归档' if not a.is_archived else '恢复'
            arc_btn = QPushButton(archive_text)
            arc_btn.setFixedSize(50, 28)
            arc_btn.setStyleSheet('background: #FEF9E7; color: #F39C12; font-size: 11px;')
            arc_btn.clicked.connect(lambda checked, aid=a.id: self._toggle_archive(aid))
            btn_layout.addWidget(arc_btn)

            self.acc_table.setCellWidget(i, 5, btn_widget)

    def _edit_account(self, account_id):
        acc = self.repo.get_account(account_id)
        if not acc:
            return
        dialog = AccountDialog(self, acc, ledger_id=self.ledger_id)
        if dialog.exec_() == AccountDialog.Accepted and dialog.account_name:
            acc.name = dialog.account_name
            acc.type = dialog.account_type
            acc.initial_balance = dialog.account_balance
            self.repo.update_account(acc)
            self.repo.update_account_balance(acc.id)
            self._refresh_accounts()

    def _toggle_archive(self, account_id):
        acc = self.repo.get_account(account_id)
        if acc:
            acc.is_archived = not acc.is_archived
            self.repo.update_account(acc)
            self._refresh_accounts()

    # ── 分类管理 ──────────────────────────────────

    def _build_category_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(20, 20, 20, 20)

        header = QHBoxLayout()
        header.addWidget(QLabel('<b>分类树</b>'))
        header.addStretch(1)
        self.cat_add_root_btn = QPushButton('+ 新增根分类')
        self.cat_add_root_btn.setStyleSheet('background: #4A90D9; color: white; padding: 6px 16px;')
        self.cat_add_root_btn.clicked.connect(self._add_root_category)
        header.addWidget(self.cat_add_root_btn)
        layout.addLayout(header)

        self.cat_tree = QTreeWidget()
        self.cat_tree.setHeaderLabels(['名称', '类型'])
        self.cat_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.cat_tree.customContextMenuRequested.connect(self._category_context_menu)
        self.cat_tree.setStyleSheet("""
            QTreeWidget { border: 1px solid #E8ECF1; border-radius: 4px; }
            QTreeWidget::item { padding: 6px; }
        """)
        layout.addWidget(self.cat_tree, 1)

        info = QLabel('右键点击分类可添加子分类或删除')
        info.setStyleSheet('color: #95A5A6; font-size: 12px;')
        layout.addWidget(info)
        return panel

    def _refresh_categories(self):
        self.cat_tree.clear()
        roots = self.repo.get_root_categories(self.ledger_id)
        for root in roots:
            root_item = QTreeWidgetItem([root.name, root.type_label])
            root_item.setData(0, Qt.UserRole, root.id)
            self._add_child_items(root_item, root.id)
            self.cat_tree.addTopLevelItem(root_item)
        self.cat_tree.expandAll()

    def _add_child_items(self, parent_item, parent_id):
        children = self.repo.get_child_categories(parent_id)
        for child in children:
            child_item = QTreeWidgetItem([child.name, child.type_label])
            child_item.setData(0, Qt.UserRole, child.id)
            parent_item.addChild(child_item)

    def _add_root_category(self):
        dialog = CategoryDialog(self, ledger_id=self.ledger_id)
        if dialog.exec_() == CategoryDialog.Accepted and dialog.category_name:
            cat = Category(
                ledger_id=self.ledger_id, name=dialog.category_name,
                type=dialog.category_type
            )
            self.repo.create_category(cat)
            self._refresh_categories()

    def _category_context_menu(self, pos):
        item = self.cat_tree.itemAt(pos)
        if not item:
            return
        cat_id = item.data(0, Qt.UserRole)
        cat = self.repo.get_category(cat_id)
        if not cat:
            return

        from PyQt5.QtWidgets import QMenu
        menu = QMenu(self)
        add_action = menu.addAction('添加子分类')
        edit_action = menu.addAction('编辑')
        del_action = menu.addAction('删除')

        action = menu.exec_(self.cat_tree.viewport().mapToGlobal(pos))

        if action == add_action:
            dialog = CategoryDialog(self, ledger_id=self.ledger_id, parent_cat=cat)
            if dialog.exec_() == CategoryDialog.Accepted and dialog.category_name:
                child = Category(
                    ledger_id=self.ledger_id, parent_id=cat.id,
                    name=dialog.category_name, type=cat.type
                )
                self.repo.create_category(child)
                self._refresh_categories()

        elif action == edit_action:
            dialog = CategoryDialog(self, cat, ledger_id=self.ledger_id)
            if dialog.exec_() == CategoryDialog.Accepted and dialog.category_name:
                cat.name = dialog.category_name
                self.repo.update_category(cat)
                self._refresh_categories()

        elif action == del_action:
            reply = QMessageBox.question(
                self, '确认删除', f'确定要删除分类"{cat.name}"及其子分类吗？',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.repo.delete_category(cat.id)
                self._refresh_categories()

    # ── 标签管理 ──────────────────────────────────

    def _build_tag_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(20, 20, 20, 20)

        header = QHBoxLayout()
        header.addWidget(QLabel('<b>标签列表</b>'))
        header.addStretch(1)
        self.tag_add_btn = QPushButton('+ 新增标签')
        self.tag_add_btn.setStyleSheet('background: #4A90D9; color: white; padding: 6px 16px;')
        self.tag_add_btn.clicked.connect(self._add_tag)
        header.addWidget(self.tag_add_btn)
        layout.addLayout(header)

        self.tag_table = QTableWidget()
        self.tag_table.setColumnCount(2)
        self.tag_table.setHorizontalHeaderLabels(['标签名称', '操作'])
        self.tag_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tag_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tag_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tag_table.verticalHeader().setVisible(False)
        layout.addWidget(self.tag_table, 1)
        return panel

    def _add_tag(self):
        dialog = TagDialog(self)
        if dialog.exec_() == TagDialog.Accepted and dialog.tag_name:
            self.repo.create_tag(self.ledger_id, dialog.tag_name)
            self._refresh_tags()

    def _refresh_tags(self):
        tags = self.repo.get_tags_by_ledger(self.ledger_id)
        self.tag_table.setRowCount(len(tags))
        for i, t in enumerate(tags):
            self.tag_table.setItem(i, 0, QTableWidgetItem(t['name']))
            del_btn = QPushButton('删除')
            del_btn.setFixedSize(50, 28)
            del_btn.setStyleSheet('background: #FDEDEC; color: #E74C3C; font-size: 11px;')
            del_btn.clicked.connect(lambda checked, tid=t['id']: self._delete_tag(tid))
            self.tag_table.setCellWidget(i, 1, del_btn)

    def _delete_tag(self, tag_id):
        self.repo.delete_tag(tag_id)
        self._refresh_tags()

    # ── 偏好设置 ──────────────────────────────────

    def _build_pref_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.addWidget(QLabel('<b>偏好设置</b>'))
        info = QLabel('偏好设置功能将在后续版本中完善。\n敬请期待...')
        info.setStyleSheet('color: #95A5A6; font-size: 14px; padding: 40px;')
        info.setAlignment(Qt.AlignCenter)
        layout.addWidget(info, 1)
        return panel

    # ── 数据管理 ──────────────────────────────────

    def _build_data_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(20, 20, 20, 20)

        layout.addWidget(QLabel('<b>数据管理</b>'))

        info = QLabel('导出记账数据为 Excel 或 CSV 文件')
        info.setStyleSheet('color: #95A5A6; font-size: 12px; padding: 4px 0 16px 0;')
        layout.addWidget(info)

        def make_btn(text, color):
            btn = QPushButton(text)
            btn.setFixedHeight(40)
            btn.setStyleSheet(f'background: {color}; color: white; padding: 8px 24px; font-size: 14px;')
            return btn

        export_csv = make_btn('导出 CSV', '#27AE60')
        export_csv.clicked.connect(self._export_csv)
        export_xlsx = make_btn('导出 Excel', '#4A90D9')
        export_xlsx.clicked.connect(self._export_excel)
        export_pdf = make_btn('导出 PDF', '#E74C3C')
        export_pdf.clicked.connect(self._export_pdf)

        layout.addWidget(export_csv)
        layout.addWidget(export_xlsx)
        layout.addWidget(export_pdf)

        layout.addSpacing(20)

        backup_btn = make_btn('备份数据库', '#F39C12')
        backup_btn.clicked.connect(self._backup_db)
        layout.addWidget(backup_btn)

        layout.addStretch(1)
        return panel

    def _export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, '导出 CSV', 'transactions.csv', 'CSV Files (*.csv)')
        if not path:
            return
        try:
            import csv
            txns, _ = self.repo.get_transactions(self.ledger_id), 0
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(['日期', '类型', '账户', '分类', '金额', '描述'])
                for t in txns:
                    writer.writerow([t.transaction_date, t.type_label,
                                     t.account_name, t.category_name,
                                     t.amount, t.description])
            QMessageBox.information(self, '导出成功', f'已导出 {len(txns)} 条记录到:\n{path}')
        except Exception as e:
            QMessageBox.critical(self, '导出失败', str(e))

    def _export_excel(self):
        path, _ = QFileDialog.getSaveFileName(self, '导出 Excel', 'transactions.xlsx', 'Excel Files (*.xlsx)')
        if not path:
            return
        try:
            from openpyxl import Workbook
            wb = Workbook()
            ws = wb.active
            ws.title = '交易记录'
            ws.append(['日期', '类型', '账户', '分类', '金额', '描述'])
            txns, _ = self.repo.get_transactions(self.ledger_id), 0
            for t in txns:
                ws.append([t.transaction_date, t.type_label,
                          t.account_name, t.category_name,
                          t.amount, t.description])
            wb.save(path)
            QMessageBox.information(self, '导出成功', f'已导出 {len(txns)} 条记录到:\n{path}')
        except Exception as e:
            QMessageBox.critical(self, '导出失败', str(e))

    def _export_pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, '导出 PDF', 'transactions.pdf', 'PDF Files (*.pdf)')
        if not path:
            return
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
            from reportlab.lib import colors
            from reportlab.lib.styles import getSampleStyleSheet
            doc = SimpleDocTemplate(path, pagesize=A4)
            elements = []
            styles = getSampleStyleSheet()
            elements.append(Paragraph('交易记录', styles['Title']))

            data = [['日期', '类型', '账户', '分类', '金额', '描述']]
            txns, _ = self.repo.get_transactions(self.ledger_id), 0
            for t in txns:
                data.append([t.transaction_date, t.type_label,
                           t.account_name, t.category_name,
                           str(t.amount), t.description])

            table = Table(data)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4A90D9')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#E8ECF1')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F6FA')]),
            ]))
            elements.append(table)
            doc.build(elements)
            QMessageBox.information(self, '导出成功', f'已导出 {len(txns)} 条记录到:\n{path}')
        except Exception as e:
            QMessageBox.critical(self, '导出失败', str(e))

    def _backup_db(self):
        path, _ = QFileDialog.getSaveFileName(self, '备份数据库', 'backup.db', 'Database Files (*.db)')
        if not path:
            return
        try:
            import shutil
            db = self.repo.conn
            db.execute("VACUUM INTO ?", (path,))
            QMessageBox.information(self, '备份成功', f'数据库已备份到:\n{path}')
        except Exception as e:
            QMessageBox.critical(self, '备份失败', str(e))

    def refresh(self):
        self._refresh_ledgers()
        self._refresh_accounts()
        self._refresh_categories()
        self._refresh_tags()
