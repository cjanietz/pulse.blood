"""Stage public inputs only. Never copy Git state, caches or private plans."""
from pathlib import Path
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
dest = Path(sys.argv[1]).resolve()
assert dest.is_dir() and root not in dest.parents and dest!=root
paths = subprocess.check_output(["git","ls-files","-co","--exclude-standard","-z"],cwd=root)
for entry in paths.decode().split("\0"):
    if not entry:
        continue
    path = Path(entry)
    assert path.parts[0] not in {".git",".tools",".blood","build","openspec","MILESTONES.md"}
    assert not (root/path).is_symlink()
    (dest/path).parent.mkdir(exist_ok=True,parents=True)
    shutil.copy2(root/path,dest/path)
print("Public inputs copied")
