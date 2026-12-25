import io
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
        self.assertIn("python3 -B tests/readiness.py ci-all", (r.ROOT/".github/workflows/ci.yml").read_text())

    def test_rejections(self):
        row = r.result("core",True,100)
        r.verify_rows([row],["core"])
        for rows in ([], [row,row], [dict(row,status="skip")], [dict(row,status="fail")],
                     [dict(row,executed=0)], [dict(row,cases=[])], [dict(row,ns=0)],
                     [dict(row,extra="PULSE_PRIVATE_test")]):
            with self.assertRaises(ValueError):
                r.verify_rows(rows,["core"])
        r.runner.controls()

    def test_support_limits(self):
        expected = {"ime": "unverified", "speech": "unverified"}
        self.assertEqual(r.runner.support_limits(), expected)
        with tempfile.TemporaryDirectory() as work, patch.object(r.runner, "ROOT", Path(work)):
            for claims in ({}, dict(expected, ime="pass"), dict(expected, speech="pass")):
                r.save(Path(work)/"tests/support.json", {"manual": claims})
                with self.assertRaisesRegex(ValueError, "support claim"):
                    r.runner.support_limits()

    def test_hosted_continues_after_failure(self):
        env = dict(GITHUB_REPOSITORY=r.REPO, GITHUB_REF="refs/heads/main",
                   GITHUB_EVENT_NAME="workflow_dispatch")
        selected = list(r.jobs("workflow_dispatch"))
        with patch.dict(r.os.environ, env), patch.object(r, "hosted") as run:
            run.side_effect = [ValueError("private")] + [None]*(len(selected)-1)
            with self.assertRaisesRegex(ValueError, "failed suites: core"), patch("sys.stdout",new_callable=io.StringIO) as log:
                r.hosted_all()
            self.assertNotIn("private",log.getvalue())
            self.assertEqual([call.args[0] for call in run.call_args_list], selected)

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
                self.assertEqual(data["artifact"],"pulse-checks-11-2")


if __name__ == "__main__":
    unittest.main()
