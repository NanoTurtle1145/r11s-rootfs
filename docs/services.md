# Services and scripts

| Unit / script | Purpose |
|---|---|
| `r11s-boot-confirm.service` | after a successful Arch boot, resets `/arch-boot-attempts` (fallback logic in the initramfs menu) |
| `r11s-switch.path` + `-request.service` | watches `/var/lib/r11s/boot-request`, runs `r11s-switch-apply` as root to write `/roots-choice` (used by the GTK switcher) |
| `r11s-gpu-fault-guard.service` | detects Adreno firmware faults, parks `a512_zap` firmware so the kernel falls back instead of looping |
| `r11s-gpu-freq.service` | applies GPU frequency/power tuning |
| `r11s-adsp.service` | boots the ADSP (audio DSP) firmware early |
| `r11s-bl-bridge.service` | bridges backlight between wled and DSI DCS panel control |
| `r11s-orientation-guard.service` | keeps the panel orientation sane after resume |
| `r11s-touch-reset.service` | resets the RMI4 touch controller when it stops reporting |
| `r11s-usb-reconnect.service` | re-binds the USB gadget (adb/ACM) after boot |
| `r11s-wifi-powersave.service` | disables WiFi power save (WCN3990 scan/connect stability) |
| `r11s-fake-hwclock*` | saves/restores system time across reboots (no RTC battery) |
| `r11s-roots` | CLI: show/set next boot target (`debian`/`arch`) |
| `r11s-archroot` | enter the Arch rootfs from Debian (`chroot` helper) |

Audio routing needs the ALSA UCM profile in
`usr/share/alsa/ucm2/conf.d/oppo-r11s/` (included in the Arch overlay).

## KDE Plasma Mobile task switcher (Arch)

`plasma-mobile` 6.8.3 with Qt 6.12 ships a `TaskList.qml` that Qt rejects
("Type annotations on default parameters are not supported"), which breaks the
swipe-up task switcher. The fix is a one-line sed; see
`arch/fix-kwin-task-switcher.sh`.

## Virtual keyboard (Arch)

In a Plasma **desktop** session KWin must be told to use it; see
`arch/kwin-virtual-keyboard.md`.

`/usr/share/plasma/keyboard/layouts/en_US/{main.qml,symbols.qml}` in the overlay
provide a QWERTY layout with sticky **Ctrl/Alt**, **Tab/Esc**, arrow keys, a
language-switch key, and an ASCII (half-width) symbols page.


## GPU 性能模式

Plasma Mobile / KWin 合成 1080p 画面时，Adreno 512 的 `simple_ondemand` 升频太慢，
QS 下拉等动画会掉帧（dmesg 里同时伴随 `[dpu] cmdenc kickoff wait ~20-30ms`）。

安装并启用 `arch/gpu-performance.service` 把 GPU 锁在最高档 588MHz：

```sh
cp arch/gpu-performance.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now gpu-performance.service
cat /sys/class/devfreq/5000000.gpu/governor   # -> performance
```

代价是功耗略升；如需省电可改回 `simple_ondemand`（但动画会重新变卡）。


## 交换空间（zram）

6GB 物理内存下用 zram（压缩内存盘）比 swapfile 更合适：读写走内存，
没有闪存磨损，且 zstd 压缩比通常 3-5:1。

```sh
cp arch/zram-generator.conf /etc/systemd/zram-generator.conf
cp arch/99-zram.conf /etc/sysctl.d/99-zram.conf
sysctl --system
systemctl daemon-reload
systemctl start systemd-zram-setup@zram0.service
```

结果（实测）：

```
/dev/zram0  zstd  4G  →  swapon 4G，prio 100
压力测试 704MB 内存压到 ~131MB
vm.swappiness=180（zram 推荐值），vm.page-cluster=0
```

重启后由 zram-generator 自动创建，无需 enable 单元。
