#!/bin/bash
# Run with: sudo bash ~/Projects/gpu-fan/install-case-fans.sh
set -e
d=$(dirname "$(readlink -f "$0")")
echo nct6775 > /etc/modules-load.d/nct6775.conf
modprobe nct6775
install -Dm755 "$d/case-fans.py" /usr/local/lib/gpu-fan/case-fans.py
install -Dm644 "$d/case-fans.service" /etc/systemd/system/case-fans.service
systemctl daemon-reload
systemctl enable --now case-fans.service
sleep 4
systemctl status case-fans.service --no-pager | head -8
