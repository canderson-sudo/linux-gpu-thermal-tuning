#!/bin/bash
# Run with: sudo bash ~/Projects/gpu-fan/install.sh
set -e
d=$(dirname "$(readlink -f "$0")")
install -Dm755 "$d/gpu-fan.py" /usr/local/lib/gpu-fan/gpu-fan.py
install -Dm644 "$d/gpu-fan.service" /etc/systemd/system/gpu-fan.service
systemctl daemon-reload
systemctl enable --now gpu-fan.service
systemctl status gpu-fan.service --no-pager | head -8
