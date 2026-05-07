from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QFormLayout,
    QComboBox, QDoubleSpinBox, QDateEdit,
    QWidget, QFrame, QListWidget, QListWidgetItem
)
from PyQt5.QtCore import Qt, QDate

from app.models.account import ACCOUNT_TYPE_LABELS
from app.models.transaction import TRANSACTION_TYPE_LABELS


class TransactionDialog(QDialog):
    def __init__(self, parent=None, transaction=None, services=None, ledger_id=1):
        super().__init__(parent)
        self.transaction = transaction
        self.services = services or {}
        self.repo = self.services.get('repo')
        self.ledger_id = ledger_id
        is_new = transaction is None
        self.setWindowTitle('新增交易' if is_new else '编辑交易')
        self.setMinimumSize(480, 420)
        self._setup_ui()
        if transaction:
            self._load_transaction()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        type_layout = QHBoxLayout()
        type_layout.setSpacing(8)
        type_layout.addWidget(QLabel('类型:'))
        self.type_combo = QComboBox()
        for key, label in TRANSACTION_TYPE_LABELS.items():
            self.type_combo.addItem(label, key)
        self.type_combo.setCurrentIndex(1)
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        type_layout.addWidget(self.type_combo)
        type_layout.addStretch(1)
        layout.addLayout(type_layout)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        self.account_combo = QComboBox()
        form.addRow('账户:', self.account_combo)

        self.to_account_container = QWidget()
        ta_layout = QVBoxLayout(self.to_account_container)
        ta_layout.setContentsMargins(0, 0, 0, 0)
        self.to_account_combo = QComboBox()
        self.to_account_combo.addItem('选择转入账户', None)
        ta_layout.addWidget(self.to_account_combo)
        form.addRow('转入账户:', self.to_account_container)

        self._load_accounts()

        self.category_container = QWidget()
        cat_layout = QVBoxLayout(self.category_container)
        cat_layout.setContentsMargins(0, 0, 0, 0)
        self.category_combo = QComboBox()
        cat_layout.addWidget(self.category_combo)
        form.addRow('分类:', self.category_container)

        self.amount_input = QDoubleSpinBox()
        self.amount_input.setRange(0, 999999999.99)
        self.amount_input.setDecimals(2)
        self.amount_input.setPrefix('¥ ')
        self.amount_input.setSingleStep(10)
        self.amount_input.setValue(0)
        form.addRow('金额:', self.amount_input)

        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(QDate.currentDate())
        self.date_input.setDisplayFormat('yyyy-MM-dd')
        form.addRow('日期:', self.date_input)

        self.desc_input = QLineEdit()
        self.desc_input.setPlaceholderText('交易描述（可选）')
        form.addRow('描述:', self.desc_input)

        layout.addLayout(form)

        self.tag_list = QListWidget()
        self.tag_list.setMaximumHeight(80)
        self.tag_list.setFlow(QListWidget.LeftToRight)
        self.tag_list.setWrapping(True)
        self.tag_list.setStyleSheet("""
            QListWidget { border: 1px solid #E8ECF1; border-radius: 4px; }
            QListWidget::item { padding: 4px 12px; margin: 2px;
                background: #F0F4F8; border-radius: 12px; }
            QListWidget::item:selected { background: #4A90D9; color: white; }
        """)
        self._load_tags()
        tag_label = QLabel('标签:')
        tag_label.setStyleSheet('font-size: 12px; color: #95A5A6;')
        layout.addWidget(tag_label)
        layout.addWidget(self.tag_list)

        layout.addStretch(1)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch(1)
        cancel_btn = QPushButton('取消')
        cancel_btn.setStyleSheet('background: #ECF0F1; color: #2C3E50; padding: 8px 24px;')
        cancel_btn.clicked.connect(self.reject)
        self.save_btn = QPushButton('保存')
        self.save_btn.setStyleSheet('background: #4A90D9; color: white; padding: 8px 24px;')
        self.save_btn.clicked.connect(self._validate_and_accept)
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(self.save_btn)
        layout.addLayout(btn_layout)

        self._on_type_changed()

    def _on_type_changed(self):
        txn_type = self.transaction_type
        is_transfer = txn_type == 'transfer'
        self.to_account_container.setVisible(is_transfer)
        self.category_container.setVisible(not is_transfer)
        self._load_categories(txn_type if not is_transfer else None)

    def _load_accounts(self):
        self.account_combo.clear()
        accounts = self.repo.get_accounts_by_ledger(self.ledger_id)
        for a in accounts:
            label = f'{a.name} (¥{a.current_balance:,.2f})'
            self.account_combo.addItem(label, a.id)
        self.to_account_combo.clear()
        self.to_account_combo.addItem('选择转入账户', None)
        for a in accounts:
            label = f'{a.name} (¥{a.current_balance:,.2f})'
            self.to_account_combo.addItem(label, a.id)

    def _load_categories(self, cat_type):
        self.category_combo.clear()
        if cat_type is None:
            return
        roots = self.repo.get_root_categories(self.ledger_id, cat_type)
        for root in roots:
            self.category_combo.addItem(f'─ {root.name}', root.id)
            children = self.repo.get_child_categories(root.id)
            for child in children:
                self.category_combo.addItem(f'  ├ {child.name}', child.id)

    def _load_tags(self):
        self.tag_list.clear()
        tags = self.repo.get_tags_by_ledger(self.ledger_id)
        for t in tags:
            item = QListWidgetItem(t['name'])
            item.setData(Qt.UserRole, t['id'])
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked)
            self.tag_list.addItem(item)

    def _validate_and_accept(self):
        if self.amount_input.value() <= 0:
            return
        if self.transaction_type == 'transfer' and not self.to_account_combo.currentData():
            return
        self.accept()

    def _load_transaction(self):
        t = self.transaction
        idx = self.type_combo.findData(t.type)
        if idx >= 0:
            self.type_combo.setCurrentIndex(idx)

        for i in range(self.account_combo.count()):
            if self.account_combo.itemData(i) == t.account_id:
                self.account_combo.setCurrentIndex(i)
                break

        for i in range(self.to_account_combo.count()):
            if self.to_account_combo.itemData(i) == t.to_account_id:
                self.to_account_combo.setCurrentIndex(i)
                break

        for i in range(self.category_combo.count()):
            if self.category_combo.itemData(i) == t.category_id:
                self.category_combo.setCurrentIndex(i)
                break

        self.amount_input.setValue(t.amount)
        self.date_input.setDate(QDate.fromString(t.transaction_date, 'yyyy-MM-dd'))
        self.desc_input.setText(t.description)

        tag_ids = set(t.tag_list())
        for i in range(self.tag_list.count()):
            item = self.tag_list.item(i)
            if item.data(Qt.UserRole) in tag_ids:
                item.setCheckState(Qt.Checked)

    @property
    def transaction_type(self):
        return self.type_combo.currentData()

    @property
    def account_id(self):
        return self.account_combo.currentData()

    @property
    def to_account_id(self):
        return self.to_account_combo.currentData() if self.transaction_type == 'transfer' else None

    @property
    def category_id(self):
        return self.category_combo.currentData() if self.transaction_type != 'transfer' else None

    @property
    def amount(self):
        return self.amount_input.value()

    @property
    def transaction_date(self):
        return self.date_input.date().toString('yyyy-MM-dd')

    @property
    def description(self):
        return self.desc_input.text().strip()

    @property
    def selected_tags(self):
        tag_ids = []
        for i in range(self.tag_list.count()):
            item = self.tag_list.item(i)
            if item.checkState() == Qt.Checked:
                tag_ids.append(item.data(Qt.UserRole))
        return tag_ids
