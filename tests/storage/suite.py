"""Run each case in an owned process group and require its positive observations."""
import os
import re
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

STORAGE = {
    "grants": ["capability Fs"],
    "test": ["Checking client." + name for name in ("storage","transactions","operation guards")],
    "schema": ["Migration interruption,"],
    "worker": ["WAL contention,"],
    "faults": ["Precommit crash passed","Postcommit crash passed","Storage races,"],
    "live": ["Seat receipts","Post-commit render failure","Durable native"],
}


CLUSTER = {
    "reader": ["Checking client.reconciliation"],
    "cluster": ["Owner fences,", "Filtered convergence", "Idle worker convergence",
                "Worker, native", "Gap, concurrent", "Mixed-board convergence",
                "Feed outage", "Killed writer convergence", "Crash recovery,"],
}


PRODUCTION = {
    "policy": ["Checking client.sessions", "Checking client.operations"],
    "production": ["Prebind refusals", "TLS boundary,", "Idle revocation", "Reader downgrade",
                   "Revocation at handoff", "Overload convergence", "Pressure, bounded",
                   "Heartbeat direct and proxy", "Readiness, admission", "Final gauges zero",
                   "Incompatible replacement", "Supervisor cutoff", "Diagnostic privacy",
                   "Gauges revoked", "Gauges handoff", "Gauges pressure", "Gauges heartbeat",
                   "Gauges drained 0 0 0 0 0"],
    "pressure": ["SSE partial writes", "SSE queue overflow", "SSE heartbeat uses", "SSE revocation"],
}


def check(output, required):
    if "PULSE_PRIVATE_" in output:
        raise SystemExit("Sensitive output suppressed")
    for marker in required:
        if output.count(marker) != 1:
            raise SystemExit("Missing or repeated observation " + marker)


def run(argv, required, timeout=240):
    with tempfile.TemporaryDirectory() as root:
        child = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 env=dict(os.environ, TMPDIR=root), start_new_session=True)
        try:
            output = child.communicate(timeout=timeout)[0].decode(errors="replace")
            if child.returncode:
                if "PULSE_PRIVATE_" not in output:
                    for line in output.splitlines():
                        frame = re.match(r'^  File ".*?/(tests/storage/[a-z_]+[.]py)", line ([0-9]{1,5}),',line)
                        if frame and Path(frame[1]).is_file():
                            print(f"Fixture {frame[1]} line {frame[2]}", flush=True)
                missing = [marker for marker in required if marker not in output]
                phase = missing[0] if missing else "cleanup"
                raise SystemExit("Fixture failed during " + phase)
            check(output, required)
            for line in output.splitlines():
                if re.fullmatch(r"Gauges (revoked|handoff|pressure|heartbeat|drained)( [0-9]{1,8}){5}",line):
                    print(line)
                for marker in required:
                    if line.startswith(marker) and re.fullmatch(r" [0-9]{1,6} ms",line[len(marker):]):
                        print(marker, int(line.split()[-2]), "ms")
            print(len(required), "observations passed", flush=True)
        except subprocess.TimeoutExpired:
            raise SystemExit("Fixture timed out")
        finally:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.wait()
            child.stdout.close()


def controls():
    for output, markers in [("Precommit crash passed", STORAGE["faults"][:2]),
                            ("PULSE_PRIVATE_secret", []),
                            ("", CLUSTER["cluster"][-1:]),
                            ("", ["Final gauges zero"])]:
        try:
            run([sys.executable,"-c","import sys; sys.stdout.write(sys.argv[1])",output],markers)
        except SystemExit as error:
            assert "secret" not in str(error)
        else:
            raise AssertionError("invalid output accepted")
    with tempfile.TemporaryDirectory() as folder:
        trace = Path(folder) / "trace"
        try:
            run(["sh","-c",'echo $$ "$TMPDIR" > "$1"; touch "$TMPDIR/owned"; sleep 30', "sh",str(trace)], [], .3)
        except SystemExit as error:
            assert "timed out" in str(error)
        else:
            raise AssertionError("timeout ignored")
        pid, tmp = trace.read_text().strip().split(" ",1)
        assert not Path(tmp).exists()
        try:
            os.kill(int(pid),0)
        except ProcessLookupError:
            return
        raise AssertionError("child leak")


def interrupt(*_):
    raise SystemExit("Interrupted")


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, interrupt)
    controls()
    for name, markers in {"storage": STORAGE, "cluster": CLUSTER, "production": PRODUCTION}[sys.argv[1]].items():
        print("Checking", name, flush=True)
        command = ["sh","tests/http/pressure.sh"] if name=="pressure" else ["sh","tests/storage.sh",name]
        run(command, markers)
    print(sys.argv[1],"suite passed")
