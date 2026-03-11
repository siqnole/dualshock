#!/usr/bin/env bash
# Install udev rules for DualSense controller access without root.
set -euo pipefail

RULES_SRC="$(dirname "$0")/../res/70-dualsense.rules"
RULES_DST="/etc/udev/rules.d/70-dualsense.rules"

if [[ $EUID -ne 0 ]]; then
    echo "This script must be run as root (sudo)."
    exit 1
fi

cp "$RULES_SRC" "$RULES_DST"
chmod 644 "$RULES_DST"
udevadm control --reload-rules
udevadm trigger

echo "udev rules installed to $RULES_DST and reloaded."
echo "Please re-plug your DualSense controller."
