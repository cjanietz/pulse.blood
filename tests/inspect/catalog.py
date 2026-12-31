"""Compare the guide and the actual authenticated rule catalog."""
import json
from support import ROOT, board, call, expect, login, page, read, wait_until

with board("memory") as s:
    first, second = login(s), login(s, 1)
    call(s.viewer, "/rules", "list", status=401)
    call(s.viewer, "/findings", "0", status=401)

    def rules(token, value="list"):
        return json.loads(call(s.viewer, "/rules", value, token))

    defaults = rules(first)
    lines = [line for line in (ROOT / "docs/inspector.md").read_text().splitlines() if line.startswith("| PULSE-D")]
    expected = ["| {code} | {title} | {scope} | {threshold} | {unit} | {ms} | {suggestion} |".format(
        ms=r["window"] if r["window"] != "0" else "—", **r) for r in defaults]
    expect(len(lines) == 10 and lines == expected, "Guide differs from the executable rule catalog")
    for value, name in (("19 1 0", "Unknown rule"), ("5 0 0", "Threshold"), ("6 101 0", "Percentage"),
                        ("7 2 0", "Invalid window"), ("1 1 1", "Invalid window")):
        expect(call(s.viewer, "/rules", value, first, 422).startswith(name), "Unnamed invalid setting")
        expect(rules(first) == defaults, "Invalid setting changed configuration")
    expect(rules(first, "2 1 0")[1]["threshold"] == "1", "Tuning")
    expect(rules(second) == defaults, "Settings crossed viewer boundary")
    from live import Stream
    cookie, fields, _ = page(s.base, "/boards/7")
    stream = Stream(s.base, cookie, fields, "/boards/7", regions=6)
    try:
        findings = wait_until(lambda: read(s, first)["findings"]["items"])
        expect(len(findings) == 6 and all(item["rule"] == 2 for item in findings), "Snapshot evidence")
        expect(not read(s, second)["findings"]["items"], "Findings crossed viewer boundary")
        expect(json.loads(call(s.viewer, "/findings", "0", first))["items"] == findings, "Finding pagination")
    finally:
        stream.close()
print("Inspector ten rules, guide, invalid settings and independent viewer findings passed")
