from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt5.QtCore import Qt
import pyqtgraph as pg


pg.setConfigOptions(antialias=True, foreground='#2C3E50')


class BaseChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(16, 16, 16, 16)

        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setBackground('white')
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)
        self.plot_widget.setLabel('left', '金额 (¥)')
        self.layout.addWidget(self.plot_widget, 1)

        self.empty_label = QLabel('暂无数据')
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.empty_label.setStyleSheet('color: #95A5A6; font-size: 16px;')
        self.empty_label.hide()
        self.layout.addWidget(self.empty_label)

    def show_empty(self, visible: bool):
        self.plot_widget.setVisible(not visible)
        self.empty_label.setVisible(visible)

    def clear(self):
        self.plot_widget.clear()
