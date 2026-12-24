"""Generate reproducible plots from a phase 3 measurements.csv (matplotlib)."""
import argparse,csv,statistics
from pathlib import Path
import matplotlib.pyplot as plt

def main():
    p=argparse.ArgumentParser();p.add_argument("measurements",type=Path);p.add_argument("--output",type=Path,default=Path("results/plots"));a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    rows=list(csv.DictReader(a.measurements.open()))
    names=["baseline","crash","loss","delayed_ack"]
    labels=["Baseline","Worker crash","10% loss","150 ms delay"]
    modes = {row["mode"] for row in rows}
    if len(modes) != 1:
        raise ValueError("Plot software and kernel experiments separately")
    mode = "Linux netem" if modes == {"external-netem"} else "application-level impairment"
    for key,title,unit in [("completion_s","Time to complete 1,000 tasks","Seconds"),("reassigned","Task reassignments","Count"),("duplicates","Duplicate results suppressed","Count"),("worker_idle_time_ms","Aggregate sampled worker idle time","Milliseconds")]:
        vals=[[float(r[key]) for r in rows if r["scenario"]==n] for n in names]
        if any(not v for v in vals): raise ValueError("All four scenarios are required")
        med=[statistics.median(v) for v in vals]
        err=[[m-min(v) for m,v in zip(med,vals)],[max(v)-m for m,v in zip(med,vals)]]
        fig,ax=plt.subplots(figsize=(8,4.6),layout="constrained")
        ax.bar(labels,med,yerr=err,capsize=5,color=["#385C7A","#387D89","#CD7C37","#6676A6"])
        ax.set(title=title,ylabel=unit); ax.grid(axis="y",alpha=.2); ax.set_axisbelow(True)
        ax.text(.01,-.17,f"Median and min/max, sample sizes {[len(v) for v in vals]}, {mode}.",transform=ax.transAxes,fontsize=8)
        fig.savefig(a.output/(key+".png"),dpi=160);plt.close(fig)

if __name__=="__main__": main()
