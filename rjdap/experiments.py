"""Run one or more reproducible, real-UDP loopback experiments."""
import argparse
import csv
import multiprocessing as mp
import os
from pathlib import Path
import shutil
import signal
import platform
import subprocess
import time
from datetime import datetime
from rjdap.server import RJDAPServer
from rjdap.worker import RJDAPWorker

SCENARIOS = {"baseline":(0,0,False), "crash":(0,0,True),
             "loss":(.10,0,False), "delayed_ack":(0,.15,False)}
ROOT=Path(__file__).resolve().parents[1]

def server_proc(folder,seed,loss,delay,port,window,stop,ready,done,output):
    os.environ["RJDAP_LOG_DIR"]=str(folder)
    RJDAPServer(seed,loss,delay,port,window).start(stop,ready,done,output)

def worker_proc(folder,seed,loss,port,target,stop,crash_ready,idle,executed,index):
    os.environ["RJDAP_LOG_DIR"]=str(folder)
    RJDAPWorker(seed,loss,port,target).start(stop,crash_ready,idle,executed,index)

def capture(folder,port,interface):
    dumpcap=shutil.which("dumpcap")
    if not dumpcap and os.name=="nt":
        candidate=Path(r"C:\Program Files\Wireshark\dumpcap.exe")
        if candidate.exists(): dumpcap=str(candidate)
    if not dumpcap: raise RuntimeError("dumpcap not found; install Wireshark or run without --capture")
    return subprocess.Popen([dumpcap,"-i",interface,"-f",f"udp port {port}","-P",
                             "-a",("duration:10" if os.name=="nt" else "duration:60"),"-w",str(folder/"traffic.pcap")],
                            stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)

def run_one(scenario,seed,folder,port=5000,window=8,cap=False,interface=None,external=False):
    folder.mkdir(parents=True,exist_ok=True)
    loss,delay,crash=SCENARIOS[scenario]
    if external: loss=delay=0
    ctx=mp.get_context("spawn")
    stop,ready,done,crash_ready=(ctx.Event() for _ in range(4))
    output=ctx.Queue()
    idle=ctx.Array("d",4)
    executed=ctx.Array("i",4)
    processes=[]
    captured=None
    killed=False
    try:
        if cap:
            captured=capture(folder,port,interface or (r"\Device\NPF_Loopback" if os.name=="nt" else "lo"))
            time.sleep(.7)
            if captured.poll() is not None:
                raise RuntimeError(captured.stderr.read().decode(errors="replace"))
        server=ctx.Process(target=server_proc,args=(folder,seed,loss,delay,port,window,stop,ready,done,output))
        server.start()
        processes.append(server)
        if not ready.wait(5): raise RuntimeError("Server failed to bind")
        for index in range(4):
            worker=ctx.Process(target=worker_proc,args=(folder,seed*10+index+1,loss,port,crash and index==0,stop,crash_ready,idle,executed,index))
            worker.start()
            processes.append(worker)
        deadline=time.monotonic()+45
        while not done.is_set() and time.monotonic()<deadline:
            if crash and not killed and crash_ready.wait(.005):
                processes[1].kill()
                processes[1].join()
                killed=True
            else:
                done.wait(.005)
            if not server.is_alive(): raise RuntimeError("Server exited")
        # Keep ACK handling and duplicate suppression alive after final acceptance.
        time.sleep(.8)
        stop.set()
        metrics=output.get(timeout=5)
        for p in processes: p.join(3)
        metrics.update(scenario=scenario,seed=seed,crash_killed=killed,
                       os=platform.system(),kernel=platform.release(),python=platform.python_version(),
                       worker_idle_time_ms=round(sum(idle),2),
                       executions=sum(executed),window=window,
                       mode="external-netem" if external else "seeded-application",
                       passed=metrics["completed"]==1000 and metrics["correct"] and
                       (not crash or killed) and (scenario!="baseline" or sum(executed)==1000))
        for i in range(4):
            metrics[f"worker_{i+1}_idle_ms"]=round(idle[i],2)
        with (folder/"metrics.csv").open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=metrics.keys())
            writer.writeheader(); writer.writerow(metrics)
        print(scenario,seed,metrics,flush=True)
        return metrics
    finally:
        stop.set()
        for p in processes:
            if p.is_alive(): p.kill()
            p.join()
        if captured:
            if os.name != "nt" and captured.poll() is None:
                captured.send_signal(signal.SIGINT)
            try:
                _,err=captured.communicate(timeout=18 if os.name=="nt" else 5)
            except subprocess.TimeoutExpired:
                captured.kill()
                _,err=captured.communicate()
            (folder/"capture.log").write_bytes(err)
            if captured.returncode != 0:
                raise RuntimeError("CAPTURE FAILED: "+err.decode(errors="replace"))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--scenario",choices=[*SCENARIOS,"all"],default="all")
    parser.add_argument("--runs",type=int,default=5)
    parser.add_argument("--seed",type=int,default=361)
    parser.add_argument("--window",type=int,default=8)
    parser.add_argument("--port",type=int,default=5000)
    parser.add_argument("--capture",action="store_true",help="capture first two runs per scenario")
    parser.add_argument("--interface")
    parser.add_argument("--external-netem",action="store_true")
    parser.add_argument("--output",type=Path,default=ROOT/"results"/"phase3")
    a=parser.parse_args()
    if a.runs<1 or not 1<=a.window<=32: parser.error("invalid runs/window")
    session=a.output/datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    session.mkdir(parents=True)
    rows=[]
    for scenario in SCENARIOS if a.scenario=="all" else [a.scenario]:
        for run in range(a.runs):
            rows.append(run_one(scenario,a.seed+run,session/f"{scenario}_{a.seed+run}",
                                a.port,a.window,a.capture and run<2,a.interface,a.external_netem))
            with (session/"measurements.csv").open("w",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
    print("Evidence:",session)
    return 0 if all(r["passed"] for r in rows) else 1

if __name__=="__main__":
    mp.freeze_support()
    raise SystemExit(main())
