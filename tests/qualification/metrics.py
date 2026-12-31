"""Only integer nanoseconds enter the latency distribution."""
import ctypes
import gzip
import json
import math
from pathlib import Path
import platform
from statistics import median
import subprocess
from prerequisites import ROOT, profile

HERE = Path(__file__).parent
OUT = ROOT / "build/qualification"
PLAN = json.loads((HERE / "workloads.json").read_text())


def resident_kib(process):
    """Read current RSS for this live child without running macOS's setuid ps."""
    # sys/proc_info.h, struct proc_taskinfo. The first two fields are byte counts.
    class TaskInfo(ctypes.Structure):
        _fields_ = [("virtual", ctypes.c_uint64), ("resident", ctypes.c_uint64),
                    ("times", ctypes.c_uint64 * 4), ("counters", ctypes.c_int32 * 12)]

    if process.poll() is not None:
        raise ValueError("Cannot sample a terminated child")
    proc_pidinfo = ctypes.CDLL("/usr/lib/libproc.dylib").proc_pidinfo
    proc_pidinfo.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int]
    proc_pidinfo.restype = ctypes.c_int
    info = TaskInfo()
    size = ctypes.sizeof(info)
    received = proc_pidinfo(process.pid, 4, 0, ctypes.byref(info), size)  # PROC_PIDTASKINFO
    if received != size or info.resident < 1024 or process.poll() is not None:
        raise ValueError("Missing or incomplete resident memory measurement")
    return info.resident // 1024


def environment():
    host = [platform.system(), platform.machine(), platform.release().split(".")[0],
            subprocess.check_output(["sysctl","-n","machdep.cpu.brand_string"],text=True).strip()]
    return dict(host=host, compiler=profile()["blood"], plan=PLAN)


def assets():
    result = {}
    for p in (ROOT / "assets").glob("pulse.*"):
        data = p.read_bytes()
        result[p.name] = [len(data), len(gzip.compress(data,mtime=0))]
    return result


def distribution(values, required):
    if len(values) != required or not all(type(v) is int and v > 0 for v in values):
        raise ValueError("Missing or invalid sample")
    ordered = sorted(values)
    result = {f"p{q}":ordered[math.ceil(q*required/100)-1] for q in (50,95,99)}
    center = median(ordered)
    result["mad"] = median(abs(v-center) for v in ordered)
    return result


def calibration(before, after):
    for lo,hi in (before,after):
        if not lo <= 0 <= hi or hi-lo > PLAN["clock_error_ns"]:
            raise ValueError("Incompatible epoch or uncertainty")
    if abs(sum(before)-sum(after)) > 2*PLAN["clock_drift_ns"]:
        raise ValueError("Clock drift")


def correlate(expected, actual, commit, observation):
    if actual != expected or observation <= commit:
        raise ValueError("Uncorrelated observation")
    return observation-commit


def controls():
    assert distribution(range(1,101),100) == dict(p50=50,p95=95,p99=99,mad=25)
    for check in [lambda: distribution([1],2),lambda: correlate(1,2,10,20),
                  lambda: correlate(2,2,20,10),lambda: calibration((-1,1),(-1,13000000)),
                  lambda: calibration((-9000000,1),(-1,9000000))]:
        try:
            check()
        except ValueError:
            continue
        raise AssertionError("Invalid measurement accepted")
