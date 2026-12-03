# 测试镜像（预装 Arch + Plasma Mobile）

Release: <https://github.com/NanoTurtle1145/r11s-rootfs/releases/tag/v0.1.0-arch-plasma>

| 资产 | 大小 | 说明 |
|---|---|---|
| `boot-r11s-test.img` | 15 MB | boot 镜像（内核 + dtb + 单系统 initramfs） |
| `r11s-arch-rootfs.tar.zst` | 1.5 GB | Arch + Plasma Mobile + NetworkManager + 内核模块 |
| `r11s-kernel-bundle.tar.zst` | 159 MB | 内核开发包（Image.gz/dtb/config/模块） |
| `README.md` / `SHA256SUMS` | | 说明与校验 |

## 刷入

```sh
fastboot flash boot boot-r11s-test.img
# userdata (p69) 挂到 /mnt 后：
tar --zstd -xf r11s-arch-rootfs.tar.zst -C /mnt --no-same-owner
```

开机自动进 Plasma Mobile：`r11s` / `r11s`；控制台 `root` / `r11s`。
WiFi 在快捷设置里触屏连接。已屏蔽 suspend（避免 s2idle 挂起后无法唤醒）。

校验：

```sh
sha256sum -c SHA256SUMS
```
