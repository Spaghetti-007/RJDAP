"""Seeded, non-blocking application-level UDP impairment for cross-platform experiments."""
import heapq
import random
import time
from rjdap.protocol.messages import decode_message
from rjdap.transport.logger import log_packet

class Link:
    def __init__(self, sock, role, seed=0, loss=0, delay=0):
        self.sock, self.role = sock, role
        self.rng = random.Random(seed)
        self.loss, self.delay = loss, delay
        self.queue = []
        self.serial = 0

    def send(self, packet, address):
        if self.rng.random() < self.loss:
            self.log("DROP", packet)
            return
        self.serial += 1
        heapq.heappush(self.queue, (time.monotonic()+self.delay, self.serial, packet, address))
        self.flush()

    def log(self, direction, packet):
        kind, header, _ = decode_message(packet)
        log_packet(direction, kind, header["task_id"], header["worker_id"],
                   len(packet), self.role, header["attempt_num"])

    def flush(self):
        now = time.monotonic()
        while self.queue and self.queue[0][0] <= now:
            _, _, packet, address = heapq.heappop(self.queue)
            self.sock.sendto(packet, address)
            self.log("SEND", packet)
