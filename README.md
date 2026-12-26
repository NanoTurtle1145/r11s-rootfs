# R11S rootfs (Debian + Arch Linux ARM)

Customization layer for running **Debian 13 (trixie)** and **Arch Linux ARM**
on the OPPO R11st (R11s series, SDM660), sharing one `userdata` partition:

```
userdata (ext4, p69)
├── /                 Debian 13 rootfs
├── /roots/arch       Arch Linux ARM rootfs
├── /roots-choice     next boot target ("debian" / "arch")
└── /arch-boot-attempts
```

This repository does **not** ship the full multi-gigabyte rootfs images. It
ships the overlay (scripts, systemd units, ALSA UCM, keyboard layout) and the
package lists, so a stock Debian/Arch arm64 rootfs can be turned into the
running system.

Companion repositories:

- [r11s-kernel](https://github.com/NanoTurtle1145/r11s-kernel) — mainline kernel (full [hardware support matrix](https://github.com/NanoTurtle1145/r11s-kernel#hardware-support))
- [r11s-uefi](https://github.com/NanoTurtle1145/r11s-uefi) — edk2-msm UEFI firmware port (full 6 GB RAM)
- [r11s-dualboot](https://github.com/NanoTurtle1145/r11s-dualboot) — boot menu,
  UEFI (edk2-msm) fixes, boot-system switcher

## Contents

```
arch/packages.txt        pacman -Qqe from the running Arch system
arch/overlay.tar.gz      /usr/local/{sbin,bin}/r11s-*, systemd units, ALSA UCM,
                         custom en_US plasma-keyboard layout
debian/packages.txt      apt-mark showmanual from the Debian system
debian/overlay.tar.gz    Debian-side r11s-* scripts + systemd units
docs/services.md         what every unit/script does
docs/setup.md            step-by-step rootfs build
```

## Quick setup

### Debian (from a Debian 13 arm64 rootfs)

```sh
# on the host, with the target rootfs mounted at $ROOT
sudo debootstrap --arch=arm64 trixie "$ROOT" http://deb.debian.org/debian

# copy overlays + install packages inside the target (chroot or first boot)
sudo cp -a debian/overlay.tar.gz "$ROOT/tmp/"
sudo chroot "$ROOT" sh -c '
  tar xzf /tmp/overlay.tar.gz -C /
  apt-get update
  xargs -a /dev/stdin apt-get install -y < /path/to/debian/packages.txt
  systemctl enable r11s-*.service
'
```

### Arch Linux ARM (from the official ALARM aarch64 rootfs)

```sh
# extract the official tarball, then inside the target:
tar xzf arch/overlay.tar.gz -C /
pacman -S --needed - < arch/packages.txt
systemctl enable r11s-adsp.service r11s-bl-bridge.service r11s-boot-confirm.service \
  r11s-gpu-fault-guard.service r11s-gpu-freq.service r11s-orientation-guard.service \
  r11s-switch.path r11s-touch-reset.service r11s-usb-reconnect.service \
  r11s-wifi-powersave.service r11s-fake-hwclock.service r11s-fake-hwclock-save.timer 2>/dev/null
```

Then install the kernel modules from
[r11s-kernel](https://github.com/NanoTurtle1145/r11s-kernel):

```sh
make INSTALL_MOD_PATH="$ROOT" modules_install
```

and flash the boot image / set up the boot menu per
[r11s-dualboot](https://github.com/NanoTurtle1145/r11s-dualboot).

## Notes

- Both rootfs must carry the **same kernel module tree**
  (`/usr/lib/modules/7.2.3-sdm660-NanoTurtle`); the boot menu shares one kernel.
- `/roots-choice` and `/arch-boot-attempts` live on the userdata root, outside
  both rootfs trees.
- The full running Debian rootfs is ~17 GB and Arch ~9 GB; publishing them as
  images is optional and not done here.
