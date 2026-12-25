"""Stage only known fields. Never upload an unchecked directory or a child log."""
import hashlib
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tests/qualification"))
from runner import FULL, OUT, record, profile, verify, validate
from metrics import assets, environment
from budget import BASE, REFERENCE

DEST = ROOT/"build/retained"
NUMERIC = set("""
probe attempts timeouts visible roundtrip render startup initial html roots tab_heap
idle_rss_delta idle_data elapsed request events snapshots rss_delta reconnect counters
renders lag peak committed wake_late_ms delayed clock summary p50 p95 p99 mad
tabs phases refused clients delivered ns rss_delta_kib revoked_ns peaks coalesced
final mounts watches streams queued pending
""".split())


def numbers(data):
    if isinstance(data,dict):
        return all(k in NUMERIC and numbers(v) for k,v in data.items())
    if isinstance(data,list):
        return all(numbers(v) for v in data)
    return type(data) in (bool,int,float) and math.isfinite(data)


def filtered(name,source,run):
    data = json.loads((OUT/(name+".json")).read_text())
    assert data.pop("source")==source
    if name!="load":
        assert data.pop("environment")==environment() and data.pop("assets")==assets()
        assert set(data)=={"runs"} and numbers(data["runs"])
        data.update(environment=environment(),assets=assets())
    else:
        assert numbers(data)
    return dict(data,schema=1,run=run,source=source)


def main():
    for value in ("Cookie=secret","draft","?q=private","<form>"):
        assert not numbers({"visible":[value]}) and not numbers({value:1})
    source = profile()["source"]
    data = json.loads((OUT/"run.json").read_text())
    run = data["run"]
    assert re.fullmatch("[0-9a-f]{32}",run) and data["source"]==source
    assert 0<len(data["suites"])<=len(FULL)
    reports = {}
    suites = []
    for expected,row in zip(FULL,data["suites"]):
        assert row==record(expected,run,source,row["status"]=="pass")
        suites.append(row)
    for name in ("memory","durable","load"):
        if (OUT/(name+".json")).exists():
            reports[name] = filtered(name,source,run)
    if (OUT/"prerequisites.json").exists():
        reports["prerequisites"] = verify()
    decision = "incomplete"
    if all(row["status"]=="pass" for row in suites) and len(suites)==len(FULL):
        validate()
        decision = "automated-pass"
    elif environment()["host"]!=REFERENCE["host"]:
        decision = "incompatible-host"
    reports["summary"] = dict(schema=1,source=source,run=run,suites=suites,
        automated=decision,manual="unverified",reproduce="docs/qualification.md",
        support="tests/support.json",baseline=hashlib.sha256(BASE.read_bytes()).hexdigest(),
        samples=sorted(reports))
    DEST.mkdir(parents=True,exist_ok=False)
    for name,report in reports.items():
        (DEST/(name+".json")).write_text(json.dumps(report,indent=2)+"\n")
    print("Sanitized evidence",decision)


if __name__=="__main__":
    main()
