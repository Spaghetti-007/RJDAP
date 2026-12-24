#!/usr/bin/env bash
# Quick Linux smoke test: verify it is actually Linux before reporting results.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "$(uname -s)" != Linux ]]; then
    echo "Linux kernel required; Windows Git Bash is not a Linux test." >&2
    exit 2
fi
PYTHON="${PYTHON:-python3}"
"$PYTHON" -c 'import platform, sys; assert sys.version_info >= (3,10); print(platform.platform(), sys.version)'
"$PYTHON" -m unittest discover -s tests -v
"$PYTHON" run_experiments.py --runs 1 --output results/linux_smoke
echo "Linux application-level UDP smoke test passed."
