# r11s-mon — 无头模式 TUI 监控面板

纯 bash 实现的轻量监控面板，适配 R11st（Arch ARM + mainline 内核），
无第三方依赖（只用 coreutils / procps / iproute2 / iw）。

## 安装

```sh
install -m755 scripts/r11s-mon /usr/local/bin/r11s-mon
```

## 使用

```sh
r11s-mon            # 交互模式，默认 2s 刷新，q 退出，r 立即刷新
r11s-mon --once     # 只输出一帧（适合脚本/日志）
REFRESH=5 r11s-mon  # 自定义刷新间隔
```

也可以通过网页终端使用：打开 `https://r11s.nanoturtle.cn/terminal/`，
在 shell 里直接运行 `r11s-mon`。

## 显示内容

- 主机名、内核版本、运行时长
- wlan0 IP / 实时收发速率 / WiFi 信号
- CPU 使用率、load、温度、大小核当前频率与调频器
- 内存、swap、zram 压缩情况
- 磁盘占用、`/srv/http/files` 文件数
- 服务状态：nginx、openlist、ttyd、nezha-agent、openlist-tunnel
- PC（911plus）在线状态 / 延迟 / 最后在线时间（读 `/srv/http/pc-status.json`）

## 无头模式相关

- 切换无头：`systemctl disable --now sddm`（登录管理器停用后不再进 Plasma）
- 恢复桌面：`systemctl enable --now sddm`
- 无头后内存占用从 ~3GB 降到 ~900MB

## 手机屏幕直接显示（tty1）

无头模式下可以让手机屏幕常驻显示这个面板：

```sh
install -m755 scripts/r11s-console-start /usr/local/bin/r11s-console-start
cp systemd/r11s-console.service /etc/systemd/system/
systemctl disable --now getty@tty1
systemctl daemon-reload
systemctl enable --now r11s-console
```

说明：

- 使用 `--ascii` 界面（Linux 控制台字体没有中文字形）
- 启动时 `dmesg -n 1` 屏蔽内核日志刷屏（DPU cmd encoder 报警会撕屏）
- `setterm --blank 0` 防止控制台自动黑屏
- 字体优先 `sun12x22`，其次 `Lat2-Terminus16`
- 想回到登录终端：`systemctl stop r11s-console && systemctl start getty@tty1`
