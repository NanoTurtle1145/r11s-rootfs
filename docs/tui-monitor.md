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
