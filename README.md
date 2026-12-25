# RJDAP

**Reliable Job Dispatch and Aggregation Protocol** · CSE361 · Team 7

One dispatcher sends 1,000 integers to four workers over UDP. Each worker squares its input and returns the result. If a worker crashes or a packet goes missing, the dispatcher can reassign the task. Workers may compute the same square twice, but the dispatcher records only one valid result per task ID.

[Phase 1](#phase-1) · [Phase 2](#phase-2) · [Phase 3](#phase-3) · [Run locally](#run-locally) · [Code guide](#code-guide)

## Phase 1

**Protocol design and prototype**

The [project proposal](docs/phase1/RJDAP_Project_Proposal.pdf) defines the workload and the failures the system must handle. The [initial Mini-RFC](docs/phase1/RJDAP_Mini_RFC_Phase1.pdf) describes how the dispatcher and workers communicate.

[Watch the prototype demo](https://drive.google.com/file/d/1dyXRzsqJ9HIdLDszshwByG9ObRvlZML1/view?usp=drive_link)

## Phase 2

**Reliability and testing**

The [updated Mini-RFC](docs/phase2/RJDAP_Mini_RFC_Phase2.pdf) covers registration, task dispatch, retries, and the experimental plan. The [Phase 2 archive](results/phase2/) preserves the measurements from that implementation.

| Test suite | Runs | What it tested |
| --- | ---: | --- |
| [Windows local](results/phase2/windows-local/measurements.csv) | 20 | Baseline, worker crash, loss, and delay |
| [Linux netem](results/phase2/linux-netem/measurements.csv) | 20 | The same four scenarios with Linux traffic control |
| [Fragmentation](results/phase2/fragmentation-check/measurements.csv) | 4 | Reassembly of messages larger than one datagram |

For packet captures and the commands used to reproduce each Linux trial, open a run folder in [linux-netem](results/phase2/linux-netem/).

## Phase 3

**Final specification and performance evaluation**

[Final Mini-RFC](docs/phase3/RJDAP_Final_Mini_RFC.pdf) · [Technical report](docs/phase3/RJDAP_Technical_Report.pdf) · [Presentation slides](docs/phase3/RJDAP_Final_Presentation.pptx) · [Demo script](docs/phase3/DEMO_SCRIPT.md)

All 20 runs in the technical report completed 1,000 tasks correctly. The table shows medians across five runs per scenario. These [Windows measurements](results/phase3/20261224_202902/measurements.csv) used application-level loss and delay and predate the logging optimization.

| Scenario | Completion time | Reassignments | Duplicate results dropped |
| --- | ---: | ---: | ---: |
| Baseline | 2.35 s | 0 | 0 |
| Worker crash | 2.36 s | 8 | 0 |
| 10% packet loss | 3.28 s | 149 | 215 |
| 150 ms outbound delay | 12.84 s | 1,102 | 3,063 |

**Why can reassignments exceed 1,000?** A task can time out more than once. Each reassignment counts as a separate event, even when the task ID stays the same.

In the [packet trace excerpt](docs/phase3/pcap_excerpt.csv), worker 3 sends the result for task 27 in frames 56 and 470. The dispatcher acknowledges it in frame 518. Open the [original capture](results/phase3/20261224_202902/loss_361/traffic.pcap) in Wireshark and filter by `udp.port == 5000` to inspect the exchange.

[Result plots](docs/phase3/plots/) · [Raw logs and captures](results/phase3/20261224_202902/) · [Submission checklist](docs/phase3/SUBMISSION_CHECKLIST.txt)

The final demo video link is pending. [README.txt](README.txt) tracks the recording link and setup instructions.

## Run locally

Use **Python 3.10 or later** from the repository root. The dispatcher, workers, and tests use only the standard library. On Linux, use `python3` if needed.

```sh
# Run the protocol tests
python -m unittest discover -s tests -v

# Start the dispatcher and four workers for one baseline run
python -m main

# Run all four scenarios once each
python run_experiments.py --runs 1
```

The baseline prints `UDP Test: PASS` on success. The experiment runner uses `127.0.0.1:5000` and saves each session in a new timestamped folder under `results/phase3/`. Check `measurements.csv` for completion times, retries, and failures.

For Linux network namespaces, packet capture permissions, and five-run experiments, see [the setup guide](README.txt) and [Linux scripts](scripts/).

## Code guide

| Start here | What to look for |
| --- | --- |
| [Dispatcher](rjdap/server.py) | Scheduling, timeouts, reassignment, and duplicate suppression |
| [Worker](rjdap/worker.py) | Registration, heartbeats, computation, and result retries |
| [Protocol](rjdap/protocol/) | The 15-byte header, CRC32, message types, and fragmentation |
| [Transport](rjdap/transport/) | Packet logging and simulated loss and delay |
| [Experiment runner](rjdap/experiments.py) | Process startup, scenario settings, and measurement collection |
| [Tests](tests/) and [tools](tools/) | Protocol checks, plotting, and trace extraction |
