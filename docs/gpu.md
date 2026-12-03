# GPU：Adreno 512 软件渲染 / 固件被 park 的问题

## 症状

- Plasma 突然变卡、动画像幻灯片
- `qdbus6 org.kde.KWin /KWin supportInformation` 显示：

```
OpenGL renderer string: llvmpipe (LLVM 23.1.5, 128 bits)
```

- dmesg 反复出现：

```
adreno_request_fw: *ERROR* failed to load a530_pm4.fw
```

## 根因

早期做 GPU 调试时装的 `r11s-gpu-fault-guard.service`（安全网：检测到 GPU fault
就 park 掉 Adreno 固件、停掉桌面，避免 watchdog 重启循环）有两个设计缺陷：

1. 用 `dmesg -w` 读**整个环形缓冲区**，历史里那条旧 fault 会被每次都匹配到
2. 触发后把 `/lib/firmware/qcom/a530_{pm4,pfp}.fw`、`a512_zap.*` 移到
   `/var/lib/r11s/gpu-fault-guard/`，然后服务无限重启循环

结果：固件被移走后再也没恢复，所有 GPU 初始化都失败，KWin 回退到 llvmpipe。

## 修复（已在 2026-12 处理）

```sh
# 1. 停掉并移除 guard（overlay 中也已删除）
rm /etc/systemd/system/r11s-gpu-fault-guard.service
rm /usr/lib/r11s/gpu-fault-guard.sh
systemctl daemon-reload
systemctl mask r11s-gpu-fault-guard.service

# 2. 恢复固件
mv /var/lib/r11s/gpu-fault-guard/a530_pm4.fw /lib/firmware/qcom/
mv /var/lib/r11s/gpu-fault-guard/a530_pfp.fw /lib/firmware/qcom/
mv /var/lib/r11s/gpu-fault-guard/a512_zap.* /lib/firmware/qcom/

# 3. 重启会话（kill kwin 后 SDDM 自动重登）
pkill -x kwin_wayland
```

验证：

```sh
qdbus6 org.kde.KWin /KWin supportInformation | grep "OpenGL renderer"
# OpenGL renderer string: FD512
```

## 备注

- 固件文件列表：`a530_pm4.fw`、`a530_pfp.fw`、`a512_zap.{mdt,b00,b01,b02,elf}`、
  `a530_gpmu.fw2`
- GPU devfreq 最高档 588MHz 本身没有问题，问题只在固件被移走
