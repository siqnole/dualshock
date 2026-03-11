"""Vertical bar gauges for L2/R2 analog trigger values."""

from __future__ import annotations

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QLinearGradient, QFont
from PySide6.QtWidgets import QWidget, QHBoxLayout, QSizePolicy

from dualshock.controller.state import ControllerState


class _TriggerBar(QWidget):
    """Single vertical trigger gauge."""

    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        self._label = label
        self._value = 0.0  # 0..1
        self.setMinimumSize(30, 60)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_value(self, v: float):
        self._value = max(0.0, min(1.0, v))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        bar_w = max(20, w * 0.4)
        bar_h = h - 36
        bar_x = (w - bar_w) / 2
        bar_y = 8

        # Background track
        p.setPen(QPen(QColor(80, 80, 85), 1.5))
        p.setBrush(QBrush(QColor(40, 40, 45)))
        p.drawRoundedRect(QRectF(bar_x, bar_y, bar_w, bar_h), 6, 6)

        # Fill
        fill_h = bar_h * self._value
        fill_y = bar_y + bar_h - fill_h
        if self._value > 0.01:
            grad = QLinearGradient(bar_x, fill_y, bar_x, bar_y + bar_h)
            grad.setColorAt(0, QColor(80, 200, 255))
            grad.setColorAt(1, QColor(40, 100, 200))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(grad))
            p.drawRoundedRect(QRectF(bar_x, fill_y, bar_w, fill_h), 6, 6)

        # Label + value
        font = QFont("Segoe UI", max(8, int(min(w, h) / 14)))
        p.setFont(font)
        p.setPen(QColor(180, 180, 185))
        p.drawText(
            QRectF(0, bar_y + bar_h + 2, w, 24),
            Qt.AlignmentFlag.AlignCenter,
            f"{self._label} {int(self._value * 100)}%",
        )
        p.end()


class TriggerBarWidget(QWidget):
    """L2 and R2 trigger bars side by side."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self._l2 = _TriggerBar("L2", self)
        self._r2 = _TriggerBar("R2", self)
        layout.addWidget(self._l2)
        layout.addWidget(self._r2)

    def update_from_state(self, state: ControllerState):
        with state.lock:
            lt = state.left_trigger
            rt = state.right_trigger
        self._l2.set_value(lt)
        self._r2.set_value(rt)
