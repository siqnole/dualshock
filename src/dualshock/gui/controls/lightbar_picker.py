"""Lightbar RGB colour picker control with rainbow animation."""

from __future__ import annotations

import colorsys
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QColorDialog, QGroupBox,
)


class LightbarPickerWidget(QWidget):
    """RGB colour picker that sets the controller's lightbar colour, with rainbow mode."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._set_color_cb = None
        self._current_color = QColor(0, 0, 255)
        self._rainbow_hue = 0.0  # 0.0–1.0

        group = QGroupBox("Lightbar")
        group.setStyleSheet("""
            QGroupBox {
                color: #b0b0b5;
                border: 1px solid #555;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 14px;
            }
            QGroupBox::title { subcontrol-position: top center; }
        """)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(group)

        layout = QVBoxLayout(group)

        # Colour swatch
        self._swatch = QLabel()
        self._swatch.setFixedSize(60, 30)
        self._swatch.setAutoFillBackground(True)
        self._update_swatch()

        # Pick button
        self._pick_btn = QPushButton("Pick Colour")
        self._pick_btn.setFixedHeight(28)
        self._pick_btn.clicked.connect(self._on_pick)

        # Quick presets
        preset_row = QHBoxLayout()
        for name, r, g, b in [
            ("Red", 255, 0, 0),
            ("Green", 0, 255, 0),
            ("Blue", 0, 0, 255),
            ("White", 255, 255, 255),
            ("Off", 0, 0, 0),
        ]:
            btn = QPushButton(name)
            btn.setFixedHeight(24)
            btn.clicked.connect(self._make_preset_cb(r, g, b))
            preset_row.addWidget(btn)

        row = QHBoxLayout()
        row.addWidget(self._swatch)
        row.addWidget(self._pick_btn)
        layout.addLayout(row)
        layout.addLayout(preset_row)

        # Rainbow animation button
        self._rainbow_btn = QPushButton("🌈 Rainbow")
        self._rainbow_btn.setFixedHeight(28)
        self._rainbow_btn.setCheckable(True)
        self._rainbow_btn.clicked.connect(self._toggle_rainbow)
        layout.addWidget(self._rainbow_btn)

        # Rainbow timer (~30 fps colour transitions)
        self._rainbow_timer = QTimer(self)
        self._rainbow_timer.setInterval(33)
        self._rainbow_timer.timeout.connect(self._rainbow_step)

    def set_callback(self, set_color):
        """set_color(r, g, b) with int 0-255."""
        self._set_color_cb = set_color

    # --- Rainbow animation ---

    def _toggle_rainbow(self, checked: bool):
        if checked:
            self._rainbow_btn.setText("■ Stop Rainbow")
            self._pick_btn.setEnabled(False)
            self._rainbow_timer.start()
        else:
            self._rainbow_btn.setText("🌈 Rainbow")
            self._pick_btn.setEnabled(True)
            self._rainbow_timer.stop()

    def _rainbow_step(self):
        """Advance hue by a small step, convert HSV→RGB, apply."""
        self._rainbow_hue = (self._rainbow_hue + 0.008) % 1.0
        r, g, b = colorsys.hsv_to_rgb(self._rainbow_hue, 1.0, 1.0)
        ri, gi, bi = int(r * 255), int(g * 255), int(b * 255)
        self._current_color = QColor(ri, gi, bi)
        self._update_swatch()
        if self._set_color_cb:
            self._set_color_cb(ri, gi, bi)

    # --- Manual colour picking ---

    def _on_pick(self):
        color = QColorDialog.getColor(self._current_color, self, "Lightbar Colour")
        if color.isValid():
            self._current_color = color
            self._update_swatch()
            self._apply()

    def _make_preset_cb(self, r, g, b):
        def cb():
            # Stop rainbow if a preset is picked
            if self._rainbow_btn.isChecked():
                self._rainbow_btn.setChecked(False)
                self._toggle_rainbow(False)
            self._current_color = QColor(r, g, b)
            self._update_swatch()
            self._apply()
        return cb

    def _apply(self):
        if self._set_color_cb:
            c = self._current_color
            self._set_color_cb(c.red(), c.green(), c.blue())

    def _update_swatch(self):
        c = self._current_color
        self._swatch.setStyleSheet(
            f"background-color: rgb({c.red()},{c.green()},{c.blue()});"
            "border: 1px solid #888; border-radius: 4px;"
        )
