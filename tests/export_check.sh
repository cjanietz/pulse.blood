#!/bin/sh
# Copy only Git source bytes and prepared dependencies into a detached export.
set -eu
cd "$(dirname "$0")/.."
root=$PWD
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
git archive --format=tar HEAD -o "$work/tree.tar"
mkdir "$work/export"
cd "$work/export"
tar xf "$work/tree.tar"
test ! -e .git
test ! -e openspec
mkdir .tools .blood
cp -R "$root/.tools/browser" "$root/.tools/firefox" .tools/
cp -R "$root/.blood/pkgs" "$root/.blood/http" .blood/
export GIT_ALLOW_PROTOCOL=file BLOOD_NO_VERDICT_CACHE=1
sh tests/consumer.sh
sh tests/board.sh native
for engine in chromium firefox; do
    export PULSE_BROWSER=$engine
    sh tests/browser.sh test
    sh tests/board.sh test
    sh tests/http.sh board-guide-test
done
PULSE_BROWSER=chromium python3 -B tests/storage/suite.py storage
python3 -B - "$work/tree.tar" <<'PY'
import sys, tarfile
from pathlib import Path
with tarfile.open(sys.argv[1]) as archive:
    for item in archive:
        if item.isfile() and archive.extractfile(item).read() != Path(item.name).read_bytes():
            raise SystemExit("Export changed "+item.name)
PY
echo 'Independent source export passed'
