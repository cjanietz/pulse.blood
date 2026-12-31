import io
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import readiness as r


class Evidence(unittest.TestCase):
    def test_inventory(self):
        routine = r.jobs("pull_request")
        self.assertEqual(len(routine), 10)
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
        for name, count in (("inspector",44), ("inspect-chromium",7), ("inspect-firefox",7), ("inspect-paired",4)):
            self.assertEqual(r.metadata(name)["executed"], count)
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

    def test_inspector_evidence(self):
        names = ["inspector", "inspect-chromium", "inspect-firefox"]
        rows = [r.result(n, True, 1) for n in names]
        r.verify_rows(rows, names)
        for damaged in (rows[:-1], [rows[0], rows[1], rows[1]],
                        [*rows[:2], dict(rows[2], status="skip")],
                        [*rows[:2], dict(rows[2], cases=rows[2]["cases"]+["PULSE_PRIVATE_test"])]):
            with self.assertRaises(ValueError):
                r.verify_rows(damaged, names)
        for failed in names[1:]:
            with patch.object(r.runner, "execute", side_effect=lambda n:n!=failed) as execute:
                with self.assertRaisesRegex(SystemExit, "Incomplete inspector"):
                    r.runner.inspect_suites()
                self.assertEqual([call.args[0] for call in execute.call_args_list], names)
        _, markers = r.CASES["inspect-firefox"][0]
        for output in (markers, markers[:-1], markers+markers[:1], markers+["PULSE_PRIVATE_test"]):
            call = [sys.executable, "-c", "print("+repr("\n".join(output))+")"]
            self.assertEqual(r.runner.run_command(call, markers), output==markers)

    def test_inspection_fingerprint(self):
        from prerequisites import profile
        import prerequisites
        with tempfile.TemporaryDirectory() as work, patch.object(prerequisites, "ROOT", Path(work)):
            root = Path(work)
            for name in ("http/limits.blood", "http/metrics.blood", "inspect/channel.blood"):
                (root/name).parent.mkdir(exist_ok=True)
                (root/name).write_bytes((r.ROOT/name).read_bytes())
            source = profile()["source"]
            (root/"inspect/channel.blood").write_text("changed")
            self.assertNotEqual(source, profile()["source"])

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

    def test_results(self):
        for count in (1, 20):
            ok = f"ok listed=0 picked={count} executed={count} passed={count} failed=0 skipped=0 refused=0"
            cmd = ["sh", str(r.ROOT/"tests/summary.sh"), str(count)]
            self.assertEqual(subprocess.run(cmd+[ok]).returncode, 0)
            for bad in ("", ok+"\n"+ok, ok.replace(f"picked={count}","picked=0"),
                        ok.replace(f"executed={count}","executed=0"), ok.replace("skipped=0","skipped=1"),
                        ok.replace("refused=0","refused=1"), ok.replace("failed=0","failed=1")):
                self.assertNotEqual(subprocess.run(cmd+[bad]).returncode, 0)

    def test_ci_matrix(self):
        for event, repo, ref in (("pull_request",r.REPO,"refs/pull/1/merge"),
                                 ("push",r.REPO,"refs/heads/main"),
                                 ("push","fork/pulse","refs/heads/main"),
                                 ("schedule",r.REPO,"refs/heads/main"),
                                 ("workflow_dispatch",r.REPO,"refs/heads/main"),
                                 ("workflow_dispatch",r.REPO,"refs/heads/topic")):
            env = dict(GITHUB_REPOSITORY=repo, GITHUB_REF=ref, GITHUB_EVENT_NAME=event)
            with patch.dict(r.os.environ,env), patch.object(r,"hosted") as run, patch("sys.stdout",new_callable=io.StringIO):
                r.hosted_all()
                selected = [call.args[0] for call in run.call_args_list]
                self.assertEqual(selected, list(r.jobs(event,repo,ref)))
                self.assertEqual("public-install" in selected, repo==r.REPO and ref=="refs/heads/main"
                                 and event in ("push","workflow_dispatch"))
        for failed, other in (("asan","ubsan"),("ubsan","asan")):
            env = dict(GITHUB_REPOSITORY=r.REPO, GITHUB_REF="refs/heads/main", GITHUB_EVENT_NAME="schedule")
            seen = []
            def simulate(job):
                seen.append(job)
                if job==failed:
                    raise ValueError("unapproved output")
            with patch.dict(r.os.environ,env), patch.object(r,"hosted",side_effect=simulate):
                with self.assertRaisesRegex(ValueError,failed), patch("sys.stdout",new_callable=io.StringIO):
                    r.hosted_all()
            self.assertEqual(seen.count(other),1)
            self.assertEqual(seen.count(failed),1)

    @patch.object(r.dist, "git", return_value=b"a"*40)
    def test_hosted(self, git):
        sha = "a"*40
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
                self.assertEqual(data["inputs"],r.evidence())
            r.os.environ["GITHUB_RUN_ATTEMPT"]="3"
            with patch.object(r.runner, "run_command", return_value=False), self.assertRaises(ValueError):
                r.hosted("ubsan")
            failed = r.read(r.ROOT/"build/ci/ubsan.json")
            self.assertEqual(failed["suites"][0]["status"],"fail")
            self.assertEqual(failed["attempt"],"3")
            with patch.dict(r.os.environ, BLOOD_STD_STORE="redirected"), self.assertRaises(SystemExit):
                r.hosted("ubsan")
            self.assertFalse((r.ROOT/"build/ci/ubsan.json").exists())
            git.return_value=b"b"*40
            with self.assertRaisesRegex(ValueError,"wrong checkout"):
                r.hosted("asan")


if __name__ == "__main__":
    unittest.main()
