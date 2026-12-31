"""Exercise prepared inputs in private copies, with another complete cache available."""
from hashlib import sha256
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time

from dependencies import ROOT, SUPPORT, verify_inputs, verify_renderer
from runtime import verify_runtime, VERSION


def fingerprint(directory):
    return {str(p.relative_to(directory)): sha256(p.read_bytes()).digest()
            for p in directory.rglob("*") if p.is_file()}


def replay(home, command, ok):
    result = subprocess.run(["sh", *command], cwd=ROOT, capture_output=True, timeout=90,
                            env=dict(os.environ, PULSE_CACHE=str(home), PULSE_OFFLINE="1"))
    if (result.returncode == 0) != ok:
        raise SystemExit(f"Unexpected replay result for {command[0]} ({result.returncode})")
    if not ok and b"pkg:" not in result.stderr:
        raise SystemExit("Unrelated failure during package control")


def interrupted(home, parent):
    sentinel = parent / "neighbor"
    sentinel.write_bytes(b"untouched")
    process = subprocess.Popen(["sh", "tests/consumer.sh"], cwd=ROOT, start_new_session=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               env=dict(os.environ, PULSE_CACHE=str(home), TMPDIR=str(parent), PULSE_OFFLINE="1"))
    try:
        until = time.monotonic() + 10
        while not list(parent.glob("pulse-core.*/client/package.blood")):
            if process.poll() is not None or time.monotonic() >= until:
                raise SystemExit("No interruptible consumer workspace")
            time.sleep(.005)
        os.killpg(process.pid, signal.SIGTERM)
        if process.wait(timeout=15) == 0 or list(parent.glob("pulse-core.*")) or sentinel.read_bytes() != b"untouched":
            raise SystemExit("Incomplete consumer cleanup")
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


def main():
    verify_runtime()
    original = Path(os.environ["PULSE_CACHE"])
    frozen = fingerprint(original / VERSION)
    for label, script in (("package.lock", ["tests/consumer.sh"]),
                          ("tests/http/package.lock", ["tests/http.sh", "replay"]),
                          ("tests/storage/package.lock", ["tests/storage.sh", "replay"])):
        key = SUPPORT["locks"][label]
        prepared = original / VERSION / key
        with tempfile.TemporaryDirectory() as private:
            home = Path(private).resolve()
            replay(home, script, False)
            target = home / VERSION / key
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(prepared, target)
            replay(home, script, True)
            if not any((target / "git").iterdir()):
                raise SystemExit("Expected a Git mirror")
            items = [target / SUPPORT["renderer_hash"].split(":")[1]]
            for prefix in ([".git-"] if label == "package.lock" else [".git-", ".tag-", ".ws-"]):
                items.append(next(target.glob(prefix + "*")))
            for item in items:
                held = home / "held"
                item.rename(held)
                replay(home, script, False)
                if item.exists():
                    raise SystemExit("Unexpected offline repair")
                held.rename(item)
            file = items[0] / "package.blood"
            before = file.read_bytes()
            file.chmod(0o600)
            file.write_bytes(before + b"\n")
            replay(home, script, False)
            file.write_bytes(before)
            replay(home, script, True)
            if label == "package.lock":
                interrupted(home, home)
        print("Offline input controls passed", label)
    try:
        verify_renderer((ROOT / "package.blood").read_text().replace(SUPPORT["renderer"], "0" * 40), "copy")
    except SystemExit:
        pass
    else:
        raise SystemExit("Accepted stale renderer")
    verify_inputs()
    if fingerprint(original / VERSION) != frozen:
        raise SystemExit("Prepared package inputs changed")
    print("Consumer interruption, stale revision and neighboring input controls passed")


if __name__ == "__main__":
    main()
