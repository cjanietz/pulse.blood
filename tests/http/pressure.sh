#!/bin/sh
# Reuse deterministic Poll.Test transport scenarios from the reviewed HTTP lock.
set -eu
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
python3 - "$work" <<'PY'
from pathlib import Path
import re, shutil, sys
work = Path(sys.argv[1])
lock = Path('tests/http/package.lock').read_text()
for name, digest in re.findall(r'name: "([^"]+)"\n +url:[^}]*?hash: "blake3:(\w+)"', lock):
    if name == 'html_dsl':
        continue
    src = Path('.blood/http/pkgs') / digest
    dst = work / name
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns('*_tests.blood', 'refusals'))
    p = dst / 'package.blood'
    dst.chmod(0o700)
    p.chmod(0o600)
    p.write_text(re.sub(r'    test_deps: \[.*?\]', '', p.read_text().split('    batches:')[0].rstrip('}\n')+'}', flags=re.S))
    if name == 'http':
        test = 'reactor_stream_tests.blood'
        (dst / test).write_text((src / test).read_text().split('test "SSE disconnect detection')[0])
PY
cat tests/http/revocation.blood.example >> "$work/http/reactor_stream_tests.blood"
cd "$work"
echo 'Workspace { members: ["http", "schedule", "tls", "tls.io"] }' >workspace.blood
for name in 'SSE partial writes' 'SSE queue overflow' 'SSE heartbeat uses' 'SSE revocation'; do
    result=$(BLOOD_NO_VERDICT_CACHE=1 blood test -k "$name") || { echo "$result"; exit 1; }
    echo "$name $result"
    echo "$result" | grep -q 'picked=1 executed=1 passed=1'
done
