"""Build, try and restore a 6144x1728 G95NC override."""
import argparse
import base64
import select
import shutil
import subprocess as sp
import sys
import time
from pathlib import Path

from edid import check, inspect, patch
from signal_mode import target, timing

LOCAL = Path(".local")
ORIGINAL = LOCAL / "original.edid"
CUSTOM = LOCAL / "6144x1728.edid"


def cli(op, *args):
    exe = shutil.which("betterdisplaycli") or "/usr/local/bin/betterdisplaycli"
    p = sp.run(
        [exe, op, "-name=Odyssey G95NC", *args],
        capture_output=True,
        text=True,
        timeout=6,
    )
    value = p.stdout.strip()
    # Missing saved data produces FAILED, so trial also requires manual confirmation.
    if op == "get" and args == ("-customEDID",) and value == "FAILED":
        return ""
    check(
        p.returncode == 0 and value != "FAILED",
        f'BetterDisplay failed: {op} {args[0].split("=")[0]}',
    )
    return value


def active():
    return base64.b64decode(cli("get", "-osEDID"), validate=True)


def saved():
    return cli("get", "-customEDID")


def auto():
    return cli("get", "-autoApplyCustomEDID")


def normal(m):
    return m[:2] == (5120, 1440) and abs(m[2] - 120) < 0.2


def encode(data):
    return base64.b64encode(data).decode()


def prepare(data):
    modified = patch(data)
    LOCAL.mkdir(mode=0o700, exist_ok=True)
    for path, value in ((ORIGINAL, data), (CUSTOM, modified)):
        if path.exists():
            check(
                path.read_bytes() == value,
                "Existing files differ. Use a fresh working directory.",
            )
        else:
            with path.open("xb") as f:
                f.write(value)
    print("Verified local files:", ORIGINAL, CUSTOM)


def pair():
    raw = ORIGINAL.read_bytes()
    modified = patch(raw)
    check(CUSTOM.read_bytes() == modified, "Unexpected custom file")
    return raw, modified


def preflight():
    raw, modified = pair()
    check(active() == raw, "Expected original EDID")
    check(auto() == "off" and not saved(), "Preserve any previous override first")
    check(normal(timing()[0]), "Start at 5120x1440 near 120 Hz")
    return modified


def apply(modified):
    cli("set", "-customEDID=" + encode(modified))
    check(saved() == encode(modified) and auto() == "off", "Staging failed")
    cli("perform", "-applyCustomEDID")
    time.sleep(5)
    check(active() == modified, "Custom EDID not confirmed")
    mode, listed = timing()
    check(listed, "Target missing from timing table")
    if not target(mode):
        cli("set", "-resolution=6144x1728", "-refreshRate=60Hz")
        time.sleep(4)
    check(target(timing()[0]), "Target listed but not active")
    print("Mac selected 6144x1728 near 60 Hz.", flush=True)


def restore():
    raw, modified = pair()
    for _ in range(3):
        try:
            check(active() in (raw, modified), "Display identity changed")
            check(saved() in ("", encode(modified)), "Unrelated saved override")
            if auto() != "off":
                cli("set", "-autoApplyCustomEDID=off")
            check(auto() == "off", "Cannot disable auto-apply")
            cli("perform", "-applyFactoryEDID")
            time.sleep(3)
            check(active() == raw, "Factory EDID not confirmed")
            if saved() == encode(modified):
                cli("set", "-customEDID=")
            if not normal(timing()[0]):
                cli("set", "-resolution=5120x1440", "-refreshRate=120Hz")
                time.sleep(3)
            check(
                active() == raw and normal(timing()[0]) and not saved(),
                "Check restored settings",
            )
            print("Original EDID and 5120x1440 near 120 Hz verified.")
            return
        except (ValueError, OSError, sp.SubprocessError, KeyError) as e:
            print("Recovery retry:", e, flush=True)
            time.sleep(1)
    raise RuntimeError("Recovery unverified. Use Reset Factory EDID in BetterDisplay.")


def guard():
    check(sys.stdin.buffer.readline() == b"G9-ARM\n", "Missing handshake")
    log = (LOCAL / "recovery.log").open("w", buffering=1)
    print("READY", flush=True)
    sys.stdout = log
    # EOF when the parent exits also triggers recovery.
    select.select([sys.stdin], [], [], 120)
    restore()


def trial(benchmark):
    import fcntl

    with (LOCAL / "trial.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        preflight()
        if benchmark:
            import metrics

            metrics.measure("Before", 6, lambda: normal(timing()[0]))
        modified = preflight()
        worker = sp.Popen(
            [sys.executable, "-u", str(Path(__file__).resolve()), "_guard"],
            stdin=sp.PIPE,
            stdout=sp.PIPE,
            start_new_session=True,
            pass_fds=(lock.fileno(),),
        )
        try:
            worker.stdin.write(b"G9-ARM\n")
            worker.stdin.flush()
            check(worker.stdout.readline() == b"READY\n", "Recovery unavailable")
            end = time.monotonic() + 120
            print(
                "Recovery armed for 120 seconds. Ctrl-C requests early restoration.",
                flush=True,
            )
            apply(modified)
            if benchmark:
                time.sleep(6)
                for _ in range(2):
                    if end - time.monotonic() > 45:
                        metrics.measure("Custom", 6, lambda: target(timing()[0]))
            while end - time.monotonic() > 12:
                time.sleep(6)
                check(target(timing()[0]), "Mode changed")
            time.sleep(max(0, end - time.monotonic()))
        finally:
            worker.stdin.close()
            worker.stdout.close()
            status = worker.wait()
            if (LOCAL / "recovery.log").exists():
                print((LOCAL / "recovery.log").read_text())
            check(status == 0, "Restore unverified. See README recovery instructions.")
        if benchmark:
            time.sleep(6)
            metrics.measure("Restored", 6, lambda: normal(timing()[0]))
            metrics.report()


def main():
    if sys.argv[1:] == ["_guard"] and not sys.stdin.isatty():
        return guard()
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="action", required=True)
    for name in ("inspect", "patch"):
        cmds.add_parser(name).add_argument("file", type=Path)
    for name in ("prepare", "status", "restore"):
        cmds.add_parser(name)
    test = cmds.add_parser("trial")
    test.add_argument(
        "--empty-slot",
        required=True,
        action="store_true",
        help="I verified no custom EDID is saved",
    )
    test.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    if args.action in ("inspect", "patch"):
        b = args.file.read_bytes()
        for x, y, hz in inspect(b):
            print(f"{x}x{y} @ {hz:.3f} Hz")
        if args.action == "patch":
            prepare(b)
        return
    check(sys.platform == "darwin", "Live commands require macOS")
    if args.action == "status":
        timing()
        print("Auto-apply:", auto())
        print("EDID timing count:", len(inspect(active())))
    elif args.action == "prepare":
        prepare(active())
    elif args.action == "restore":
        restore()
    else:
        trial(args.benchmark)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("Interrupted. Check display status.")
    except (OSError, ValueError, RuntimeError, KeyError, sp.SubprocessError) as e:
        sys.exit(str(e))
