# How the 6144×1728 DisplayID timing works

The G95NC profile we read offered 7680×2160 and 5120×1440 at roughly 60 and 120 Hz. Our base M2 exposed only the latter pair from those four records. We tested an intermediate 32:9 mode rather than inferring support from the pixel count.

| Parameter | Horizontal | Vertical |
|---|---:|---:|
| Active | 6144 | 1728 |
| Front porch | 48 | 3 |
| Sync width | 32 | 10 |
| Back porch | 80 | 37 |
| Total | 6304 | 1778 |
| Sync polarity | + | − |

At 672.50 MHz the frame rate is 672500000 / (6304 × 1778) = 59.999044 Hz. The [reduced blanking calculation](https://code.googlesource.com/linux/torvalds/linux/+/1e2f2d31997a9496f99e2b43255d6a48b06fbcc2/drivers/gpu/drm/drm_modes.c) provides the starting geometry.

## Byte layout

The 384-byte input contains a base EDID, CTA extension and DisplayID 1.2 extension. The code checks the vendor, model, display name, original timing set, available zero padding and four checksums. This is a narrow compatibility check, not a general EDID validator.

- Preserve bytes 0–262 and all four original 20-byte Type I records at offsets 264–343.
- Increase the Type I payload length at offset 263 from 80 to 100. Put one non-preferred record at 344–363. The section already reserves 121 payload bytes.
- Recompute the DisplayID section checksum at 382 and the EDID extension checksum at 383. Preserve the display identity and all original preference flags.

## Active signal verification

The parser matches the current DPTimingModeId to the corresponding TimingElements record in the macOS I/O Registry. The vertical PreciseSyncRate is fixed-point with a divisor of 65536. Timing IDs can change across connections. Parsing depends on the macOS registry format and requires one unambiguous external table. This reports the Mac's selected timing. It does not measure link errors, chroma, HDR, or the panel scaler.
