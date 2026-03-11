"""Button and D-pad state indicator widget."""

from __future__ import annotations

import math
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QFont, QPen, QBrush, QPainterPath
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QSizePolicy

from dualshock.controller.state import ControllerState


# PlayStation-signature button colours
_COLORS = {
    "btn_cross": QColor(100, 150, 255),       # blue
    "btn_circle": QColor(255, 80, 80),         # red
    "btn_square": QColor(230, 100, 230),       # pink
    "btn_triangle": QColor(80, 220, 130),      # green
    "btn_l1": QColor(200, 200, 200),
    "btn_r1": QColor(200, 200, 200),
    "btn_l2": QColor(200, 200, 200),
    "btn_r2": QColor(200, 200, 200),
    "btn_l3": QColor(200, 200, 200),
    "btn_r3": QColor(200, 200, 200),
    "btn_create": QColor(180, 180, 180),
    "btn_options": QColor(180, 180, 180),
    "btn_ps": QColor(70, 130, 230),
    "btn_mute": QColor(255, 170, 60),
    "btn_touchpad": QColor(160, 160, 160),
}

_LABELS = {
    "btn_cross": "✕",
    "btn_circle": "○",
    "btn_square": "□",
    "btn_triangle": "△",
    "btn_l1": "L1",
    "btn_r1": "R1",
    "btn_l2": "L2",
    "btn_r2": "R2",
    "btn_l3": "L3",
    "btn_r3": "R3",
    "btn_create": "Create",
    "btn_options": "Options",
    "btn_ps": "PS",
    "btn_mute": "Mute",
    "btn_touchpad": "TP",
}


class ButtonPanelWidget(QWidget):
    """Draws face buttons, bumpers, and auxiliary buttons as labelled indicators."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(160, 140)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._state: dict[str, bool] = {k: False for k in _LABELS}
        self._dpad: dict[str, bool] = {
            "btn_up": False, "btn_down": False,
            "btn_left": False, "btn_right": False,
        }

    def update_from_state(self, state: ControllerState):
        with state.lock:
            for k in self._state:
                self._state[k] = getattr(state, k, False)
            for k in self._dpad:
                self._dpad[k] = getattr(state, k, False)
        self.update()

    # ---- painting ---------------------------------------------------

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        # Use a smaller font that adapts to widget size
        font = QFont("Segoe UI", max(8, int(min(w, h) / 28)))
        p.setFont(font)

        # --- layout regions ---
        # Face buttons (right cluster) – arranged like a DualSense diamond
        face_cx, face_cy = int(w * 0.72), int(h * 0.38)
        face_r = int(min(w, h) * 0.065)
        face_spacing = face_r * 2.6
        face_positions = {
            "btn_triangle": (face_cx, face_cy - face_spacing * 0.5),
            "btn_cross":    (face_cx, face_cy + face_spacing * 0.5),
            "btn_square":   (face_cx - face_spacing * 0.5, face_cy),
            "btn_circle":   (face_cx + face_spacing * 0.5, face_cy),
        }
        for key, (cx, cy) in face_positions.items():
            self._draw_button(p, cx, cy, face_r, key)

        # D-pad (left cluster) – arrows
        dpad_cx, dpad_cy = int(w * 0.22), int(h * 0.38)
        dpad_size = int(min(w, h) * 0.065)
        self._draw_dpad(p, dpad_cx, dpad_cy, dpad_size)

        # Bumpers row
        bump_y = int(h * 0.09)
        bump_w_sz = int(w * 0.14)
        bump_h_sz = int(h * 0.08)
        self._draw_rect_btn(p, int(w * 0.13), bump_y, bump_w_sz, bump_h_sz, "btn_l1")
        self._draw_rect_btn(p, int(w * 0.73), bump_y, bump_w_sz, bump_h_sz, "btn_r1")

        # Trigger indicators (digital)
        trig_y = bump_y + bump_h_sz + int(h * 0.02)
        self._draw_rect_btn(p, int(w * 0.13), trig_y, bump_w_sz, bump_h_sz, "btn_l2")
        self._draw_rect_btn(p, int(w * 0.73), trig_y, bump_w_sz, bump_h_sz, "btn_r2")

        # Stick clicks
        stick_y = int(h * 0.70)
        sr = int(min(w, h) * 0.05)
        self._draw_button(p, int(w * 0.30), stick_y, sr, "btn_l3")
        self._draw_button(p, int(w * 0.70), stick_y, sr, "btn_r3")

        # Auxiliary row
        aux_y = int(h * 0.88)
        aux_r = int(min(w, h) * 0.04)
        aux_spacing = w / 6
        for i, key in enumerate(["btn_create", "btn_touchpad", "btn_ps", "btn_mute", "btn_options"]):
            cx = int(aux_spacing * (i + 0.5) + w * 0.04)
            self._draw_button(p, cx, aux_y, aux_r, key)

        p.end()

    def _draw_button(self, p: QPainter, cx: float, cy: float, r: int, key: str):
        pressed = self._state.get(key, False)
        color = _COLORS.get(key, QColor(180, 180, 180))
        if pressed:
            p.setBrush(QBrush(color))
            p.setPen(QPen(color.darker(130), 2))
        else:
            p.setBrush(QBrush(QColor(50, 50, 55)))
            p.setPen(QPen(QColor(90, 90, 95), 1.5))
        p.drawEllipse(QPointF(cx, cy), r, r)

        # Label
        text_color = QColor(20, 20, 20) if pressed else QColor(160, 160, 160)
        p.setPen(text_color)
        label = _LABELS.get(key, "")
        rect = QRectF(cx - r, cy - r, r * 2, r * 2)
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)

    def _draw_rect_btn(self, p: QPainter, x: int, y: int, w: int, h: int, key: str):
        pressed = self._state.get(key, False)
        color = _COLORS.get(key, QColor(180, 180, 180))
        if pressed:
            p.setBrush(QBrush(color))
            p.setPen(QPen(color.darker(130), 2))
        else:
            p.setBrush(QBrush(QColor(50, 50, 55)))
            p.setPen(QPen(QColor(90, 90, 95), 1.5))
        p.drawRoundedRect(x, y, w, h, 6, 6)

        text_color = QColor(20, 20, 20) if pressed else QColor(160, 160, 160)
        p.setPen(text_color)
        p.drawText(QRectF(x, y, w, h), Qt.AlignmentFlag.AlignCenter, _LABELS.get(key, ""))

    def _draw_dpad(self, p: QPainter, cx: int, cy: int, size: int):
        """Draw 4 directional arrows as a cross-shaped D-pad."""
        directions = {
            "btn_up":    (0, -1),
            "btn_down":  (0, 1),
            "btn_left":  (-1, 0),
            "btn_right": (1, 0),
        }
        arm_len = size * 2.4
        arm_w = size * 0.9

        for key, (dx, dy) in directions.items():
            pressed = self._dpad.get(key, False)
            if pressed:
                p.setBrush(QBrush(QColor(220, 220, 220)))
                p.setPen(QPen(QColor(255, 255, 255), 1.5))
            else:
                p.setBrush(QBrush(QColor(60, 60, 65)))
                p.setPen(QPen(QColor(90, 90, 95), 1.5))

            # Rectangle arm
            if dx != 0:
                rx = cx + (dx * arm_w * 0.5) if dx > 0 else cx - arm_len + arm_w * 0.5
                ry = cy - arm_w / 2
                rw = arm_len - arm_w * 0.5
                rh = arm_w
                if dx < 0:
                    rx = cx - arm_len + arm_w * 0.1
                    rw = arm_len - arm_w * 0.1
                else:
                    rx = cx + arm_w * 0.1
                    rw = arm_len - arm_w * 0.1
            else:
                rx = cx - arm_w / 2
                ry = cy + (dy * arm_w * 0.5) if dy > 0 else cy - arm_len + arm_w * 0.5
                rw = arm_w
                rh = arm_len - arm_w * 0.5
                if dy < 0:
                    ry = cy - arm_len + arm_w * 0.1
                    rh = arm_len - arm_w * 0.1
                else:
                    ry = cy + arm_w * 0.1
                    rh = arm_len - arm_w * 0.1

            p.drawRoundedRect(QRectF(rx, ry, rw, rh), 3, 3)

        # Center square
        p.setBrush(QBrush(QColor(55, 55, 60)))
        p.setPen(Qt.PenStyle.NoPen)
        half = arm_w / 2
        p.drawRect(QRectF(cx - half, cy - half, arm_w, arm_w))
