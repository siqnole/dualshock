"""Thread-safe snapshot of all controller state."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Optional

import numpy as np


@dataclass
class ControllerState:
    """A thread-safe snapshot of every DualSense input/sensor value.

    Updated from the controller's background HID thread via callbacks;
    read by the GUI thread via the lock.
    """

    lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    # -- Digital buttons (True = pressed) --
    btn_cross: bool = False
    btn_circle: bool = False
    btn_square: bool = False
    btn_triangle: bool = False
    btn_l1: bool = False
    btn_r1: bool = False
    btn_l2: bool = False
    btn_r2: bool = False
    btn_l3: bool = False
    btn_r3: bool = False
    btn_up: bool = False
    btn_down: bool = False
    btn_left: bool = False
    btn_right: bool = False
    btn_create: bool = False
    btn_options: bool = False
    btn_ps: bool = False
    btn_mute: bool = False
    btn_touchpad: bool = False

    # -- Analog sticks (normalized -1.0 … 1.0) --
    left_stick_x: float = 0.0
    left_stick_y: float = 0.0
    right_stick_x: float = 0.0
    right_stick_y: float = 0.0

    # -- Analog triggers (normalized 0.0 … 1.0) --
    left_trigger: float = 0.0
    right_trigger: float = 0.0

    # -- Gyroscope (raw int16) --
    gyro_x: int = 0
    gyro_y: int = 0
    gyro_z: int = 0

    # -- Accelerometer (raw int16) --
    accel_x: int = 0
    accel_y: int = 0
    accel_z: int = 0

    # -- Orientation (degrees) --
    orientation_pitch: float = 0.0
    orientation_roll: float = 0.0
    orientation_yaw: Optional[float] = None

    # -- Touchpad --
    touch1_active: bool = False
    touch1_x: int = 0
    touch1_y: int = 0
    touch2_active: bool = False
    touch2_x: int = 0
    touch2_y: int = 0

    # -- Battery --
    battery_percent: float = 0.0
    battery_charging: bool = False
    battery_full: bool = False

    # -- Motion history ring buffers (written here for chart widget) --
    HISTORY_LEN: int = field(default=500, repr=False)
    gyro_history: Optional[np.ndarray] = field(default=None, repr=False)
    accel_history: Optional[np.ndarray] = field(default=None, repr=False)
    _history_idx: int = field(default=0, repr=False)

    def __post_init__(self):
        self.gyro_history = np.zeros((self.HISTORY_LEN, 3), dtype=np.float32)
        self.accel_history = np.zeros((self.HISTORY_LEN, 3), dtype=np.float32)

    # ----- helpers -----

    def push_motion_sample(self):
        """Append current gyro/accel to the ring buffers (call while holding lock)."""
        idx = self._history_idx % self.HISTORY_LEN
        self.gyro_history[idx] = [self.gyro_x, self.gyro_y, self.gyro_z]
        self.accel_history[idx] = [self.accel_x, self.accel_y, self.accel_z]
        self._history_idx += 1

    def get_gyro_history(self) -> np.ndarray:
        """Return the ring buffer contents in chronological order (copy)."""
        return self._ordered_history(self.gyro_history)

    def get_accel_history(self) -> np.ndarray:
        return self._ordered_history(self.accel_history)

    def _ordered_history(self, buf: np.ndarray) -> np.ndarray:
        n = min(self._history_idx, self.HISTORY_LEN)
        if n < self.HISTORY_LEN:
            return buf[:n].copy()
        start = self._history_idx % self.HISTORY_LEN
        return np.concatenate([buf[start:], buf[:start]]).copy()
