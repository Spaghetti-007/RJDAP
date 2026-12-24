"""Command-line entry point for the RJDAP experiment runner."""
from multiprocessing import freeze_support

from rjdap.experiments import main

if __name__ == "__main__":
    freeze_support()
    raise SystemExit(main())
