"""Optional gyroscope / accelerometer bias calibration."""

from __future__ import annotations

import time
import threading
from dataclasses import dataclass, field


@dataclass
class CalibrationData:
    gyro_bias: tuple[float, float, float] = (0.0, 0.0, 0.0)
    accel_bias: tuple[float, float, float] = (0.0, 0.0, 0.0)
    done: bool = False


class Calibrator:
    """Collects N samples while the controller is still and computes bias offsets."""

    def __init__(self, duration_s: float = 2.0):
        self._duration = duration_s
        self._gyro_samples: list[tuple[int, int, int]] = []
        self._accel_samples: list[tuple[int, int, int]] = []
        self._start_time: float | None = None
        self._lock = threading.Lock()
        self.result = CalibrationData()

    @property
    def is_running(self) -> bool:
        return self._start_time is not None and not self.result.done

    def start(self):
        with self._lock:
            self._gyro_samples.clear()
            self._accel_samples.clear()
            self._start_time = time.monotonic()
            self.result = CalibrationData()

    def feed(self, gx: int, gy: int, gz: int, ax: int, ay: int, az: int):
        """Feed a raw motion sample. Call from the HID thread."""
        with self._lock:
            if self._start_time is None or self.result.done:
                return
            elapsed = time.monotonic() - self._start_time
            if elapsed > self._duration:
                self._finalize()
                return
            self._gyro_samples.append((gx, gy, gz))
            self._accel_samples.append((ax, ay, az))

    def _finalize(self):
        n = len(self._gyro_samples)
        if n == 0:
            self.result.done = True
            return
        gx = sum(s[0] for s in self._gyro_samples) / n
        gy = sum(s[1] for s in self._gyro_samples) / n
        gz = sum(s[2] for s in self._gyro_samples) / n
        ax = sum(s[0] for s in self._accel_samples) / n
        ay = sum(s[1] for s in self._accel_samples) / n
        az = sum(s[2] for s in self._accel_samples) / n
        self.result = CalibrationData(
            gyro_bias=(gx, gy, gz),
            accel_bias=(ax, ay, az),
            done=True,
        )

    @property
    def progress(self) -> float:
        """0.0 – 1.0 progress."""
        if self._start_time is None:
            return 0.0
        if self.result.done:
            return 1.0
        return min(1.0, (time.monotonic() - self._start_time) / self._duration)
