"""Compile shared wire samples into an isolated Blood client test."""
import json
from pathlib import Path

cases = json.loads(Path(__file__).with_name("frames.json").read_text())
assert len(cases) == 12 and len({(x["kind"], x["valid"]) for x in cases}) == 12
print('namespace client\ntest "wire fixtures" {')
for i, case in enumerate(cases):
    raw = json.dumps(case["data"], ensure_ascii=False)
    literal = json.dumps(raw, ensure_ascii=False)
    expected = str(case["valid"]).lower()
    print(f'    let f{i} = std.json.decode<pulse_http.Frame>({literal}) ?? {{ assert false; return }}')
    print(f'    assert f{i}.valid("{case["kind"]}") == {expected}')
print("}")
