#!/bin/sh
# Run inside an Arch Linux ARM (aarch64) rootfs to apply the R11S overlay.
set -e
cd "$(dirname "$0")"
tar xzf overlay.tar.gz -C /
pacman -S --needed --noconfirm - < packages.txt
for u in r11s-adsp.service r11s-bl-bridge.service r11s-boot-confirm.service \
         r11s-gpu-fault-guard.service r11s-gpu-freq.service \
         r11s-orientation-guard.service r11s-switch.path \
         r11s-touch-reset.service r11s-usb-reconnect.service \
         r11s-wifi-powersave.service r11s-fake-hwclock.service \
         r11s-fake-hwclock-save.timer; do
	[ -f "/etc/systemd/system/$u" ] && systemctl enable "$u" 2>/dev/null || true
done
depmod -a 2>/dev/null || true
echo "Arch overlay installed"
