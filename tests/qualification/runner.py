"""Fixed command catalog and fail-closed, source-bound evidence verifier."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import signal
import subprocess
import sys
import tempfile
import time

from prerequisites import ROOT, SUITES, REPORT, profile, verify
from budget import evaluate, negative
from metrics import OUT

FRAMES = [item["id"] for item in json.loads((ROOT/"tests/http/frames.json").read_text())]
SAN = "ok listed=0 picked=22 executed=22 passed=22 failed=0 skipped=0 refused=0"
INSPECTOR = """Checking client.durable observations
Inspector durable activation, ordinary reporting, production refusal and independent shutdown passed
Inspector reads left SQLite sessions, resources and admission gauges unchanged
Inspector memory activation, ordinary reporting, production refusal and independent shutdown passed
Inspector origin, application cookies, reuse, prior runs, rate and no-store passed
Inspector four readers, fifth refusal, readmission, paginated cut and stalled readers passed
Inspector ten rules, guide, invalid settings and independent viewer findings passed
Checking client.closed capture
Inspector wire, hostile inputs, errors and deliberate leak rejection passed
Checking viewer.viewer access
Inspector bounded drain, partial write recovery, final loss and live state passed
Inspector stalled and disconnected during pending SQLite command with one effect
Checking client.viewer rules
Checking client.render diagnostic thresholds
Checking client.transport diagnostic thresholds
Checking client.loss diagnostic thresholds
Checking client.diagnostic evidence
Checking client.diagnostic gaps
Checking client.transport evidence
Checking client.encoded rejection
Checking client.measured board
Checking client.board decisions
Checking client.merged reasons
Checking client.observed lifetime
Checking client.observed membership
Checking client.observed scheduling
Checking client.independent audience
Checking client.indexed audience
Checking pulse.indexed overflow
Checking client.zero grant observer off
Checking client.checkpoint boundary
Checking client.loss while idle
Checking client.inspection wire
Checking client.temporary references
Checking client.capture bounds
Checking client.capture projection
Checking client.timed region
Checking client.pulse consumer version
Inspector partial write, blocked peer, disconnect and board continuity passed
Inspector workspace passed
Inspector external feed, gap recovery, stalled revocation and drain passed
Inspector termination at failed committed refresh, single effect and authorized recovery passed""".splitlines()
# A marker is required exactly once in the command's output.
CATALOG = {
    "core":[("sh tests/verify.sh",["Checking client.shared builder","Checking client.pulse consumer version",
             "Checking pulse.pulse package version --release"])],
    "install":[("sh tests/install.sh",["Git transport refusals passed",
                                      "Full revision, renderer and offline locks passed"])],
    "reference":[("sh tests/reference.sh check",["pulse 344 public entries check","pulse_http 218 public entries check"])],
    "guides":[("python3 -B tools/docs.py check",["Guide inventory and controls passed"])],
    "http":[("sh tests/http.sh native",["Native routing, policy, ownership, 303, 409 and 422 passed",
                                        "Native race passed with one 303 and one 409"]),
            ("sh tests/board.sh native",["Board permissions, native operations, query, capacity and restart passed"])],
    "migration":[("sh tests/http.sh migration",["Migration and native fallback passed"])],
    "conformance":[("sh tests/conformance.sh",["SSE race, private outcomes, replacement and recovery passed",
                    "Interrupted stream resumed without partial DOM","Repeated injected divergence",
                    "SSE partial writes","SSE queue overflow","SSE heartbeat uses","SSE revocation",
                    *["Wire "+frame+"\n" for frame in FRAMES]])],
    "cleanup":[("python3 -B tests/qualification/browser_cleanup.py",["Browser interruption controls passed"]),
               ("python3 -B tests/qualification/accessibility.py controls",["Manual evidence controls passed"])],
    "inspector":[("sh tests/inspect.sh test", INSPECTOR),
                 ("sh tests/inspect.sh rehearse", ["Inspector terminal rehearsal and interruption cleanup passed"]),
                 ("sh tests/inspect.sh profile-controls", ["Paired inspection controls passed"])],
}
for engine in ("chromium","firefox"):
    CATALOG["inspect-"+engine] = [
        ("sh tests/inspect.sh browser", ["Inspector browser credential and storage privacy passed",
            engine+" inspector keyboard live graph private actions and evidence passed",
            engine+" inspector clock gaps merged failures retention isolation and distributions passed"]),
        ("sh tests/inspect.sh acceptance", [engine+" inspector "+state+" concurrent board native live same-session and draft passed"
            for state in ("enabled","off","stalled","disconnected")])]
    CATALOG[engine] = [
        ("sh tests/browser.sh test",[engine+" seat passed compete tabs interrupted lost_reply wire correlation fallback"]),
        ("sh tests/board.sh test",[engine+" board passed native live navigation_control accessibility navigation collaboration signals controls limits conflicts privacy race reconnect",engine+" extension passed archive"]),
        ("sh tests/http.sh board-guide-test",[engine+" extension passed archive"])]
for suite in SUITES:
    CATALOG[suite] = [("python3 -B tests/storage/suite.py "+suite,[suite+" suite passed"])]
ROUTINE = list(CATALOG)
for sanitizer in ("asan","ubsan"):
    CATALOG[sanitizer] = [("blood test --frozen --"+sanitizer,[SAN])]
CATALOG["load"] = [("sh tests/load.sh",["Watchers "+str(n)+" plus two tabs" for n in (1,10,100,126)]+["Load and drain passed"])]
CATALOG["performance"] = [("sh tests/performance.sh",["Performance check passed"])]
FULL = list(CATALOG)
FILES = ("prerequisites","memory","durable","load")


def inventory(name):
    return [command+" / "+marker.strip() for command,markers in CATALOG[name] for marker in markers]


def run_command(argv,markers,engine="chromium",deadline=420):
    with tempfile.TemporaryDirectory() as work:
        proc = subprocess.Popen(argv,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
             start_new_session=True,env=dict(os.environ,TMPDIR=work,PULSE_BROWSER=engine,
                 BLOOD_NO_VERDICT_CACHE="1",GIT_ALLOW_PROTOCOL="file"))
        try:
            output = proc.communicate(timeout=deadline)[0].decode(errors="replace")
            ok = (proc.returncode==0 and markers and "PULSE_PRIVATE_" not in output
                  and all(output.count(m)==1 for m in markers))
            if not ok and "GITHUB_ACTIONS" in os.environ and "PULSE_PRIVATE_" not in output:
                # Report only fixed fixture IDs and repository source locations.
                for line in output.splitlines():
                    if re.fullmatch(r"Checking (grants|test|schema|worker|faults|live|reader|cluster|policy|production|pressure)", line):
                        print(line, flush=True)
                    fixture = re.fullmatch(r"Fixture (tests/storage/[a-z_]+[.]py) line [0-9]{1,5}",line)
                    if fixture and (ROOT/fixture[1]).is_file():
                        print(line, flush=True)
                    frame = re.match(r'^  File ".*?/(tests/[a-z_]+/[a-z_]+[.]py)", line ([0-9]{1,5}),',line)
                    if frame and (ROOT/frame[1]).is_file():
                        print(frame[1], "line", frame[2], flush=True)
                print("Exit",proc.returncode,"missing or repeated marker indexes",
                      [i for i,m in enumerate(markers) if output.count(m)!=1],flush=True)
            return ok
        except subprocess.TimeoutExpired:
            return False
        finally:
            try:
                os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            proc.stdout.close()


def execute(name):
    engine = "firefox" if name in ("firefox","inspect-firefox") else "chromium"
    for command,markers in CATALOG[name]:
        if not run_command(command.split(),markers,engine):
            print("Failed",name,command,flush=True)
            return False
    print("Passed",name,flush=True)
    return True


def inspect_suites(browsers_only=False):
    source = profile()["source"]
    names = ["inspect-chromium", "inspect-firefox"]
    if not browsers_only:
        names.insert(0, "inspector")
    results = [execute(name) for name in names]
    if not all(results) or profile()["source"] != source:
        raise SystemExit("Incomplete inspector qualification")
    print("Inspector qualification passed")


def record(name,run,source,ok):
    return dict(name=name,run=run,source=source,status="pass" if ok else "fail",
                cases=inventory(name) if ok else [])


def check_run(data,names,source):
    run = data["run"]
    assert re.fullmatch("[0-9a-f]{32}",run)
    assert data["schema"]==1 and data["source"]==source
    assert 0<=time.time()-data["created"]<86400
    assert data["suites"]==[record(n,run,source,True) for n in names]
    assert set(data)=={"schema","source","run","created","suites","files"}


def digests(directory,names):
    return {f:hashlib.sha256((directory/(f+".json")).read_bytes()).hexdigest() for f in names}


def support_limits():
    manual = json.loads((ROOT/"tests/support.json").read_text())["manual"]
    if manual != {"ime": "unverified", "speech": "unverified"}:
        raise ValueError("Unexpected 1.0.0 manual support claim")
    return manual


def validate(directory=OUT,full=True):
    support_limits()
    data = json.loads((directory/"run.json").read_text())
    source = profile()["source"]
    check_run(data,FULL if full else ROUTINE,source)
    verify(directory/"prerequisites.json")
    assert digests(directory,FILES if full else FILES[:1])==data["files"]
    if full:
        for mode in ("memory","durable"):
            evaluate(json.loads((directory/(mode+".json")).read_text()),mode,source)
        load = json.loads((directory/"load.json").read_text())
        assert load["source"]==source and load["tabs"]==2 and load["refused"]==503
        assert [(p["clients"],p["delivered"]) for p in load["phases"]]==[(1,1),(10,6),(100,50),(126,64)]
        assert all(0<p["ns"]<3000000000 and p["rss_delta_kib"]<262144 for p in load["phases"])
        assert load["final"]==dict.fromkeys(("mounts","watches","streams","queued","pending"),0)
        assert load["coalesced"]>0 and load["revoked_ns"]<3000000000 and max(load["peaks"])<=64*65536
    return data


def run(full, observe=None):
    for stage in ("local","remote","released"):
        (OUT/"release"/(stage+".json")).unlink(missing_ok=True)
    OUT.mkdir(parents=True,exist_ok=True)
    for name in (*FILES,"run"):
        (OUT/(name+".json")).unlink(missing_ok=True)
    before = profile()
    run = secrets.token_hex(16)
    data = dict(schema=1,run=run,source=before["source"],created=int(time.time()),suites=[],files={})
    path = OUT/"run.json"
    initial = FULL[:-2] if full else ROUTINE
    # Keep browsers and durable cases isolated in their own workspaces.
    with ThreadPoolExecutor(2) as pool:
        def timed(name):
            start = time.monotonic_ns()
            ok = execute(name)
            if observe:
                observe(name, ok, time.monotonic_ns()-start)
            return ok
        results = list(pool.map(timed,initial))
    data["suites"] = [record(name,run,before["source"],ok) for name,ok in zip(initial,results)]
    path.write_text(json.dumps(data,indent=2)+"\n")
    if profile()!=before:
        raise SystemExit("Public inputs changed")
    if all(results[initial.index(n)] for n in SUITES):
        REPORT.write_text(json.dumps(dict(before,passed=list(SUITES)),indent=2)+"\n")
        if full:
            for name in FULL[-2:]:
                ok = timed(name)
                results.append(ok)
                data["suites"].append(record(name,run,before["source"],ok))
    if all(results):
        data["files"] = digests(OUT,FILES if full else FILES[:1])
    path.write_text(json.dumps(data,indent=2)+"\n")
    if not all(results):
        raise SystemExit("Incomplete qualification")
    validate(OUT,full)
    print("Automated qualification passed" if full else "Routine qualification passed")


def reject(fn):
    try:
        fn()
    except (AssertionError,ValueError,KeyError,FileNotFoundError):
        return
    raise AssertionError("Invalid evidence accepted")


def controls():
    negative()
    source = profile()["source"]
    run = secrets.token_hex(16)
    valid = dict(schema=1,run=run,source=source,created=int(time.time()),files={},
                 suites=[record(n,run,source,True) for n in FULL])
    check_run(valid,FULL,source)
    for mutate in (lambda d:d.update(created=0),lambda d:d["suites"].pop(),
                   lambda d:d["suites"].append(d["suites"][0]),lambda d:d["suites"].clear(),
                   lambda d:d["suites"][0].update(cases=[]),lambda d:d["suites"][0].update(status="skip"),
                   lambda d:d["suites"][0].update(source="stale"),lambda d:d["suites"][0].update(run="mixed")):
        damaged = deepcopy(valid)
        mutate(damaged)
        reject(lambda:check_run(damaged,FULL,source))
    for bad in ("asan","ubsan"):
        damaged = deepcopy(valid)
        for name in ("asan","ubsan"):
            code = "print("+repr(SAN)+");raise SystemExit("+str(int(bad==name))+")"
            ok = run_command([sys.executable,"-c",code],[SAN])
            assert ok==(bad!=name)
            damaged["suites"][FULL.index(name)] = record(name,run,source,ok)
        reject(lambda:check_run(damaged,FULL,source))
    assert not run_command([sys.executable,"-c","print('wrong result')"],[SAN])
    assert not run_command([sys.executable,"-c","import time;time.sleep(20)"],[SAN],deadline=.2)
    assert not run_command(["blood","test","--frozen","--exact","-k","pulse.missing-test"],[SAN])
    for value in ("Cookie=secret","draft","?query=value","<form>"):
        secret = "PULSE_PRIVATE_"+value
        ok = run_command([sys.executable,"-c","print("+repr(secret)+")"],[secret])
        assert not ok and secret not in json.dumps(record("http",run,source,ok))
    print("Qualification rejection controls passed")


def rehearse():
    data = validate()
    with tempfile.TemporaryDirectory() as work:
        copy = Path(work)
        for name in FILES:
            (copy/(name+".json")).write_bytes((OUT/(name+".json")).read_bytes())
        data["suites"].pop()
        (copy/"run.json").write_text(json.dumps(data))
        reject(lambda:validate(copy))
    print("Complete evidence accepted and damaged copy rejected")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(1))
    action, = sys.argv[1:]
    if action in ("routine","automated","docs"):
        controls()
        run(action=="automated")
    elif action in ("inspect", "inspect-browsers"):
        inspect_suites(action=="inspect-browsers")
    elif action=="controls":
        controls()
    elif action=="rehearse":
        rehearse()
    elif action in ("check","release"):
        validate()
        print(json.dumps(support_limits(),sort_keys=True))
        print(action,"passed")
    else:
        raise SystemExit("Use routine, automated, controls, inspect, inspect-browsers, check, rehearse or release")
