import struct
import zlib

from rjdap.protocol.constants import (
    PROTOCOL_ID,
    PROTOCOL_VERSION,
    HEADER_FORMAT,
    HEADER_SIZE
)


class ProtocolError(Exception):
    """Raised when an invalid RJDAP packet is received."""
    pass


def calculate_checksum(payload: bytes) -> int:
    """Calculate CRC32 checksum for the payload."""
    return zlib.crc32(payload) & 0xFFFFFFFF


def build_header(
    message_type: int,
    task_id: int = 0,
    worker_id: int = 0,
    attempt_num: int = 0,
    payload: bytes = b""
) -> bytes:
    """Build the binary RJDAP header."""

    if not isinstance(payload, bytes):
        raise TypeError("Payload must be bytes")

    checksum = calculate_checksum(payload)

    try:
        return struct.pack(
            HEADER_FORMAT,
            PROTOCOL_ID,
            PROTOCOL_VERSION,
            message_type,
            task_id,
            worker_id,
            attempt_num,
            checksum
        )
    except struct.error as error:
        raise ValueError(f"Invalid header field: {error}") from error


def parse_packet(packet: bytes) -> tuple:
    """Parse and validate a complete RJDAP packet."""

    if len(packet) < HEADER_SIZE:
        raise ProtocolError("Packet is smaller than the header")

    header_data = packet[:HEADER_SIZE]
    payload = packet[HEADER_SIZE:]

    (
        protocol_id,
        version,
        message_type,
        task_id,
        worker_id,
        attempt_num,
        received_checksum
    ) = struct.unpack(HEADER_FORMAT, header_data)

    if protocol_id != PROTOCOL_ID:
        raise ProtocolError("Invalid protocol ID")

    if version != PROTOCOL_VERSION:
        raise ProtocolError("Unsupported protocol version")

    expected_checksum = calculate_checksum(payload)

    if received_checksum != expected_checksum:
        raise ProtocolError("Payload checksum mismatch")

    header = {
        "protocol_id": protocol_id,
        "version": version,
        "message_type": message_type,
        "task_id": task_id,
        "worker_id": worker_id,
        "attempt_num": attempt_num,
        "payload_checksum": received_checksum
    }

    return header, payload
