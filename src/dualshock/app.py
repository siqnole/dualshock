"""Application entry point — initializes controller and launches the GUI."""

from __future__ import annotations

import logging
import sys

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import Qt

from dualshock.controller.manager import ControllerManager
from dualshock.gui.main_window import MainWindow

log = logging.getLogger("dualshock")


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    app = QApplication(sys.argv)
    app.setApplicationName("DualSense Dashboard")

    manager = ControllerManager()

    # --- Discover controller ---
    if not manager.discover():
        QMessageBox.critical(
            None,
            "DualSense Not Found",
            "No DualSense controller was detected.\n\n"
            "Please check:\n"
            "  1. The controller is connected via USB\n"
            "  2. udev rules are installed (run: sudo scripts/install_udev.sh)\n"
            "  3. Steam is not running (it may grab exclusive access)\n"
            "  4. libhidapi is installed (sudo apt install libhidapi-dev)",
        )
        sys.exit(1)

    # --- Activate controller ---
    try:
        manager.activate()
    except Exception as exc:
        QMessageBox.critical(
            None,
            "Activation Failed",
            f"Failed to activate the DualSense controller:\n\n{exc}\n\n"
            "Try re-plugging the controller and running again.",
        )
        sys.exit(1)

    # Start optional gyro calibration (non-blocking, runs in background)
    manager.calibrator.start()
    log.info("Gyro/accel calibration started — hold controller still for 2 s")

    # --- Launch GUI ---
    window = MainWindow(manager)
    window.show()

    exit_code = app.exec()
    manager.deactivate()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
