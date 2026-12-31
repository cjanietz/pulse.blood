"""Read-only comparison against a separately reviewed reference host."""
import hashlib
import json
import sys
from statistics import median
from metrics import (HERE, OUT, PLAN, ROOT, environment, distribution, calibration,
                     assets, controls, profile)

BASE = HERE/"baseline.json"
PREVIOUS = HERE/"baseline-0.0.20.json"
REFERENCE = json.loads(BASE.read_text())


def reviewed():
    for path, manifest in ((BASE, "target.json"), (PREVIOUS, "control.json")):
        expected = json.loads((ROOT/"tests/inspect"/manifest).read_text())["baseline"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unreviewed measurement budget {path.name}")


def comparable(env):
    reviewed()
    sys.path.insert(0,str(ROOT/"tests/http"))
    from engine import VERSIONS
    if (env != environment() or env["host"]!=REFERENCE["host"] or
            env["compiler"]!=REFERENCE["compiler"] or VERSIONS["chromium"]!=REFERENCE["engine"] or
            hashlib.sha256((HERE/"workloads.json").read_bytes()).hexdigest()!=REFERENCE["plan_sha256"]):
        raise ValueError("Unreviewed measurement profile")


def limit(name):
    rule = REFERENCE[name]
    assert len(rule["samples"])==REFERENCE["runs"]>=3 and rule["tolerance"]>=0
    if rule["direction"]=="max":
        return max(rule["samples"])+rule["tolerance"]
    assert rule["direction"]=="min"
    # The reviewed rate inputs have two decimal places. Compare unrounded measurements.
    return round(min(rule["samples"])-rule["tolerance"], 2)


def compare(name, value):
    bound = limit(name)
    maximum = REFERENCE[name]["direction"]=="max"
    if (value>bound if maximum else value<bound):
        raise ValueError(f"memory {name} {value} outside {'<=' if maximum else '>='} {bound} {REFERENCE[name]['unit']}")


def evaluate(report, mode, source, *, observation=False):
    if observation:
        assert report["environment"] == environment()
    else:
        comparable(report["environment"])
    assert report["source"]==source and report["assets"]==assets()
    runs = report["runs"]
    assert len(runs)==2*REFERENCE["runs"] and PLAN["memory"]>=REFERENCE["minimum"]>=1000
    for i,r in enumerate(runs):
        probe = i%2==1
        n = PLAN[mode] if probe else PLAN["control"]
        assert r["probe"] is probe and r["attempts"]==n+PLAN["warmup"] and r["timeouts"]==0
        assert all(r[k]>0 for k in ("elapsed","initial","startup","request","events","reconnect","html","roots","snapshots"))
        assert r["idle_data"]==0 and r["tab_heap"]>0
        distribution(r["roundtrip"],n)
        if mode=="durable":
            assert r["counters"]["committed"]==r["attempts"] and r["counters"]["renders"]>=n
            assert r["counters"]["peak"]<=64*65536 and r["wake_late_ms"]>=0
        if not probe:
            continue
        calibration(*r["clock"])
        assert r["delayed"]>=PLAN["delay_ms"]*1000000
        summary = distribution(r["visible"],n)
        assert r["summary"]==summary
        if mode=="durable":
            distribution(r["render"],n)
        rate = n*1e9/r["elapsed"]
        if not observation and mode==REFERENCE["workload"]:
            compare("p95",summary["p95"])
            compare("rate",rate)
        print(mode,i//2+1,summary,"writes/s",round(rate,2),
              "paired median overhead ns",median(r["roundtrip"])-median(runs[i-1]["roundtrip"]))


def negative():
    controls()
    reviewed()
    before = BASE.read_bytes()
    previous = json.loads(PREVIOUS.read_text())
    assert previous["compiler"] != REFERENCE["compiler"]
    assert previous["plan_sha256"] == REFERENCE["plan_sha256"]
    for name in ("rate", "p95"):
        assert previous[name]["tolerance"] == REFERENCE[name]["tolerance"]
        compare(name,limit(name))
    assert limit("p95") <= max(previous["p95"]["samples"]) + previous["p95"]["tolerance"]
    assert limit("rate") >= round(min(previous["rate"]["samples"]) - previous["rate"]["tolerance"], 2)
    for fn in (lambda:compare("p95",limit("p95")+1),lambda:compare("rate",limit("rate")-1),
               lambda:comparable(dict(environment(),compiler=previous["compiler"])),
               lambda:comparable(dict(environment(),host=[])),lambda:comparable({})):
        try:
            fn()
        except ValueError:
            continue
        raise AssertionError("Invalid budget accepted")
    assert before==BASE.read_bytes()


if __name__=="__main__":
    negative()
    if sys.argv[1:] in (["check"], ["observe"]):
        for name in ("memory","durable"):
            evaluate(json.loads((OUT/(name+".json")).read_text()),name,profile()["source"],
                     observation=sys.argv[1]=="observe")
    elif sys.argv[1:]!=["controls"]:
        raise SystemExit(2)
    print("Performance",sys.argv[1],"passed")
