"""Haptic rumble motor control sliders."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSlider, QLabel, QPushButton, QGroupBox,
)


class HapticPanelWidget(QWidget):
    """Two sliders (0–255) for left/right rumble, plus a test-vibration button."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._set_left_cb = None
        self._set_right_cb = None

        group = QGroupBox("Haptic Rumble")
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

        # Left motor
        row_l = QHBoxLayout()
        row_l.addWidget(QLabel("L"))
        self._left_slider = QSlider(Qt.Orientation.Horizontal)
        self._left_slider.setRange(0, 255)
        self._left_slider.setValue(0)
        self._left_label = QLabel("0")
        self._left_label.setFixedWidth(30)
        row_l.addWidget(self._left_slider)
        row_l.addWidget(self._left_label)
        layout.addLayout(row_l)

        # Right motor
        row_r = QHBoxLayout()
        row_r.addWidget(QLabel("R"))
        self._right_slider = QSlider(Qt.Orientation.Horizontal)
        self._right_slider.setRange(0, 255)
        self._right_slider.setValue(0)
        self._right_label = QLabel("0")
        self._right_label.setFixedWidth(30)
        row_r.addWidget(self._right_slider)
        row_r.addWidget(self._right_label)
        layout.addLayout(row_r)

        # Test button
        self._test_btn = QPushButton("Test Vibration")
        self._test_btn.setFixedHeight(28)
        layout.addWidget(self._test_btn)

        # Connections
        self._left_slider.valueChanged.connect(self._on_left_changed)
        self._right_slider.valueChanged.connect(self._on_right_changed)
        self._test_btn.clicked.connect(self._on_test)

    def set_callbacks(self, set_left, set_right):
        """set_left(float), set_right(float) — normalized 0.0–1.0."""
        self._set_left_cb = set_left
        self._set_right_cb = set_right

    def _on_left_changed(self, value: int):
        self._left_label.setText(str(value))
        if self._set_left_cb:
            self._set_left_cb(value / 255.0)

    def _on_right_changed(self, value: int):
        self._right_label.setText(str(value))
        if self._set_right_cb:
            self._set_right_cb(value / 255.0)

    def _on_test(self):
        """Pulse both motors at ~60% for 400 ms, then stop."""
        if self._set_left_cb:
            self._set_left_cb(0.6)
        if self._set_right_cb:
            self._set_right_cb(0.6)
        QTimer.singleShot(400, self._stop_test)

    def _stop_test(self):
        if self._set_left_cb:
            self._set_left_cb(0.0)
        if self._set_right_cb:
            self._set_right_cb(0.0)
        self._left_slider.setValue(0)
        self._right_slider.setValue(0)
