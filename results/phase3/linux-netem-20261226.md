# Phase 3 — Linux kernel netem measurements

Verified on 26 December 2026 (Cairo time) with [GitHub Actions run 6](https://github.com/Spaghetti-007/RJDAP/actions/runs/51854958084), commit `04ba435`. All 20 experiments completed 1,000 correct unique tasks; all 8 PCAP files were validated using Wireshark capinfos. The raw archive [linux-netem-20261226.zip](linux-netem-20261226.zip) is the exact downloaded artifact (SHA-256: `e7d1b27c1f50a69bc9104fd6a4b1ed37a7a4e7bfc653a60ad29dccdbd56962d5`).

## Method

- Linux kernel 7.0.0-1021-aws, Python 3.13.18, four workers, 1,000 tasks, eight outstanding slots per worker, seeds 361–365.
- Baseline, hard worker crash, 10% bidirectional kernel packet loss, and 150 ms server-outbound kernel delay; each with five repetitions and two captures.
- The Linux script isolates traffic in a private network namespace. These are real UDP kernel impairments, not Windows application-level simulation. The Python seeds control application randomness; kernel loss draws are not guaranteed identical across runs.
- Reproduce with `CAPTURE=1 RUNS=5 bash scripts/run_netem.sh` or the GitHub Actions workflow. See the script for exact tc commands.
- Reassignments count events, not distinct task IDs. Idle is the existing aggregate estimate, including drain time. Completion time excludes setup and final drain. Sample variance uses n−1.

## Measurements

| Scenario | Metric | Min | Median | Max | Sample variance |
|---|---|---:|---:|---:|---:|
| baseline | Completion time (s) | 0.061 | 0.063 | 0.065 | 0.000003 |
| baseline | Reassignment events | 0 | 0 | 0 | 0.000000 |
| baseline | Duplicates dropped | 0 | 0 | 0 | 0.000000 |
| baseline | Retry events | 0 | 0 | 0 | 0.000000 |
| baseline | Aggregate worker idle (ms) | 3429.390 | 3437.890 | 3447.250 | 44.259330 |
| crash | Completion time (s) | 0.201 | 0.203 | 0.206 | 0.000003 |
| crash | Reassignment events | 8 | 8 | 8 | 0.000000 |
| crash | Duplicates dropped | 0 | 0 | 0 | 0.000000 |
| crash | Retry events | 8 | 8 | 8 | 0.000000 |
| crash | Aggregate worker idle (ms) | 2996.740 | 3001.140 | 3008.120 | 18.791380 |
| loss | Completion time (s) | 1.618 | 1.868 | 2.169 | 0.047665 |
| loss | Reassignment events | 138 | 160 | 175 | 199.300000 |
| loss | Duplicates dropped | 180 | 210 | 243 | 641.300000 |
| loss | Retry events | 196 | 213 | 240 | 330.700000 |
| loss | Aggregate worker idle (ms) | 9654.640 | 11251.370 | 11863.310 | 743203.545730 |
| delayed_ack | Completion time (s) | 4.812 | 4.812 | 4.814 | 0.000001 |
| delayed_ack | Reassignment events | 0 | 0 | 0 | 0.000000 |
| delayed_ack | Duplicates dropped | 0 | 0 | 0 | 0.000000 |
| delayed_ack | Retry events | 0 | 0 | 0 | 0.000000 |
| delayed_ack | Aggregate worker idle (ms) | 22440.360 | 22441.630 | 22446.190 | 6.429750 |

## Packet capture validation

| Scenario | Seed 361 packets | Seed 362 packets |
|---|---:|---:|
| baseline | 3012 | 3012 |
| crash | 3019 | 3019 |
| loss | 3404 | 3454 |
| delayed_ack | 3032 | 3032 |

All baseline measurements recorded zero duplicate executions and zero reassignments. Loss runs recorded 793 reassignment events and 1,057 suppressed duplicate results in total; no task was counted twice. The delayed scenario achieved completion with bounded retransmission (see raw CSV). These Linux data are supplementary to the historical Windows technical report, not a replacement for the Windows results.
