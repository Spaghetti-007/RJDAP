import struct

# RJDAP Protocol Configuration

PROTOCOL_ID = 0x524A
PROTOCOL_VERSION = 1

# Binary Header Configuration

HEADER_FORMAT = "!HBBIHBI"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)

# Network Configuration

MAX_PAYLOAD_SIZE = 512
DEFAULT_SERVER_PORT = 5000

# Reliability Configuration

DEFAULT_TIMEOUT_MS = 200
MAX_RETRY_ATTEMPTS = 5
HEARTBEAT_INTERVAL_MS = 1000

# Task Configuration

TOTAL_TASKS = 1000
MIN_WORKERS = 4
