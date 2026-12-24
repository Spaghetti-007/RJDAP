import json
import socket
import time
from rjdap.protocol.constants import DEFAULT_SERVER_PORT, MAX_PAYLOAD_SIZE, MAX_RETRY_ATTEMPTS
from rjdap.protocol.messages import MessageType as M, create_message, decode_message
from rjdap.protocol.header import ProtocolError
from rjdap.transport.link import Link
from rjdap.protocol.fragments import encode_packets, FragmentAssembler
from rjdap.transport.logger import log_packet

class RJDAPWorker:
    def __init__(self, seed=0, loss=0, port=DEFAULT_SERVER_PORT, crash_target=False):
        self.socket = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        self.socket.bind(("127.0.0.1",0))
        self.socket.settimeout(.005)
        self.server_address = ("127.0.0.1",port)
        self.link = Link(self.socket,"worker",seed,loss)
        self.fragments = FragmentAssembler()
        self.worker_id = 0
        self.cache = {}
        self.pending = {}
        self.acked = set()
        self.executions = 0
        self.busy = 0
        self.crash_target = crash_target
        self.started = time.monotonic()

    def send(self, kind, task=0, attempt=0, payload=b""):
        for packet in encode_packets(kind,task,self.worker_id,attempt,payload):
            self.link.send(packet,self.server_address)

    def start(self, stop=None, crash_ready=None, idle=None, executed=None, index=0):
        next_control = 0
        try:
            while stop is None or not stop.is_set():
                now = time.monotonic()
                if idle is not None:
                    idle[index] = max(0,(now-self.started-self.busy)*1000)
                    executed[index] = self.executions
                self.link.flush()
                if now >= next_control:
                    self.send(M.HEARTBEAT if self.worker_id else M.WORKER_JOIN)
                    next_control = now + (1 if self.worker_id else .2)
                for (task,attempt),(payload,deadline,count) in list(self.pending.items()):
                    if now >= deadline:
                        if count >= MAX_RETRY_ATTEMPTS:
                            del self.pending[(task,attempt)]
                            continue
                        self.send(M.TASK_RESULT,task,attempt,payload)
                        self.pending[(task,attempt)] = (payload,now+.35,count+1)
                try:
                    packet,address = self.socket.recvfrom(65535)
                except (socket.timeout, ConnectionResetError):
                    continue
                if address != self.server_address:
                    continue
                try:
                    kind,h,payload=decode_message(packet)
                except (ValueError,TypeError,ProtocolError):
                    continue
                task,worker,attempt=h["task_id"],h["worker_id"],h["attempt_num"]
                log_packet("RECV",kind,task,worker,len(packet),"worker",attempt)
                try:
                    payload=self.fragments.accept(kind,h,payload,address)
                except ProtocolError:
                    continue
                if payload is None: continue
                if kind == M.WORKER_JOIN:
                    self.worker_id = worker
                elif kind == M.TASK_DISPATCH and worker and self.worker_id in (0,worker):
                    self.worker_id = worker
                    try:
                        number=json.loads(payload)["number"]
                        if type(number) is not int or number != task:
                            continue
                    except (ValueError,TypeError,KeyError):
                        continue
                    if self.crash_target and crash_ready is not None:
                        crash_ready.set()
                        time.sleep(10)  # parent hard-kills while this task is outstanding
                    begin=time.monotonic()
                    if task not in self.cache:
                        self.cache[task]=json.dumps({"result":number*number}).encode()
                        self.executions += 1
                    self.busy += time.monotonic()-begin
                    key=(task,attempt)
                    if key not in self.acked:
                        self.send(M.TASK_RESULT,task,attempt,self.cache[task])
                        self.pending[key]=(self.cache[task],time.monotonic()+.35,1)
                elif kind == M.ACK_RESULT and worker == self.worker_id:
                    key=(task,attempt)
                    self.pending.pop(key,None)
                    self.acked.add(key)
        except KeyboardInterrupt:
            pass
        finally:
            self.socket.close()

if __name__ == "__main__":
    RJDAPWorker().start()
