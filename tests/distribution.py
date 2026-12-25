"""Audit the candidate and inspect archives without extracting any members."""
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = re.compile(
    r"(^|/)(MILESTONES\.md|\.?openspec|\.blood|\.tools|build|dist|coverage|node_modules|"
    r"test-results|playwright-report|blob-report|__pycache__|\.env(?!\.example$)[^/]*|"
    r"\.(agents|codex|claude)/skills/openspec-[^/]*|\.claude/commands/opsx|"
    r"\.github/prompts/opsx-[^/]*)(/|$)|\.(log|key|pem|pyc|db|sqlite3?)(-wal|-shm|-journal)?$")
SECRET = re.compile(
    rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|gh[pousr]_[\w]{32,}|github_pat_\w{50,}|"
    rb"AKIA[A-Z0-9]{16}|https?://[^/\s:]+:[^/\s]+@|/(?:Users|Volumes|home)/[\w.-]+/|"
    rb"""(?i:(?:password|api_key|secret|token)\s*=\s*['"][\w/+.-]{16,})""")
MAX = 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=ROOT)


def identity(revision):
    require(git("rev-parse", "--is-shallow-repository").strip() == b"false", "shallow history")
    require(git("rev-parse", "--show-toplevel").decode().strip() == str(ROOT), "wrong root")
    require(not git("status", "--porcelain", "--untracked-files=all"), "dirty public inputs")
    head = git("rev-parse", "HEAD").decode().strip()
    require(head == revision, "HEAD differs from reviewed revision")
    return dict(revision=head, tree=git("rev-parse", "HEAD^{tree}").decode().strip())


def history(revision):
    seen = set()
    for commit in git("rev-list", revision).decode().splitlines():
        # Scan the original metadata and message, including both author and committer.
        info = git("cat-file", "commit", commit)
        require(not SECRET.search(info) and b"\nauthor " in info, "review metadata "+commit)
        for row in git("ls-tree", "-rz", commit).split(b"\0")[:-1]:
            meta, raw = row.split(b"\t", 1)
            mode, kind, oid = meta.split()
            require(not SECRET.search(raw), "sensitive path in "+commit)
            path = raw.decode()
            where = commit+" "+path
            require(mode in (b"100644", b"100755") and kind == b"blob", "mode "+where)
            require(not PRIVATE.search(path), "private path "+where)
            if (oid, path) in seen:
                continue
            seen.add((oid, path))
            data = git("cat-file", "blob", oid)
            # The board privacy test types this exact synthetic draft into a field.
            if path == "tests/http/editing.py":
                data = data.replace(b'        secret = "sentinel-' + b'draft-739"\n', b'')
            require(len(data) <= MAX and b"\0" not in data and not SECRET.search(data),
                    "review object "+where)
            try:
                data.decode()
            except UnicodeDecodeError:
                raise ValueError("binary object "+where) from None


def inventory():
    names = (ROOT/"tests/distribution.txt").read_text().splitlines()
    actual = set(git("ls-files", "-z").decode().split("\0")[:-1])
    require(names == sorted(actual), "inventory drift "+str(sorted(set(names)^actual)))
    for asset, digest in json.loads((ROOT/"tests/assets.json").read_text()).items():
        require(sha256((ROOT/"assets"/asset).read_bytes()).hexdigest() == digest, "asset "+asset)


def audit(revision):
    start = identity(revision)
    history(revision)
    inventory()
    require(identity(revision) == start, "changed inputs")
    return start


def blobs(revision):
    files = {}
    for row in git("ls-tree", "-rz", revision).split(b"\0")[:-1]:
        meta, name = row.split(b"\t", 1)
        files[name.decode()] = git("cat-file", "blob", meta.split()[2])
    return files


def compare(path, expected, fmt):
    seen, roots, remaining = set(), set(), set(expected)

    def visit(name, directory, size, read):
        key = name.removesuffix("/")
        parts = key.split("/")
        require(key not in seen and not {"", ".", ".."}.intersection(parts)
                and "\\" not in name and ":" not in name and "\0" not in name, "unsafe member")
        seen.add(key)
        roots.add(parts[0])
        require(len(roots) == 1, "multiple archive roots")
        rel = "/".join(parts[1:])
        if directory:
            require(size == 0 and (not rel or any(p.startswith(rel+"/") for p in expected)),
                    "unknown directory")
            return
        require(rel in remaining, "unexpected file")
        require(size == len(expected[rel]) and read() == expected[rel], "changed "+rel)
        remaining.remove(rel)

    if fmt == "zip":
        with zipfile.ZipFile(path) as archive:
            for item in archive.infolist():
                kind = stat.S_IFMT(item.external_attr >> 16)
                require(kind in (0, stat.S_IFDIR if item.is_dir() else stat.S_IFREG),
                        "unsupported ZIP member")
                visit(item.orig_filename, item.is_dir(), item.file_size, lambda: archive.read(item))
    else:
        with tarfile.open(path) as archive:
            for item in archive:
                require(item.isdir() or item.isreg(), "unsupported tar member")
                visit(item.name, item.isdir(), item.size, lambda: archive.extractfile(item).read())
    require(not remaining, "missing "+str(sorted(remaining)))


if __name__ == "__main__":
    action, rev, *paths = sys.argv[1:]
    require((action, len(paths)) in (("audit", 0), ("archives", 2), ("rehearsal", 0)),
            "audit SHA, rehearsal SHA or archives SHA ZIP TAR")
    print("Reviewed", audit(rev))
    if action != "audit":
        with tempfile.TemporaryDirectory() as work:
            if action == "rehearsal":
                for fmt in ("zip", "tar.gz"):
                    path = str(Path(work)/("source."+fmt))
                    git("archive", "--prefix=pulse/", "--format="+fmt, "-o", path, rev)
                    paths.append(path)
            files = blobs(rev)
            for fmt, path in zip(("zip", "tar"), paths):
                compare(path, files, fmt)
                print("Verified", fmt)
