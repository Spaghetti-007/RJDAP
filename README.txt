RJDAP | CSE361 | Team 7
=======================

Open this Network folder in VS Code. Use Python 3.10 or newer. The server,
workers, tests and experiment runner use only the Python standard library.
Use python3 in place of python on Linux if needed.

Run from this folder
--------------------
    python -m main
    python -m unittest discover -s tests -v
    python run_experiments.py --runs 1
    python run_experiments.py --runs 5 --capture

The first command runs 1,000 tasks on four loopback workers with one outstanding
task per worker. The experiment runner uses eight slots per worker. It covers
baseline, hard worker crash, 10% packet loss and 150 ms server-outbound delay.
Default runs use software impairment over real IPv4 UDP on 127.0.0.1:5000.
The default seeds are 361 to 365. Use --help for individual scenario options.
The optional --capture flag needs dumpcap (Wireshark) and capture permission.
It records the first two runs of each scenario. Windows captures last 10 s.
The measured completion time excludes registration and the final 800 ms drain.

Folder guide
------------
    main.py                 Small baseline entry point
    run_experiments.py      Command-line interface for all scenarios
    rjdap/                  Dispatcher, worker and experiment runner
    rjdap/protocol/         Wire format, CRC and fragmentation
    rjdap/transport/        UDP simulation and packet logs
    tests/                  Protocol and reliability unit tests
    scripts/                Linux validation scripts
    tools/                  Plotting, trace extraction and baseline runs
    tools/reporting/        PDF and slide generators
    docs/phase1/            Original proposal and draft specification
    docs/phase2/            Updated Mini-RFC with sections 4-7
    results/phase2/         Archived Windows, Linux netem and fragmentation trials
    docs/phase3/            Final reports, slides, demo script, checklist and plots
    results/phase3/         Measured packet logs, raw CSVs and PCAP traces
    .github/workflows/      Private CI validation
    .vscode/                Editor tasks and interpreter preferences

New runs get a timestamped results directory. Git tracks the archived Phase 2
results and the original Phase 3 measurement session. Local archives stay outside the repository.

Linux
-----
    bash scripts/test_linux.sh
    CAPTURE=0 RUNS=1 bash scripts/run_netem.sh
    bash scripts/run_netem.sh

The smoke test runs the same software scenarios on Linux. The netem runner
uses sudo, iproute2 and Linux kernel support for network namespaces and netem.
It creates a temporary namespace with its own loopback device. It applies
bidirectional loss and server-only outbound delay in separate scenarios.
The script removes the namespace on exit. The full run uses five repetitions
and requires dumpcap permissions for the calling user. On Debian/Ubuntu, the
relevant packages are python3, iproute2, sudo and wireshark-common.
Linux netem runs write a combined CSV under results/linux_netem/<session>/.
A successful workflow saves test logs and measurements with its run.

Evidence and reproduction
-------------------------
The original report uses results/phase3/20261224_202902/ on Windows. That
directory contains 20 runs and eight captures. Timings in that report predate
the logging optimization. New runs record the OS, kernel and Python version.
The logger keeps one line-buffered CSV open per process. The 200 ms dispatch
deadline, 350 ms ACK retry, five-send limits and 512-byte datagrams are unchanged.
A server registers each result once even when different workers compute it.

For the archived report, substitute the paths below for its older script paths.
Plotting requires matplotlib. Trace extraction requires tshark on PATH.

    python tools/plot_results.py results/phase3/20261224_202902/measurements.csv
    python tools/extract_trace.py results/phase3/20261224_202902/loss_361/traffic.pcap
    python -m tools.run_baseline

Generated plots go to results/plots/. The report and slide builders are optional
authoring tools for the historical Windows data. They require ReportLab and the
original Artifact Tool runtime respectively. They are unnecessary for testing.

Demo
----
Phase 1 video
https://drive.google.com/file/d/1dyXRzsqJ9HIdLDszshwByG9ObRvlZML1/view?usp=drive_link
Final demo video pending. See docs/phase3/DEMO_SCRIPT.md.
