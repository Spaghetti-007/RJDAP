
import subprocess
import sys
import csv
import time
import statistics
from pathlib import Path


# Local Baseline Configuration
NUMBER_OF_RUNS = 5
TEST_TIMEOUT = 30

PROJECT_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_DIR / "results"
RESULTS_FILE = RESULTS_DIR / "baseline_results.csv"


def run_one_test(run_number):

    print(f"\n========== RUN {run_number} ==========")

    start_time = time.perf_counter()

    try:
        result = subprocess.run(
            [sys.executable, "-u", "-m", "main"],
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
            timeout=TEST_TIMEOUT
        )

        elapsed_time = (
            time.perf_counter() - start_time
        )

        print(result.stdout)

        if result.stderr:
            print(result.stderr)

        passed = (
            result.returncode == 0
            and "UDP Test: PASS" in result.stdout
        )

    except subprocess.TimeoutExpired:
        elapsed_time = (
            time.perf_counter() - start_time
        )

        print("[BASELINE] Test timed out")
        passed = False

    status = "PASS" if passed else "FAIL"

    print(f"[BASELINE] Status: {status}")
    print(f"[BASELINE] Time: {elapsed_time:.3f} seconds")

    return [
        run_number,
        status,
        round(elapsed_time, 3)
    ]


def run_baseline():

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    results = []

    print("[BASELINE] Starting Local tests")

    for run_number in range(1, NUMBER_OF_RUNS + 1):

        test_result = run_one_test(run_number)

        results.append(test_result)

        # Small pause between tests
        time.sleep(1)

    # Save results to CSV
    with open(
        RESULTS_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "run_number",
            "status",
            "completion_time_seconds"
        ])

        writer.writerows(results)

    # Calculate statistics for successful runs
    successful_times = [
        row[2] for row in results
        if row[1] == "PASS"
    ]

    print("\n========== BASELINE SUMMARY ==========")

    print(f"Total Runs: {NUMBER_OF_RUNS}")
    print(f"Passed: {len(successful_times)}")
    print(f"Failed: {NUMBER_OF_RUNS - len(successful_times)}")

    if successful_times:

        print(f"Minimum Time: {min(successful_times):.3f} s")

        print(
            f"Median Time: "
            f"{statistics.median(successful_times):.3f} s"
        )

        print(f"Maximum Time: {max(successful_times):.3f} s")

    print(f"Results saved to: {RESULTS_FILE}")
    print("======================================")

    if len(successful_times) != NUMBER_OF_RUNS:
        sys.exit(1)


if __name__ == "__main__":
    run_baseline()
