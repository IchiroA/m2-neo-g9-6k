"""Validate the measured G95NC DisplayPort layout and add one Type I record."""
from struct import pack, unpack

# Type I uses clock units of 10 kHz, minus one. Bit 15 encodes positive sync.
TIMING = (
    (67250 - 1).to_bytes(3, "little")
    + bytes([8])
    + pack("<8H", 6143, 159, 0x802F, 31, 1727, 49, 2, 9)
)


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def decode(t):
    x, h, _, _, y, v, _, _ = unpack("<8H", t[4:])
    return (
        x + 1,
        y + 1,
        (int.from_bytes(t[:3], "little") + 1) * 10000 / ((x + h + 2) * (y + v + 2)),
    )


def inspect(data):
    check(
        len(data) == 384
        and data.startswith(bytes.fromhex("00 ff ff ff ff ff ff 00 4c 2d 76 74"))
        and data[126] == 2,
        "Expected 384-byte Samsung 7476 EDID",
    )
    check(
        data[90:108] == b"\0\0\0\xfc\0Odyssey G95NC" and data[128:130] == b"\x02\x03",
        "Unexpected name or CTA layout",
    )
    for i in (0, 128, 256):
        check(sum(data[i : i + 128]) % 256 == 0, f"Bad checksum at offset {i}")
    check(sum(data[257:383]) % 256 == 0, "Bad DisplayID checksum")
    check(
        data[256:263] == bytes.fromhex("70 12 79 03 00 03 01")
        and data[263] in (80, 100),
        "Unexpected DisplayID layout",
    )
    end = 264 + data[263]
    check(not any(data[end:382]), "Data in DisplayID padding")
    modes = [decode(data[i : i + 20]) for i in range(264, end, 20)]
    check(
        [(x, y, round(hz)) for x, y, hz in modes[:4]]
        == [(7680, 2160, 120), (7680, 2160, 60), (5120, 1440, 120), (5120, 1440, 60)],
        "Unexpected timings",
    )
    if end == 364:
        check(data[344:364] == TIMING, "Unknown fifth timing")
    return modes


def patch(data):
    check(len(inspect(data)) == 4, "Already patched")
    out = bytearray(data)
    out[263] += 20
    out[344:364] = TIMING
    out[382] = -sum(out[257:382]) % 256
    out[383] = -sum(out[256:383]) % 256
    inspect(out)
    return bytes(out)
