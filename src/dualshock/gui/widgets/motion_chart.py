"""Real-time gyroscope and accelerometer time-series charts using pyqtgraph."""

from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtWidgets import QWidget, QVBoxLayout, QSizePolicy

from dualshock.controller.state import ControllerState

# Axis colours
_AXIS_COLORS = [
    (255, 80, 80),   # X — red
    (80, 220, 80),   # Y — green
    (80, 130, 255),  # Z — blue
]
_AXIS_LABELS = ["X", "Y", "Z"]


class MotionChartWidget(QWidget):
    """Two stacked live line-charts: gyroscope (top) and accelerometer (bottom)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(200, 120)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        pg.setConfigOptions(antialias=True, background="#1e1e22", foreground="#b0b0b5")

        # --- Gyroscope plot ---
        self._gyro_pw = pg.PlotWidget(title="Gyroscope")
        self._gyro_pw.setLabel("left", "raw")
        self._gyro_pw.setLabel("bottom", "samples")
        self._gyro_pw.showGrid(x=True, y=True, alpha=0.15)
        self._gyro_pw.addLegend(offset=(60, 10))
        self._gyro_curves = []
        for i, (color, label) in enumerate(zip(_AXIS_COLORS, _AXIS_LABELS)):
            curve = self._gyro_pw.plot(pen=pg.mkPen(color=color, width=1.5), name=label)
            self._gyro_curves.append(curve)
        layout.addWidget(self._gyro_pw)

        # --- Accelerometer plot ---
        self._accel_pw = pg.PlotWidget(title="Accelerometer")
        self._accel_pw.setLabel("left", "raw")
        self._accel_pw.setLabel("bottom", "samples")
        self._accel_pw.showGrid(x=True, y=True, alpha=0.15)
        self._accel_pw.addLegend(offset=(60, 10))
        self._accel_curves = []
        for i, (color, label) in enumerate(zip(_AXIS_COLORS, _AXIS_LABELS)):
            curve = self._accel_pw.plot(pen=pg.mkPen(color=color, width=1.5), name=label)
            self._accel_curves.append(curve)
        layout.addWidget(self._accel_pw)

    def update_from_state(self, state: ControllerState):
        with state.lock:
            gyro = state.get_gyro_history()
            accel = state.get_accel_history()

        if len(gyro) > 0:
            for i, curve in enumerate(self._gyro_curves):
                curve.setData(gyro[:, i])
        if len(accel) > 0:
            for i, curve in enumerate(self._accel_curves):
                curve.setData(accel[:, i])
