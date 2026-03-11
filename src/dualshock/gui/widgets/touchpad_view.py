"""Touchpad finger position visualization."""

from __future__ import annotations

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont
from PySide6.QtWidgets import QWidget, QSizePolicy

from dualshock.controller.state import ControllerState

# DualSense touchpad resolution
_TP_W = 1920
_TP_H = 1080


class TouchpadViewWidget(QWidget):
    """Draws a scaled touchpad rectangle with up to 2 touch points."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._t1_active = False
        self._t1_x = 0
        self._t1_y = 0
        self._t2_active = False
        self._t2_x = 0
        self._t2_y = 0
        self.setMinimumSize(100, 60)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def update_from_state(self, state: ControllerState):
        with state.lock:
            self._t1_active = state.touch1_active
            self._t1_x = state.touch1_x
            self._t1_y = state.touch1_y
            self._t2_active = state.touch2_active
            self._t2_x = state.touch2_x
            self._t2_y = state.touch2_y
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        # Compute pad rect (16:9 aspect, centered, with margin)
        margin = 8
        avail_w = w - margin * 2
        avail_h = h - margin * 2 - 20  # room for text
        aspect = _TP_W / _TP_H
        if avail_w / avail_h > aspect:
            pad_h = avail_h
            pad_w = pad_h * aspect
        else:
            pad_w = avail_w
            pad_h = pad_w / aspect
        pad_x = (w - pad_w) / 2
        pad_y = margin

        # Pad background
        p.setPen(QPen(QColor(90, 90, 95), 1.5))
        p.setBrush(QBrush(QColor(45, 45, 50)))
        p.drawRoundedRect(QRectF(pad_x, pad_y, pad_w, pad_h), 10, 10)

        # Touch points
        for active, tx, ty, color_name in [
            (self._t1_active, self._t1_x, self._t1_y, QColor(100, 200, 255)),
            (self._t2_active, self._t2_x, self._t2_y, QColor(255, 150, 100)),
        ]:
            if active:
                sx = pad_x + (tx / _TP_W) * pad_w
                sy = pad_y + (ty / _TP_H) * pad_h
                dot_r = max(6, pad_h * 0.08)

                # Glow
                p.setPen(Qt.PenStyle.NoPen)
                glow = QColor(color_name)
                glow.setAlpha(40)
                p.setBrush(QBrush(glow))
                p.drawEllipse(QPointF(sx, sy), dot_r * 2.2, dot_r * 2.2)

                # Dot
                p.setBrush(QBrush(color_name))
                p.setPen(QPen(color_name.lighter(140), 1))
                p.drawEllipse(QPointF(sx, sy), dot_r, dot_r)

        # Status text
        font = QFont("Segoe UI", max(8, int(min(w, h) / 16)))
        p.setFont(font)
        p.setPen(QColor(160, 160, 165))
        parts = []
        if self._t1_active:
            parts.append(f"T1({self._t1_x}, {self._t1_y})")
        if self._t2_active:
            parts.append(f"T2({self._t2_x}, {self._t2_y})")
        if not parts:
            parts.append("No touch")
        text = "  ".join(parts)
        p.drawText(
            QRectF(0, pad_y + pad_h + 2, w, 18),
            Qt.AlignmentFlag.AlignCenter,
            text,
        )
        p.end()
