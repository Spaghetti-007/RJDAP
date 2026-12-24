"""Optional bounded fragmentation for RJDAP v1 JSON payloads."""
import struct
import time
from rjdap.protocol.constants import HEADER_SIZE, MAX_PAYLOAD_SIZE
from rjdap.protocol.messages import create_message
from rjdap.protocol.header import ProtocolError

MARKER=b"\xffR"  # cannot begin a valid UTF-8 JSON payload
ENVELOPE=struct.Struct("!2sHH")
CHUNK=MAX_PAYLOAD_SIZE-HEADER_SIZE-ENVELOPE.size
MAX_FRAGMENTS=34   # at most 16,694 bytes
TTL=2.0

def encode_packets(kind, task, worker, attempt, payload=b""):
    if len(payload)<=MAX_PAYLOAD_SIZE-HEADER_SIZE:
        return [create_message(kind,task,worker,attempt,payload)]
    count=(len(payload)+CHUNK-1)//CHUNK
    if count>MAX_FRAGMENTS:
        raise ValueError("Logical payload exceeds fragmentation limit")
    return [create_message(kind,task,worker,attempt,
             ENVELOPE.pack(MARKER,index,count)+payload[index*CHUNK:(index+1)*CHUNK])
            for index in range(count)]

class FragmentAssembler:
    def __init__(self):
        self.parts={}
    def accept(self,kind,header,payload,address):
        now=time.monotonic()
        for key,(deadline,_,_) in list(self.parts.items()):
            if deadline<=now: del self.parts[key]
        if not payload.startswith(MARKER): return payload
        if len(payload)<ENVELOPE.size: raise ProtocolError("Short fragment envelope")
        _,index,count=ENVELOPE.unpack_from(payload)
        body=payload[ENVELOPE.size:]
        if not 2<=count<=MAX_FRAGMENTS or index>=count or not body or (index<count-1 and len(body)!=CHUNK):
            raise ProtocolError("Invalid fragment")
        key=(address,kind,header["task_id"],header["worker_id"],header["attempt_num"])
        if key not in self.parts:
            if len(self.parts)>=128: raise ProtocolError("Fragment buffer full")
            self.parts[key]=(now+TTL,count,{})
        _,expected,parts=self.parts[key]
        if count!=expected or (index in parts and parts[index]!=body):
            del self.parts[key]
            raise ProtocolError("Conflicting fragments")
        parts[index]=body
        if len(parts)!=count: return None
        del self.parts[key]
        return b"".join(parts[i] for i in range(count))
