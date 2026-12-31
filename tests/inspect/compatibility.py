"""Check the ordinary packages separately from the inspection workspace."""
from hashlib import sha256
import json
from pathlib import Path

from paired import CONTROL, TARGET, check_files

root = Path(__file__).resolve().parents[2]
control = CONTROL
check_files(root, TARGET["sha256"])
# Remove the additive inspection families and the small additions to existing
# families. Compare every pre-change key, family, declaration and signature.
for package, additions in {
    "pulse": ("Batch.executed", "Batch.render_region", "RegionSize", "RegionSize.field.bytes",
              "RegionSize.field.revision", "Registry.committed_by", "Registry.feed_entry",
              "Registry.field.trace", "Registry.install_labeled", "Screen.installed_size"),
    "pulse_http": ("Hub.closed_with", "Hub.complete_labeled", "Hub.flush_measured", "Hub.measured_frames"),
}.items():
    path = f"docs/reference/{package}.json"
    entries = json.loads((root / path).read_text())
    for key in additions:
        del entries[package+"."+key]
    original = {k:v for k,v in entries.items() if v[0] not in ("Observation and attribution", "HTTP observations")}
    if sha256((json.dumps(original, indent=2)+"\n").encode()).hexdigest() != control["sha256"][path]:
        raise SystemExit(f"Inspector changed a pre-existing {package} declaration")
for name, digest in (control["sha256"] | TARGET["sha256"]).items():
    if not name.startswith("docs/reference/"):
        if sha256((root / name).read_bytes()).hexdigest() != digest:
            raise SystemExit(f"Inspector changed the application contract in {name}")
locks = [(root / d / "package.lock").read_text() for d in (".", "tests/http", "tests/storage")]
renderer = next(line for line in locks[0].splitlines() if "commit:" in line)
for lock in locks:
    if lock.count(renderer) != 1 or lock.count('name: "html_dsl"') != 1:
        raise SystemExit("Expected one matching renderer")

sample, = (line for line in (root / "docs/inspector.md").read_text().splitlines()
           if line.startswith('["7","9007199254740993"'))
if json.dumps(sample) not in (root / "tests/inspect/codec.blood.example").read_text():
    raise SystemExit("Guide record differs from the checked codec example")
