"""Build the final Mini-RFC and technical report from actual experiment evidence.
Requires reportlab. Run from Network, passing the phase3 session directory.
"""
import argparse,csv,statistics,json,sys,io,zipfile
from collections import defaultdict
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.lib.utils import ImageReader

p=argparse.ArgumentParser();p.add_argument("session",type=Path);p.add_argument("--output",type=Path,default=Path("docs/phase3"));p.add_argument("--linux-archive",type=Path,default=Path("results/phase3/linux-netem-20261226.zip"));a=p.parse_args()
out=a.output;out.mkdir(exist_ok=True,parents=True)
rows=list(csv.DictReader((a.session/"measurements.csv").open()))
names=["baseline","crash","loss","delayed_ack"]; labels=["Baseline","Worker crash","10% loss","150 ms delay"]
groups=[[r for r in rows if r["scenario"]==n] for n in names]
if any(len(g)!=5 for g in groups):raise SystemExit("Need five completed measurements per scenario")
def distinct_from_log(log_rows, expected):
    attempts = defaultdict(dict)
    for e in log_rows:
        if e["message_type"] == "TASK_DISPATCH" and e["direction"] in ("SEND","DROP"):
            attempts[e["task_id"]][int(e["attempt"])] = e["worker_id"]
    counts = []
    for task in attempts.values():
        workers = [v for _,v in sorted(task.items())]
        counts.append(sum(x != y for x,y in zip(workers, workers[1:])))
    if sum(counts) != int(expected):
        raise ValueError(f"Reassignment log mismatch: {sum(counts)} != {expected}")
    return sum(n > 0 for n in counts)

for row in rows:
    folder = a.session / f'{row["scenario"]}_{row["seed"]}'
    with next(folder.glob("server_*.csv")).open(newline="") as log:
        row["unique_reassigned"] = distinct_from_log(csv.DictReader(log), row["reassigned"])

with zipfile.ZipFile(a.linux_archive) as archive:
    paths = archive.namelist()
    root_csv, = [n for n in paths if n.startswith("linux_netem/") and n.count("/") == 2 and n.endswith("/measurements.csv")]
    linux_rows = list(csv.DictReader(io.StringIO(archive.read(root_csv).decode("utf-8"))))
    for row in linux_rows:
        suffix = f'/{row["scenario"]}_{row["seed"]}/server_'
        log, = [n for n in paths if n.startswith("linux_netem/") and suffix in n and n.endswith(".csv")]
        row["unique_reassigned"] = distinct_from_log(csv.DictReader(io.StringIO(archive.read(log).decode("utf-8"))), row["reassigned"])
    linux_pcaps = [n for n in paths if n.startswith("linux_netem/") and n.endswith("traffic.pcap")]
    assert len(linux_pcaps) == 8

linux_groups = [[r for r in linux_rows if r["scenario"]==n] for n in names]
assert all(len(g)==5 and all(x["completed"]=="1000" and x["correct"]=="True" and x["passed"]=="True" for x in g) for g in linux_groups)
def stats(key, source=groups):
    return [(min(v),statistics.median(v),max(v)) for g in source for v in [[float(r[key]) for r in g]]]
def variance(key, source):
    return [statistics.variance([float(r[key]) for r in g]) for g in source]
times=stats("completion_s"); reassigned=stats("reassigned"); duplicates=stats("duplicates"); idle=stats("worker_idle_time_ms"); executions=stats("executions")
passes=[sum(r["passed"]=="True" for r in g) for g in groups]
trace=list(csv.DictReader((out/"pcap_excerpt.csv").open()))
team=["Ahmed Mostafa Mousa  |  24P0030","Mohamed Ahmed Fouad  |  24P0049","Mohamed Wael Mohamed  |  24P0033","Youssef Salah Awad  |  24P0046"]
navy=colors.HexColor("#16334D"); teal=colors.HexColor("#007E87"); dark=colors.HexColor("#263746"); muted=colors.HexColor("#607182")
W,H=A4
class Doc:
    def __init__(self,name,kind):
        self.c=canvas.Canvas(str(out/name),pagesize=A4)
        self.c.setTitle(kind+" | RJDAP");self.kind=kind;self.n=0
    def page(self,title,subtitle=""):
        if self.n:self.c.showPage()
        self.n+=1;c=self.c
        c.setFillColor(navy);c.rect(0,H-94,W,94,fill=1,stroke=0)
        c.setFillColor(colors.white);c.setFont("Helvetica-Bold",12);c.drawString(42,H-28,"CSE361 / NETWORKS / TEAM 7")
        c.setFont("Helvetica-Bold",23);c.drawString(42,H-58,title)
        c.setFont("Helvetica",10);c.drawString(42,H-78,subtitle)
        c.setFillColor(muted);c.setFont("Helvetica",9);c.drawString(42,24,self.kind+" | RJDAP v1 | Fall 2026");c.drawRightString(W-42,24,str(self.n))
        self.y=H-122
    def text(self,s,style="body"):
        size=11 if style=="body" else 13
        font="Helvetica" if style=="body" else "Helvetica-Bold"
        para=Paragraph(escape(s),ParagraphStyle("x",fontName=font,fontSize=size,leading=size+4,textColor=dark if style=="body" else teal))
        _,h=para.wrap(W-84,900)
        if self.y-h<45:raise ValueError(f"page {self.n} exceeds content area: {s[:35]}")
        para.drawOn(self.c,42,self.y-h);self.y-=h+10
    def section(self,h,*paras):
        self.text(h,"head")
        for s in paras:self.text(s)
    def table(self,headers,data,widths,rh=28,fontsize=9.5):
        c=self.c
        x=42;
        if self.y-rh*(1+len(data))<45:raise ValueError("table overflow")
        for i,row in enumerate([headers]+data):
            c.setFillColor(navy if i==0 else (colors.HexColor("#EAF1F5") if i%2 else colors.white));c.rect(x,self.y-rh,sum(widths),rh,fill=1,stroke=0)
            c.setFillColor(colors.white if i==0 else dark);c.setFont("Helvetica-Bold" if i==0 else "Helvetica",fontsize)
            xx=x
            for v,w in zip(row,widths):
                if c.stringWidth(str(v), "Helvetica-Bold" if i==0 else "Helvetica", fontsize) > w-12:
                    raise ValueError(f"Table cell too wide on page {self.n}: {v}")
                c.drawString(xx+6,self.y-rh/2-3,str(v));xx+=w
            self.y-=rh
        self.y-=15
    def image(self,path,h=250):
        c=self.c
        if self.y-h<45:raise ValueError("image overflow")
        c.drawImage(str(path),42,self.y-h,width=W-84,height=h,preserveAspectRatio=True,anchor="c")
        self.y-=h+12
    def save(self):self.c.save()

def cover(d,title,subtitle):
    d.page(title,subtitle)
    d.section("Reliable Job Dispatch & Aggregation Protocol","Project 2: central UDP dispatcher with four compute workers. The task queue contains 1,000 independent integer-square operations. Version 1 preserves the original compact header and extends the prototype with reliability features.")
    d.section("Team members",*team)
    d.section("Scope","The protocol and experiments are written in Python. This document describes the implemented behavior, measured Windows application-level and Linux kernel netem loopback results. The server accepts at most one valid result per task; it cannot guarantee a single physical computation under failure.")
    d.section("Evidence set",f"Windows session {a.session.name}; Linux GitHub Actions run 6 (commit 04ba435, 26 December 2026 Cairo time). Each platform: five runs per scenario, seeds 361-365, eight Wireshark captures. See results/phase3/linux-netem-20261226.zip.")

r=Doc("RJDAP_Final_Mini_RFC.pdf","Final Mini-RFC")
cover(r,"Final Mini-RFC","Protocol specification / version 1")
r.page("1. Introduction","Purpose and assumptions")
r.section("Motivation","UDP preserves message boundaries and avoids a connection handshake, but it may lose, duplicate, or reorder packets. RJDAP adds delivery control at the application layer for independent deterministic jobs.")
r.section("Constraints","Four or more workers; 1,000 numbered tasks in the standard experiment; IPv4 UDP port 5000; maximum application datagram 512 bytes including header. Tasks are idempotent and results are deterministic. A worker with no traffic for 3 s is considered unavailable.")
r.section("2. Protocol Architecture","The dispatcher owns the queue, the attempt ledger, the current in-flight assignment and accepted results. Workers register by source endpoint, maintain their computed-result cache and keep an ACK-pending map. There is no peer-to-peer traffic.")
r.table(["State","Event","Next state"],[["Queued","dispatch attempt 1","In flight"],["In flight","200 ms expires","Queued / failed"],["In flight","valid issued result","Complete"],["Complete","repeat result","Complete + ACK"],["Failed","late valid issued result","Complete"]],[113,192,205])
r.text("Worker FSM: unregistered -> registered -> task received -> compute/cache -> result pending -> acknowledged. Each attempt has its own ACK state. Retransmission is bounded; heartbeat continues while registered.")
r.page("3. Message Formats","15-byte big-endian header + optional payload")
r.table(["Field","Bytes","Offset","Meaning"],[["Protocol_ID","2","0-1","0x524A (RJ)"],["Version","1","2","1"],["Message_Type","1","3","1-5"],["Task_ID","4","4-7","unsigned job identifier"],["Worker_ID","2","8-9","unsigned worker identifier"],["Attempt_Num","1","10","dispatch attempt 1-5; control 0"],["Payload_Checksum","4","11-14","CRC32 of exact payload"]],[132,50,58,270])
r.section("Wire format","struct format: !HBBIHBI. UDP datagram size determines payload length. Normal control packets have empty payload and checksum zero. The 15-byte header permits 497 payload bytes within the 512-byte cap.")
r.table(["Type","ID","Payload"],[["WORKER_JOIN","1","empty; request Worker_ID 0"],["HEARTBEAT","2","empty"],["TASK_DISPATCH","3",'{"number": 5}'],["TASK_RESULT","4",'{"result": 25}'],["ACK_RESULT","5","empty; mirrors task, worker, attempt"]],[145,43,322])
r.text("Example: dispatch task 5 to worker 2 on attempt 1. A 13-byte UTF-8 JSON payload plus the 15-byte header produces a 28-byte datagram. Fields permit over 4 billion task IDs and 65,535 worker IDs.")
r.page("4. Communication Procedures","Registration, normal case and error recovery")
r.section("Session start","A worker binds an ephemeral UDP port and sends WORKER_JOIN every 200 ms until assigned an ID. Duplicate joins from the same endpoint retain the same ID. The dispatcher begins when four workers register.")
r.section("Normal exchange","Server sends TASK_DISPATCH with Task_ID and Attempt_Num. Worker validates the task, computes its square if absent from cache, then returns TASK_RESULT. Server verifies source endpoint, previously issued attempt and numeric result. It records a result once, sends ACK_RESULT, and fills free dispatch slots.")
r.section("Recovery","If dispatch or result is lost, the server's 200 ms deadline expires. It requeues the task and prefers a different live worker with free capacity. If at least three pending tasks for a worker time out together, the server marks it suspect until valid traffic returns. If all live workers are suspect, it may use them to avoid deadlock.")
r.section("Shutdown","The test harness records completion time when 1,000 unique results arrive, then allows 800 ms for outstanding ACK retries before stopping processes. Standalone endpoints can be stopped using Ctrl+C.")
r.section("Fragmentation","For payloads above 497 bytes, each datagram carries a six-byte envelope: 0xFF52 marker, uint16 fragment index, uint16 fragment count. The fragment body is at most 491 bytes. At most 34 fragments are accepted; the receiver uses endpoint/type/task/worker/attempt as its reassembly key, deduplicates fragments, and expires incomplete buffers after 2 s. This mechanism is unit-tested separately; square tasks need no fragments.")
r.page("5. Reliability & Performance Features","Bounded retry and exactly-once aggregation")
r.section("Timeout calculation","Dispatch deadline = monotonic send-scheduling time + 0.200 seconds. Worker retry deadline = result send-scheduling time + 0.350 seconds. Both use static limits; a maximum of five dispatch attempts and five result transmissions per attempt prevent indefinite retries. A 1 s heartbeat refreshes worker presence; 3 missed intervals imply timeout.")
r.section("Attempt-aware completion","Only a result referencing a previously issued (Task_ID, Worker_ID, Attempt_Num) is accepted. A result from an older valid attempt can still win a race. The first valid result is recorded by Task_ID; subsequent valid copies are ACKed but counted as duplicates, regardless of arrival order.")
r.section("Original mechanisms","Attempt-authorized late completion permits useful work from an earlier worker without overwriting the current result. A cache keyed by Task_ID within each worker avoids repeated local computation on re-dispatch. Multi-timeout suspicion temporarily removes a likely dead endpoint before its heartbeat lease expires.")
r.section("Window and integrity","Eight in-flight jobs per worker amortize link latency in the experimental setup. CRC32 covers each datagram payload (including fragment metadata) and detects accidental damage. ID/version/type/size validation rejects malformed packets; CRC is not authentication.")
r.section("Comparison","Unlike a generic UDP application without reliability, RJDAP defines task-level completion and duplicate suppression. Unlike TCP, it does not impose an ordered byte stream or retransmit an entire connection. It cannot promise exactly-once computation across workers after a timeout.")
r.page("6. Experimental Evaluation Plan","Five repetitions per scenario, seeds 361-365")
r.table(["Scenario","Condition","Acceptance"],[["Baseline","No impairment","1,000 results; 1,000 executions"],["Worker crash","Hard kill one client","100% completion"],["Severe loss","10% outbound drop","No double-counted result"],["Delayed ACK","150 ms server outbound","Bounded retries; completion"]],[100,158,252])
r.section("Metrics","Completion time begins when four workers register and ends when the last unique valid result arrives. Reassigned events count re-dispatches to a different worker; distinct reassigned task IDs are derived from the logged dispatch attempts and checked against the event count. Duplicate count is accepted-format repeat result arrivals discarded. Worker idle is the sum of sampled worker lifetimes less measured computation, including the 800 ms ACK drain.")
r.section("Reproduction","Windows: python run_experiments.py --capture. The application injects independent seeded outbound loss or fixed server-outbound delay while using real UDP sockets. Capture the first two runs per scenario with dumpcap; use the CSV for all five.")
r.section("Linux netem","Run bash scripts/run_netem.sh on an isolated Linux testbed. Commands: sudo tc qdisc add dev lo root netem loss 10%; sudo tc qdisc del dev lo root. For delay, create a priority qdisc, attach netem delay 150ms to band 1:3 and classify UDP source port 5000 into that band. Script applies and removes it. All 20 Linux runs passed with 1,000 correct results each and two PCAPs per scenario (run 6). The kernel loss RNG is not guaranteed repeatable solely from the Python seed.")
r.page("7. Example Use Case Walkthrough","Actual packet capture excerpt: loss scenario")
r.text("The following frames were decoded from a Wireshark capture using tshark. Message 4 is TASK_RESULT; message 5 is ACK_RESULT. Frame time is relative to the beginning of the capture.")
r.table(["Frame","Time (s)","Type","Task","Worker","Attempt"],[[x["frame"],f'{float(x["time"]):.6f}',"RESULT" if x["kind"]=="4" else "ACK",x["task"],x["worker"],x["attempt"]] for x in trace[:8]],[65,100,100,75,85,85])
r.section("Interpretation","Repeated result datagrams share Task_ID, Worker_ID and Attempt_Num. A result retry follows the worker's ACK timeout; repeated valid messages do not create additional entries in the server's result dictionary. The dispatcher still acknowledges repeated copies.")
r.section("8. Limitations & Future Work","The server is a single point of failure and holds results only in memory. Endpoints are trusted; CRC32 is insufficient for security. A lost ACK can cause retransmission, and reassignment may repeat physical computation. Five retries cannot guarantee delivery under arbitrary loss. Larger-fragment workloads, non-loopback networks, and adaptive timeout tuning require further evaluation.")
r.section("9. References","CSE361 Computer Networks Major Task, Fall 2026; Team 7 Phase 1 proposal and Mini-RFC; RFC 768 (UDP); Python socket, struct, zlib and multiprocessing documentation; Wireshark dumpcap and tshark documentation.")
r.save()

d=Doc("RJDAP_Technical_Report.pdf","Technical report")
cover(d,"Technical Report","Implementation and experimental evaluation")
d.page("1. Methodology","Real UDP sockets on Windows and Linux")
d.section("Research question","Can application-level reliability complete a 1,000-task queue correctly when workers fail, UDP packets are lost, or server outbound traffic is delayed?")
d.section("Environment","Windows Python 3.13.9 (Anaconda), and GitHub Actions Ubuntu Linux kernel 7.0.0-1021-aws with Python 3.13.18. Both use IPv4 loopback, one dispatcher and four independent worker processes. Wireshark dumpcap captured traffic.")
d.section("Procedure","For each of the four conditions, execute five runs using seeds 361-365. The runner starts the dispatcher, waits for its socket to bind, starts four workers, and waits up to 45 s for all results. The final 800 ms drain permits late ACK handling. The crash target is terminated while it has outstanding work.")
d.section("Controls","Use the same 1,000 inputs, eight dispatch slots per worker, 200 ms dispatch deadline and 350 ms ACK deadline. No intentional loss in baseline/crash. Windows injects seeded 10% loss per sender and 150 ms outbound server delay in software. Linux applies kernel netem loss and classifies server-port UDP traffic into a 150 ms delay queue within an isolated namespace.")
d.section("Instrumentation","Packet CSVs record UTC timestamp, direction, type, task, worker, size and attempt number. The server validates all results before saving one per ID. Real socket-level pcap traces are provided for two runs of each condition. Windows software drops are logged as DROP; Linux kernel drops occur below the application log. The Python seeds do not fix kernel random draws.")
def fmt(t,dec=0):
    return " / ".join(f"{n:.{dec}f}" for n in t)
def metric_pair(d, source, left, right, left_label, right_label, left_dec=0, right_dec=0):
    ls,rs=stats(left,source),stats(right,source)
    lv,rv=variance(left,source),variance(right,source)
    # Scientific notation keeps the sample variances readable across scales.
    def vfmt(v):
        return "0" if v == 0 else f"{v:.3g}"
    d.table(["Scenario",left_label,"Var.",right_label,"Var."],
            [[labels[i],fmt(ls[i],left_dec),vfmt(lv[i]),fmt(rs[i],right_dec),vfmt(rv[i])] for i in range(4)],
            [100,133,64,149,64],rh=25,fontsize=8.5)
def results_tables(d, source):
    metric_pair(d,source,"completion_s","worker_idle_time_ms","Time (s)","Idle (ms)",3,0)
    metric_pair(d,source,"reassigned","unique_reassigned","Reassign events","Distinct reassigned IDs")
    metric_pair(d,source,"duplicates","retries","Duplicates dropped","Retry events")
d.page("2. Windows results summary","Five runs per condition; min / median / max and sample variance")
results_tables(d, groups)
d.text(f"All {sum(passes)}/20 Windows runs passed. Baseline: 1,000 executions per run and zero duplicate results. Variance uses n-1 (units squared); idle is aggregate worker time, not CPU utilization. Distinct reassigned IDs were derived from server SEND/DROP logs.")
d.text("Historical Windows measurements predate logging optimization. All subsequent plots on pages 4-6 refer to this Windows suite.")
d.page("3. Completion time","Windows application-level impairment")
d.image(out/"plots/completion_s.png",285)
d.section("Interpretation",f"Baseline median is {times[0][1]:.3f} s. Worker crash median is {times[1][1]:.3f} s, loss median is {times[2][1]:.3f} s, and server-outbound delay median is {times[3][1]:.3f} s. The delayed condition adds transit time to every dispatch and ACK. A 200 ms deadline may become too aggressive near a 150 ms one-way delay, generating additional assignments and mixed-attempt traffic.")
d.text("Ranges capture variability in process scheduling, logging, random drops, and queue contention. They do not establish statistical significance or general WAN performance.")
d.page("4. Recovery and duplication","Windows application-level impairment")
d.image(out/"plots/reassigned.png",240)
d.image(out/"plots/duplicates.png",240)
d.text("Both measures count events, not unique tasks. A reassignment can create duplicate computation. The server counts an accepted Task_ID once, then re-ACKs duplicate valid results.")
d.page("5. Worker utilization and traces","Windows application-level impairment")
d.image(out/"plots/worker_idle_time_ms.png",245)
d.section("Idle time","The sum represents sampled lifetimes of the four worker processes minus measured compute time. It includes registration, waiting, networking/logging and 800 ms drain. The killed process stops contributing; remaining workers' aggregate wait can therefore differ from baseline. Squaring is intentionally trivial, so this is not CPU utilization.")
d.table(["Frame","Time (s)","Type","Task","Worker","Attempt"],[[x["frame"],f'{float(x["time"]):.6f}',"RESULT" if x["kind"]=="4" else "ACK",x["task"],x["worker"],x["attempt"]] for x in trace[:4]],[65,100,100,75,85,85])
d.text("Source: loss_361/traffic.pcap, actual UDP frame excerpt decoded using tshark. Repeated TASK_RESULT and matching ACK_RESULT show the retry path.")
d.page("6. Linux kernel netem results","Five runs per condition; min / median / max and sample variance")
results_tables(d,linux_groups)
d.text("All 20/20 Linux runs passed; eight PCAPs verified (two per scenario). Loss produced 793 reassignment events and 1,057 duplicates dropped across five runs. The delayed case completed with zero retries. Baseline had no duplicate executions.")
d.text("Evidence: GitHub Actions run 6, commit 04ba435; results/phase3/linux-netem-20261226.zip. The Windows and Linux runs differ in host, logging and impairment method; their timings do not isolate an OS effect.")
d.page("7. Limitations and conclusion","What the evaluation supports and what remains")
d.section("Acceptance","The logs and measured counts demonstrate the implementation's ability to recover within finite retries under the tested conditions. The baseline validates one execution per task; the failure tests focus on correct, duplicate-free result aggregation rather than exactly-once execution.")
d.section("Limitations","Both suites passed, but Windows software injection and Linux kernel netem are not identical. Host hardware, process startup/scheduling and logging differ. Loopback avoids real path congestion, NAT, MTU changes and independent host clocks. Pcap capture duration is bounded; the delayed condition can outlast the capture window. Static timers can induce spurious retries, and a finite retry budget may fail under longer or burstier impairment.")
d.section("Future improvement","Use per-worker RTT estimates and adaptive RTO with exponential backoff, keep replay-safe persistent completion state, authenticate endpoints, and compare large fragmented payloads on multiple hosts. Repeat across physical hosts and additional kernel-loss seeds; measure contention and adaptive timers under burst loss.")
d.section("Reproducibility","python -m unittest discover -s tests -v; python run_experiments.py --capture; python tools/plot_results.py results/phase3/<session>/measurements.csv; CAPTURE=1 RUNS=5 bash scripts/run_netem.sh. The Windows charts report median and range; tables include sample variance. Linux archive and raw CSVs support the results. See README.txt and DEMO_SCRIPT.md.")
d.section("References","Course project description (CSE361, Fall 2026); RFC 768; Python 3 standard library; Wireshark command-line capture tools; Team 7 Phase 1 Mini-RFC.")
d.save()

summary={"labels":labels,"passes":passes,"times":times,"reassigned":reassigned,"duplicates":duplicates,"idle":idle,"executions":executions,"trace":trace[:6],"session":a.session.name,"linux":{"passes":[5]*4,"times":stats("completion_s",linux_groups),"reassigned":stats("reassigned",linux_groups),"unique_reassigned":stats("unique_reassigned",linux_groups),"duplicates":stats("duplicates",linux_groups),"idle":stats("worker_idle_time_ms",linux_groups),"archive":a.linux_archive.name},"unique_reassigned":stats("unique_reassigned"),"windows_variance":{k:variance(k,groups) for k in ("completion_s","reassigned","unique_reassigned","duplicates","retries","worker_idle_time_ms")},"linux_variance":{k:variance(k,linux_groups) for k in ("completion_s","reassigned","unique_reassigned","duplicates","retries","worker_idle_time_ms")}}
(out/"summary.json").write_text(json.dumps(summary,indent=2))
