"""Compatibility entry point for the original automated local test."""
import multiprocessing as mp
from pathlib import Path
from datetime import datetime
from rjdap.experiments import run_one

def run_test():
    folder=Path(__file__).resolve().parent/"results"/"manual"/datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    result=run_one("baseline",361,folder,window=1)
    print("UDP Test: PASS" if result["passed"] else "UDP Test: FAIL")
    return result["passed"]

if __name__=="__main__":
    mp.freeze_support()
    raise SystemExit(0 if run_test() else 1)
