import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import readiness as r


class Evidence(unittest.TestCase):
    def test_inventory(self):
        routine = r.jobs("pull_request")
        self.assertEqual(len(routine), 9)
        self.assertEqual(set(r.jobs("schedule"))-routine.keys(), {"asan","ubsan","measurements"})
        self.assertEqual(set(r.jobs("push"))-routine.keys(), {"public-install"})
        full = r.jobs("workflow_dispatch")
        self.assertIn("distribution", full)
        self.assertNotIn("public-install", r.jobs("push","other/repo"))
        self.assertNotIn("public-install", r.jobs("workflow_dispatch",r.REPO,"refs/heads/topic"))
        selected = [s for group in full.values() for s in group]
        self.assertEqual(len(selected),len(set(selected)))
        self.assertEqual(set(selected), set(r.CASES)-{"performance","rehearsal"})
        for name in selected:
            self.assertGreater(r.metadata(name)["executed"], 0)
        self.assertEqual(r.metadata("firefox-protocol")["seeds"], [2,9,14,21,33,54])
        self.assertIn("fail-fast: false", (r.ROOT/".github/workflows/ci.yml").read_text())

    def test_rejections(self):
        row = r.result("core",True,100)
        r.verify_rows([row],["core"])
        for rows in ([], [row,row], [dict(row,status="skip")], [dict(row,status="fail")],
                     [dict(row,executed=0)], [dict(row,cases=[])], [dict(row,ns=0)],
                     [dict(row,extra="PULSE_PRIVATE_test")]):
            with self.assertRaises(ValueError):
                r.verify_rows(rows,["core"])
        r.runner.controls()

    def test_manual(self):
        with tempfile.TemporaryDirectory() as work, patch.object(r,"OUT",Path(work)):
            with self.assertRaisesRegex(ValueError,"Manual"):
                r.manual()
            example = r.template()
            path = r.OUT/"manual.json"
            for engine in example["engines"].values():
                self.assertNotIn("speech", engine)
                ime = engine["ime"]
                ime["tool"] = "control"
                ime["steps"] = dict.fromkeys(ime["steps"], "pass")
            r.save(path, example)
            self.assertEqual(r.manual(), r.digest(path))
            for engine in example["engines"].values():
                ime = engine.pop("ime")
                r.save(path, example)
                with self.assertRaisesRegex(ValueError, "Manual IME"):
                    r.manual()
                engine["ime"] = ime
            example["source"] = "previous"
            r.save(r.OUT/"manual.json", example)
            with self.assertRaises(SystemExit):
                r.manual()

    def test_hosted(self):
        sha = r.dist.git("rev-parse","HEAD").decode().strip()
        env = dict(GITHUB_REPOSITORY=r.REPO, GITHUB_REF="refs/heads/main", GITHUB_EVENT_NAME="schedule",
                   GITHUB_SHA=sha, GITHUB_RUN_ID="11", GITHUB_RUN_ATTEMPT="2")
        with tempfile.TemporaryDirectory() as tmp, patch.dict(r.os.environ,env), patch.object(r,"ROOT",Path(tmp)):
            (r.ROOT/"tests").mkdir()
            (r.ROOT/"tests/suites.json").write_text(json.dumps(r.PLAN))
            with patch.object(r.runner,"run_command",return_value=False):
                with self.assertRaises(ValueError):
                    r.hosted("asan")
            with patch.object(r.runner,"run_command",return_value=True):
                r.hosted("ubsan")
            for job, verdict in [("asan","fail"),("ubsan","pass")]:
                data = r.read(r.ROOT/"build/ci"/(job+".json"))
                self.assertEqual(data["suites"][0]["status"],verdict)
                self.assertEqual(data["artifact"],f"pulse-{job}-11-2")


if __name__ == "__main__":
    unittest.main()
