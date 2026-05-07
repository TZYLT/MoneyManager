from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QFormLayout,
                             QComboBox)
from PyQt5.QtCore import Qt


class CategoryDialog(QDialog):
    def __init__(self, parent=None, category=None, ledger_id=1, parent_cat=None):
        super().__init__(parent)
        self.category = category
        self.ledger_id = ledger_id
        self.parent_cat = parent_cat
        is_new = category is None
        self.setWindowTitle('新增分类' if is_new else '编辑分类')
        self.setFixedSize(400, 220)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        form = QFormLayout()
        form.setSpacing(12)

        if self.parent_cat:
            parent_label = QLabel(f'父分类: {self.parent_cat.name}')
            parent_label.setStyleSheet('color: #95A5A6;')
            form.addRow('', parent_label)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText('输入分类名称')
        if self.category:
            self.name_input.setText(self.category.name)
        form.addRow('分类名称:', self.name_input)

        self.type_combo = QComboBox()
        self.type_combo.addItem('支出', 'expense')
        self.type_combo.addItem('收入', 'income')
        if self.category:
            idx = self.type_combo.findData(self.category.type)
            if idx >= 0:
                self.type_combo.setCurrentIndex(idx)
        if self.parent_cat:
            self.type_combo.setEnabled(False)
            idx = self.type_combo.findData(self.parent_cat.type)
            if idx >= 0:
                self.type_combo.setCurrentIndex(idx)
        form.addRow('类型:', self.type_combo)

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
    def category_name(self):
        return self.name_input.text().strip()

    @property
    def category_type(self):
        return self.type_combo.currentData()
