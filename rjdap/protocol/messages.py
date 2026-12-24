from enum import IntEnum

from rjdap.protocol.header import build_header, parse_packet, ProtocolError
from rjdap.protocol.constants import MAX_PAYLOAD_SIZE, HEADER_SIZE


class MessageType(IntEnum):
    # Worker initialization
    WORKER_JOIN = 1

    # Worker status
    HEARTBEAT = 2

    # Task exchange
    TASK_DISPATCH = 3
    TASK_RESULT = 4
    ACK_RESULT = 5


def create_message(
    message_type: MessageType,
    task_id: int = 0,
    worker_id: int = 0,
    attempt_num: int = 0,
    payload: bytes = b""
) -> bytes:
    """
    Create a complete RJDAP message:
    Binary Header + Payload.
    """

    if not isinstance(payload, bytes):
        raise TypeError("Payload must be bytes")

    packet_size = HEADER_SIZE + len(payload)

    if packet_size > MAX_PAYLOAD_SIZE:
        raise ValueError(
            f"Packet size exceeds maximum of {MAX_PAYLOAD_SIZE} bytes"
        )

    header = build_header(
        message_type=int(message_type),
        task_id=task_id,
        worker_id=worker_id,
        attempt_num=attempt_num,
        payload=payload
    )

    return header + payload


def decode_message(packet: bytes) -> tuple:
    """
    Decode a complete RJDAP message.

    Returns:
        message_type, header, payload
    """

    if len(packet) > MAX_PAYLOAD_SIZE:
        raise ProtocolError("Packet exceeds maximum allowed size")

    header, payload = parse_packet(packet)

    try:
        message_type = MessageType(header["message_type"])
    except ValueError:
        raise ProtocolError("Unknown message type")

    return message_type, header, payload
