from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QFormLayout,
    QComboBox, QDoubleSpinBox, QDateEdit
)
from PyQt5.QtCore import Qt, QDate

from app.models.budget import PERIOD_LABELS


class BudgetDialog(QDialog):
    def __init__(self, parent=None, budget=None, services=None, ledger_id=1):
        super().__init__(parent)
        self.budget = budget
        self.services = services or {}
        self.repo = self.services.get('repo')
        self.ledger_id = ledger_id
        self.setWindowTitle('新增预算' if budget is None else '编辑预算')
        self.setMinimumSize(400, 320)
        self._setup_ui()
        if budget:
            self._load_budget()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        self.period_combo = QComboBox()
        for key, label in PERIOD_LABELS.items():
            self.period_combo.addItem(label, key)
        form.addRow('周期:', self.period_combo)

        self.category_combo = QComboBox()
        self.category_combo.addItem('全部类别（总预算）', None)
        self._load_categories()
        form.addRow('分类（可选）:', self.category_combo)

        self.amount_input = QDoubleSpinBox()
        self.amount_input.setRange(0.01, 999999999.99)
        self.amount_input.setDecimals(2)
        self.amount_input.setPrefix('¥ ')
        self.amount_input.setSingleStep(100)
        self.amount_input.setValue(1000)
        form.addRow('预算金额:', self.amount_input)

        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDate(QDate.currentDate())
        self.start_date.setDisplayFormat('yyyy-MM-dd')
        form.addRow('开始日期:', self.start_date)

        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDate(QDate.currentDate().addYears(1))
        self.end_date.setDisplayFormat('yyyy-MM-dd')
        form.addRow('结束日期:', self.end_date)

        self.note_input = QLineEdit()
        self.note_input.setPlaceholderText('备注（可选）')
        form.addRow('备注:', self.note_input)

        layout.addLayout(form)
        layout.addStretch(1)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch(1)
        cancel_btn = QPushButton('取消')
        cancel_btn.setStyleSheet('background: #ECF0F1; color: #2C3E50; padding: 8px 24px;')
        cancel_btn.clicked.connect(self.reject)
        self.save_btn = QPushButton('保存')
        self.save_btn.setStyleSheet('background: #4A90D9; color: white; padding: 8px 24px;')
        self.save_btn.clicked.connect(self.accept)
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(self.save_btn)
        layout.addLayout(btn_layout)

    def _load_categories(self):
        for cat_type in ('expense', 'income'):
            roots = self.repo.get_root_categories(self.ledger_id, cat_type)
            for root in roots:
                self.category_combo.addItem(f'[{cat_type}] {root.name}', root.id)

    def _load_budget(self):
        b = self.budget
        for i in range(self.period_combo.count()):
            if self.period_combo.itemData(i) == b.period:
                self.period_combo.setCurrentIndex(i)
                break

        for i in range(self.category_combo.count()):
            if self.category_combo.itemData(i) == b.category_id:
                self.category_combo.setCurrentIndex(i)
                break

        self.amount_input.setValue(b.amount)

        if b.start_date:
            self.start_date.setDate(QDate.fromString(b.start_date, 'yyyy-MM-dd'))
        if b.end_date:
            self.end_date.setDate(QDate.fromString(b.end_date, 'yyyy-MM-dd'))

        self.note_input.setText(b.note)

    @property
    def period(self):
        return self.period_combo.currentData()

    @property
    def category_id(self):
        return self.category_combo.currentData()

    @property
    def amount(self):
        return self.amount_input.value()

    @property
    def start_date_str(self):
        return self.start_date.date().toString('yyyy-MM-dd')

    @property
    def end_date_str(self):
        return self.end_date.date().toString('yyyy-MM-dd')

    @property
    def note(self):
        return self.note_input.text().strip()
