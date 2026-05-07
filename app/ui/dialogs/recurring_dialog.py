from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QFormLayout,
    QComboBox, QDoubleSpinBox, QDateEdit, QRadioButton,
    QButtonGroup
)
from PyQt5.QtCore import Qt, QDate

from app.models.recurring import FREQUENCY_LABELS
from app.models.transaction import TRANSACTION_TYPE_LABELS


class RecurringDialog(QDialog):
    def __init__(self, parent=None, recurring=None, services=None, ledger_id=1):
        super().__init__(parent)
        self.recurring = recurring
        self.services = services or {}
        self.repo = self.services.get('repo')
        self.ledger_id = ledger_id
        self.setWindowTitle('新增周期交易' if recurring is None else '编辑周期交易')
        self.setMinimumSize(450, 400)
        self._setup_ui()
        if recurring:
            self._load_recurring()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        type_layout = QHBoxLayout()
        type_layout.setSpacing(8)
        self.type_group = QButtonGroup(self)
        for i, (key, label) in enumerate(TRANSACTION_TYPE_LABELS.items()):
            if key == 'transfer':
                continue
            rb = QRadioButton(label)
            if key == 'expense':
                rb.setChecked(True)
            self.type_group.addButton(rb, i)
            type_layout.addWidget(rb)
        layout.addLayout(type_layout)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        self.desc_input = QLineEdit()
        self.desc_input.setPlaceholderText('如: 房租、工资、会员费')
        form.addRow('描述:', self.desc_input)

        self.account_combo = QComboBox()
        self._load_accounts()
        form.addRow('账户:', self.account_combo)

        self.category_combo = QComboBox()
        self._load_categories('expense')
        form.addRow('分类:', self.category_combo)

        self.amount_input = QDoubleSpinBox()
        self.amount_input.setRange(0.01, 999999999.99)
        self.amount_input.setDecimals(2)
        self.amount_input.setPrefix('¥ ')
        self.amount_input.setSingleStep(100)
        self.amount_input.setValue(0)
        form.addRow('金额:', self.amount_input)

        self.frequency_combo = QComboBox()
        for key, label in FREQUENCY_LABELS.items():
            self.frequency_combo.addItem(label, key)
        form.addRow('频率:', self.frequency_combo)

        self.interval_input = QComboBox()
        for i in range(1, 13):
            self.interval_input.addItem(str(i), i)
        form.addRow('每(N)个周期:', self.interval_input)

        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDate(QDate.currentDate())
        self.start_date.setDisplayFormat('yyyy-MM-dd')
        form.addRow('开始日期:', self.start_date)

        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDate(QDate.currentDate().addYears(5))
        self.end_date.setDisplayFormat('yyyy-MM-dd')
        self.end_date.setSpecialValueText('永不过期')
        never = QDate(2000, 1, 1)
        self.end_date.setMinimumDate(never)
        self.end_date.setDate(never)
        form.addRow('结束日期:', self.end_date)

        layout.addLayout(form)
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

    def _load_accounts(self):
        accounts = self.repo.get_accounts_by_ledger(self.ledger_id)
        for a in accounts:
            self.account_combo.addItem(f'{a.name} (¥{a.current_balance:,.2f})', a.id)

    def _load_categories(self, cat_type):
        self.category_combo.clear()
        self.category_combo.addItem('不指定', None)
        roots = self.repo.get_root_categories(self.ledger_id, cat_type)
        for root in roots:
            self.category_combo.addItem(f'─ {root.name}', root.id)
            children = self.repo.get_child_categories(root.id)
            for child in children:
                self.category_combo.addItem(f'  ├ {child.name}', child.id)

    def _validate_and_accept(self):
        if self.amount_input.value() <= 0:
            return
        if not self.desc_input.text().strip():
            return
        self.accept()

    def _load_recurring(self):
        r = self.recurring
        type_keys = [k for k in TRANSACTION_TYPE_LABELS if k != 'transfer']
        idx = type_keys.index(r.type) if r.type in type_keys else 0
        self.type_group.button(idx).setChecked(True)

        self.desc_input.setText(r.description)

        for i in range(self.account_combo.count()):
            if self.account_combo.itemData(i) == r.account_id:
                self.account_combo.setCurrentIndex(i)
                break

        self._load_categories(r.type)
        for i in range(self.category_combo.count()):
            if self.category_combo.itemData(i) == r.category_id:
                self.category_combo.setCurrentIndex(i)
                break

        self.amount_input.setValue(r.amount)

        for i in range(self.frequency_combo.count()):
            if self.frequency_combo.itemData(i) == r.frequency:
                self.frequency_combo.setCurrentIndex(i)
                break

        for i in range(self.interval_input.count()):
            if self.interval_input.itemData(i) == r.interval_value:
                self.interval_input.setCurrentIndex(i)
                break

        self.start_date.setDate(QDate.fromString(r.start_date, 'yyyy-MM-dd'))
        if r.end_date:
            self.end_date.setDate(QDate.fromString(r.end_date, 'yyyy-MM-dd'))
        else:
            never = QDate(2000, 1, 1)
            self.end_date.setMinimumDate(never)
            self.end_date.setDate(never)

    @property
    def transaction_type(self):
        type_keys = [k for k in TRANSACTION_TYPE_LABELS if k != 'transfer']
        return type_keys[self.type_group.checkedId()]

    @property
    def account_id(self):
        return self.account_combo.currentData()

    @property
    def category_id(self):
        return self.category_combo.currentData()

    @property
    def amount(self):
        return self.amount_input.value()

    @property
    def frequency(self):
        return self.frequency_combo.currentData()

    @property
    def interval_value(self):
        return self.interval_input.currentData()

    @property
    def description(self):
        return self.desc_input.text().strip()

    @property
    def start_date_str(self):
        return self.start_date.date().toString('yyyy-MM-dd')

    @property
    def end_date_str(self):
        d = self.end_date.date()
        return d.toString('yyyy-MM-dd') if d.isValid() and d > QDate.currentDate() else None
