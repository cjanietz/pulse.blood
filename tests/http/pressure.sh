#!/bin/sh
# Reuse deterministic Poll.Test transport scenarios from the reviewed HTTP lock.
set -eu
cd "$(dirname "$0")/../.."
. ./tests/environment.sh
pulse_graph tests/http/package.lock
sh tests/http.sh replay
work=$(mktemp -d)
pulse_scratch
python3 - "$work" <<'PY'
from pathlib import Path
import os, re, shutil, sys
work = Path(sys.argv[1])
lock = Path('tests/http/package.lock').read_text()
for name, digest in re.findall(r'name: "([^"]+)"\n +url:[^}]*?hash: "blake3:(\w+)"', lock):
    if name == 'html_dsl':
        continue
    src = Path(os.environ["BLOOD_PKG_CACHE"]) / digest
    dst = work / name
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns('*_tests.blood', 'refusals'))
    p = dst / 'package.blood'
    dst.chmod(0o700)
    p.chmod(0o600)
    p.write_text(re.sub(r'    test_deps: \[.*?\]', '', p.read_text().split('    batches:')[0].rstrip('}\n')+'}', flags=re.S))
    if name == 'http':
        test = 'reactor_stream_tests.blood'
        text = (src / test).read_text()
        boundary = 'test "SSE disconnect detection'
        if text.count(boundary) != 1:
            raise SystemExit("Unreviewed SSE fixture boundary")
        keep = text.split(boundary)[0]
        for label in ("SSE partial writes", "SSE queue overflow", "SSE heartbeat uses"):
            if keep.count('test "' + label) != 1:
                raise SystemExit("Changed SSE selection")
        (dst / test).write_text(keep)
if {p.name for p in work.iterdir()} != {"html", "http", "schedule", "tls", "tls.io"}:
    raise SystemExit("Incomplete native HTTP closure")
PY
cat tests/http/revocation.blood.example >> "$work/http/reactor_stream_tests.blood"
cd "$work"
echo 'Workspace { members: ["html", "http", "schedule", "tls", "tls.io"] }' >workspace.blood
blood pkg lock --offline
for name in 'SSE partial writes' 'SSE queue overflow' 'SSE heartbeat uses' 'SSE revocation'; do
    result=$(blood test --frozen -k "$name") || { echo "$result"; exit 1; }
    echo "$name $result"
    test "$result" = 'ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0'
done
