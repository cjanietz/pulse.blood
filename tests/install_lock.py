"""Verify direct and transitive package identities separately."""
from pathlib import Path
import re
import sys

url, revision, renderer = sys.argv[1:]
lock = Path("package.lock").read_text()
deps = re.findall(r"LockedDep \{([^}]+)\}", lock)
if len(deps) != 2 or re.search(r"caps:\s*\[\s*[^\s\]]", lock+Path("package.blood").read_text()):
    raise SystemExit("Expected two grant-free packages")
for name, origin, sha in (("pulse", url, revision),
                          ("html_dsl", "https://github.com/cjanietz/html.blood.git", renderer)):
    fields = dict(name=name, url=origin, commit=sha, version="1.0.0")
    if sum(all(f'{key}: "{value}"' in dep for key, value in fields.items()) for dep in deps) != 1:
        raise SystemExit("Wrong resolved dependency "+name)
