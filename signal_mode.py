import re
import subprocess as sp

from edid import check as require


def timing():
    s = sp.check_output(
        ["/usr/sbin/ioreg", "-lw0"], text=True, errors="replace", timeout=5
    )
    return parse(s)


def parse(s):
    ids = re.findall(r'"DPTimingModeId" = (\d+)', s)
    tables = [l for l in s.splitlines() if '"TimingElements" =' in l]
    require(len(ids) == len(tables) == 1, "Cannot isolate one DisplayPort timing table")
    modes = {}
    for entry in tables[0].split('"HorizontalAttributes"=')[1:]:
        xy = re.findall(r'"Active"=(\d+)', entry)
        rates = re.findall(r'"PreciseSyncRate"=(\d+)', entry)
        keys = re.findall(r'"ID"=(\d+)', entry)
        if keys and len(xy) >= 2 and len(rates) >= 2:
            modes[keys[-1]] = (int(xy[0]), int(xy[1]), round(int(rates[1]) / 65536, 3))
    m = modes[ids[0]]
    print(f"Active DP timing {ids[0]} = {m[0]}x{m[1]} @ {m[2]} Hz")
    return m, any(target(v) for v in modes.values())


def target(m):
    return m[:2] == (6144, 1728) and abs(m[2] - 60) < 0.1
