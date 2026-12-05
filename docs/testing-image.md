# 测试镜像（Arch + Plasma Mobile）

Release: <https://github.com/NanoTurtle1145/r11s-rootfs/releases/tag/v0.1.0-arch-plasma>

| 资产 | 大小 | 说明 |
|---|---|---|
| `boot-r11s-test.img` | 15 MB | boot 镜像（内核 + dtb + initramfs） |
| `r11s-arch-rootfs.tar.gz` | 1.6 GB | Arch + Plasma Mobile rootfs（gzip，TWRP 可直接解包） |
| `r11s-busybox-arm64` | 1.1 MB | TWRP 里解包用的静态 busybox |
| `twrp-r11s.img` | 64 MB | TWRP recovery（仅安装用） |
| `r11s-kernel-bundle.tar.zst` | 158 MB | 内核开发包（刷机不需要） |

> rootfs 只提供 **tar.gz**，不再用 zst 打包（Windows + TWRP 的 tar 不支持 zstd）。

## Windows 刷写（fastboot + TWRP adb shell）

```bat
:: fastboot 模式（关机后音量下+电源）
fastboot flash boot boot-r11s-test.img
fastboot boot twrp-r11s.img

:: TWRP 里
adb push r11s-arch-rootfs.tar.gz /data/
adb push r11s-busybox-arm64 /tmp/busybox
adb shell
```

```sh
chmod +x /tmp/busybox
cd /data
/tmp/busybox tar -xzf r11s-arch-rootfs.tar.gz
sync
```

TWRP 里先把 Data 格式化为 ext4（Wipe → Advanced Wipe → Data → Change File System → ext4）。

开机自动进 Plasma Mobile：`r11s` / `r11s`；控制台 `root` / `r11s`。
WiFi 在快捷设置里连；触摸反向 `/root/touch-fix.sh on`。

校验：

```sh
sha256sum -c SHA256SUMS
```
