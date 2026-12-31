"""Validate independent, matched inspection trials. Never update release evidence."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/qualification"))
from metrics import PLAN, distribution

ORIGINAL = ROOT / "tests/inspect/control.json"
CONTROL = json.loads(ORIGINAL.read_text())
TARGET = json.loads((ROOT / "tests/inspect/target.json").read_text())
OVERLAY = {"package.blood", "package.lock", "http/package.blood", "http/lib.blood",
           "tests/http/package.blood.example", "tests/http/package.lock",
           "tests/storage/package.blood.example", "tests/storage/package.lock"}
if set(TARGET["sha256"]) != OVERLAY or sha256(ORIGINAL.read_bytes()).hexdigest() != TARGET["original"]:
    raise SystemExit("Inconclusive. Unexpected control inputs.")
OUT = ROOT / "build/inspector/paired.json"
BASELINE = ROOT / "tests/qualification/baseline.json"
TARGETS = {"disabled": 1, "enabled": 5}
MODES = ("control", *TARGETS)
BACKENDS = ("memory", "durable")


def build_files(root, candidate=False):
    # All source inputs to the two builds, including the assembly recipes.
    patterns = ["*.blood", "http/*.blood", "sqlite/*.blood", "assets/pulse.*",
                "examples/board/*.blood.example", "examples/durable/*.blood.example",
                "examples/durable/*.patch", "tests/storage/assemble.sh"]
    for folder in ("http", "storage"):
        patterns += [f"tests/{folder}/{file}" for file in
                     ("package.blood.example", "workspace.blood.example", "package.lock")]
    if candidate:
        patterns += ["inspect/*.blood", "examples/inspect/*", "tools/inspect*",
                     "tests/inspect.sh", "tests/inspect/profile.sh", "tests/inspect/support.py",
                     "tests/inspect/package.blood.example", "tests/inspect/workspace.blood.example",
                     "tests/inspect/viewer.blood.example", "tests/browser_env.sh", "tests/browser_inputs.py",
                     "tests/inspect/control.json", "tests/inspect/paired.py", "tests/inspect/measure_pair.py",
                     "tests/inspect/target.json", "tests/inspect/compatibility.py", "package.lock",
                     "tests/environment.sh", "tests/git-transport.sh", "tests/runtime.py",
                     "tests/support.json", "tests/dependencies.py",
                     "tests/qualification/measure.py", "tests/qualification/metrics.py",
                     "tests/qualification/workloads.json", "tests/qualification/prerequisites.py",
                     "tests/http/board_controls.py", "tests/http/engine.py", "tests/http/native.py"]
    return sorted({p for pattern in patterns for p in root.glob(pattern) if p.is_file()})


def digest(root, candidate=False):
    result = sha256()
    for path in build_files(root, candidate):
        result.update(path.relative_to(root).as_posix().encode() + b"\0")
        result.update(sha256(path.read_bytes()).digest())
    return result.hexdigest()


def check_files(root, expected):
    for name, value in expected.items():
        path = root / name
        if not path.is_file() or path.resolve() != path or sha256(path.read_bytes()).hexdigest() != value:
            raise SystemExit(f"Inconclusive. Changed control input {name}")


def prepare(original, destination):
    # Never compile the historical export. Check its complete build recipe first,
    # then copy only the build inputs into a new directory with eight substitutions.
    original = original.resolve()
    if digest(original) != CONTROL["build"]:
        raise SystemExit("Inconclusive. Pre-change build inputs differ.")
    check_files(original, {**CONTROL["sha256"], "tests/qualification/baseline.json": CONTROL["baseline"]})
    check_files(ROOT, TARGET["sha256"])
    destination.mkdir()
    for source in [*build_files(original), original / "package.lock"]:
        name = source.relative_to(original)
        if source.resolve() != source:
            raise SystemExit("Inconclusive. Redirected control input.")
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(((ROOT if name.as_posix() in OVERLAY else original) / name).read_bytes())
    check_files(destination.resolve(), TARGET["sha256"])
    if digest(destination) != TARGET["build"]:
        raise SystemExit("Inconclusive. Adjusted build inputs differ.")


def inputs(root):
    if digest(root) != TARGET["build"] or sha256(BASELINE.read_bytes()).hexdigest() != TARGET["baseline"]:
        raise SystemExit("Inconclusive. Adjusted inputs or reviewed budget changed.")
    check_files(root.resolve(), TARGET["sha256"])
    return digest(ROOT, True)


def header():
    import time
    from metrics import environment
    sys.path.insert(0, str(ROOT / "tests/http"))
    from engine import VERSIONS
    clock = time.get_clock_info("monotonic")
    if (clock.adjustable or not clock.monotonic or clock.resolution > 1e-6 or
            sha256(BASELINE.read_bytes()).hexdigest() != TARGET["baseline"]):
        raise ValueError("Unreliable timing or changed baseline")
    return dict(schema=1, control=CONTROL["commit"], build=TARGET["build"], source=digest(ROOT, True),
                original=CONTROL["build"], baseline=TARGET["baseline"],
                environment=environment(), chromium=VERSIONS["chromium"], clock=clock.implementation,
                resolution_ns=round(clock.resolution*1e9), clock_scope="one foreground driver",
                dashboard="Overview, one active reader, 250 ms", pace_ms=100)


def order():
    for i in range(PLAN["runs"]):
        for mode in MODES[i % 3:] + MODES[:i % 3]:
            yield i+1, mode


def costs(control, candidate):
    # With equal sample counts, the rate ratio is inverse elapsed time.
    from fractions import Fraction
    return (100*(Fraction(candidate["p95"], control["p95"])-1),
            100*(1-Fraction(control["elapsed"], candidate["elapsed"])))


def stable(values):
    return (max(values)-min(values))*5 <= median(values)


def summarize(row, backend, index, mode):
    n = PLAN[backend]
    total = n + PLAN["warmup"]
    assert set(row) == set("backend round mode elapsed samples attempts success responses snapshots rss viewer_rss capture".split())
    assert (row["backend"], row["round"], row["mode"]) == (backend, index, mode)
    assert all(type(row[k]) is int for k in ("elapsed","attempts","success","responses","snapshots","rss","viewer_rss","round"))
    assert row["attempts"] == row["responses"] == row["success"] == total
    assert row["snapshots"] == 6 + total*3 and row["rss"] > 0
    summary = distribution(row["samples"], n)
    expected = sum(row["samples"]) + ((n-1)*100000000 if backend == "durable" else 0)
    assert expected <= row["elapsed"] <= expected*1.2
    assert summary["p50"] >= 1000000 and max(row["samples"]) < 5000000000
    cap = row["capture"]
    if mode == "enabled":
        assert set(cap) == set("actions decisions replies reads gaps caught lost omitted truncated retained reserved".split())
        assert all(type(v) is int for k, v in cap.items() if k not in ("truncated", "caught"))
        assert row["viewer_rss"] > 0 and cap["reads"] > 1 and cap["caught"] is True
        assert cap["actions"] == cap["decisions"] == cap["replies"] == total
        assert cap["gaps"] == cap["lost"] == cap["omitted"] == 0 and cap["truncated"] is False
        assert 0 < cap["retained"] <= cap["reserved"] <= 4194304
    else:
        assert cap is None and row["viewer_rss"] == 0
    return dict(**summary, elapsed=row["elapsed"], rate=n*1e9/row["elapsed"], rss=row["rss"],
                viewer_rss=row["viewer_rss"], retained=cap["retained"] if cap else 0,
                reserved=cap["reserved"] if cap else 0, success=total, snapshots=row["snapshots"])


def analyze(data, expected):
    assert PLAN["runs"] >= 3 and PLAN["memory"] >= 1000 and PLAN["durable"] >= 30 and PLAN["warmup"] == 6
    assert type(data) is dict and type(data.get("trials")) is list
    assert {k:v for k,v in data.items() if k != "trials"} == expected
    schedule = [(b,i,m) for b in BACKENDS for i,m in order()]
    assert len(data["trials"]) == len(schedule)
    rows = {key: summarize(row, *key) for key, row in zip(schedule, data["trials"])}
    results = {}
    for backend in BACKENDS:
        for i, mode in order():
            row = rows[backend,i,mode]
            row["costs"] = costs(rows[backend,i,"control"], row)
        for mode, threshold in TARGETS.items():
            series = [rows[backend,i,m] for i,m in order() if m == mode]
            controls = [rows[backend,i,m] for i,m in order() if m == "control"]
            if backend == "durable":
                status = "descriptive"
            elif not all(stable([r[k] for r in group]) for group in (series, controls) for k in ("p95", "rate")):
                status = "inconclusive"
            else:
                status = "met" if all(max(r["costs"]) < threshold for r in series) else "not met"
            results[backend,mode] = status
    return rows, results


def read_report(path):
    def unique(pairs):
        if len(pairs) != len(dict(pairs)):
            raise ValueError("Duplicate measurement field")
        return dict(pairs)
    if path.stat().st_size > 1024*1024:
        raise ValueError("Oversized measurement report")
    return json.loads(path.read_text(), object_pairs_hook=unique)


def display(data, rows, results):
    print("Paired inspection samples", data["environment"]["host"], data["environment"]["compiler"],
          data["chromium"], data["clock"], data["resolution_ns"], "ns")
    print("backend round mode warm p50/95/99 ms writes/s host+viewer KiB trace/reserved B successes snapshots loss p95% rate-cost%")
    for (backend, i, mode), r in rows.items():
        print(backend, i, mode, PLAN[backend], *(f"{r[k]/1e6:.3f}" for k in ("p50", "p95", "p99")),
              f'{r["rate"]:.2f}', r["rss"], r["viewer_rss"], r["retained"], r["reserved"],
              r["success"], r["snapshots"], 0, *(f"{float(v):+.3f}" for v in r["costs"]))
    for (backend, mode), status in results.items():
        group = [r["costs"] for (b,i,m),r in rows.items() if (b,m)==(backend,mode)]
        ranges = [f"[{float(min(v)):+.3f}, {float(max(v)):+.3f}]" for v in zip(*group)]
        print(backend, mode, f"<{TARGETS[mode]}%", status, "p95 and rate costs in %", *ranges)


def controls():
    from copy import deepcopy
    from tempfile import TemporaryDirectory
    before = BASELINE.read_bytes()
    checks = costs(dict(p95=100,elapsed=99),dict(p95=105,elapsed=100))
    assert checks == (5,1) and costs(dict(p95=100,elapsed=101),dict(p95=99,elapsed=100)) == (-1,-1)
    assert stable([90,100,110]) and not stable([90,100,111])
    expected = header()
    valid = dict(expected, trials=[])
    for b in BACKENDS:
        for i, m in order():
            total = PLAN[b] + 6
            capture = None
            if m == "enabled":
                capture = dict(reads=9, actions=total, decisions=total, replies=total, gaps=0, caught=True,
                               lost=0, omitted=0, truncated=False, retained=491520, reserved=3571712)
            elapsed = PLAN[b]*10000000 + (0 if b == "memory" else (PLAN[b]-1)*100000000)
            valid["trials"].append(dict(backend=b, round=i, mode=m, samples=[10000000]*PLAN[b],
                elapsed=elapsed, attempts=total, success=total, responses=total, snapshots=6+3*total,
                rss=1, viewer_rss=int(m=="enabled"), capture=capture))
    assert list(analyze(valid, expected)[1].values()) == ["met", "met", "descriptive", "descriptive"]
    for change in (lambda d:d["trials"].pop(0), lambda d:d["trials"].append(d["trials"][0]),
                   lambda d:d["trials"].reverse(), lambda d:d.update(source="stale"),
                   lambda d:d.update(resolution_ns=1000000), lambda d:d.update(status="met"),
                   lambda d:d["trials"][0]["samples"].pop(), lambda d:d["trials"][1].update(elapsed=1),
                   lambda d:d["trials"][0]["samples"].__setitem__(1,0),
                   lambda d:d["trials"][1].update(responses=0), lambda d:d["trials"][2].update(snapshots=1),
                   lambda d:d["trials"][2]["capture"].update(caught=False),
                   lambda d:d["trials"][2]["capture"].update(truncated=True),
                   lambda d:d["trials"][2]["capture"].update(lost=1),
                   lambda d:d["trials"][2]["capture"].update(omitted=1),
                   lambda d:d["trials"][2]["capture"].update(gaps=1),
                   lambda d:d["trials"][2]["capture"].update(actions=0),
                   lambda d:d["trials"][2].update(note="PULSE_PRIVATE_test")):
        bad = deepcopy(valid)
        change(bad)
        try:
            analyze(bad, expected)
        except (ValueError, KeyError, AssertionError):
            continue
        raise AssertionError("Inadequate evidence accepted")
    for index, cost, status in ((1,1,"not met"), (2,5,"not met"), (1,25,"inconclusive")):
        changed = deepcopy(valid)
        ns = 10000000 + cost*100000
        changed["trials"][index].update(samples=[ns]*PLAN["memory"], elapsed=ns*PLAN["memory"])
        assert analyze(changed, expected)[1]["memory", MODES[index]] == status
    with TemporaryDirectory() as empty:
        try:
            inputs(Path(empty))
        except SystemExit:
            pass
        else:
            raise AssertionError("Missing build accepted")
        file = Path(empty)/"incomplete.json"
        file.write_text('{"trials":"PULSE_PRIVATE_test","trials":[]}')
        try:
            read_report(file)
        except ValueError:
            pass
        else:
            raise AssertionError("Duplicate measurement field accepted")
        valid["trials"].pop(0)
        file.write_text(json.dumps(valid))
        try:
            analyze(read_report(file), expected)
        except AssertionError:
            pass
        else:
            raise AssertionError("Incomplete report accepted")
    assert BASELINE.read_bytes() == before
    print("Paired inspection controls passed")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    if sys.argv[1:] == ["profile-controls"]:
        controls()
    elif sys.argv[1:] == ["profile-check"]:
        try:
            report = read_report(OUT)
            display(report, *analyze(report, header()))
        except (AssertionError, KeyError, TypeError, ValueError, OSError, OverflowError, RecursionError):
            raise SystemExit("Inconclusive. Incomplete or incompatible inspection measurements.") from None
    elif len(sys.argv) == 4 and sys.argv[1] == "prepare":
        prepare(Path(sys.argv[2]), Path(sys.argv[3]))
    elif len(sys.argv) == 3 and sys.argv[1] == "inputs":
        print(inputs(Path(sys.argv[2])))
    else:
        raise SystemExit(2)
