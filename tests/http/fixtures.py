"""One case inventory for the Blood decoder, loopback and browser checks."""
import json
from pathlib import Path

KINDS = {"snapshot", "ready", "ack", "navigate", "resync", "access-lost"}
REQUIRED = {kind + suffix: kind for kind in KINDS for suffix in ("-valid", "-invalid")}


REQUIRED.update({"snapshot-" + name: "snapshot" for name in
                 ("foreign", "build", "protocol", "max", "overflow", "padded", "root", "bytes")})


def inventory(cases):
    indexed = {}
    for case in cases:
        key = case["id"]
        if key in indexed or REQUIRED.get(key) != case["kind"]:
            raise ValueError(f"duplicate or unknown frame: {key}")
        if key == "snapshot-bytes":
            if (case["blood"],case["transport"],case["browser"]) != (None,"invalid-utf8","recover"):
                raise ValueError("invalid byte expectations")
            try:
                bytes.fromhex(case["hex"]).decode()
            except UnicodeDecodeError:
                indexed[key] = case
                continue
            raise ValueError("valid UTF-8 in rejection fixture")
        if (type(case["blood"]) is not bool or case["transport"] != "json" or
                case["browser"] not in {"apply", "recover", "ready", "ignore", "settle",
                                        "navigate", "clear", "retire"}):
            raise ValueError(f"missing expectation: {key}")
        indexed[key] = case
    if missing := REQUIRED.keys() - indexed.keys():
        raise ValueError(f"missing frames: {sorted(missing)}")
    return indexed


def load():
    cases = json.loads(Path(__file__).with_name("frames.json").read_text())
    for bad in (cases[1:], cases + [cases[0]]):
        try:
            inventory(bad)
        except ValueError:
            continue
        raise AssertionError("invalid inventory accepted")
    return inventory(cases)


def generate():
    print('namespace client\ntest "wire fixtures" {')
    for i, case in enumerate(load().values()):
        if case["blood"] is None:
            raw = ", ".join(map(str, bytes.fromhex(case["hex"])))
            print(f'    let bytes: Vec<u8> = [{raw}]')
            print('    assert (std.text.from_utf8_slice(bytes.view_of()) ?? "invalid") == "invalid"')
            continue
        literal = json.dumps(json.dumps(case["data"], ensure_ascii=False), ensure_ascii=False)
        expected = str(case["blood"]).lower()
        kind = case["kind"]
        print(f'    let f{i} = std.json.decode<pulse_http.Frame>({literal}) ?? {{ assert false; return }}')
        print(f'    assert f{i}.valid("{kind}") == {expected}')
        variant = ".Some(_)" if case["blood"] else ".None"
        print(f'    assert f{i}.encode("{kind}") is {variant}')
    print("}")


if __name__ == "__main__":
    generate()
