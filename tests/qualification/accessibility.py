"""Keep hands-on observations distinct from automated DOM assertions."""
import argparse
import json
from pathlib import Path
import platform
import re
import sys

from prerequisites import ROOT, profile

sys.path.insert(0, str(ROOT / "tests/http"))
from engine import VERSIONS

DIRECTORY = ROOT / "build/qualification"
STEPS = {
    "speech": ("validation", "focus-change", "saving", "final-status", "uncertain-status"),
    "ime": ("candidate-continuity", "committed-text", "latest-review", "typing-ahead"),
}


def template():
    return {
        "source": profile()["source"],
        "platform": platform.platform(),
        "engines": {
            name: {"version": version, **{
                kind: {"tool": "", "steps": dict.fromkeys(steps, "unverified")}
                for kind, steps in STEPS.items()}}
            for name, version in VERSIONS.items()}
    }


def matrix(record, expected):
    if (record.get("source") != expected["source"] or
            record.get("platform") != expected["platform"]):
        raise SystemExit("Manual evidence belongs to another source or platform")
    result = {}
    for name, version in VERSIONS.items():
        engine = record.get("engines", {}).get(name, {})
        if engine.get("version") != version:
            raise SystemExit(f"Wrong or missing manual engine version for {name}")
        for kind, steps in STEPS.items():
            entry = engine.get(kind, {})
            observed = entry.get("steps", {})
            tool = entry.get("tool", "").strip()
            outcomes = [observed.get(step, "unverified") for step in steps]
            if any(value not in ("pass", "fail", "unverified") for value in outcomes):
                raise SystemExit(f"Unknown observation for {name} {kind}")
            if tool and not re.fullmatch(r"[\w .()+/-]{1,80}", tool):
                raise SystemExit(f"Invalid tool description for {name} {kind}")
            result[name + "." + kind] = ("fail" if "fail" in outcomes else
                "pass" if tool and all(value == "pass" for value in outcomes) else "unverified")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["template", "check", "controls"])
    args = parser.parse_args()
    expected = template()
    path = DIRECTORY / "manual.json"
    if args.action == "template":
        DIRECTORY.mkdir(parents=True, exist_ok=True)
        with path.open("x") as output:
            json.dump(expected, output, indent=2)
            output.write("\n")
        return
    if args.action == "controls":
        assert set(matrix(expected, expected).values()) == {"unverified"}
        sample = template()
        for engine in sample["engines"].values():
            for kind, steps in STEPS.items():
                engine[kind] = dict(tool="control", steps=dict.fromkeys(steps, "pass"))
        assert set(matrix(sample, expected).values()) == {"pass"}
        speech = sample["engines"]["firefox"]["speech"]["steps"]
        del speech["saving"]
        assert matrix(sample, expected)["firefox.speech"] == "unverified"
        speech["saving"] = "fail"
        assert matrix(sample, expected)["firefox.speech"] == "fail"
        print("Manual evidence controls passed")
        return
    results = matrix(json.loads(path.read_text()) if path.exists() else expected, expected)
    print(json.dumps(results, sort_keys=True))
    if set(results.values()) != {"pass"}:
        raise SystemExit("Manual speech and IME verification incomplete")


if __name__ == "__main__":
    main()
