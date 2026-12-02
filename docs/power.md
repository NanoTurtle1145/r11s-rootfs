# 电源管理：为什么屏蔽 suspend

## 问题

R11st 上 Plasma Mobile 空闲/锁屏后，`org_kde_powerdevil` 会向 systemd-logind
发起 suspend，系统进入 s2idle：

```
systemd-logind: suspend requested from client PID 1103 ('org_kde_powerde')
systemd-logind: The system will suspend now!
kernel: PM: suspend entry (s2idle)
```

但 mainline sdm660 的 s2idle 唤醒不走（屏幕黑、WiFi 断、按键无响应），
表现上就是「手机锁屏后自己关机」。

## 处理

屏蔽所有睡眠 target（systemd 会拒绝 logind 的 suspend 请求）：

```sh
systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target
```

验证：

```sh
systemctl suspend
# Call to Suspend failed: Access denied
```

屏幕仍会按 Plasma 的空闲设置关闭（省电），但系统保持运行、WiFi 不掉，
不会出现「锁屏=关机」。

## 说明

- 这是 R11st mainline 的已知限制，不是 Plasma 的 bug
- 以后如果 s2idle 唤醒被修好，可以 `systemctl unmask ...` 恢复
- 测试镜像 `r11s-arch-rootfs.tar.zst` 里已经默认屏蔽
