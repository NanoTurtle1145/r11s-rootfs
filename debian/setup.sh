#!/bin/sh
# Run inside a Debian 13 (trixie) arm64 rootfs to apply the R11S overlay.
set -e
cd "$(dirname "$0")"
tar xzf overlay.tar.gz -C /
apt-get update
xargs -a packages.txt apt-get install -y
for u in r11s-adsp.service r11s-bl-bridge.service r11s-gpu-fault-guard.service \
         r11s-gpu-freq.service r11s-orientation-guard.service \
         r11s-switch-request.service r11s-touch-reset.service \
         r11s-usb-reconnect.service r11s-wifi-powersave.service; do
	[ -f "/etc/systemd/system/$u" ] && systemctl enable "$u" 2>/dev/null || true
done
depmod -a 2>/dev/null || true
echo "Debian overlay installed"
