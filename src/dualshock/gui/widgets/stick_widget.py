"""Analog stick crosshair visualization widget."""

from __future__ import annotations

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QVBoxLayout, QSizePolicy

from dualshock.controller.state import ControllerState


class _StickView(QWidget):
    """Single analog stick reticle."""

    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        self._label = label
        self._x = 0.0
        self._y = 0.0
        self.setMinimumSize(60, 70)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_position(self, x: float, y: float):
        self._x = x
        self._y = y
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        side = min(self.width(), self.height() - 24)
        radius = side * 0.42
        cx = self.width() / 2
        cy = side / 2

        # Outer ring
        p.setPen(QPen(QColor(90, 90, 95), 1.5))
        p.setBrush(QBrush(QColor(35, 35, 40)))
        p.drawEllipse(QPointF(cx, cy), radius, radius)

        # Cross-hairs
        p.setPen(QPen(QColor(70, 70, 75), 0.8))
        p.drawLine(QPointF(cx - radius, cy), QPointF(cx + radius, cy))
        p.drawLine(QPointF(cx, cy - radius), QPointF(cx, cy + radius))

        # Dead-zone circle
        dz = radius * 0.1
        p.setPen(QPen(QColor(80, 80, 85), 0.5, Qt.PenStyle.DotLine))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(cx, cy), dz, dz)

        # Dot (x goes right, y goes up in our normalized coords but screen y is inverted)
        dot_x = cx + self._x * radius
        dot_y = cy - self._y * radius  # invert for screen coords
        dot_r = max(5, radius * 0.12)

        # Outer glow
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(100, 180, 255, 60)))
        p.drawEllipse(QPointF(dot_x, dot_y), dot_r * 1.8, dot_r * 1.8)

        # Inner dot
        p.setBrush(QBrush(QColor(100, 180, 255)))
        p.setPen(QPen(QColor(140, 210, 255), 1))
        p.drawEllipse(QPointF(dot_x, dot_y), dot_r, dot_r)

        # Label and coordinates text
        font = QFont("Segoe UI", max(8, int(side / 16)))
        p.setFont(font)
        p.setPen(QColor(170, 170, 175))
        text_y = side + 4
        p.drawText(
            QRectF(0, text_y, self.width(), 20),
            Qt.AlignmentFlag.AlignCenter,
            f"{self._label}  ({self._x:+.2f}, {self._y:+.2f})",
        )

        p.end()


class StickWidget(QWidget):
    """Side-by-side left + right analog stick displays."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self._left = _StickView("L", self)
        self._right = _StickView("R", self)
        layout.addWidget(self._left)
        layout.addWidget(self._right)

    def update_from_state(self, state: ControllerState):
        with state.lock:
            lx, ly = state.left_stick_x, state.left_stick_y
            rx, ry = state.right_stick_x, state.right_stick_y
        self._left.set_position(lx, ly)
        self._right.set_position(rx, ry)
