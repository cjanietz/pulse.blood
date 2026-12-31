"""One suite inventory for local qualification and read-only hosted verification."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

import distribution as dist
from distribution import ROOT, require
from runtime import evidence, verify_runtime

sys.path.insert(0, str(ROOT/"tests/qualification"))
import runner
from metrics import OUT

if not __debug__:
    raise SystemExit("Assertions required")
PLAN = json.loads((ROOT/"tests/suites.json").read_text())
REPO = PLAN["repository"]
RELEASE = OUT/"release"
SUMMARY = OUT/"candidate.json"
CASES = dict(runner.CATALOG)
CASES.update({
    "firefox-protocol": runner.CATALOG["conformance"],
    "prerequisites": [("python3 -B tests/qualification/prerequisites.py run", ["Prerequisites passed"])],
    "observations": [("sh tests/performance.sh observe", ["Performance observe passed"])],
    "inspect-paired": [("sh tests/inspect.sh profile", [
        "memory disabled <1%", "memory enabled <5%",
        "durable disabled <1% descriptive", "durable enabled <5% descriptive"])],
    "export": [("sh tests/export_check.sh", ["Independent source export passed"])],
    "audit": [("python3 -B tests/distribution.py audit REV", ["Reviewed"])],
    "archives": [("python3 -B tests/distribution.py rehearsal REV", ["Verified zip", "Verified tar"])],
    "controls": [("python3 -B tests/test_"+key+".py", ["\nOK\n"])
                 for key in ("distribution", "readiness", "release")],
})
for mode in ("candidate", "main", "sha"):
    CASES[mode] = [("sh tests/install.sh "+mode+" REV", ["Full revision, renderer and offline locks passed"])]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    def unique(items):
        require(len(dict(items)) == len(items), "duplicate evidence key")
        return dict(items)
    return json.loads(path.read_text(), object_pairs_hook=unique)


def save(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, sort_keys=True, indent=2, allow_nan=False)+"\n")
    tmp.replace(path)


def jobs(event, repo=REPO, ref="refs/heads/main"):
    require(PLAN["schema"] == 1, "unsupported suite schema")
    require(event in ("push", "pull_request", "schedule", "workflow_dispatch"), "unexpected event")
    result = PLAN["routine"].copy()
    if event in ("schedule", "workflow_dispatch"):
        result.update(PLAN["extended"])
    if event == "workflow_dispatch":
        result.update(PLAN["dispatch"])
    if event in ("push", "workflow_dispatch") and repo == REPO and ref == "refs/heads/main":
        result.update(PLAN["public"])
    return result


def metadata(name):
    markers = [cmd+" / "+marker.strip() for cmd, expected in CASES[name] for marker in expected]
    require(markers and len(markers)==len(set(markers)), "invalid case inventory")
    return dict(name=name, cases=markers, executed=len(markers),
                seeds=PLAN["seeds"] if name in ("conformance","firefox-protocol") else [])


def result(name, ok, ns):
    return dict(metadata(name), status="pass" if ok else "fail", ns=ns) if ok else dict(
        name=name, status="fail", ns=ns, executed=0, cases=[], seeds=[])


def verify_rows(rows, names):
    require(len(rows)==len(names), "missing suite")
    for row, name in zip(rows, names):
        ns = row.get("ns")
        require(type(ns) is int and ns>0 and row == result(name, True, ns), "invalid "+name)


def execute(name, sha):
    start = time.monotonic_ns()
    engine = "firefox" if name in ("firefox","firefox-protocol","inspect-firefox") else "chromium"
    for cmd, markers in CASES[name]:
        if not runner.run_command(cmd.replace(" REV"," "+sha).split(), markers, engine, 1800):
            print("Failed", name, cmd, flush=True)
            return result(name, False, time.monotonic_ns()-start)
    print("Passed", name, flush=True)
    return result(name, True, time.monotonic_ns()-start)


def job_identity(job, event, sha, run, attempt):
    require(re.fullmatch("[0-9a-f]{40}", sha) and str(run).isdigit() and str(attempt).isdigit()
            and int(run)>0 and int(attempt)>0, "invalid CI identity")
    return dict(schema=PLAN["schema"], job=job, event=event, revision=sha, run=str(run),
                attempt=str(attempt), artifact=f"pulse-checks-{run}-{attempt}",
                profile="hosted-observation" if job=="measurements" else "macos-arm64",
                manifest=digest(ROOT/"tests/suites.json"), inputs=evidence())


def verify_measurements(summary):
    require(set(summary)=={"memory","durable","watchers"}, "incomplete measurement profile")
    for mode in ("memory","durable"):
        values = summary[mode]
        require(len(values)==3 and all(type(v) is int and v>0 for v in values), "invalid p95")
    require(summary["watchers"]==[1,10,100,126], "incomplete load observations")


def measured_summary():
    summary = {}
    for mode in ("memory","durable"):
        runs = read(OUT/(mode+".json"))["runs"]
        summary[mode] = [row["summary"]["p95"] for row in runs if row["probe"]]
    summary["watchers"] = [row["clients"] for row in read(OUT/"load.json")["phases"]]
    verify_measurements(summary)
    return summary


def hosted(job):
    env = os.environ
    event, sha = env["GITHUB_EVENT_NAME"], env["GITHUB_SHA"]
    names = jobs(event, env["GITHUB_REPOSITORY"], env["GITHUB_REF"])[job]
    path = ROOT/"build/ci"/(job+".json")
    path.unlink(missing_ok=True)
    verify_runtime()
    info = job_identity(job, event, sha, env["GITHUB_RUN_ID"], env["GITHUB_RUN_ATTEMPT"])
    require(dist.git("rev-parse","HEAD").decode().strip()==sha, "wrong checkout")
    rows = [execute(name, sha) for name in names]
    verify_runtime()
    require(info == job_identity(job, event, sha, env["GITHUB_RUN_ID"], env["GITHUB_RUN_ATTEMPT"])
            and dist.git("rev-parse","HEAD").decode().strip()==sha, "changed CI inputs")
    # Only catalog constants, bounded identifiers and measured numbers leave the runner.
    data = dict(info, suites=rows)
    if job == "measurements" and all(row["status"]=="pass" for row in rows):
        data["measurements"] = measured_summary()
    require("PULSE_PRIVATE_" not in json.dumps(data), "unsafe result")
    save(path, data)
    verify_rows(rows, names)


def hosted_all():
    env = os.environ
    selected = jobs(env["GITHUB_EVENT_NAME"], env["GITHUB_REPOSITORY"], env["GITHUB_REF"])
    failed = []
    for job in selected:
        print("::group::"+job, flush=True)
        try:
            hosted(job)
        except (Exception, SystemExit) as error:
            failed.append(job)
            print(f"::error::{job} failed ({type(error).__name__})", flush=True)
        finally:
            print("::endgroup::", flush=True)
    require(not failed, "failed suites: "+", ".join(failed))


def identity(sha):
    git = dist.identity(sha)
    require(dist.git("rev-parse", "refs/heads/main").decode().strip()==sha, "main changed")
    inputs = ["package.lock","tests/http/package.lock","tests/storage/package.lock","tests/assets.json",
              "tests/support.json","tests/qualification/baseline.json","tests/suites.json",
              "tests/toolchain.sh","tests/runtime.py","tests/environment.sh","tests/git-transport.sh",
              "tests/dependencies.py",
              "tests/inspect/control.json","tests/inspect/target.json",".github/workflows/ci.yml"]
    current = runner.profile()
    return dict(git, version="1.0.0", repository=REPO, source=current["source"],
                compiler=current["blood"], verified=current["inputs"], inputs={p:digest(ROOT/p) for p in inputs})


def validate(sha):
    data = read(SUMMARY)
    run = runner.validate()
    require(data == dict(identity=identity(sha), run=run["run"], report=digest(OUT/"run.json"),
                         suites=data["suites"]), "stale or foreign summary")
    verify_rows(data["suites"], runner.FULL+EXTRAS)
    return data


EXTRAS = ["candidate","firefox-protocol","controls","audit","archives","export","rehearsal"]
CASES["rehearsal"] = [("python3 -B tests/release.py rehearse REV", ["Rehearsal passed"])]


def run(sha, full):
    SUMMARY.unlink(missing_ok=True)
    for stage in ("local","remote","released"):
        (RELEASE/(stage+".json")).unlink(missing_ok=True)
    initial = identity(sha)
    rows = {}
    runner.controls()
    runner.run(full, lambda name, ok, ns: rows.update({name:result(name, ok, ns)}))
    names = runner.FULL if full else runner.ROUTINE
    suites = [rows[name] for name in names]
    verify_rows(suites,names)
    if full:
        suites.extend(execute(name, sha) for name in EXTRAS)
        verify_rows(suites, names+EXTRAS)
        require(initial==identity(sha), "source changed")
        save(SUMMARY, dict(identity=initial, run=read(OUT/"run.json")["run"],
                           report=digest(OUT/"run.json"), suites=suites))
        validate(sha)
    print("Automated checks complete. Release review remains separate.")


if __name__=="__main__":
    action, *args = sys.argv[1:]
    if action=="matrix":
        print(json.dumps(list(jobs(*args))))
    elif action=="ci-all":
        hosted_all()
    elif action=="ci":
        hosted(*args)
    elif action in ("routine","full"):
        sha, = args
        run(sha, action=="full")
    elif action=="check":
        validate(*args)
    else:
        raise SystemExit("Use matrix EVENT REPO REF, ci JOB, ci-all, routine SHA, full SHA or check SHA")
