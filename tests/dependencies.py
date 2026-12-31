"""Verify the reviewed package inputs before any resolution or compilation."""
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SUPPORT = json.loads((ROOT / "tests/support.json").read_text())
HTML = "https://github.com/cjanietz/html.blood.git"
MANIFESTS = ("package.blood", "http/package.blood", "inspect/package.blood",
             "tests/http/package.blood.example", "tests/storage/package.blood.example",
             "tests/inspect/package.blood.example", "tests/inspect/viewer.blood.example")


def verify_renderer(text, label):
    edge = ('Dep { name: "html_dsl", source: .Git { url: "' + HTML + '", rev: "'
            + SUPPORT["renderer"] + '" }, caps: [] }')
    if text.count('name: "html_dsl"') != 1 or edge not in text:
        raise SystemExit(f"Expected one grant-free renderer at the reviewed revision in {label}")


def verify_inputs():
    if json.loads((ROOT / "tests/support.json").read_text()) != SUPPORT:
        raise SystemExit("Support profile changed during verification")
    for path in MANIFESTS:
        verify_renderer((ROOT / path).read_text(), path)
    if set(SUPPORT["locks"]) != {"package.lock", "tests/http/package.lock", "tests/storage/package.lock"}:
        raise SystemExit("Missing reviewed dependency graph")
    for path, digest in SUPPORT["locks"].items():
        contents = (ROOT / path).read_bytes()
        if sha256(contents).hexdigest() != digest:
            raise SystemExit(f"Unreviewed lock bytes in {path}")
        blocks = re.findall(r"LockedDep \{([^}]+)\}", contents.decode())
        renderer = [block for block in blocks if 'name: "html_dsl"' in block]
        expected = dict(name="html_dsl", url=HTML, version=SUPPORT["renderer_version"],
                        commit=SUPPORT["renderer"], hash=SUPPORT["renderer_hash"])
        if len(renderer) != 1 or dict(re.findall(r'(\w+): "([^"]+)"', renderer[0])) != expected:
            raise SystemExit(f"Wrong renderer in {path}")
        for block in blocks:
            if block not in renderer and f'commit: "{SUPPORT["blood_revision"]}"' not in block:
                raise SystemExit(f"Wrong native revision in {path}")


if __name__ == "__main__":
    verify_inputs()
