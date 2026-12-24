#!/usr/bin/env bash
# Run on native Linux or a Linux VM. All impairment is isolated in a private
# network namespace; the host interface and its queue discipline are untouched.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ "$(uname -s)" != Linux ]]; then
    echo "run_netem.sh requires a Linux kernel (not Git Bash on Windows)." >&2
    exit 2
fi

PORT="${PORT:-5000}"
RUNS="${RUNS:-5}"
PYTHON="${PYTHON:-python3}"
CAPTURE="${CAPTURE:-1}"
PYTHON_BIN="$(command -v "$PYTHON")" || { echo "Python 3 is required." >&2; exit 2; }
for tool in sudo ip tc; do
    command -v "$tool" >/dev/null || { echo "Missing $tool (install iproute2 and sudo)." >&2; exit 2; }
done
"$PYTHON_BIN" -c 'import sys; assert sys.version_info >= (3,10), "Python 3.10+ required"'
if [[ "$CAPTURE" == 1 ]]; then
    command -v dumpcap >/dev/null || { echo "Install Wireshark/dumpcap or set CAPTURE=0." >&2; exit 2; }
    capture_args=(--capture --interface lo)
elif [[ "$CAPTURE" == 0 ]]; then
    capture_args=()
else
    echo "CAPTURE must be 0 or 1." >&2
    exit 2
fi
# The Python endpoints bind 127.0.0.1, so use lo inside the namespace.
namespace="rjdap-$$"
results="$(pwd)/results/linux_netem/$(date +%Y%m%d_%H%M%S)_$$"
mkdir -p "$results"
uid="$(id -u)"
created=0
cleanup() {
    if [[ "$created" == 1 ]]; then
        sudo ip netns del "$namespace" || true
    fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sudo ip netns add "$namespace"
created=1
sudo ip netns exec "$namespace" ip link set lo up

tc_ns() { sudo ip netns exec "$namespace" tc "$@"; }
run_case() {
    local scenario="$1"
    # Demote Python to the original user so logs remain user-owned. Capture
    # requires permission to use dumpcap as that user.
    sudo ip netns exec "$namespace" sudo -u "#$uid" -- "$PYTHON_BIN" \
        run_experiments.py --scenario "$scenario" --runs "$RUNS" --window 8 \
        --port "$PORT" --external-netem --output "$results/$scenario" "${capture_args[@]}"
}

run_case baseline
run_case crash
tc_ns qdisc add dev lo root netem loss 10%
run_case loss
tc_ns qdisc del dev lo root
# Default traffic uses band 1:1; ONLY UDP packets from the server's port
# enter 1:3 and receive the 150ms delay. No worker-outbound delay.
tc_ns qdisc add dev lo root handle 1: prio bands 3 priomap 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0
tc_ns qdisc add dev lo parent 1:3 handle 30: netem delay 150ms
tc_ns filter add dev lo protocol ip parent 1: prio 1 u32 \
    match ip protocol 17 0xff match ip sport "$PORT" 0xffff flowid 1:3
run_case delayed_ack
# Merge the per-scenario results into the common CSV used by plot_results.py.
"$PYTHON_BIN" - "$results" <<'PY'
import csv
from pathlib import Path
import sys
root = Path(sys.argv[1])
files = [next((root / scenario).glob("*/measurements.csv"))
         for scenario in ("baseline", "crash", "loss", "delayed_ack")]
with (root / "measurements.csv").open("w", newline="", encoding="utf-8") as dst:
    writer = None
    for source in files:
        with source.open(newline="", encoding="utf-8") as src:
            reader = csv.DictReader(src)
            if writer is None:
                writer = csv.DictWriter(dst, fieldnames=reader.fieldnames)
                writer.writeheader()
            writer.writerows(reader)
print("Linux netem evidence:", root)
PY
