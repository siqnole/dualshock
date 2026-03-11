"""Player LEDs and battery indicator control."""

from __future__ import annotations

import random
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QProgressBar, QGroupBox,
    QPushButton,
)

from dualshock.controller.state import ControllerState

_LED_PATTERNS = ["Off", "Center", "Inner", "Outer", "All"]


class LedBatteryWidget(QWidget):
    """Player LED selection, brightness, battery gauge, and LED cycle animation."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._manager = None
        self._cycling = False

        group = QGroupBox("LEDs & Battery")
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

        # LED pattern
        led_row = QHBoxLayout()
        led_row.addWidget(QLabel("Pattern:"))
        self._led_combo = QComboBox()
        self._led_combo.addItems(_LED_PATTERNS)
        self._led_combo.setCurrentIndex(4)
        self._led_combo.currentTextChanged.connect(self._on_led_pattern)
        led_row.addWidget(self._led_combo)
        layout.addLayout(led_row)

        # LED brightness
        bright_row = QHBoxLayout()
        bright_row.addWidget(QLabel("Brightness:"))
        self._bright_combo = QComboBox()
        self._bright_combo.addItems(["High", "Medium", "Low"])
        self._bright_combo.setCurrentIndex(0)
        self._bright_combo.currentTextChanged.connect(self._on_brightness)
        bright_row.addWidget(self._bright_combo)
        layout.addLayout(bright_row)

        # Cycle animation button
        self._cycle_btn = QPushButton("▶ Cycle LEDs")
        self._cycle_btn.setFixedHeight(28)
        self._cycle_btn.setCheckable(True)
        self._cycle_btn.clicked.connect(self._toggle_cycle)
        layout.addWidget(self._cycle_btn)

        # Cycle timer (200ms per pattern change)
        self._cycle_timer = QTimer(self)
        self._cycle_timer.setInterval(300)
        self._cycle_timer.timeout.connect(self._cycle_step)

        # Battery
        bat_row = QHBoxLayout()
        bat_row.addWidget(QLabel("Battery:"))
        self._bat_bar = QProgressBar()
        self._bat_bar.setRange(0, 100)
        self._bat_bar.setValue(0)
        self._bat_bar.setTextVisible(True)
        self._bat_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #555;
                border-radius: 4px;
                background: #2a2a2f;
                text-align: center;
                color: #ccc;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #2ecc71, stop:1 #27ae60);
                border-radius: 3px;
            }
        """)
        bat_row.addWidget(self._bat_bar)
        self._bat_status = QLabel("")
        self._bat_status.setFixedWidth(72)
        bat_row.addWidget(self._bat_status)
        layout.addLayout(bat_row)

    def set_manager(self, manager):
        """Pass the ControllerManager so we can call LED methods."""
        self._manager = manager

    def update_from_state(self, state: ControllerState):
        with state.lock:
            pct = state.battery_percent
            charging = state.battery_charging
            full = state.battery_full
        self._bat_bar.setValue(int(pct))
        if full:
            self._bat_status.setText("Full")
        elif charging:
            self._bat_status.setText("Charging")
        else:
            self._bat_status.setText("Discharging")

    # --- LED cycle animation ---

    def _toggle_cycle(self, checked: bool):
        if checked:
            self._cycling = True
            self._cycle_btn.setText("■ Stop Cycle")
            self._led_combo.setEnabled(False)
            self._cycle_timer.start()
        else:
            self._cycling = False
            self._cycle_btn.setText("▶ Cycle LEDs")
            self._led_combo.setEnabled(True)
            self._cycle_timer.stop()

    def _cycle_step(self):
        if not self._manager:
            return
        # Pick a random pattern (excluding current to ensure visible change)
        current = self._led_combo.currentText()
        choices = [p for p in _LED_PATTERNS if p != current]
        pick = random.choice(choices)
        self._led_combo.blockSignals(True)
        self._led_combo.setCurrentText(pick)
        self._led_combo.blockSignals(False)
        self._apply_led_pattern(pick)

        # Also randomly toggle brightness
        if random.random() < 0.3:
            bright = random.choice(["High", "Medium", "Low"])
            self._bright_combo.blockSignals(True)
            self._bright_combo.setCurrentText(bright)
            self._bright_combo.blockSignals(False)
            self._apply_brightness(bright)

    # --- LED pattern / brightness ---

    def _on_led_pattern(self, text: str):
        self._apply_led_pattern(text)

    def _apply_led_pattern(self, text: str):
        if not self._manager:
            return
        method = {
            "Off": self._manager.set_player_leds_off,
            "Center": self._manager.set_player_leds_center,
            "Inner": self._manager.set_player_leds_inner,
            "Outer": self._manager.set_player_leds_outer,
            "All": self._manager.set_player_leds_all,
        }.get(text)
        if method:
            method()

    def _on_brightness(self, text: str):
        self._apply_brightness(text)

    def _apply_brightness(self, text: str):
        if not self._manager:
            return
        method = {
            "High": self._manager.set_player_leds_brightness_high,
            "Medium": self._manager.set_player_leds_brightness_medium,
            "Low": self._manager.set_player_leds_brightness_low,
        }.get(text)
        if method:
            method()
