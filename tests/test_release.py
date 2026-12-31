from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import readiness as r
import release as rel

SHA = "a"*40
TAG = dict(name=rel.TAG,type="tag",object="b"*40,commit=SHA)


def simulated(directory, stage, identity, tag):
    data = dict(mode="rehearsal",identity=identity,reviewer="simulation",limitations="fixture only",
                destinations=rel.DESTINATIONS[stage],checks={})
    for key in rel.CHECKS[stage].split():
        log = directory/f"{stage}-{key}.log"
        log.write_text("synthetic observation")
        data["checks"][key]=dict(status="passed",sha256=r.digest(log))
    sha = identity["revision"]
    if stage=="remote":
        data.update(main=sha,runs=[])
        for num,event in enumerate(("push","workflow_dispatch"),1):
            jobs = r.jobs(event)
            run = dict(event=event,sha=sha,branch="main",conclusion="success",id=num,attempt=1,
                       url=rel.URL+"/actions/runs/"+str(num),
                       jobs={"checks":"success"},artifacts={})
            for job,names in jobs.items():
                info = r.job_identity(job,event,sha,num,1)
                path = directory/info["artifact"]/(job+".json")
                if job == "measurements":
                    info["measurements"] = dict(memory=[1,2,3],durable=[4,5,6],watchers=[1,10,100,126])
                r.save(path,dict(info,suites=[r.result(n, True, 30) for n in names]))
                run["artifacts"][job]=r.digest(path)
            data["runs"].append(run)
    if stage=="released":
        data.update(main_at_tag=sha,tag=tag,release=dict(url=rel.DESTINATIONS[stage][0],
                    stable=True,tag=rel.TAG,object=tag["object"]),
                    archives={"zip":r.digest(directory/"source.zip"),
                              "tar":r.digest(directory/"source.tar.gz")})
    return data


class Release(unittest.TestCase):
    def test_recovery(self):
        published = dict(url=rel.DESTINATIONS["released"][0],tag=rel.TAG,object=TAG["object"],stable=True)
        for tag, state, expected in ((None,False,"tag"),(TAG,False,"publish"),(TAG,published,"verify")):
            self.assertEqual(rel.transition(SHA,SHA,tag,state),expected)
        for main,tag,state in (("other",TAG,False),(SHA,None,published),(SHA,dict(TAG,type="commit"),False),
                               (SHA,dict(TAG,commit="other"),False),(SHA,TAG,dict(published,stable=False)),
                               (SHA,TAG,dict(published,object="c"*40)),(SHA,TAG,None)):
            with self.assertRaises(ValueError):
                rel.transition(SHA,main,tag,state)

    def test_hosted(self):
        identity = dict(repository=r.REPO,version="1.0.0",revision=SHA)
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            data = simulated(folder,"remote",identity,TAG)
            rel.observations("remote",folder,data,identity,True)
            with self.assertRaises(ValueError):
                rel.observations("remote",folder,data,identity)
            for change in (lambda d:d["identity"].update(repository="other"),
                           lambda d:d["identity"].update(version="0.1.0"),
                           lambda d:d["identity"].update(revision="wrong"),
                           lambda d:d["runs"][0].update(branch="topic"),
                           lambda d:d["runs"][0].update(attempt=2),
                           lambda d:d["runs"][0]["jobs"].pop("checks"),
                           lambda d:d["runs"][0]["artifacts"].pop("http"),
                           lambda d:d["runs"][1].update(conclusion="failure"),
                           lambda d:d["runs"][1].update(sha="wrong")):
                copy = deepcopy(data)
                change(copy)
                with self.assertRaises((ValueError,FileNotFoundError)):
                    rel.observations("remote",folder,copy,identity,True)
            run = data["runs"][0]
            job = folder/"pulse-checks-1-1/core.json"
            original = r.read(job)
            for key in ("compiler","store","binary_sha256","store_sha256","support_sha256",
                        "blood_revision","locks","renderer","renderer_version","renderer_hash"):
                damaged = deepcopy(original)
                damaged["inputs"][key] = "changed"
                r.save(job, damaged)
                run["artifacts"]["core"] = r.digest(job)
                with self.assertRaisesRegex(ValueError, "job identity mismatch"):
                    rel.observations("remote",folder,data,identity,True)
            r.save(job, original)
            run["artifacts"]["core"] = r.digest(job)
            log = folder/"remote-links.log"
            log.write_text("changed")
            with self.assertRaises(ValueError):
                rel.observations("remote",folder,data,identity,True)
            log.write_text("PULSE_PRIVATE_test")
            data["checks"]["links"]["sha256"]=r.digest(log)
            with self.assertRaises(ValueError):
                rel.observations("remote",folder,data,identity,True)

    def test_predecessor(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            summary = folder/"candidate.json"
            identity = dict(repository=r.REPO,version="1.0.0",revision=SHA)
            r.save(summary, dict(identity=identity))
            for stage in ("local","remote"):
                record = simulated(folder,stage,identity,TAG)
                record.update(mode="live",reviewer="unit test")
                for key in record["checks"]:
                    log = folder/f"{stage}-{key}.log"
                    log.write_text("test-only result")
                    record["checks"][key]["sha256"] = r.digest(log)
                r.save(folder/(stage+"-review.json"),record)
            with patch.object(rel,"RELEASE",folder), patch.object(r,"SUMMARY",summary), \
                 patch.object(r,"identity",return_value=identity), patch.object(rel.dist,"audit"), \
                 patch.object(r,"validate",return_value=r.read(summary)):
                rel.decide("local",SHA)
                rel.decide("remote",SHA)
                self.assertEqual(r.read(folder/"remote.json")["evidence"]["parent"],r.digest(folder/"local.json"))
                r.save(folder/"local.json", {})
                with self.assertRaisesRegex(ValueError,"stale local"):
                    rel.decide("remote",SHA)
                self.assertFalse((folder/"remote.json").exists())

    def test_interruption(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            with patch.object(r,"RELEASE",folder), patch.object(r,"SUMMARY",folder/"candidate.json"), \
                 patch.object(r,"identity",side_effect=KeyboardInterrupt):
                for stage in rel.STAGES:
                    r.save(folder/(stage+".json"),{})
                with self.assertRaises(KeyboardInterrupt):
                    r.run(SHA,True)
                self.assertFalse(list(folder.iterdir()))


if __name__=="__main__":
    unittest.main()
