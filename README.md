# RJDAP

Team 7 · CSE361 · Reliable Job Dispatch and Aggregation Protocol

A dispatcher sends 1,000 integer-square tasks to four workers over UDP. Workers
can repeat a computation after a timeout. The dispatcher counts each task ID once.

## Run locally

Use Python 3.10 or later from the repository root. The tests and UDP runner use
only the standard library. Use `python3` on Linux if needed.

```sh
python -m unittest discover -s tests -v
python -m main
python run_experiments.py --runs 1
```

The last command runs a baseline, a worker crash, 10% packet loss and 150 ms
outbound delay on localhost. Each run writes a new folder under `results/phase3/`.

## Project guide

| Path | Contents |
| --- | --- |
| [rjdap](rjdap/) | Dispatcher, worker and experiment runner |
| [protocol](rjdap/protocol/) | Header, messages, CRC and fragmentation |
| [transport](rjdap/transport/) | Packet logging, simulated loss and delay |
| [tests](tests/) | Protocol and result handling tests |
| [scripts](scripts/) | Linux smoke tests and network namespace experiments |
| [tools](tools/) | Baseline measurements, plots, trace extraction and report builders |
| [docs](docs/) | Phase 1 proposal, Phase 2 Mini-RFC and Phase 3 deliverables |
| [results](results/phase3/20261224_202902/) | Original 20 Windows runs and eight packet captures |

## Evidence

The [Phase 2 Mini-RFC](docs/phase2/RJDAP_Mini_RFC_Phase2.pdf) documents the earlier implementation. Its [archived results](results/phase2/) include 20 Windows runs, 20 Linux netem runs and four fragmentation checks. These measurements predate the Phase 3 code.

The [technical report](docs/phase3/RJDAP_Technical_Report.pdf) uses Windows
application-level impairment. Linux netem is a separate experiment.
See the [Mini-RFC](docs/phase3/RJDAP_Final_Mini_RFC.pdf) for the wire format
and [README.txt](README.txt) for capture instructions, Linux setup and demo status.
