"""Verify the effective process environment before dispatching Blood."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

from dependencies import ROOT, SUPPORT, verify_inputs

VERSION = "0.0.25"
VINTAGE = "e480e909ff3ee1f9b5d59b2ac315f2281f30f8afe0da5bac00010e0267188aee"
BANNER = f"blood {VERSION} (store vintage #{VINTAGE[:8]})"
PAIR = {"blood": "50913458f1b8177e8a094bb49efec55f5c7d13c6fedd06feef828207a2eba1c6",
        "std-store/sysroot.k2": "ec7992c5dc738493bd6a5e23d82da63645cf621a8634bfd6c4d57615edd0e84c"}
DISPATCH = {"BLOOD_TOOLCHAIN": "local", "BLOOD_TOOLCHAIN_AUTO": "0", "BLOOD_NO_VERDICT_CACHE": "1"}
OVERRIDES = ("BLOOD_TOOLCHAIN_ACTIVE", "BLOOD_DB", "BLOOD_STD_STORE", "BLOOD_PKG_OFFICIAL_REPO",
             "BLOOD_TOOLCHAIN_REPO", "BLOOD_RELEASE_REPO", "BLOOD_PKG_ALLOW_LOCAL")


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def directory(key):
    path = Path(os.environ.get(key, ""))
    require(path.is_absolute() and path.is_dir() and path.resolve() == path,
            f"Set {key} to an absolute, physical directory")
    require(path != ROOT and ROOT not in path.parents, f"{key} must be outside this checkout")
    return path


def verify_selection(system, arch, clang, effective, expected, hashes, env):
    require((system, arch) == ("Darwin", "arm64"), "Expected macOS arm64")
    match = re.search(r"clang version (\d+)\.", clang)
    require(match and int(match[1]) >= 16, "Expected Clang 16 or newer")
    require(effective == expected, "Expected the selected Blood executable first on PATH")
    for member, digest in PAIR.items():
        require(hashes.get(member) == digest, f"Missing, redirected or corrupt {member} for Blood {VERSION}")
    require(all(env.get(k) == v for k, v in DISPATCH.items()) and not any(k in env for k in OVERRIDES),
            "Conflicting Blood selection")


def verify_version(banner, identity):
    require(banner == BANNER and identity.get("ok") is True and identity.get("version") == VERSION
            and identity.get("store_vintage") == VINTAGE, "Wrong compiler or store vintage")


def verify_runtime():
    tool = directory("PULSE_TOOLCHAIN")
    cache = directory("PULSE_CACHE")
    require(cache.stat().st_uid == os.getuid() and cache.stat().st_mode & 0o077 == 0,
            "PULSE_CACHE must be a private directory owned by this user")
    require(tool != cache and cache not in tool.parents and tool not in cache.parents,
            "Keep caches separate from the distribution")
    builds = Path(os.environ.get("BLOOD_CACHE_DIR", ""))
    require(builds.parent == cache and (builds.name == "workspaces" or
            re.fullmatch(r"session\.[a-zA-Z0-9]{8}", builds.name)), "Unexpected build cache")
    package = Path(os.environ.get("BLOOD_PKG_CACHE", ""))
    require(package.parent == cache / VERSION and package.name in SUPPORT["locks"].values(),
            "Unexpected package cache")
    for path in (builds, package, cache / "browsers"):
        require(path.resolve() == path, "Redirected cache directory")
    verify_inputs()
    for field, value in dict(compiler=VERSION, store=VINTAGE[:8], store_vintage=VINTAGE,
                             binary_sha256=PAIR["blood"], store_sha256=PAIR["std-store/sysroot.k2"]).items():
        require(SUPPORT[field] == value, f"Wrong support identity for {field}")
    hashes = {}
    for member in PAIR:
        path = tool / member
        if path.is_file() and path.resolve() == path:
            hashes[member] = sha256(path.read_bytes()).hexdigest()
    clang = subprocess.check_output(["clang", "--version"], text=True).splitlines()[0]
    binary = tool / "blood"
    verify_selection(platform.system(), platform.machine(), clang, shutil.which("blood"),
                     str(binary), hashes, os.environ)
    # Never invoke a PATH default, a redirected binary or a mismatched pair.
    banner = subprocess.check_output([binary, "-V"], text=True).strip()
    identity = json.loads(subprocess.check_output([binary, "--version", "--json"]))
    verify_version(banner, identity)
    return dict(compiler=banner, store=VINTAGE, binary_sha256=hashes["blood"],
                store_sha256=hashes["std-store/sysroot.k2"], clang=clang)


def evidence():
    # Keep paths, host details and subprocess output out of retained reports.
    verify_inputs()
    return dict(compiler=BANNER, store=VINTAGE, binary_sha256=PAIR["blood"],
                store_sha256=PAIR["std-store/sysroot.k2"], blood_revision=SUPPORT["blood_revision"],
                locks=SUPPORT["locks"], renderer=SUPPORT["renderer"],
                renderer_version=SUPPORT["renderer_version"], renderer_hash=SUPPORT["renderer_hash"],
                support_sha256=sha256((ROOT / "tests/support.json").read_bytes()).hexdigest())


def controls():
    def refuse(fn, *args):
        try:
            fn(*args)
        except SystemExit:
            return
        raise AssertionError("Invalid toolchain accepted")

    valid = dict(ok=True, version=VERSION, store_vintage=VINTAGE)
    verify_version(BANNER, valid)
    for version in ("0.0.20", "0.0.24", "0.0.26", "0.0.250", "0.0.25-dev"):
        refuse(verify_version, BANNER.replace(VERSION, version), valid)
        refuse(verify_version, BANNER, dict(valid, version=version))
    refuse(verify_version, BANNER, dict(valid, store_vintage=VINTAGE[:8]))
    args = dict(system="Darwin", arch="arm64", clang="Apple clang version 16.0.0",
                effective="/selected/blood", expected="/selected/blood", hashes=PAIR, env=DISPATCH)
    verify_selection(**args)
    for patch in (dict(arch="x86_64"), dict(system="Linux"), dict(clang="clang version 15.0"),
                  dict(effective="/redirect/blood"), dict(hashes={"blood": PAIR["blood"]}),
                  dict(hashes={**PAIR, "std-store/sysroot.k2": "corrupt"}),
                  dict(hashes=dict(PAIR, blood="wrong"))):
        refuse(lambda: verify_selection(**{**args, **patch}))
    for key in (*DISPATCH, *OVERRIDES):
        refuse(lambda: verify_selection(**{**args, "env": {**DISPATCH, key: "conflict"}}))
    print("Toolchain identity controls passed")


if __name__ == "__main__":
    details = verify_runtime()
    if sys.argv[1:] == ["controls"]:
        controls()
    elif sys.argv[1:] == ["show"]:
        print(details["compiler"])
        print(details["clang"])
    elif sys.argv[1:]:
        raise SystemExit(2)
