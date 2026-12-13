# Samsung G95NC compatibility and resource measurements

| Host | Connection | Result |
|---|---|---|
| 13-inch MacBook Pro (2022), Mac14,7, base M2, macOS 27.2.1, BetterDisplay 5.4.1 | DisplayPort, 57-inch Neo G9, 120 Hz EDID profile | 6144×1728 at 59.999 Hz active, usable picture, restored to 5120×1440 at 119.97 Hz |
| Other Macs and G95NC firmware profiles | Various | Untested |
| HDMI, PBP and 49-inch G9 models | Various | Outside tested scope |

The test confirmed the active timing repeatedly. After the timed test we also loaded the override through BetterDisplay and saw both modes enumerated. We have not verified login, sleep or hot-plug behavior across systems.

## One desktop session

Two everyday apps were open. Values below are phase means from the original benchmark. Each sample covered about five seconds.

| Metric | Before (6) | Custom (12) | Restored (6) |
|---|---:|---:|---:|
| System CPU | 24.93% | 24.94% | 39.47% |
| Estimated RAM, MiB | 11924 | 12277 | 9030 |
| WindowServer CPU | 34.62% | 38.05% | 30.58% |
| WindowServer resident memory, MiB | 151 | 184 | 248 |
| BetterDisplay CPU | 4.70% | 0.58% | 0.20% |
| BetterDisplay resident memory, MiB | 141 | 168 | 195 |

Total CPU was nearly unchanged during this run. Estimated RAM rose by 353 MiB. The large shift after restoration suggests background work changed. These numbers cannot isolate the cost of the mode. Both resolution and refresh changed. GPU utilization, power and input latency were not measured.

Process CPU uses 100% per core. The system figure uses total CPU ticks. Memory estimates sum anonymous, wired and compressed physical pages. Resident memory can include shared pages. Missing process values are left blank. For better comparisons, repeat with the same workload, disable unrelated scheduled jobs when practical and compare several runs.
