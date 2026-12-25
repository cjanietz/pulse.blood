"""Pin explicitly prepared binaries and reject missing inputs before offline tests."""
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent / "http"))
from engine import VERSIONS, selected

FETCH = "Run sh tests/browser.sh fetch"


def digest(path):
    with path.open('rb') as binary:
        return hashlib.file_digest(binary, "sha256").hexdigest()


def executable(name):
    flags = ["--only-shell"] if name == "chromium" else []
    info = subprocess.check_output([sys.executable, "-m", "playwright", "install",
                                    "--dry-run", name, *flags], text=True)
    folder = Path(info.split("Install location:", 1)[1].splitlines()[0].strip())
    names = ("chrome-headless-shell", "headless_shell") if name == "chromium" else ("firefox",)
    matches = [p for p in folder.rglob("*") if p.name in names and p.is_file()]
    if len(matches) != 1 or VERSIONS[name] not in info:
        raise SystemExit(f"Missing pinned {name}. {FETCH}")
    return matches[0]


def check(name, binary, expected):
    if not binary.is_file() or digest(binary) != expected:
        raise SystemExit(f"Missing or changed {name}. {FETCH}")


def controls(name):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / name
        path.write_bytes(b'original')
        expected = digest(path)
        check(name, path, expected)
        for change in (lambda: path.write_bytes(b'altered'), path.unlink):
            change()
            try:
                check(name, path, expected)
            except SystemExit as error:
                if name in str(error):
                    continue
            raise AssertionError(f"{name} negative control failed")


name = selected()
version = {"chromium":"1.58.0", "firefox":"1.66.1"}[name]
if importlib.metadata.version("playwright") != version:
    sys.exit("Playwright mismatch. " + FETCH)
stamp = Path(sys.prefix) / "inputs.json"
if sys.argv[1] == "fetch":
    stamp.write_text(json.dumps({name: digest(executable(name))}))
if not stamp.exists():
    sys.exit(FETCH)
check(name, executable(name), json.loads(stamp.read_text()).get(name))
controls(name)
for asset, expected in json.loads(Path("tests/assets.json").read_text()).items():
    check(asset, Path("assets") / asset, expected)
