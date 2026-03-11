"""Wraps the DualSenseController lifecycle and populates a thread-safe ControllerState."""

from __future__ import annotations

import logging
from typing import Optional

from dualsense_controller import DualSenseController, Mapping
from dualsense_controller.core.state.read_state.value_type import (
    Gyroscope, Accelerometer, Orientation, TouchFinger, Battery,
)

from dualshock.controller.state import ControllerState
from dualshock.controller.calibration import Calibrator

log = logging.getLogger(__name__)


class ControllerManager:
    """Discovers, activates, and reads the DualSense controller.

    All callbacks are fired from the library's HID background thread.
    We write into *ControllerState* under its lock so the GUI thread
    can poll it safely from a QTimer.
    """

    def __init__(self):
        self.state = ControllerState()
        self.calibrator = Calibrator(duration_s=2.0)
        self._ds: Optional[DualSenseController] = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def discover(self) -> bool:
        """Return True if a DualSense is detected (does NOT activate yet)."""
        try:
            devices = DualSenseController.enumerate_devices()
            return len(devices) > 0
        except Exception as exc:
            log.warning("Device enumeration failed: %s", exc)
            return False

    def activate(self):
        """Create, register callbacks, and activate the controller."""
        self._ds = DualSenseController(
            device_index_or_device_info=0,
            mapping=Mapping.NORMALIZED,
            gyroscope_threshold=0,
            accelerometer_threshold=0,
            orientation_threshold=0,
        )
        self._register_callbacks()
        self._ds.activate()
        log.info("DualSense controller activated")

    def deactivate(self):
        if self._ds and self._ds.is_active:
            self._ds.deactivate()
            log.info("DualSense controller deactivated")

    @property
    def controller(self) -> Optional[DualSenseController]:
        return self._ds

    # ------------------------------------------------------------------
    # Rumble / lightbar / LED helpers (called from GUI thread)
    # ------------------------------------------------------------------

    def set_left_rumble(self, value: float):
        if self._ds and self._ds.is_active:
            self._ds.left_rumble.set(value)

    def set_right_rumble(self, value: float):
        if self._ds and self._ds.is_active:
            self._ds.right_rumble.set(value)

    def set_lightbar_color(self, r: int, g: int, b: int):
        if self._ds and self._ds.is_active:
            self._ds.lightbar.set_color(r, g, b)

    def set_player_leds_off(self):
        if self._ds and self._ds.is_active:
            self._ds.player_leds.set_off()

    def set_player_leds_center(self):
        if self._ds and self._ds.is_active:
            self._ds.player_leds.set_center()

    def set_player_leds_inner(self):
        if self._ds and self._ds.is_active:
            self._ds.player_leds.set_inner()

    def set_player_leds_outer(self):
        if self._ds and self._ds.is_active:
            self._ds.player_leds.set_outer()

    def set_player_leds_all(self):
        if self._ds and self._ds.is_active:
            self._ds.player_leds.set_all()

    def set_player_leds_brightness_high(self):
        if self._ds and self._ds.is_active:
            self._ds.player_leds.set_brightness_high()

    def set_player_leds_brightness_medium(self):
        if self._ds and self._ds.is_active:
            self._ds.player_leds.set_brightness_medium()

    def set_player_leds_brightness_low(self):
        if self._ds and self._ds.is_active:
            self._ds.player_leds.set_brightness_low()

    # ------------------------------------------------------------------
    # Callback registration
    # ------------------------------------------------------------------

    def _register_callbacks(self):
        assert self._ds is not None
        ds = self._ds

        # -- Digital buttons --
        button_map = {
            "btn_cross": "btn_cross",
            "btn_circle": "btn_circle",
            "btn_square": "btn_square",
            "btn_triangle": "btn_triangle",
            "btn_l1": "btn_l1",
            "btn_r1": "btn_r1",
            "btn_l2": "btn_l2",
            "btn_r2": "btn_r2",
            "btn_l3": "btn_l3",
            "btn_r3": "btn_r3",
            "btn_up": "btn_up",
            "btn_down": "btn_down",
            "btn_left": "btn_left",
            "btn_right": "btn_right",
            "btn_create": "btn_create",
            "btn_options": "btn_options",
            "btn_ps": "btn_ps",
            "btn_mute": "btn_mute",
            "btn_touchpad": "btn_touchpad",
        }
        for lib_attr, state_attr in button_map.items():
            prop = getattr(ds, lib_attr)
            prop.on_change(self._make_button_cb(state_attr))

        # -- Sticks --
        ds.left_stick_x.on_change(self._make_float_cb("left_stick_x"))  # type: ignore[arg-type]
        ds.left_stick_y.on_change(self._make_float_cb("left_stick_y"))  # type: ignore[arg-type]
        ds.right_stick_x.on_change(self._make_float_cb("right_stick_x"))  # type: ignore[arg-type]
        ds.right_stick_y.on_change(self._make_float_cb("right_stick_y"))  # type: ignore[arg-type]

        # -- Triggers --
        ds.left_trigger.on_change(self._make_float_cb("left_trigger"))  # type: ignore[arg-type]
        ds.right_trigger.on_change(self._make_float_cb("right_trigger"))  # type: ignore[arg-type]

        # -- Gyroscope --
        ds.gyroscope.on_change(self._on_gyroscope)  # type: ignore[arg-type]

        # -- Accelerometer --
        ds.accelerometer.on_change(self._on_accelerometer)  # type: ignore[arg-type]

        # -- Orientation --
        ds.orientation.on_change(self._on_orientation)  # type: ignore[arg-type]

        # -- Touchpad --
        ds.touch_finger_1.on_change(self._on_touch1)  # type: ignore[arg-type]
        ds.touch_finger_2.on_change(self._on_touch2)  # type: ignore[arg-type]

        # -- Battery --
        ds.battery.on_change(self._on_battery)  # type: ignore[arg-type]

        # -- Errors --
        ds.on_error(self._on_error)  # type: ignore[arg-type]

    # ------------------------------------------------------------------
    # Callback factories
    # ------------------------------------------------------------------

    def _make_button_cb(self, attr: str):
        def cb(value: bool):
            with self.state.lock:
                setattr(self.state, attr, value)
        return cb

    def _make_float_cb(self, attr: str):
        def cb(value: float):
            with self.state.lock:
                setattr(self.state, attr, value)
        return cb

    # ------------------------------------------------------------------
    # Sensor callbacks
    # ------------------------------------------------------------------

    def _on_gyroscope(self, gyro: Gyroscope):
        gx, gy, gz = gyro.x, gyro.y, gyro.z
        # Feed calibrator
        if self.calibrator.is_running:
            ax, ay, az = self.state.accel_x, self.state.accel_y, self.state.accel_z
            self.calibrator.feed(gx, gy, gz, ax, ay, az)
        # Apply bias
        bias = self.calibrator.result.gyro_bias
        with self.state.lock:
            self.state.gyro_x = int(gx - bias[0])
            self.state.gyro_y = int(gy - bias[1])
            self.state.gyro_z = int(gz - bias[2])
            self.state.push_motion_sample()

    def _on_accelerometer(self, accel: Accelerometer):
        ax, ay, az = accel.x, accel.y, accel.z
        bias = self.calibrator.result.accel_bias
        with self.state.lock:
            self.state.accel_x = int(ax - bias[0])
            self.state.accel_y = int(ay - bias[1])
            self.state.accel_z = int(az - bias[2])

    def _on_orientation(self, ori: Orientation):
        with self.state.lock:
            self.state.orientation_pitch = ori.pitch
            self.state.orientation_roll = ori.roll
            self.state.orientation_yaw = ori.yaw

    def _on_touch1(self, t: TouchFinger):
        with self.state.lock:
            self.state.touch1_active = t.active
            self.state.touch1_x = t.x
            self.state.touch1_y = t.y

    def _on_touch2(self, t: TouchFinger):
        with self.state.lock:
            self.state.touch2_active = t.active
            self.state.touch2_x = t.x
            self.state.touch2_y = t.y

    def _on_battery(self, bat: Battery):
        with self.state.lock:
            self.state.battery_percent = bat.level_percentage
            self.state.battery_charging = bat.charging
            self.state.battery_full = bat.full

    @staticmethod
    def _on_error(error):
        log.error("DualSense error: %s", error)
