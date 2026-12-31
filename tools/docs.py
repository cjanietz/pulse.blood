"""Check public instructions offline. Never execute commands extracted from prose."""
import hashlib
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tests/qualification"))
from runner import CATALOG, ROUTINE
sys.path.insert(0,str(ROOT/"tests/http"))
from engine import VERSIONS
from dependencies import verify_inputs
from runtime import BANNER, PAIR, VERSION, VINTAGE

REPO = "https://github.com/cjanietz/pulse.blood"
DESTINATIONS = {"remote": [REPO, REPO+"/security/advisories/new"],
                "released": [REPO+"/releases/tag/v1.0.0"]}
DEFER = set(DESTINATIONS["remote"] + DESTINATIONS["released"])
BLOCK = re.compile(r"^```([^\n]*)\n(.*?)^```$",re.M|re.S)
LINK = re.compile(r"\]\(([^ )]+)\)")


def require(condition,where):
    if not condition:
        raise ValueError(str(where))


def books():
    return {str(p.relative_to(ROOT)):p.read_text() for p in
            [*ROOT.glob("*.md"),*(ROOT/"docs").rglob("*.md")] if p.name!="MILESTONES.md"}


def links(documents):
    for name,text in documents.items():
        for link in LINK.findall(text):
            if link.startswith(("https://","http://","mailto:")):
                continue
            path,_,anchor = link.partition("#")
            target = ((ROOT/name).parent/path if path else ROOT/name).resolve()
            require(target.is_relative_to(ROOT) and target.exists(),name+" "+link)
            if anchor:
                content = documents[str(target.relative_to(ROOT))]
                headings = re.findall("^#+ (.+)$",content,re.M)
                require(anchor in [re.sub(r"[^\w -]","",h.lower()).replace(" ","-") for h in headings],name+" "+link)


def blocks(documents,manifest):
    actual = set()
    for name,text in documents.items():
        require(text.count("```")==2*len(BLOCK.findall(text)),name)
        for i,(tag,body) in enumerate(BLOCK.findall(text)):
            key = name+"#"+str(i)
            if tag=="text":
                continue
            actual.add(key)
            item = manifest["blocks"].get(key,{})
            require(item.get("language")==tag and item.get("sha256")==hashlib.sha256(body.encode()).hexdigest(),key)
            require(item["checks"] and set(item["checks"])<=set(CATALOG)|{"preparation","operator"},key)
            if tag=="blood":
                require(body in (ROOT/item["source"]).read_text(),key)
    require(actual==manifest["blocks"].keys(),"missing example")
    ids = set()
    for lesson in manifest["lessons"]:
        key = lesson["id"]
        require(key not in ids and lesson["outcome"] and lesson["cleanup"],key)
        ids.add(key)
        require(lesson["inputs"] and all((ROOT/p).is_file() for p in lesson["inputs"]),key)
        require(lesson["checks"] and set(lesson["checks"])<=set(ROUTINE),key)
    require(ids==set("install fragment action validation live board edit durable external archive migration inspector".split()),"lesson coverage")
    require(manifest["commands"]=={key:[command for command,_ in steps] for key,steps in CATALOG.items()},"command drift")


def assets(documents,hashes):
    for asset in ("pulse.css","pulse.js"):
        route = "/pulse-v1."+asset.split(".")[1]
        require(route in documents["docs/compatibility.md"] and route in (ROOT/"http/document.blood").read_text(),
                "docs/compatibility.md "+route)
        require(hashes[asset]==hashlib.sha256((ROOT/"assets"/asset).read_bytes()).hexdigest(),"docs/compatibility.md "+asset)


def support(documents,data):
    name = "docs/compatibility.md"
    text = documents[name]
    require(data["evidence"]==dict(packages=["core","install","reference"],
        protocol=["conformance","http","migration"],browsers=["chromium","firefox","cleanup"],
        schema=["storage","cluster","production"]),name)
    require(data["browsers"]==VERSIONS and data["manual"]==dict(ime="unverified",speech="unverified"),name)
    for field in [data["platform"],data["compiler"],data["store"],data["version"],
                  *VERSIONS.values(),*data["automation"].values(),
                  "Native IME and screen-reader speech remain unverified and are outside the 1.0.0 release criteria.",
                  "build 1, protocol 1","local schema 2"]:
        require(field in text,name)
    require(data["protocol"]==data["build"]==1 and data["schema"]==2,name)
    require(data["store"] in (ROOT/"docs/development.md").read_text(),name)
    require(data["compiler"]==VERSION and data["store"]==VINTAGE[:8] and data["store_vintage"]==VINTAGE,name)
    require(data["binary_sha256"]==PAIR["blood"] and data["store_sha256"]==PAIR["std-store/sysroot.k2"],name)
    require(BANNER in documents["docs/development.md"] and "sh tests/toolchain.sh" in documents["docs/development.md"],name)
    require(data["renderer_version"]=="2.0.0" and "html_dsl "+data["renderer_version"] in text,name)
    require(data["renderer"] in documents["docs/installation.md"],name)
    require(data["blood_revision"]=="427981f4d5a53da52eaa1f70b75170bd23c2de46",name)
    verify_inputs()
    require(data["reference_adapter"]=={"name":"pulse_sqlite","version":"0.1.0","scope":"single-host"},name)
    require(data["version"]=="1.0.0" and data["platform"]=="macOS arm64",name)
    for pkg in ("pulse","pulse_http"):
        inventory = ROOT/"docs/reference"/(pkg+".json")
        require(data["inventory"][pkg]==hashlib.sha256(inventory.read_bytes()).hexdigest(),pkg)
    for pkg,folder in zip(data["packages"],(".","http","sqlite"),strict=True):
        manifest = (ROOT/folder/"package.blood").read_text()
        version = data["reference_adapter"]["version"] if folder=="sqlite" else data["version"]
        require(f'name: "{pkg}"' in manifest and f'version: "{version}"' in manifest,name)
    for folder in (".","tests/http","tests/storage"):
        lock = (ROOT/folder/"package.lock").read_text()
        require(lock.count(data["renderer"])==1 and lock.count('name: "html_dsl"')==1,name)
        require(lock.count(data["renderer_hash"])==1,name)
        path = (ROOT/folder/"package.lock").relative_to(ROOT).as_posix()
        require(data["locks"].get(path)==hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),name)
    assets(documents,json.loads((ROOT/data["assets"]).read_text()))


def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("Invalid guide passed")


def controls(docs,manifest,data):
    reject(lambda:blocks(docs,dict(manifest,lessons=manifest["lessons"]*2)))
    reject(lambda:blocks(docs,dict(manifest,commands={})))
    for old,new in (("pulse.fragment","pulse.missing"),("sh tests/browser.sh test","sh tests/missing")):
        path = "docs/tutorial.md" if "pulse." in old else "docs/browser.md"
        reject(lambda:blocks({**docs,path:docs[path].replace(old,new)},manifest))
    for link in ("missing.md","README.md#absent"):
        reject(lambda:links({"README.md":"[bad]("+link+")"}))
    key = "docs/compatibility.md"
    reject(lambda:support({**docs,key:docs[key].replace("/pulse-v1.js","/wrong.js")},data))
    reject(lambda:support({**docs,key:docs[key].replace(VERSIONS["firefox"],"999")},data))
    reject(lambda:support(docs,dict(data,evidence={})))
    reject(lambda:support(docs,dict(data,manual=dict(ime="pass",speech="unverified"))))
    reject(lambda:support(docs,dict(data,platform="Linux")))
    for key in ("store_vintage","compiler","blood_revision","renderer_version","renderer_hash","binary_sha256","store_sha256"):
        reject(lambda:support(docs,{**data,key:"stale"}))
    reject(lambda:support(docs,dict(data,locks={})))
    reject(lambda:support(docs,dict(data,inventory=dict(data["inventory"],pulse="changed"))))
    reject(lambda:assets(docs,{"pulse.js":"changed","pulse.css":"changed"}))
    require("https://example.invalid/broken" not in DEFER,"external deferral")


if __name__=="__main__":
    docs = books()
    if sys.argv[1:]==["online"]:
        urls = {link for text in docs.values() for link in LINK.findall(text) if link.startswith("https://")}
        for url in sorted(urls-DEFER):
            with urllib.request.urlopen(url,timeout=10) as response:
                require(response.status==200,url)
        print("External links checked",len(urls-DEFER),"deferred",len(urls&DEFER))
    elif sys.argv[1:]==["check"]:
        manifest = json.loads((ROOT/"tools/lessons.json").read_text())
        data = json.loads((ROOT/"tests/support.json").read_text())
        links(docs)
        blocks(docs,manifest)
        support(docs,data)
        controls(docs,manifest,data)
        print("Guide inventory and controls passed")
    else:
        raise SystemExit(2)
