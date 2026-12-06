# 当前基础设施清单（2026-12）

## 机器（3 台）

| # | 机器 | 地址 | 角色 | 运行环境 |
|---|---|---|---|---|
| 1 | **R11st**（OPPO R11s） | 192.168.0.122（家庭 WiFi） | 主力服务器 | Arch Linux ARM，rootfs 在 `/dev/mmcblk1p69[/roots/arch]`，无头模式 |
| 2 | **911plus**（PC） | 192.168.0.104（家庭 WiFi） | 开发/管理节点 | Arch Linux，桌面主机 |
| 3 | **RainYun VPS** | 23.141.172.52 | 公网入口 + 监控中心 | Debian 12（宝塔面板 nginx） |

## 服务与真实位置

| 服务 | 跑在哪 | 监听/单元 |
|---|---|---|
| nginx（站点/文件） | 手机 | `nginx.service`，80；站点根 `/srv/http` |
| OpenList | 手机 | `openlist.service`，127.0.0.1:5244；数据 `/var/lib/openlist` |
| ttyd 网页终端 | 手机 | `ttyd.service`，127.0.0.1:7681，前缀 `/terminal/` |
| 方案面板 r11s-console | 手机 tty1 | `r11s-console.service`（音量键/电源键交互） |
| Nezha agent（手机） | 手机 | `nezha-agent.service` → VPS:8008 |
| Nezha agent（PC） | PC | `systemctl --user nezha-agent` → VPS:8008 |
| SSH 反向隧道 | 手机 → VPS | `openlist-tunnel.service`（autossh） |
| Nezha Dashboard | VPS | `nezha-dashboard.service`，:8008；SQLite `/opt/nezha/data/sqlite.db` |
| 公网 nginx + TLS | VPS | 80/443，LE 证书 |
| OpenList 存储 | 手机（挂载）+ 雨云 S3 | `/本地文件`、`/r11s`（桶 `r11s`）、`/PC文件`（SFTP） |

## 域名记录（全部指向 23.141.172.52）

| 域名 | 去向 |
|---|---|
| `r11s.nanoturtle.cn` | VPS:443 → `127.0.0.1:15245` → 手机 nginx（主页/文件/OpenList/终端） |
| `r11s-panel.nanoturtle.cn` | 同上（旧记录，保留） |
| `nezha.nanoturtle.cn` | VPS:443 → `127.0.0.1:8008`（Nezha Dashboard） |
| `dsh.nanoturtle.cn` | VPS:3090（已有 DSH 服务，不属于本项目） |

DNS 托管在 `myhostadmin.net`；证书为 Let's Encrypt（上述前四个名字都有）。

## 桥接方式

1. **SSH 反向隧道（主链路）**
   手机主动连 VPS（密钥 `/root/.ssh/id_ed25519_vps`，VPS `authorized_keys` 注释 `r11s-openlist-tunnel`）：
   - `-R 127.0.0.1:15244:127.0.0.1:5244`（OpenList）
   - `-R 127.0.0.1:15245:127.0.0.1:80`（手机 nginx）
   手机没有公网入站（CGNAT），所有公网流量都经这条隧道。

2. **VPS nginx 反代 + TLS 终止**
   `r11s*` → 15245；`nezha` → 8008；LE 证书自动续期（deploy hook 复制证书并 reload）。

3. **Nezha 监控链路**
   两台机器的 agent 直连 `nezha.nanoturtle.cn:8008`（VPS UFW 放行 8008）。
   记录名（SQLite `servers` 表）：
   - id 1 `resolved-quagga` = **手机**
   - id 2 `valid-chigger` = **911plus**（停 PC agent 实测告警名即此）
   告警规则：`server offline`（30s）→ 通知组 `default` → ntfy `https://ntfy.sh/r11s-14a881b1`。

4. **OpenList ↔ PC（SFTP）**
   手机 `maoist` 用 `/opt/openlist-keys/pc_ed25519` 登录 PC `nt@192.168.0.104:22`
   （PC `authorized_keys` 注释 `openlist-pc-sftp`），挂载 `/PC文件` → `/home/nt/共享`。

5. **管理/状态链路**
   - PC → 手机 root SSH（`~/.ssh/id_ed25519`，`~/.ssh/config` 别名 `r11s`，IP 已过期，实际用 .122）
   - PC → VPS SSH（别名 `vps-dsh`，密钥 `dsh_jump_tunnel_ed25519`）
   - 手机 `pc-monitor.timer` 每 30s ping PC → `/srv/http/pc-status.json` → 主页状态卡
