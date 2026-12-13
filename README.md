# Samsung Odyssey Neo G9 57″ on Apple M2 — 6144×1728 at 60 Hz

Stuck at **5120×1440** on a 57-inch Samsung Odyssey Neo G9 (G95NC) with a base M2 Mac? We added a **6144×1728** DisplayPort timing using a custom EDID and BetterDisplay Pro. The Mac selected **59.999 Hz**, and the monitor displayed a stable desktop. The original 120 Hz mode remained available.

| Choose | Active signal | Pixels per frame | Trade-off |
|---|---|---:|---|
| Smooth scrolling | 5120 × 1440 at 119.97 Hz | 7,372,800 | Higher refresh rate |
| More workspace | **6144 × 1728 at 59.999 Hz** | **10,616,832** | 44% more pixels, half the refresh rate |

Both modes use the full 32:9 aspect ratio. “6K” here means 6,144 pixels wide. The [G95NC panel](https://www.samsung.com/us/monitors/gaming/odyssey-neo-g9-g95nc-57-inch-240hz-curved-dual-uhd-ls57cg952nnxza/) is 7680×2160. This project does **not** unlock native dual UHD or 240 Hz.

[How it works](docs/timing.md) · [Compatibility and benchmark](docs/results.md) · [Recovery](#recovery) · [MIT license](LICENSE)

## What you need

- **Offline** — Python 3.10+ with the standard library. No account, package installation or display required.
- **Live** — Apple silicon Mac, one external G95NC over DisplayPort, a matching 384-byte EDID, and **BetterDisplay Pro** running with its CLI enabled. [BetterDisplay documents apply, restore and auto-apply as Pro features](https://betterdisplay.pro/guide/integration/cli-reference/).
- Verified on one 2022 13-inch MacBook Pro with the **base M2**, macOS 27.2.1 and BetterDisplay 5.4.1. Other chips, monitor revisions, cables and firmware can behave differently.

The original scripts switched this hardware and restored it. The refactored public CLI has offline tests and reproduces the tested EDID byte for byte. Its live switching sequence still needs an independent hardware run.

## Try the patcher without touching your display

Run from the repository root. These tests use anonymized examples and simulate display changes.

```sh
python3 -m unittest discover -s tests -v
```

The [original](examples/original.hex) and [patched](examples/patched.hex) examples are hex text for comparison only. **Never apply someone else’s EDID.** To inspect or patch your own exported binary offline, run these commands with your actual path.

```sh
python3 g9.py inspect "/path/to/my-display.edid"
python3 g9.py patch "/path/to/my-display.edid"
```

## How to get 6144x1728 on a Samsung Neo G9 with BetterDisplay

### 1. Verify the starting point

In BetterDisplay, open **Settings → Application → Integration & AI**. Enable CLI access and install the CLI launcher. In Terminal, run the following from this repository.

```sh
python3 g9.py status
python3 g9.py prepare
```

These commands do not change the display. Start with the factory EDID, 5120×1440 at 120 Hz, and the display name **Odyssey G95NC**. The patcher saves your original and a modified copy in the hidden `.local/` directory. It refuses a different layout or conflicting local files. Keep both files for recovery.

If you already have a working override, **stop here**. The trial assumes an empty custom EDID slot. A failed BetterDisplay query can also mean no saved data, so visually check **Displays → Odyssey G95NC → Load Custom EDID**. Confirm no data is loaded and auto-apply is off.

### 2. Test temporarily

Save your work. Keep the laptop open, plugged in and awake, with its built-in display usable. The external screen may go black, flicker or rearrange windows. Read [Recovery](#recovery) first. Keep Terminal and BetterDisplay running and leave cables connected.

```sh
python3 g9.py trial --empty-slot
```

The flag confirms you checked the slot. A separate process attempts factory restoration after 120 seconds or earlier if the trial exits. Press **Ctrl+C once** for early restoration. Recovery depends on BetterDisplay, macOS and a responsive display. There is no guarantee of automatic recovery.

Look for an **active** DP timing of 6144x1728 near 60 Hz and confirm you see a usable picture. A mode appearing in the list alone is insufficient. Wait for the original EDID and 120 Hz timing to be verified.

For a CPU and RAM comparison, run this **instead** of the previous command. Keep the same apps and workload throughout. The benchmark adds baseline and post-restore sampling and saves a CSV under `.local/`.

```sh
python3 g9.py trial --empty-slot --benchmark
```

### 3. Keep both resolutions available

Only after a successful trial and restore, open **Displays → Odyssey G95NC → Load Custom EDID**. Use **Load EDID Data** to select `.local/6144x1728.edid` inside this repository. Press **⌘⇧.** in the file picker to reveal hidden folders. Choose **Apply Custom EDID Now**.

Check the picture and run `python3 g9.py status`. If satisfied, turn on **Automatically apply custom EDID upon detection of this display**. Enable BetterDisplay at login if you want it to reapply after sign-in. Use the menu bar to select the resolution and refresh rate together. Switching back to 5120×1440 can leave refresh at 60 Hz, so verify 120 Hz.

This is a Mac-side override. **Do not use Write EDID to Device.** The manual persistent setup has no rollback timer.

## Recovery

For a trial or persistent override made with these files, from the same directory run:

```sh
python3 g9.py restore
```

This disables auto-apply, requests the factory EDID, clears this project's saved override and checks for 5120×1440 near 120 Hz. It expects the original pair of files and the same display. It does not restore unrelated settings or disable login launch.

If the CLI fails, use the built-in screen. In **BetterDisplay → Displays → Odyssey G95NC → Load Custom EDID**, turn off automatic application, choose **Reset Factory EDID (Unapply)** and select 5120×1440 at 120 Hz. If necessary, quit BetterDisplay before reconnecting the G9. Check the display before re-enabling any automation.

## FAQ

**Is this a virtual display or HiDPI scaling?** The patch adds a physical DisplayPort timing. We verified the active timing ID in macOS and checked the picture visually. Logical desktop size can still differ with scaling.

**Does this require DisplayLink?** No. We used one native DisplayPort connection. BetterDisplay and DisplayLink are different products.

**Will it work on my M1, M2 Pro, M3, M4 or 49-inch G9?** Other Macs need independent testing. The EDID checks deliberately exclude the 49-inch models. Please [report results](.github/ISSUE_TEMPLATE/compatibility.md) without serial numbers, EDIDs or full logs.

**Why does the script reject my EDID?** The input, monitor settings or firmware may expose different timings. Compare your layout with the [technical notes](docs/timing.md). Keep the checks in place.

Independent community project. No affiliation with Apple, Samsung or BetterDisplay.
