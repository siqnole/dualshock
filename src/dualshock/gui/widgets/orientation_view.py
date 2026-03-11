"""Orientation (pitch/roll) tilt visualization widget."""

from __future__ import annotations

import math
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QTransform
from PySide6.QtWidgets import QWidget, QSizePolicy

from dualshock.controller.state import ControllerState


class OrientationViewWidget(QWidget):
    """Draws a tilting rectangle representing the controller's pitch and roll."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pitch = 0.0  # degrees
        self._roll = 0.0
        self.setMinimumSize(90, 90)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def update_from_state(self, state: ControllerState):
        with state.lock:
            self._pitch = state.orientation_pitch
            self._roll = state.orientation_roll
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2
        side = min(w, h)

        # --- Background circle (horizon reference) ---
        p.setPen(QPen(QColor(70, 70, 75), 1))
        p.setBrush(QBrush(QColor(30, 30, 35)))
        outer_r = side * 0.44
        p.drawEllipse(QPointF(cx, cy), outer_r, outer_r)

        # Horizon line (rotate by roll)
        p.save()
        p.translate(cx, cy)
        p.rotate(-self._roll)

        # Sky/ground split based on pitch
        pitch_offset = max(-outer_r, min(outer_r, self._pitch / 90.0 * outer_r))

        # Ground half
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(50, 75, 50)))
        p.setClipRegion(
            self._ellipse_region(0, 0, outer_r, pitch_offset, bottom=True)
        )
        p.drawEllipse(QPointF(0, 0), outer_r, outer_r)

        # Sky half
        p.setBrush(QBrush(QColor(40, 55, 90)))
        p.setClipRegion(
            self._ellipse_region(0, 0, outer_r, pitch_offset, bottom=False)
        )
        p.drawEllipse(QPointF(0, 0), outer_r, outer_r)
        p.setClipping(False)

        # Horizon line
        p.setPen(QPen(QColor(200, 200, 200, 180), 1.5))
        p.drawLine(QPointF(-outer_r, pitch_offset), QPointF(outer_r, pitch_offset))

        # Pitch indicator lines (every 15°)
        p.setPen(QPen(QColor(150, 150, 155, 100), 0.8))
        font = QFont("Segoe UI", max(7, int(side / 28)))
        p.setFont(font)
        for angle in range(-75, 76, 15):
            if angle == 0:
                continue
            y = pitch_offset - angle / 90.0 * outer_r
            if abs(y) > outer_r:
                continue
            line_half = outer_r * 0.2
            p.drawLine(QPointF(-line_half, y), QPointF(line_half, y))
            p.setPen(QColor(140, 140, 145, 120))
            p.drawText(QPointF(line_half + 4, y + 4), f"{angle}°")
            p.setPen(QPen(QColor(150, 150, 155, 100), 0.8))

        p.restore()

        # --- Center reticle (fixed) ---
        p.setPen(QPen(QColor(255, 200, 50), 2))
        arm = side * 0.06
        p.drawLine(QPointF(cx - arm, cy), QPointF(cx - arm * 0.3, cy))
        p.drawLine(QPointF(cx + arm * 0.3, cy), QPointF(cx + arm, cy))
        p.drawLine(QPointF(cx, cy - arm * 0.3), QPointF(cx, cy + arm * 0.3))

        # --- Text readout ---
        font = QFont("Segoe UI", max(8, int(side / 22)))
        p.setFont(font)
        p.setPen(QColor(180, 180, 185))
        p.drawText(
            QRectF(0, h - 22, w, 20),
            Qt.AlignmentFlag.AlignCenter,
            f"Pitch {self._pitch:+.1f}°   Roll {self._roll:+.1f}°",
        )
        p.end()

    # -----------------------------------------------------------------

    @staticmethod
    def _ellipse_region(cx, cy, r, split_y, bottom: bool):
        """Create a QRegion that is either the top or bottom half of the ellipse,
        split at a horizontal line at *split_y* (in local coords)."""
        from PySide6.QtGui import QPainterPath, QRegion
        path = QPainterPath()
        path.addEllipse(QPointF(cx, cy), r, r)

        clip = QPainterPath()
        big = r * 2
        if bottom:
            clip.addRect(QRectF(-big, split_y, big * 2, big * 2))
        else:
            clip.addRect(QRectF(-big, -big, big * 2, split_y + big))

        return QRegion((path & clip).toFillPolygon().toPolygon())
