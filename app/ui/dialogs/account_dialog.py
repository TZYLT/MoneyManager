from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QFormLayout,
                             QComboBox, QDoubleSpinBox)
from PyQt5.QtCore import Qt

from app.models.account import ACCOUNT_TYPE_LABELS


class AccountDialog(QDialog):
    def __init__(self, parent=None, account=None, ledger_id=1):
        super().__init__(parent)
        self.account = account
        self.ledger_id = ledger_id
        self.setWindowTitle('新增账户' if account is None else '编辑账户')
        self.setFixedSize(420, 320)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        form = QFormLayout()
        form.setSpacing(12)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText('如: 工商银行工资卡')
        if self.account:
            self.name_input.setText(self.account.name)
        form.addRow('账户名称:', self.name_input)

        self.type_combo = QComboBox()
        for key, label in ACCOUNT_TYPE_LABELS.items():
            self.type_combo.addItem(label, key)
        if self.account:
            idx = self.type_combo.findData(self.account.type)
            if idx >= 0:
                self.type_combo.setCurrentIndex(idx)
        form.addRow('账户类型:', self.type_combo)

        self.balance_input = QDoubleSpinBox()
        self.balance_input.setRange(0, 999999999.99)
        self.balance_input.setDecimals(2)
        self.balance_input.setPrefix('¥ ')
        self.balance_input.setSingleStep(100)
        if self.account:
            self.balance_input.setValue(self.account.initial_balance)
        else:
            self.balance_input.setValue(0)
        self.balance_label = QLabel('初始余额:')
        form.addRow(self.balance_label, self.balance_input)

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

    @property
    def account_name(self):
        return self.name_input.text().strip()

    @property
    def account_type(self):
        return self.type_combo.currentData()

    @property
    def account_balance(self):
        return self.balance_input.value()
