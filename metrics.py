import csv
import ctypes as ct
import re
import statistics
import subprocess as sp
import time
from pathlib import Path

from edid import check as require

lib = ct.CDLL(None)
rows = []
say = print
root = Path(".local")
path = root / ("G9-resources-" + time.strftime("%Y%m%d-%H%M%S") + ".csv")


def processes(s):
    out = {}
    for line in s.splitlines():
        fields = line.strip().split(None, 3)
        if len(fields) != 4:
            continue
        pid, t, rss, cmd = fields
        name = cmd.split("/")[-1]
        if name not in ("WindowServer", "BetterDisplay"):
            continue
        try:
            parts = t.split(":")
            seconds = sum(float(v) * 60**i for i, v in enumerate(reversed(parts)))
            if name not in out or int(rss) > out[name][2]:
                out[name] = (pid, seconds, int(rss))
        except ValueError:
            continue
    return out


def sample():
    ticks = (ct.c_uint * 4)()
    require(
        lib.host_statistics(lib.mach_host_self(), 3, ticks, ct.byref(ct.c_uint(4)))
        == 0,
        "CPU counters unavailable",
    )
    vm = sp.check_output(["/usr/bin/vm_stat"], text=True, timeout=3)
    size = int(re.search(r"page size of (\d+)", vm)[1]) / 1048576
    p = {k: int(v) * size for k, v in re.findall(r"^([^:]+):\s+(\d+)", vm, re.M)}
    ram = sum(
        p[k]
        for k in ("Anonymous pages", "Pages wired down", "Pages occupied by compressor")
    )
    try:
        procs = processes(
            sp.check_output(
                ["/bin/ps", "-Aww", "-o", "pid=,time=,rss=,comm="],
                stderr=sp.DEVNULL,
                text=True,
                timeout=3,
            )
        )
    except (OSError, sp.SubprocessError):
        procs = {}
    return time.monotonic(), list(ticks), ram, procs


def measure(label, count, check=None):
    say(label + " measurement. Keep the same workload.")
    for i in range(count):
        a = sample()
        time.sleep(5)
        b = sample()
        if check:
            require(check(), "Display timing changed")
        diff = [(y - x) % 2**32 for x, y in zip(a[1], b[1])]
        row = {
            "phase": label,
            "time": time.strftime("%H:%M:%S"),
            "CPU_pct": round(100 * (1 - diff[2] / sum(diff)), 2),
            "RAM_est_MiB": round(b[2], 1),
        }
        for name in ("WindowServer", "BetterDisplay"):
            x, y = a[3].get(name), b[3].get(name)
            ok = x and y and x[0] == y[0]
            row[name + "_CPU_pct"] = (
                round(100 * (y[1] - x[1]) / (b[0] - a[0]), 2) if ok else None
            )
            row[name + "_RSS_MiB"] = round(y[2] / 1024, 1) if y else None
        with path.open("a" if rows else "x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=row)
            if not rows:
                w.writeheader()
            w.writerow(row)
        rows.append(row)
        say(
            f"{label} {i+1}/{count} | CPU {row['CPU_pct']}% | RAM ~{row['RAM_est_MiB']/1024:.2f} GiB"
        )


def report():
    say("Averages: before / custom / restored / custom minus before")
    for k in list(rows[0])[2:]:
        means = []
        for phase in ("Before", "Custom", "Restored"):
            vals = [r[k] for r in rows if r["phase"] == phase and r[k] is not None]
            means.append(statistics.mean(vals) if vals else None)
        if None not in means[:2]:
            means.append(means[1] - means[0])
        say(k + "  " + " / ".join("n/a" if v is None else f"{v:.2f}" for v in means))
    say(
        "CPU differences in percentage points. Process CPU uses 100% per core. RSS is resident memory. CSV: "
        + str(path)
    )
