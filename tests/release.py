"""Validate observed release state. No GitHub writes and no publication credentials."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import distribution as dist
import readiness as r
from readiness import ROOT, RELEASE, digest, read, require, save

STAGES = ("local", "remote", "released")
TAG = "v1.0.0"
URL = "https://github.com/"+r.REPO
DESTINATIONS = {"local": [], "remote": [URL, URL+"/security/advisories/new"],
                "released": [URL+"/releases/tag/"+TAG]}
CHECKS = {
    "local": "history provenance contract budget support limitations",
    "remote": "authorization owner settings anonymous-clone reporting links sha main http board durable archive-guide performance",
    "released": "authorization tag release-page reporting links sha offline zip tar native live editing durable archive-guide"
}


def transition(sha, main, tag, published):
    require(main == sha, "main changed")
    if tag is None:
        require(published is False, "release without tag")
        return "tag"
    require(tag.get("type") == "tag" and tag.get("commit") == sha and tag.get("name") == TAG
            and re.fullmatch("[a-f0-9]{40}", tag.get("object","")), "conflicting tag")
    if published is False:
        return "publish"
    require(published == {"url": DESTINATIONS["released"][0], "tag": TAG,
                          "object": tag["object"], "stable": True}, "conflicting release")
    return "verify"


def hosted(directory, runs, sha):
    require(len(runs)==2 and {run["event"] for run in runs}=={"push","workflow_dispatch"}
            and len({run["id"] for run in runs})==2, "expected push and dispatch")
    for run in runs:
        event = run["event"]
        jobs = r.jobs(event)
        require(run["sha"]==sha and run["branch"]=="main" and run["conclusion"]=="success"
                and run["url"]==URL+"/actions/runs/"+str(run["id"])
                and run["jobs"]=={"checks":"success"}, "incomplete workflow")
        require(set(run["artifacts"]) == set(jobs), "missing artifacts")
        for job, names in jobs.items():
            info = r.job_identity(job,event,sha,run["id"],run["attempt"])
            path = directory/info["artifact"]/(job+".json")
            require(digest(path)==run["artifacts"][job], "changed job evidence")
            record = read(path)
            if job=="measurements":
                r.verify_measurements(record.pop("measurements"))
            rows = record.pop("suites")
            require(record==info, "job identity mismatch")
            r.verify_rows(rows,names)


def observations(stage, directory, data, identity, rehearsal=False):
    require(data["identity"]==identity and data["mode"]==("rehearsal" if rehearsal else "live"),
            "wrong candidate or evidence mode")
    require(data["destinations"]==DESTINATIONS[stage], "wrong destinations")
    require(set(data["checks"])==set(CHECKS[stage].split()), "missing review")
    require(data["reviewer"] != "simulation" or rehearsal, "synthetic reviewer")
    for key in ("reviewer","limitations"):
        require(isinstance(data[key],str) and data[key].strip() and "PULSE_PRIVATE_" not in data[key],
                "missing or unsafe "+key)
    for check, expected in data["checks"].items():
        path = directory/f"{stage}-{check}.log"
        raw = path.read_bytes()
        require(rehearsal or raw != b"synthetic observation", "synthetic log")
        require(raw.strip() and not dist.SECRET.search(raw) and b"PULSE_PRIVATE_" not in raw
                and expected==dict(status="passed",sha256=digest(path)), "invalid review "+check)
    sha = identity["revision"]
    if stage=="remote":
        require(data["main"]==sha, "wrong remote main")
        hosted(directory,data["runs"],sha)
    if stage=="released":
        require(transition(sha,data["main_at_tag"],data["tag"],data["release"])=="verify",
                "release incomplete")
        require(set(data["archives"])=={"zip","tar"}, "missing download")
        files = dist.blobs(sha)
        for fmt, name in (("zip","source.zip"),("tar","source.tar.gz")):
            path = directory/name
            require(data["archives"][fmt]==digest(path), "archive digest mismatch")
            dist.compare(path,files,fmt)


def decide(stage, sha):
    index = STAGES.index(stage)
    for item in STAGES[index:]:
        (RELEASE/(item+".json")).unlink(missing_ok=True)
    identity = r.validate(sha)["identity"]
    dist.audit(sha)
    evidence = {"summary":digest(r.SUMMARY), "support":digest(ROOT/"tests/support.json")}
    for current in STAGES[:index+1]:
        path = RELEASE/(current+"-review.json")
        data = read(path)
        observations(current, RELEASE, data, identity)
        record = dict(stage=current, identity=identity, evidence=evidence,
                      review=digest(path),reviewer=data["reviewer"],limitations=data["limitations"],
                      pending=list(STAGES[STAGES.index(current)+1:]))
        if current == "remote":
            record.update(runs=data["runs"])
        elif current == "released":
            record.update(tag=data["tag"], release=data["release"], archives=data["archives"],
                          runs=read(RELEASE/"remote.json")["runs"])
        out = RELEASE/(current+".json")
        if current==stage:
            require(r.identity(sha)==identity, "candidate changed during verification")
            save(out,record)
        else:
            require(read(out)==record, "stale "+current+" decision")
            evidence = dict(parent=digest(out))
    print("Verified", stage, sha, "pending", record["pending"])


def rehearse(sha):
    from test_release import simulated
    identity = r.identity(sha)
    with tempfile.TemporaryDirectory() as work:
        directory = Path(work)
        repo = directory/"clone"
        subprocess.run(["git","clone","-q","--no-local","--no-tags",str(ROOT),str(repo)],check=True)

        def git(*args):
            return subprocess.check_output(["git","-c","user.name=Rehearsal",
                 "-c","user.email=test@example.invalid","-c","tag.gpgSign=false",*args],
                 cwd=repo).decode().strip()

        # Compute a synthetic annotated object ID without writing the object or any ref.
        require(git("rev-parse","HEAD^{commit}")==sha, "wrong rehearsal commit")
        body = (f"object {sha}\ntype commit\ntag {TAG}\n"
                "tagger Rehearsal <test@example.invalid> 1 +0000\n\nDisposable rehearsal\n")
        oid = subprocess.check_output(["git","hash-object","-t","tag","--stdin"],
                                      cwd=repo, input=body, text=True).strip()
        tag = dict(type="tag", object=oid, name=TAG, commit=sha)
        for fmt in ("zip","tar.gz"):
            git("archive","--prefix=pulse/","--format="+fmt,"-o",str(directory/("source."+fmt)),sha)
        for stage in STAGES:
            data = simulated(directory,stage,identity,tag)
            observations(stage,directory,data,identity,rehearsal=True)
            try:
                observations(stage,directory,data,identity)
            except ValueError:
                continue
            raise ValueError("simulation accepted")
    print("Rehearsal passed")


if __name__=="__main__":
    stage, revision = sys.argv[1:]
    if stage=="rehearse":
        rehearse(revision)
    else:
        decide(stage,revision)
