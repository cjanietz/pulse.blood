#!/bin/sh
# Stage only public bytes. Use external, receipt-complete package stores.
set -eu
cd "$(dirname "$0")/.."
root=$PWD
. ./tests/environment.sh
export PULSE_OFFLINE=1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
case "${1:-candidate}" in
    candidate)
        test -z "$(git status --porcelain --untracked-files=all)" || exit 1
        git archive --format=tar HEAD -o "$work/tree.tar" ;;
    working)
        # Rehearse a reviewed inventory even when no Git metadata is present.
        python3 -B - "$work/tree.tar" <<'PYWORK'
from pathlib import Path
import sys, tarfile
names = Path("tests/distribution.txt").read_text().splitlines()
if names != sorted(set(names)) or "tests/distribution.txt" not in names:
    raise SystemExit("Invalid public inventory")
with tarfile.open(sys.argv[1], "w") as archive:
    for name in names:
        path = Path(name)
        if (path.is_absolute() or ".." in path.parts or path.is_symlink() or not path.is_file()
                or path.parts[0] in {".git", ".blood", ".tools", "openspec", "MILESTONES.md", "build"}
                or path.resolve() != Path.cwd()/path):
            raise SystemExit("Invalid public input")
        archive.add(path, recursive=False)
PYWORK
        ;;
    *) exit 2 ;;
esac
mkdir "$work/export"
cd "$work/export"
tar xf "$work/tree.tar"
test ! -e .git
test ! -e openspec
cmp "$root/tests/distribution.txt" tests/distribution.txt
cmp "$root/tests/support.json" tests/support.json
. ./tests/environment.sh
sh tests/http.sh replay
sh tests/storage.sh replay
sh tests/consumer.sh
mkdir .tools
cp -R "$root/.tools/browser" "$root/.tools/firefox" .tools/
sh tests/board.sh native
sh tests/inspect.sh qualify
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
    expected = set()
    for item in archive:
        if item.isfile():
            path = Path(item.name)
            expected.add(path)
            if archive.extractfile(item).read() != path.read_bytes():
                raise SystemExit("Export changed "+item.name)
    if expected != {Path(n) for n in Path("tests/distribution.txt").read_text().splitlines()}:
        raise SystemExit("Export inventory mismatch")
    for path in Path(".").rglob("*"):
        if path.parts[0] == ".tools":
            continue
        if path.is_symlink() or (path.is_file() and path not in expected):
            raise SystemExit("Unexpected artifact in public export")
PY
echo 'Independent source export passed'
