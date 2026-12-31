"""Verify Pulse and its renderer independently before running an installed client."""
from pathlib import Path
import re
import sys

from dependencies import HTML, SUPPORT, verify_inputs


def verify(lock, manifest, url, revision, branch=False):
    deps = re.findall(r"LockedDep \{([^}]+)\}", lock)
    if len(deps) != 2 or re.search(r"caps:\s*\[\s*[^\s\]]|\bffi:\s*true\b", lock + manifest):
        raise SystemExit("Expected two grant-free packages")
    expected = {
        "pulse": dict(name="pulse", url=url, commit=revision, version=SUPPORT["version"]),
        "html_dsl": dict(name="html_dsl", url=HTML, commit=SUPPORT["renderer"],
                         version=SUPPORT["renderer_version"], hash=SUPPORT["renderer_hash"]),
    }
    if branch:
        expected["pulse"]["ref"] = "refs/heads/main"
    for dep in deps:
        fields = re.findall(r'(\w+): "([^"]+)"', dep)
        actual = dict(fields)
        name = actual.get("name")
        if name == "pulse":
            digest = actual.pop("hash", "")
            if not re.fullmatch(r"blake3:[0-9a-f]{64}", digest) or 'deps: ["html_dsl"]' not in dep:
                raise SystemExit("Missing Pulse content or renderer edge")
        elif "deps:" in dep:
            raise SystemExit("Unexpected renderer dependency")
        if len(fields) != len(dict(fields)) or expected.pop(name, None) != actual:
            raise SystemExit(f"Wrong resolved dependency {name}")
    return digest


if __name__ == "__main__":
    verify_inputs()
    url, revision, selector = sys.argv[1:]
    lock = Path("package.lock").read_text()
    manifest = Path("package.blood").read_text()
    digest = verify(lock, manifest, url, revision, selector == "main")
    if selector == "fixture":
        # These edits are inert strings. Only the original lock reaches Blood.
        for damaged in (lock.replace('version: "2.0.0"', 'version: "1.0.0"'),
                        lock.replace('version: "1.0.0"', 'version: "0.1.0"'),
                        lock.replace(SUPPORT["renderer_hash"], "blake3:" + "0" * 64),
                        lock.replace(revision, "0" * 40),
                        lock.replace('name: "html_dsl"', 'name: "html_dsl"\n      ffi: true'),
                        lock.replace('deps: ["html_dsl"]', 'deps: ["html_dsl"]\n      caps: [.Fs]')):
            try:
                verify(damaged, manifest, url, revision)
            except SystemExit:
                continue
            raise SystemExit("Accepted substituted package metadata")
    print(digest)
