"""Check distributed package identities before testing clients."""
from pathlib import Path
import re

from dependencies import verify_inputs

verify_inputs()

root = Path(__file__).resolve().parents[1]
for folder, name, version in ((".", "pulse", "1.0.0"), ("http", "pulse_http", "1.0.0"),
                               ("sqlite", "pulse_sqlite", "0.1.0"), ("inspect", "pulse_inspect", "0.1.0")):
    path = root / folder / "package.blood"
    manifest = path.read_text()
    for field, expected in (("name", name), ("version", version)):
        if re.findall(rf'^\s*{field}:\s*"([^"]+)"\s*$', manifest, re.M) != [expected]:
            raise SystemExit(f"Expected {name} {version} in {path.relative_to(root)}")
    if folder == "." and (manifest.count("Dep {") != 1 or 'caps: []' not in manifest
                          or 'name: "html_dsl"' not in manifest):
        raise SystemExit("Expected only the grant-free renderer in pulse")
