from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QFormLayout)
from PyQt5.QtCore import Qt


class LedgerDialog(QDialog):
    def __init__(self, parent=None, ledger=None):
        super().__init__(parent)
        self.ledger = ledger
        self.setWindowTitle('新增账本' if ledger is None else '编辑账本')
        self.setFixedSize(400, 200)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        form = QFormLayout()
        form.setSpacing(12)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText('输入账本名称')
        if self.ledger:
            self.name_input.setText(self.ledger.name)
        form.addRow('账本名称:', self.name_input)

        self.desc_input = QLineEdit()
        self.desc_input.setPlaceholderText('可选描述')
        if self.ledger:
            self.desc_input.setText(self.ledger.description)
        form.addRow('描述:', self.desc_input)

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
    def ledger_name(self):
        return self.name_input.text().strip()

    @property
    def ledger_description(self):
        return self.desc_input.text().strip()
