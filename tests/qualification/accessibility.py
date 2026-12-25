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
IME_STEPS = ("candidate-continuity", "committed-text", "latest-review", "typing-ahead")


def ime_verified(results):
    return all(results.get(name + ".ime") == "pass" for name in VERSIONS)


def template():
    return {
        "source": profile()["source"],
        "platform": platform.platform(),
        "engines": {
            name: {"version": version,
                   "ime": {"tool": "", "steps": dict.fromkeys(IME_STEPS, "unverified")}}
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
        # Speech is outside the 1.0.0 review. No DOM check can attest to it.
        result[name + ".speech"] = "unverified"
        entry = engine.get("ime", {})
        observed = entry.get("steps", {})
        tool = entry.get("tool", "").strip()
        outcomes = [observed.get(step, "unverified") for step in IME_STEPS]
        if any(value not in ("pass", "fail", "unverified") for value in outcomes):
            raise SystemExit(f"Unknown IME observation for {name}")
        if tool and not re.fullmatch(r"[\w .()+/-]{1,80}", tool):
            raise SystemExit(f"Invalid IME tool description for {name}")
        result[name + ".ime"] = ("fail" if "fail" in outcomes else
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
            engine["ime"] = dict(tool="control", steps=dict.fromkeys(IME_STEPS, "pass"))
        results = matrix(sample, expected)
        assert ime_verified(results)
        for name in VERSIONS:
            assert results[name + ".speech"] == "unverified"
            ime = sample["engines"][name]["ime"]
            del ime["steps"]["latest-review"]
            assert not ime_verified(matrix(sample, expected))
            ime["steps"]["latest-review"] = "fail"
            assert matrix(sample, expected)[name + ".ime"] == "fail"
            ime["steps"]["latest-review"] = "pass"
            ime["tool"] = ""
            assert not ime_verified(matrix(sample, expected))
            ime["tool"] = "control"
        print("Manual evidence controls passed")
        return
    results = matrix(json.loads(path.read_text()) if path.exists() else expected, expected)
    print(json.dumps(results, sort_keys=True))
    if not ime_verified(results):
        raise SystemExit("Manual IME verification incomplete")


if __name__ == "__main__":
    main()
