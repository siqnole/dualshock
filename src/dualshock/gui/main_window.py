"""Main application window — organizes all widgets into a dashboard layout."""

from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QGridLayout, QVBoxLayout, QHBoxLayout,
    QLabel, QScrollArea, QSplitter, QFrame, QSizePolicy,
)
from PySide6.QtGui import QFont

from dualshock.controller.manager import ControllerManager
from dualshock.gui.widgets.button_panel import ButtonPanelWidget
from dualshock.gui.widgets.stick_widget import StickWidget
from dualshock.gui.widgets.trigger_bar import TriggerBarWidget
from dualshock.gui.widgets.motion_chart import MotionChartWidget
from dualshock.gui.widgets.orientation_view import OrientationViewWidget
from dualshock.gui.widgets.touchpad_view import TouchpadViewWidget
from dualshock.gui.controls.haptic_panel import HapticPanelWidget
from dualshock.gui.controls.lightbar_picker import LightbarPickerWidget
from dualshock.gui.controls.led_battery import LedBatteryWidget


_STYLE = """
QMainWindow, QWidget {
    background-color: #1e1e22;
    color: #d0d0d5;
}
QLabel {
    color: #b0b0b5;
}
QSlider::groove:horizontal {
    background: #3a3a40;
    height: 6px;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #6ec6ff;
    width: 14px;
    margin: -4px 0;
    border-radius: 7px;
}
QComboBox {
    background: #2a2a2f;
    color: #d0d0d5;
    border: 1px solid #555;
    border-radius: 4px;
    padding: 3px 6px;
}
QComboBox::drop-down { border: none; }
QPushButton {
    background: #3a3a45;
    color: #d0d0d5;
    border: 1px solid #555;
    border-radius: 4px;
    padding: 4px 10px;
}
QPushButton:hover {
    background: #4a4a55;
}
QPushButton:pressed {
    background: #5a5a65;
}
"""


class MainWindow(QMainWindow):
    """Top-level window for the DualSense visualization dashboard."""

    def __init__(self, manager: ControllerManager):
        super().__init__()
        self._manager = manager
        self.setWindowTitle("DualSense Controller Dashboard")
        self.setMinimumSize(640, 480)
        self.resize(1200, 800)
        self.setStyleSheet(_STYLE)

        # ---- create widgets ----
        self._buttons = ButtonPanelWidget()
        self._sticks = StickWidget()
        self._triggers = TriggerBarWidget()
        self._motion = MotionChartWidget()
        self._orientation = OrientationViewWidget()
        self._touchpad = TouchpadViewWidget()
        self._haptic = HapticPanelWidget()
        self._lightbar = LightbarPickerWidget()
        self._led_battery = LedBatteryWidget()

        # Wire control callbacks
        self._haptic.set_callbacks(manager.set_left_rumble, manager.set_right_rumble)
        self._lightbar.set_callback(manager.set_lightbar_color)
        self._led_battery.set_manager(manager)

        # ---- layout ----
        # Use a scroll area so the dashboard remains usable even when very small
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        self.setCentralWidget(scroll)

        central = QWidget()
        scroll.setWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        # Title
        title = QLabel("DualSense Live Dashboard")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #e0e0e5; padding: 4px;")
        title.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        root.addWidget(title)

        # ---- Top row: Buttons | Sticks | Triggers ----
        top_row = QHBoxLayout()
        top_row.setSpacing(6)
        top_row.addWidget(self._section("Buttons & D-Pad", self._buttons), 4)
        top_row.addWidget(self._section("Analog Sticks", self._sticks), 3)
        top_row.addWidget(self._section("Triggers", self._triggers), 1)
        root.addLayout(top_row, 3)

        # ---- Middle row: Motion charts | Orientation ----
        mid_row = QHBoxLayout()
        mid_row.setSpacing(6)
        mid_row.addWidget(self._section("Motion Sensors", self._motion), 5)
        mid_row.addWidget(self._section("Orientation", self._orientation), 2)
        root.addLayout(mid_row, 3)

        # ---- Bottom row: Touchpad | Controls ----
        bot_row = QHBoxLayout()
        bot_row.setSpacing(6)
        bot_row.addWidget(self._section("Touchpad", self._touchpad), 3)

        controls_col = QVBoxLayout()
        controls_col.setSpacing(4)
        controls_col.addWidget(self._haptic)
        controls_col.addWidget(self._lightbar)
        controls_col.addWidget(self._led_battery)
        controls_col.addStretch()

        controls_frame = QFrame()
        controls_frame.setLayout(controls_col)
        controls_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        bot_row.addWidget(controls_frame, 3)
        root.addLayout(bot_row, 2)

        # ---- 60 fps refresh timer ----
        self._timer = QTimer(self)
        self._timer.setInterval(16)  # ~60 fps
        self._timer.timeout.connect(self._refresh)
        self._timer.start()

    # ------------------------------------------------------------------

    def _refresh(self):
        """Called at ~60 fps — read shared state and update all widgets."""
        state = self._manager.state
        self._buttons.update_from_state(state)
        self._sticks.update_from_state(state)
        self._triggers.update_from_state(state)
        self._motion.update_from_state(state)
        self._orientation.update_from_state(state)
        self._touchpad.update_from_state(state)
        self._led_battery.update_from_state(state)

    # ------------------------------------------------------------------

    @staticmethod
    def _section(title: str, widget: QWidget) -> QFrame:
        """Wrap *widget* in a titled frame."""
        frame = QFrame()
        frame.setFrameShape(QFrame.Shape.StyledPanel)
        frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        frame.setStyleSheet(
            "QFrame { border: 1px solid #3a3a40; border-radius: 6px; "
            "background-color: #252528; }"
        )
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(6, 4, 6, 6)
        layout.setSpacing(2)
        lbl = QLabel(title)
        lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        lbl.setStyleSheet("color: #8899aa; border: none; background: transparent;")
        lbl.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        layout.addWidget(lbl)
        widget.setStyleSheet("border: none; background: transparent;")
        widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(widget, 1)
        return frame

    def closeEvent(self, event):
        self._timer.stop()
        self._manager.deactivate()
        event.accept()
