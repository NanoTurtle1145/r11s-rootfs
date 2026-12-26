#!/usr/bin/env python3
"""r11s-console — R11st 无头模式 tty1 交互面板

按键:
  音量上/下  = 上/下移动选中项（调节模式下 = 增大/减小亮度）
  电源键     = 确认 / 进入调节 / 再按退出调节；危险操作需按两次确认

可在 SSH 里运行查看（自动检测 tty 宽度）。
"""
import glob
import json
import os
import select
import struct
import subprocess
import sys
import time

REFRESH = float(os.environ.get("REFRESH", "2"))
IGNORE_DEV = os.environ.get("R11S_IGNORE_DEV", "0") == "1"
W = int(os.environ.get("R11S_MON_WIDTH", "80"))


def _term_size():
    for args in (["stty", "size"],):
        try:
            with open("/dev/tty1", "rb") as tty:
                out = subprocess.run(args, stdin=tty, capture_output=True,
                                     text=True, timeout=2).stdout.split()
            if len(out) == 2:
                return int(out[1]), int(out[0])   # cols, rows
        except Exception:
            pass
    try:
        sz = os.get_terminal_size()
        return sz.columns, sz.lines
    except OSError:
        return 80, 24


COLS, ROWS = _term_size()
if COLS > 2:
    W = min(W, COLS - 2)
INNER = W - 2

KEY_VOLUMEDOWN = 114
KEY_VOLUMEUP = 115
KEY_POWER = 116
CODES = {KEY_VOLUMEDOWN: "down", KEY_VOLUMEUP: "up", KEY_POWER: "power"}
EVENT_FMT = struct.Struct("llHHi")  # struct input_event on 64-bit
KEY_NAMES = ["Brightness", "Refresh", "RestartOpenList", "Reboot", "Poweroff"]
KEY_NAMES_EN = ["Brightness", "Refresh", "RestartOpenList", "Reboot", "Poweroff"]

R = "\x1b[0m"
B = "\x1b[1m"
DIM = "\x1b[2m"
GRN = "\x1b[32m"
RED = "\x1b[31m"
YEL = "\x1b[33m"
CYA = "\x1b[36m"
REV = "\x1b[7m"

state = {"sel": 0, "adjust": False, "confirm": False, "msg": "", "msg_until": 0.0}
prev = {"rx": 0, "tx": 0, "t": 0, "cpu_total": 0, "cpu_idle": 0, "frame": 0}
cache = {"disk": "", "files": "", "frame": -10}


def sh(cmd, timeout=3):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except Exception:
        return ""


def read_file(path, default=""):
    try:
        with open(path) as f:
            return f.read().strip()
    except Exception:
        return default


def fmt_uptime(s):
    d, h, m = s // 86400, (s % 86400) // 3600, (s % 3600) // 60
    if d:
        return f"{d}d {h}h{m:02d}m"
    if h:
        return f"{h}h{m:02d}m"
    return f"{m}m{s % 60:02d}s"


def bright_files():
    out = []
    for d in glob.glob("/sys/class/backlight/*"):
        b = os.path.join(d, "brightness")
        mx = os.path.join(d, "max_brightness")
        if os.path.exists(b) and os.path.exists(mx):
            out.append((b, int(read_file(mx, "0") or 0)))
    return out


def brightness_get():
    for b, mx in bright_files():
        if mx:
            return round(100 * int(read_file(b, "0") or 0) / mx)
    return 0


def brightness_set(pct):
    pct = max(5, min(100, pct))
    for b, mx in bright_files():
        if mx:
            try:
                with open(b, "w") as f:
                    f.write(str(round(mx * pct / 100)))
            except Exception:
                pass
    msg(f"Brightness {pct}%")


def msg(text):
    state["msg"] = text
    state["msg_until"] = time.time() + 4


def do_action():
    sel = state["sel"]
    if sel == 0:  # 亮度调节
        state["adjust"] = True
        msg("ADJUST: VOL +/- brightness, POWER done")
        return
    if sel == 1:
        msg("Refreshed")
        return
    if sel == 2:
        msg("Restarting OpenList...")
        sh(["systemctl", "restart", "openlist"], 20)
        msg("OpenList restarted")
        return
    if sel == 3:
        msg("Rebooting in 3s...")
        subprocess.Popen(["systemctl", "reboot"])
        return
    if sel == 4:
        msg("Poweroff in 3s...")
        subprocess.Popen(["systemctl", "poweroff"])
        return


def on_key(k):
    st = state
    if k == "up":
        if st["adjust"]:
            brightness_set(brightness_get() + 10)
        elif st["confirm"]:
            st["confirm"] = False
            st["msg"] = ""
        else:
            st["sel"] = (st["sel"] - 1) % len(KEY_NAMES)
    elif k == "down":
        if st["adjust"]:
            brightness_set(brightness_get() - 10)
        elif st["confirm"]:
            st["confirm"] = False
            st["msg"] = ""
        else:
            st["sel"] = (st["sel"] + 1) % len(KEY_NAMES)
    if k == "power":
        if st["adjust"]:
            st["adjust"] = False
            msg("Brightness saved")
        elif st["confirm"]:
            st["confirm"] = False
            st["msg"] = ""
            do_action()
        elif st["sel"] in (3, 4):
            st["confirm"] = True
            msg("CONFIRM? press POWER again (VOL cancels)")
        else:
            do_action()


def metrics():
    now = time.time()
    up_s = int(float(read_file("/proc/uptime", "0").split()[0] or 0))
    load = " ".join(read_file("/proc/loadavg").split()[:3])
    h = read_file("/proc/sys/kernel/hostname")
    krel = os.uname().release
    # CPU
    parts = read_file("/proc/stat").splitlines()[0].split()
    vals = [int(x) for x in parts[1:11]]
    idle, total = vals[3] + vals[4], sum(vals)
    busy = 0
    if prev["cpu_total"] and total > prev["cpu_total"]:
        busy = round(100 * ((total - prev["cpu_total"]) - (idle - prev["cpu_idle"])) / (total - prev["cpu_total"]))
    prev["cpu_total"], prev["cpu_idle"] = total, idle
    # 内存
    mi = {}
    for line in read_file("/proc/meminfo").splitlines():
        p = line.split()
        if len(p) >= 2:
            mi[p[0].rstrip(":")] = int(p[1])
    mem_total = mi.get("MemTotal", 0) // 1024
    mem_avail = mi.get("MemAvailable", 0) // 1024
    mem_cached = mi.get("Cached", 0) // 1024
    swap_total = mi.get("SwapTotal", 0) // 1024
    swap_free = mi.get("SwapFree", 0) // 1024
    z_used = z_orig = 0
    zs = read_file("/sys/block/zram0/mm_stat")
    if zs:
        zp = zs.split()
        z_used, z_orig = int(zp[2]) // 1048576, int(zp[0]) // 1048576
    # 频率/温度
    freq_l = int(read_file("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq", "0") or 0)
    freq_b = int(read_file("/sys/devices/system/cpu/cpu4/cpufreq/scaling_cur_freq", "0") or 0)
    gov_l = read_file("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor", "-")
    gov_b = read_file("/sys/devices/system/cpu/cpu4/cpufreq/scaling_governor", "-")
    temps = [int(read_file(p, "0") or 0) for p in glob.glob("/sys/class/thermal/thermal_zone*/temp")]
    temp = (max(temps) // 1000) if temps else 0
    # 网络
    rx = int(read_file("/sys/class/net/wlan0/statistics/rx_bytes", "0") or 0)
    tx = int(read_file("/sys/class/net/wlan0/statistics/tx_bytes", "0") or 0)
    rate_rx = rate_tx = 0
    if prev["t"] and now > prev["t"]:
        dt = now - prev["t"]
        rate_rx = int((rx - prev["rx"]) / dt / 1024)
        rate_tx = int((tx - prev["tx"]) / dt / 1024)
    prev["rx"], prev["tx"], prev["t"] = rx, tx, now
    ip = ""
    for line in sh(["ip", "-4", "addr", "show", "wlan0"]).splitlines():
        if "inet " in line:
            ip = line.split()[1].split("/")[0]
    sig = ""
    iw = sh(["iw", "dev", "wlan0", "link"])
    for line in iw.splitlines():
        if "signal:" in line:
            sig = line.split("signal:")[1].strip().split()[0]
    # 缓存磁盘/文件数
    if prev["frame"] % 5 == 0 or not cache["disk"]:
        cache["disk"] = (lambda l: f"{l[2]}/{l[1]} {l[4]}" if len(l) > 4 else "")(sh(["df", "-h", "/"]).splitlines()[-1].split())
        cache["files"] = sh(["bash", "-c", "find /srv/http/files -maxdepth 1 -type f 2>/dev/null | wc -l"])
    prev["frame"] += 1
    # 服务
    svc = []
    for name, unit in [("nginx", "nginx"), ("openlist", "openlist"), ("ttyd", "ttyd"),
                       ("nezha", "nezha-agent"), ("tunnel", "openlist-tunnel")]:
        svc.append((name, sh(["systemctl", "is-active", unit]) == "active"))
    # PC 状态
    pc = {"on": False, "lat": "", "last": ""}
    try:
        with open("/srv/http/pc-status.json") as f:
            d = json.load(f)
        pc["on"] = bool(d.get("online"))
        pc["lat"] = d.get("latency_ms")
        pc["last"] = d.get("last_seen")
    except Exception:
        pass
    return dict(up=up_s, load=load, host=h, krel=krel, busy=busy, mem_total=mem_total,
                mem_avail=mem_avail, mem_cached=mem_cached, swap_total=swap_total,
                swap_free=swap_free, z_used=z_used, z_orig=z_orig, freq_l=freq_l,
                freq_b=freq_b, gov_l=gov_l, gov_b=gov_b, temp=temp, ip=ip, sig=sig,
                rate_rx=rate_rx, rate_tx=rate_tx, disk=cache["disk"], files=cache["files"],
                svc=svc, pc=pc, now=time.strftime("%F %T"))


def hline(l, m, r):
    return CYA + l + m * INNER + r + R


def row(text):
    plain = text
    # 去 ANSI 后计算可见宽度
    import re
    vis = re.sub(r"\x1b\[[0-9;]*m", "", text)
    pad = max(0, INNER - len(vis))
    return CYA + "|" + R + text + " " * pad + CYA + "|" + R


def badges(svc):
    out = ""
    for name, on in svc:
        out += (GRN + "*" + R if on else RED + "x" + R) + " " + name + "  "
    return out


def render():
    m = metrics()
    st = state
    bright = brightness_get()
    lines = []
    lines.append(hline("+", "-", "+"))
    lines.append(row(f"{B}R11st - headless console{R}      {DIM}{m['now']}{R}"))
    lines.append(row(f"{DIM}{m['host']}{R} - {m['krel']} - up {fmt_uptime(m['up'])}"))
    lines.append(row(f"IP {m['ip'] or '-'}  rx {m['rate_rx']}K/s tx {m['rate_tx']}K/s  sig {m['sig'] or '?'} dBm"))
    lines.append(hline("+", "-", "+"))
    lines.append(row(f"CPU {YEL}{m['busy']}%{R}  load {m['load']}  temp {m['temp']}C"))
    lines.append(row(f"LITTLE {m['freq_l'] // 1000} MHz  BIG {m['freq_b'] // 1000} MHz ({m['gov_l']}/{m['gov_b']})"))
    lines.append(row(f"MEM {m['mem_total'] - m['mem_avail']}/{m['mem_total']} MB  avail {m['mem_avail']} MB  cache {m['mem_cached']} MB"))
    lines.append(row(f"swap {m['swap_total'] - m['swap_free']}/{m['swap_total']} MB  zram {m['z_used']}MB/{m['z_orig']}MB"))
    lines.append(row(f"DISK {m['disk']}  files {m['files']}"))
    lines.append(hline("+", "-", "+"))
    lines.append(row(f"SERVICES {badges(m['svc'])}"))
    if m["pc"]["on"]:
        pc_line = f"{GRN}*{R} online  {DIM}latency{R} {m['pc']['lat'] if m['pc']['lat'] is not None else '--'} ms"
    else:
        pc_line = f"{RED}x{R} offline"
    lines.append(row(f"PC  {pc_line}"))
    lines.append(hline("+", "-", "+"))

    # 按钮行
    btns = []
    for i, name in enumerate(KEY_NAMES_EN):
        label = name
        if i == 0:
            label = f"{name} {bright}%"
        if i == st["sel"]:
            btns.append(REV + "[" + label + "]" + R)
        else:
            btns.append(" " + label + " ")
    lines.append(row(" ".join(btns)))
    # 提示行
    if st["adjust"]:
        hint = "ADJUST: VOL+/- brightness, POWER done"
    elif st["confirm"]:
        hint = f"{RED}CONFIRM?{R} press POWER again (VOL cancels)"
    elif st["msg"] and time.time() < st["msg_until"]:
        hint = st["msg"]
    else:
        hint = "VOL+/- move, POWER select"
    lines.append(row(DIM + hint + R))
    lines.append(hline("+", "-", "+"))
    tty_out = os.isatty(1)
    padx = max(0, (COLS - W) // 2) if tty_out else 0
    pady = max(0, (ROWS - len(lines)) // 2) if tty_out else 0
    body = [" " * padx + l for l in lines]
    sys.stdout.write("\x1b[H" + "\n" * pady + "\n".join(body) + "\x1b[J\n")
    sys.stdout.flush()


def scan_inputs(devs, opened):
    """把新出现的 /dev/input/event* 加进来（开机时 udev 可能还没建好节点）"""
    for p in sorted(glob.glob("/dev/input/event*")):
        if p in opened:
            continue
        try:
            fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK)
            devs.append(fd)
            opened.add(p)
        except Exception:
            pass
    return devs


def main():
    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    devs = []
    opened = set()
    if not IGNORE_DEV:
        scan_inputs(devs, opened)
    fifo_fd = None
    fifo_path = "/run/r11s-keys.fifo"
    if os.path.exists(fifo_path):
        try:
            fifo_fd = os.open(fifo_path, os.O_RDWR | os.O_NONBLOCK)
        except Exception:
            fifo_fd = None
    last = 0.0
    last_scan = time.time()
    while True:
        if not IGNORE_DEV and time.time() - last_scan > 2:
            scan_inputs(devs, opened)
            last_scan = time.time()
        render()
        fds = list(devs)
        if fifo_fd is not None:
            fds.append(fifo_fd)
        try:
            r, _, _ = select.select(fds, [], [], REFRESH)
        except (OSError, ValueError):
            r = []
        for fd in r:
            try:
                data = os.read(fd, EVENT_FMT.size * 64)
            except Exception:
                continue
            if not data:
                continue
            if fd == fifo_fd:
                for line in data.decode("utf-8", "ignore").splitlines():
                    if line in ("up", "down", "power"):
                        on_key(line)
                continue
            for i in range(0, len(data) - EVENT_FMT.size + 1, EVENT_FMT.size):
                _s, _us, typ, code, val = EVENT_FMT.unpack_from(data, i)
                if typ == 1 and code in CODES and val == 1:
                    now = time.time()
                    if now - last < 0.15:
                        continue
                    last = now
                    on_key(CODES[code])


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[?25h\x1b[0m\x1b[H\x1b[2J")
        sys.stdout.flush()
