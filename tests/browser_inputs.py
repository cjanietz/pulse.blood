"""Check the exact browser binary prepared for this checkout, without network."""
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys

if importlib.metadata.version("playwright") != "1.58.0":
    sys.exit("Playwright mismatch. Run sh tests/browser.sh fetch")
info = subprocess.check_output([sys.executable, "-m", "playwright", "install",
                                "--dry-run", "chromium", "--only-shell"], text=True)
folder = Path(info.split("Install location:", 1)[1].splitlines()[0].strip())
binaries = [p for p in folder.rglob("*") if p.name in ("chrome-headless-shell", "headless_shell") and p.is_file()]
if len(binaries) != 1 or "145.0.7632.6" not in info:
    sys.exit("Missing pinned Chromium. Run sh tests/browser.sh fetch")
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

stamp = Path(".tools/browser/inputs.json")
inputs = {"chromium": digest(binaries[0])}
if sys.argv[1] == "fetch":
    stamp.write_text(json.dumps(inputs))
if not stamp.exists() or json.loads(stamp.read_text()) != inputs:
    sys.exit("Chromium changed. Run sh tests/browser.sh fetch")
for name, expected in json.loads(Path("tests/assets.json").read_text()).items():
    if digest(Path("assets") / name) != expected:
        sys.exit("Runtime digest mismatch: " + name)
