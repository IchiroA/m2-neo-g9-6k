import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import edid
import g9
import metrics
import signal_mode


def fixture(name):
    return bytes.fromhex(
        (Path(__file__).resolve().parents[1] / "examples" / f"{name}.hex").read_text()
    )


raw = fixture("original")
custom = fixture("patched")
standard = (5120, 1440, 119.97)
high = (6144, 1728, 59.999)


class Edid(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(edid.patch(raw), custom)
        self.assertEqual(raw[:263], custom[:263])
        self.assertEqual(raw[264:344], custom[264:344])
        x, y, hz = edid.inspect(custom)[-1]
        self.assertEqual((x, y), (6144, 1728))
        self.assertAlmostEqual(hz, 59.999044, 5)

    def test_corrupt(self):
        for i in (12, 162, 300, 382, 383):
            b = bytearray(raw)
            b[i] ^= 1
            with self.assertRaises(ValueError):
                edid.patch(b)

    def test_reject(self):
        for b in (raw[:-1], custom, bytes(384)):
            with self.assertRaises(ValueError):
                edid.patch(b)

    def test_padding_and_wrong_model(self):
        for i in (11, 356, 263):
            b = bytearray(raw)
            b[i] ^= 1
            b[127] = -sum(b[:127]) % 256
            b[382] = -sum(b[257:382]) % 256
            b[383] = -sum(b[256:383]) % 256
            with self.assertRaises(ValueError):
                edid.patch(b)

    def test_mode_id(self):
        t = '"TimingElements" = ('
        for i, (w, h, hz) in enumerate([standard, high]):
            t += f'"HorizontalAttributes"={{"Active"={w},"PreciseSyncRate"=0}},"VerticalAttributes"={{"Active"={h},"PreciseSyncRate"={round(hz*65536)}}},"ID"={i},'
        for i, m in enumerate([standard, high]):
            self.assertEqual(
                signal_mode.parse(t + f'\n"DPTimingModeId" = {i}'), (m, True)
            )
        with self.assertRaises(ValueError):
            signal_mode.parse(t + "\n" + t)

    def test_process(self):
        self.assertEqual(
            metrics.processes("123 1:20.00 1234 /System/WindowServer")["WindowServer"],
            ("123", 80, 1234),
        )


class Display(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cwd = os.getcwd()
        self.addCleanup(os.chdir, cwd)
        os.chdir(tmp.name)
        self.data = raw
        self.slot = ""
        self.mode = standard
        self.auto = "off"
        self.accept = True
        g9.prepare(raw)
        for func in [
            patch.object(g9, "cli", self.cli),
            patch.object(g9.time, "sleep"),
            patch.object(g9, "timing", lambda: (self.mode, self.data == custom)),
        ]:
            func.start()
            self.addCleanup(func.stop)

    def cli(self, op, key, *args):
        if op == "get":
            return {
                "-osEDID": g9.encode(self.data),
                "-customEDID": self.slot,
                "-autoApplyCustomEDID": self.auto,
            }[key]
        if key.startswith("-customEDID="):
            self.slot = key.split("=", 1)[1]
        elif key == "-applyCustomEDID":
            self.data = custom
        elif key == "-applyFactoryEDID":
            self.data = raw
        elif key.startswith("-resolution="):
            if self.accept:
                self.mode = high if "6144" in key else standard
        else:
            self.fail(key)

    def test_restore(self):
        g9.apply(g9.preflight())
        self.assertEqual(self.mode, high)
        g9.restore()
        self.assertEqual((self.slot, self.data, self.mode), ("", raw, standard))

    def test_rejected(self):
        self.accept = False
        with self.assertRaisesRegex(ValueError, "not active"):
            g9.apply(g9.preflight())
        g9.restore()
        self.assertEqual(self.data, raw)

    def test_no_overwrite(self):
        self.slot = "existing"
        with self.assertRaises(ValueError):
            g9.preflight()
        with self.assertRaises(RuntimeError):
            g9.restore()
        self.assertEqual(self.slot, "existing")

    def test_auto(self):
        self.auto = "on"
        with self.assertRaises(ValueError):
            g9.preflight()

    def test_no_clobber(self):
        g9.CUSTOM.write_bytes(b"other")
        with self.assertRaises(ValueError):
            g9.prepare(raw)
        self.assertEqual(g9.CUSTOM.read_bytes(), b"other")
