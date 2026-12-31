"""Measure prerequisites from a checkout or public export. Never reuse stale results."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from runtime import evidence, verify_runtime

REPORT = ROOT / "build/qualification/prerequisites.json"
SUITES = ("storage", "cluster", "production")


def profile():
    observed = verify_runtime()
    digest = hashlib.sha256()
    for folder in (".", "http", "sqlite", "inspect", "examples", "assets", "tests", "docs", "tools"):
        directory = ROOT / folder
        for path in sorted(directory.glob("*" if folder == "." else "**/*")):
            if not path.is_file() or path.suffix in (".pyc", ".log") or path.name.startswith("."):
                continue
            if path.name == "MILESTONES.md" or (folder == "." and path.suffix not in (".blood", ".lock", ".md")):
                continue
            digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    limits = (ROOT / "http/limits.blood").read_text().split("pub struct Limits {")[1].split("\n}")[0]
    budgets = {scope: {k: int(v) for k, v in re.findall(r"(\w+): (\d+)", values)}
               for scope, values in re.findall(r"(\w+): Budget = .\{([^}]+)", limits)}
    budgets.update({k: int(v) for k, v in re.findall(r"(frame|queue): u64 = (\d+)", limits)})
    metrics = (ROOT / "http/metrics.blood").read_text().split("pub struct Metrics {")[1].split("\n}")[0]
    counters = re.findall(r"(\w+): u64", metrics)
    if set(budgets) != {"actor", "tenant", "process", "frame", "queue"} or "renders" not in counters:
        raise SystemExit("Unrecognized operational profile")
    return dict(schema=1, source=digest.hexdigest(), limits=budgets, counters=counters,
                clocks=dict(driver=time.get_clock_info("monotonic").implementation,
                            scheduling="Clock.now", authorization="Clock.wall"),
                blood=observed["compiler"], inputs=evidence())


def verify(report=REPORT):
    if not report.is_file():
        raise SystemExit("Missing prerequisite profile")
    expected = dict(profile(), passed=list(SUITES))
    if json.loads(report.read_text()) != expected:
        raise SystemExit("Stale or incomplete prerequisite profile")
    return expected


def capture():
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.unlink(missing_ok=True)
    before = profile()
    for suite in SUITES:
        subprocess.run([sys.executable, "-B", "tests/storage/suite.py", suite], cwd=ROOT, check=True)
    if profile() != before:
        raise SystemExit("Inputs changed during verification")
    REPORT.write_text(json.dumps(dict(before, passed=list(SUITES)), indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1:] == ["run"]:
        capture()
    elif sys.argv[1:] != ["check"]:
        raise SystemExit("Use run or check")
    print("Prerequisites passed", verify()["source"])
