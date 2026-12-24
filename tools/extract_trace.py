"""Extract repeated RJDAP result frames from a genuine capture using tshark."""
import csv,subprocess,struct,sys
from collections import defaultdict
from pathlib import Path
def extract(capture,tshark):
    out=subprocess.check_output([tshark,"-r",str(capture),"-Y","udp.port==5000","-T","fields","-e","frame.number","-e","frame.time_relative","-e","udp.srcport","-e","udp.dstport","-e","udp.payload"],text=True)
    rows=[]
    for line in out.splitlines():
        fields=line.split("\t")
        if len(fields)!=5: continue
        try:
            p=bytes.fromhex(fields[4].replace(":",""))
            ident,version,kind,task,worker,attempt,crc=struct.unpack("!HBBIHBI",p[:15])
        except (ValueError,struct.error):continue
        if ident!=0x524a:continue
        rows.append(dict(frame=int(fields[0]),time=float(fields[1]),src=fields[2],dst=fields[3],kind=kind,task=task,worker=worker,attempt=attempt))
    groups=defaultdict(list)
    for r in rows:
        if r["kind"]==4: groups[(r["task"],r["worker"],r["attempt"])].append(r)
    for (task,worker,attempt),g in groups.items():
        if len(g)>=2:
            ack=[r for r in rows if r["kind"]==5 and (r["task"],r["worker"],r["attempt"])==(task,worker,attempt)]
            if ack:
                return sorted(g+ack,key=lambda r:r["frame"])[:10]
    raise RuntimeError("No repeat and ACK found")
if __name__=="__main__":
    capture=Path(sys.argv[1]); tshark=sys.argv[2] if len(sys.argv)>2 else "tshark"
    rows=extract(capture,tshark)
    w=csv.DictWriter(sys.stdout,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
