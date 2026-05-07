from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt5.QtCore import Qt, QRectF
from PyQt5.QtGui import QPainter, QColor, QFont

from .base_chart import BaseChart


class PieChart(QWidget):
    def __init__(self, repo, parent=None):
        super().__init__(parent)
        self.repo = repo
        self._data = []
        self._total = 0
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)

        self.title = QLabel('分类支出占比')
        self.title.setStyleSheet('font-size: 14px; font-weight: bold; color: #2C3E50;')
        layout.addWidget(self.title)

        self.legend_widget = QWidget()
        self.legend_layout = QVBoxLayout(self.legend_widget)
        self.legend_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.legend_widget, alignment=Qt.AlignCenter)

    def render(self, ledger_id: int, start_date: str, end_date: str, cat_type: str = 'expense'):
        raw = self.repo.get_category_summary(ledger_id, start_date, end_date)
        self._data = [r for r in raw if r['type'] == cat_type and r['parent_id'] is None and r['total'] > 0]
        self._total = sum(d['total'] for d in self._data)

        for i in reversed(range(self.legend_layout.count())):
            w = self.legend_layout.itemAt(i).widget()
            if w:
                w.deleteLater()

        colors = ['#E74C3C', '#F39C12', '#27AE60', '#4A90D9', '#9B59B6',
                  '#1ABC9C', '#E67E22', '#3498DB', '#E91E63', '#00BCD4']

        for i, d in enumerate(self._data):
            pct = (d['total'] / self._total * 100) if self._total > 0 else 0
            color = colors[i % len(colors)]
            lbl = QLabel(
                f'<span style="color:{color}; font-size:18px;">●</span> '
                f'{d["name"]}: ¥{d["total"]:,.2f} ({pct:.1f}%)'
            )
            self.legend_layout.addWidget(lbl)

        if not self._data:
            lbl = QLabel('暂无数据')
            lbl.setStyleSheet('color: #95A5A6; padding: 40px;')
            lbl.setAlignment(Qt.AlignCenter)
            self.legend_layout.addWidget(lbl)

        self.update()

    def paintEvent(self, event):
        if not self._data:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        size = min(w, h) - 40
        if size <= 0:
            return

        rect = QRectF((w - size) / 2, 20, size, size)
        colors = ['#E74C3C', '#F39C12', '#27AE60', '#4A90D9', '#9B59B6',
                  '#1ABC9C', '#E67E22', '#3498DB', '#E91E63', '#00BCD4']

        start_angle = 90 * 16
        for i, d in enumerate(self._data):
            span = int(d['total'] / self._total * 360 * 16) if self._total > 0 else 0
            painter.setBrush(QColor(colors[i % len(colors)]))
            painter.setPen(Qt.NoPen)
            painter.drawPie(rect, start_angle, span)
            start_angle += span

        painter.end()
