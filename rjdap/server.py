import socket
import json
import time
from collections import deque, Counter
from rjdap.protocol.constants import DEFAULT_SERVER_PORT, MAX_PAYLOAD_SIZE, TOTAL_TASKS, MAX_RETRY_ATTEMPTS
from rjdap.protocol.messages import MessageType as M, create_message, decode_message
from rjdap.protocol.header import ProtocolError
from rjdap.transport.logger import log_packet
from rjdap.transport.link import Link
from rjdap.protocol.fragments import encode_packets, FragmentAssembler

class RJDAPServer:
    def __init__(self, seed=0, loss=0, delay=0, port=DEFAULT_SERVER_PORT, window=8, expected_workers=4):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.bind(("127.0.0.1", port))
        self.socket.settimeout(.005)
        self.link = Link(self.socket, "server", seed, loss, delay)
        self.fragments = FragmentAssembler()
        self.window, self.expected_workers = window, expected_workers
        self.workers = {}
        self.addresses = {}
        self.last_seen = {}
        self.pending = {}
        self.ready = deque(range(1, TOTAL_TASKS+1))
        self.attempts = Counter()
        self.issued = {}
        self.results = {}
        self.distribution = Counter()
        self.reassigned = self.duplicates = self.retries = 0
        self.failed = set()
        self.started = None
        self.finished = None
        self.last_worker = {}
        self.suspect = set()
        self.rto = .2

    def send(self, kind, task, worker, attempt=0, payload=b""):
        for packet in encode_packets(kind, task, worker, attempt, payload):
            self.link.send(packet, self.workers[worker])

    def schedule(self):
        now = time.monotonic()
        if self.started is None:
            if len(self.workers) < self.expected_workers:
                return
            self.started = now
        expired = Counter()
        for task, (worker, attempt, timestamp) in list(self.pending.items()):
            if now-timestamp >= self.rto:
                del self.pending[task]
                expired[worker] += 1
                if self.attempts[task] >= MAX_RETRY_ATTEMPTS:
                    self.failed.add(task)
                else:
                    self.ready.appendleft(task)
        self.suspect.update(w for w,n in expired.items() if n >= 3)
        live = [w for w in self.workers if now-self.last_seen[w] < 3]
        available = [w for w in live if w not in self.suspect] or live
        loads = Counter(w for w, _, _ in self.pending.values())
        for _ in range(len(self.ready)):
            if not self.ready:
                break
            task = self.ready.popleft()
            if task in self.results or task in self.failed:
                continue
            candidates = [w for w in available if loads[w] < self.window]
            if not candidates:
                self.ready.appendleft(task)
                break
            previous = self.last_worker.get(task)
            worker = min(candidates, key=lambda w:(w == previous, loads[w], w))
            self.attempts[task] += 1
            attempt = self.attempts[task]
            if previous is not None:
                self.retries += 1
                self.reassigned += int(previous != worker)
            self.last_worker[task] = worker
            self.issued.setdefault(task, set()).add((worker, attempt))
            self.pending[task] = (worker, attempt, now)
            self.distribution[worker] += 1
            loads[worker] += 1
            self.send(M.TASK_DISPATCH, task, worker, attempt, json.dumps({"number":task}).encode())

    def handle(self, packet, address):
        try:
            kind, h, payload = decode_message(packet)
        except (ValueError, TypeError, ProtocolError):
            return
        task, worker, attempt = h["task_id"], h["worker_id"], h["attempt_num"]
        log_packet("RECV",kind,task,worker,len(packet),"server",attempt)
        try:
            payload = self.fragments.accept(kind,h,payload,address)
        except ProtocolError:
            return
        if payload is None: return
        if kind == M.WORKER_JOIN:
            if address not in self.addresses:
                worker = len(self.workers)+1
                self.addresses[address] = worker
                self.workers[worker] = address
            worker = self.addresses[address]
            self.last_seen[worker] = time.monotonic()
            self.send(M.WORKER_JOIN, 0, worker)
            return
        if self.workers.get(worker) != address:
            return
        self.last_seen[worker] = time.monotonic()
        self.suspect.discard(worker)
        if kind != M.TASK_RESULT or (worker, attempt) not in self.issued.get(task, set()):
            return
        try:
            result = json.loads(payload)["result"]
            if type(result) is not int or result != task*task:
                return
        except (ValueError, TypeError, KeyError):
            return
        if task in self.results:
            self.duplicates += 1
        else:
            self.results[task] = result
            self.pending.pop(task, None)
            self.failed.discard(task)
            if len(self.results) == TOTAL_TASKS:
                self.finished = time.monotonic()
        self.send(M.ACK_RESULT, task, worker, attempt)

    def start(self, stop=None, ready=None, complete=None, out=None):
        if ready is not None:
            ready.set()
        try:
            while stop is None or not stop.is_set():
                self.link.flush()
                self.schedule()
                try:
                    packet, address = self.socket.recvfrom(65535)
                    self.handle(packet,address)
                except (socket.timeout, ConnectionResetError):
                    pass
                if self.finished is not None and complete is not None:
                    complete.set()
        except KeyboardInterrupt:
            pass
        finally:
            if out is not None:
                out.put({"completed":len(self.results),"correct":all(v==k*k for k,v in self.results.items()),
                         "completion_s":(self.finished or time.monotonic())-(self.started or time.monotonic()),
                         "reassigned":self.reassigned,"retries":self.retries,"duplicates":self.duplicates,
                         "failed":len(self.failed),"distribution":dict(self.distribution)})
            self.socket.close()

if __name__ == "__main__":
    RJDAPServer().start()
