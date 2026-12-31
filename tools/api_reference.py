"""Generate both public inventories from Blood's resolved map and type bodies."""
import json
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/reference"
# Include a working consumer and a guide for every source family.
FAMILIES = [
    ("Pages", "lib mounts actions", "lifecycle", "examples/seat", "Check the scope before applying a transition. A page may be absent, expired or owned by another process."),
    ("Views", "rendering regions", "rendering", "examples/seat-view", "Borrow the builder only inside the callback. Consume a finished value once. Discard failed renders."),
    ("Forms", "bindings forms", "forms", "examples/tasks-view", "Decode with the application's message type. Keep rejected drafts on their originating form."),
    ("Watches", "topics", "topics", "examples/topics", "Publish typed interests after a change. Treat overflow as a reason to resynchronize."),
    ("Services", "service reader", "reconciliation", "examples/service", "Settle results against the current owner. Read from durable state after a feed gap."),
    ("Observation and attribution", "observations attribution", "inspector", "tests/inspect/membership", "Opt in on a fresh registry. Use temporary references only and treat a gap as incomplete evidence."),
    ("HTTP", "lib document policy request", "http", "examples/live/server", "Authenticate before mounting. Validate origin and media type before decoding form input."),
    ("Streams", "pages protocol stream", "live", "examples/board/server", "Fence each attachment. Replace only complete roots and remount on incompatible builds."),
    ("Operations", "deferred limits metrics operation", "limits", "examples/durable/server", "Reserve capacity before dispatch and release it on completion. Never retry an uncertain command automatically."),
    ("HTTP observations", "observations", "inspector", "examples/board/server", "Associate an action only after admission. Keep response and transport decisions independent.")
]


def members(body):
    start = depth = 0
    for i,c in enumerate(body+"\n"):
        if c in "{([<":
            depth += 1
        if c in "})]>" and body[i-1:i] != "-":
            depth -= 1
        if c in ",\n" and depth==0:
            field = " ".join(body[start:i].split())
            start = i+1
            if field and not field.startswith(("priv ","//")):
                if not re.match(r"^\w+",field):
                    raise ValueError("Unreadable member")
                yield field
    if depth:
        raise ValueError("Unbalanced declaration")


def inventory(package):
    def blood(*args):
        return json.loads(subprocess.check_output(["blood",*args,"--frozen","--json"]))
    rows = blood("map","--sig",package)["sigs"]
    # map can label package-local helpers as pub. Only explicit exports and
    # derived impls for exported receivers are callable by this consumer.
    exports = {r["name"] for r in rows if r["sig"].startswith("pub ")}
    rows = [r for r in rows if r["name"] in exports or
            (r["kind"]=="impl" and r["sig"].split()[-1] in exports)]
    types = [r["name"] for r in rows if r["kind"] in ("struct","enum")]
    result = blood("show",*types)
    bodies = {r["name"]:r["text"] for r in result["items"]}
    assert result["ok"] and set(types)==bodies.keys() and len(types)==len(bodies)>0
    table = {}
    for row in rows:
        key,kind,sig = (row[k] for k in ("name","kind","sig"))
        assert row["visibility"]=="pub" and key.startswith(package+".") and key not in table
        assert kind in ("struct","enum","impl","fn","const") and sig and "..." not in sig, key
        stem = Path(row["file"]).stem
        families = FAMILIES[:6] if package=="pulse" else FAMILIES[6:]
        family, = [name for name,files,*_ in families if stem in files.split()]
        table[key] = [family,kind,sig]
        if key in bodies:
            assert sig in bodies[key], (sig,bodies[key][:120])
            body = bodies[key].split(sig,1)[1].strip()
            assert body.startswith("{") and body.endswith("}"), key
            tag = "field" if kind=="struct" else "variant"
            for field in members(body[1:-1]):
                member = key+"."+tag+"."+re.match(r"\w+",field)[0]
                assert member not in table
                table[member] = [family,tag,field]
    for path in Path("." if package=="pulse" else "pulse_http").glob("*.blood"):
        if not path.is_file():
            continue
        for symbol in re.findall(r"^pub (?:struct|fn|enum|const) ([\w.]+)",path.read_text(),re.M):
            assert package+"."+symbol in table, symbol
    assert {row[0] for row in table.values()}=={row[0] for row in families}
    return table


def page(package, table):
    grants = ("No host grants." if package=="pulse" else
              "Grant Clock, Fs, Net, Process, Random and Scheduler on both HTTP edges.")
    lines = ["# "+package+" API","",grants+" See [installation](../installation.md).",
             "","[Reference index](README.md)",""]
    for title,_,guide,client,note in FAMILIES:
        entries = sorted(k for k,v in table.items() if v[0]==title)
        if not entries:
            continue
        lines += ["## "+title,"",note,"",f"[Guide](../{guide}.md) · [Client](../../{client}.blood.example)",""]
        for key in entries:
            _,kind,sig = table[key]
            lines += [f"- `{key}` ({kind}) — `{sig}`"]
        lines.append("")
    return "\n".join(lines)


def compare(expected, actual):
    if expected != actual:
        raise ValueError("Public inventory drift")


def controls(table):
    missing = next(iter(table.values()))[0]
    try:
        compare(table,{key:v for key,v in table.items() if v[0]!=missing})
    except ValueError:
        pass
    else:
        raise AssertionError("Missing API family accepted")
    for kind in ("field","fn"):
        key = next(k for k,v in table.items() if v[1]==kind and (kind=="field" or "move " in v[2]))
        other = dict(table)
        if kind=="field":
            other[key + "_substitute"] = other.pop(key)
        else:
            other[key] = [*other[key][:2], other[key][2].replace("move ", "", 1)]
        assert len(other) == len(table)
        try:
            compare(table,other)
        except ValueError:
            continue
        raise AssertionError("Undetected inventory change")
    try:
        list(members("Incomplete {"))
    except ValueError:
        return
    raise AssertionError("Unreadable declaration accepted")


if __name__=="__main__":
    package,mode = sys.argv[1:]
    assert package in ("pulse","pulse_http") and mode in ("check","write")
    table = inventory(package)
    controls(table)
    for path,data in [(OUT/(package+".json"),json.dumps(table,sort_keys=True,indent=2)+"\n"),
                      (OUT/(package+".md"),page(package,table))]:
        if mode=="write":
            path.write_text(data)
        else:
            compare(path.read_text(),data)
    print(package,len(table),"public entries",mode)
