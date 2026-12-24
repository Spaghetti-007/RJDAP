"""Write each process's packet events to one line-buffered CSV stream."""
import atexit
import csv
from datetime import datetime, timezone
import os
from pathlib import Path

DEFAULT_LOG_DIR = Path(__file__).resolve().parents[2] / "results" / "logs"
_streams = {}


def close_logs():
    for stream, _ in _streams.values():
        stream.close()
    _streams.clear()


atexit.register(close_logs)


def log_packet(direction, message_type, task_id, worker_id, packet_size, role, attempt=0):
    key = (os.environ.get("RJDAP_LOG_DIR"), role, os.getpid())
    if key not in _streams:
        root = Path(key[0] or DEFAULT_LOG_DIR)
        root.mkdir(parents=True, exist_ok=True)
        path = root / f"{role}_{key[2]}.csv"
        # A crash test can kill the worker without normal process shutdown.
        stream = path.open("a", newline="", encoding="utf-8", buffering=1)
        writer = csv.writer(stream)
        if stream.tell() == 0:
            writer.writerow(["timestamp", "direction", "message_type", "task_id",
                             "worker_id", "packet_size", "attempt"])
        _streams[key] = (stream, writer)
    _streams[key][1].writerow([
        datetime.now(timezone.utc).isoformat(), direction, message_type.name,
        task_id, worker_id, packet_size, attempt
    ])
