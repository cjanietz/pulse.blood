"""Private, read-only client for inspector checks. Never include a request in errors."""
from http.client import HTTPConnection
import json
from pathlib import Path
import sys
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests/http")]
from inspect_board import board, origin, process, startup_line
from native import request, page


def expect(condition, message):
    if not condition:
        raise AssertionError(message)


def wait_until(check, message="Inspector time limit", timeout=5):
    deadline = time.monotonic() + timeout
    while True:
        value = check()
        if value:
            return value
        if time.monotonic() >= deadline:
            raise TimeoutError(message)
        time.sleep(0.02)


def call(base, path, body=None, token="", status=200, **extra):
    conn = HTTPConnection("127.0.0.1", urlsplit(base).port, timeout=5)
    headers = {"Content-Type": "text/plain", "Origin": base} if body is not None else {}
    if token:
        headers["Authorization"] = "Bearer " + token
    headers.update(extra)
    try:
        conn.request("GET" if body is None else "POST", path, body,
                     {k: v for k, v in headers.items() if v is not None})
        response = conn.getresponse()
        data = response.read().decode()
        expect(response.status == status, f"Inspector HTTP {response.status}, expected {status}")
        h = response.headers
        expect("no-store" in h.get("Cache-Control", "") and
               "frame-ancestors 'none'" in h.get("Content-Security-Policy", "") and
               h["Cross-Origin-Resource-Policy"] == "same-origin" and
               h["X-Content-Type-Options"] == "nosniff" and h["Referrer-Policy"] == "no-referrer" and
               h["Set-Cookie"] is None and h["Access-Control-Allow-Origin"] is None, "Viewer policies")
        if status == 422 and path == "/rules":
            expect(data in {"Unknown rule", "Threshold must be a positive integer",
                            "Invalid window for this rule", "Percentage must be 1 through 100"}, "Rule error")
        elif status >= 400:
            expect(data == "Inspector request refused", "Refusal must not include source details")
        return data
    finally:
        conn.close()


def login(s, index=0):
    token = call(s.viewer, "/access", s.codes[index])
    expect(len(token) == 64 and token not in s.codes, "Independent viewer credential")
    return token


def read(s, token, body="open"):
    data = json.loads(call(s.viewer, "/read", body, token))
    expect(data["version"] == 1 and len(data["rows"]) <= 64, "Bounded versioned read")
    for key in ("run", "floor", "high", "ns", "lost", "omitted", "through", "next", "retained", "reserved"):
        expect(str(int(data[key])) == data[key], "Wide counter")
    for row in data["rows"]:
        expect(len(row) == 15 and row[0] == data["run"] and
               all(str(int(v)) == v for i, v in enumerate(row) if i != 3), "Observation encoding")
    return data


def snapshot(s, token):
    first = read(s, token)
    result = first["rows"].copy()
    tail = first
    while tail["next"] != "0":
        tail = read(s, token, "more {run} {through} {next}".format(**tail))
        expect(tail["through"] == first["through"] and not tail["boundary"], "Consistent cut")
        result.extend(tail["rows"])
    expect(len(result) <= 4096 and len({row[1] for row in result}) == len(result), "Unique state rows")
    first["rows"] = result
    return first


def history(s, token):
    head = read(s, token)
    rows = []
    pos = head["high"]
    while pos != "0":
        batch = read(s, token, f'before {head["run"]} {pos} {head["lost"]}')
        expect(not batch["state"], "History overtaken")
        rows[:0] = batch["rows"]
        pos = batch["next"]
    expect(len(rows) <= 4096 and [int(e[1]) for e in rows] == list(range(
        int(head["floor"]), int(head["high"]) + 1)), "Contiguous retained history")
    return rows
