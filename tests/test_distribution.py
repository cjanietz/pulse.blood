import io
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import distribution as d


class Distribution(unittest.TestCase):
    def test_inspection_inventory(self):
        names = (d.ROOT/"tests/distribution.txt").read_text().splitlines()
        self.assertEqual(names, sorted(set(names)))
        for name in ("inspect/package.blood", "tools/inspect.sh", "tests/inspect.sh",
                     "examples/inspect/inspector.js", "docs/inspector.md"):
            self.assertIn(name, names)
            self.assertTrue((d.ROOT/name).is_file())
        for name in ("build/inspector/paired.json", "pulse.db-wal", "viewer.log", ".tools/browser"):
            self.assertRegex(name, d.PRIVATE)
        for changed in (names[1:], names+["build/inspector/paired.json"]):
            with patch.object(d, "git", return_value=("\0".join(changed)+"\0").encode()):
                with self.assertRaisesRegex(ValueError, "inventory drift"):
                    d.inventory()

    def test_history(self):
        with tempfile.TemporaryDirectory() as work, patch.object(d, "ROOT", Path(work).resolve()):
            def git(*args):
                return d.git("-c", "user.name=Tester", "-c", "user.email=test@example.invalid",
                             "-c", "commit.gpgsign=false", *args)
            git("init", "-q", "-b", "main")
            path = Path(work)/"file"
            path.write_text("ok")
            git("add", "file")
            git("commit", "-qm", "base")
            rev = git("rev-parse", "HEAD").decode().strip()
            d.identity(rev)
            d.history(rev)
            with self.assertRaisesRegex(ValueError, "HEAD"):
                d.identity("0"*40)
            with patch.object(d, "git", return_value=b"true"):
                with self.assertRaisesRegex(ValueError, "shallow"):
                    d.identity(rev)
            for name in ("openspec/change", ".openspec/x", ".agents/skills/openspec-a/x",
                         ".codex/skills/openspec-a/x", ".claude/skills/openspec-a/x",
                         ".claude/commands/opsx/x", ".github/prompts/opsx-y", "MILESTONES.md"):
                self.assertRegex(name, d.PRIVATE)
            for i, data in enumerate((b"/"+"Users/demo/private".encode(), b"ghp_"+b"x"*36,
                                      b"binary\0", b"z"*(d.MAX+1), b"private")):
                path.write_bytes(data)
                with self.assertRaisesRegex(ValueError, "dirty"):
                    d.identity(rev)
                if i == 4:
                    git("mv", "file", "MILESTONES.md")
                git("commit", "-qam", "introduced")
                git("rm", "-q", "MILESTONES.md" if i == 4 else "file")
                git("commit", "-qm", "deleted")
                with self.assertRaises(ValueError) as error:
                    d.history("HEAD")
                self.assertNotIn("ghp_", str(error.exception))
                git("switch", "-qc", "case"+str(i), rev)

    def test_containers(self):
        for fmt in ("zip", "tar"):
            for name in ("root/app", "root/../outside", "/absolute", "root/./app", "root/extra",
                         "link", "duplicate", "changed", "omitted"):
                with self.subTest(fmt=fmt, name=name), tempfile.TemporaryDirectory() as work:
                    target = Path(work)/"source"
                    data = b"no" if name == "changed" else b"ok"
                    key = "root/app" if "/" not in name else name
                    if fmt == "zip":
                        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
                            if name == "duplicate":
                                z.mkdir("root")
                                with self.assertWarns(UserWarning): z.mkdir("root/")
                            info = zipfile.ZipInfo(key)
                            if name == "link":
                                info.external_attr = 0o120777 << 16
                            if name != "omitted":
                                z.writestr(info, data)
                    else:
                        with tarfile.open(target, "w:gz") as t:
                            info = tarfile.TarInfo(key)
                            info.size = len(data)
                            if name == "link":
                                info.type = tarfile.SYMTYPE
                            if name != "omitted":
                                t.addfile(info, io.BytesIO(data))
                            if name == "duplicate":
                                t.addfile(info, io.BytesIO(data))
                    if name == "root/app":
                        d.compare(target, {"app": b"ok"}, fmt)
                    else:
                        with self.assertRaises(ValueError):
                            d.compare(target, {"app": b"ok"}, fmt)
                    self.assertEqual(list(Path(work).iterdir()), [target])


if __name__ == "__main__":
    unittest.main()
