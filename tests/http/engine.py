"""Common engine selection for the public application journeys."""
from contextlib import contextmanager
import os

VERSIONS = {"chromium": "145.0.7632.6", "firefox": "162.0.1"}


def selected():
    name = os.environ.get("PULSE_BROWSER", "chromium")
    if name not in VERSIONS:
        raise SystemExit("PULSE_BROWSER must be chromium or firefox")
    return name


@contextmanager
def launch(pw):
    name = selected()
    with getattr(pw, name).launch(timeout=60000) as browser:
        if browser.version != VERSIONS[name]:
            raise SystemExit(f"Unexpected {name} version {browser.version}")
        print("Browser", name, browser.version, flush=True)
        yield browser


def require_journeys(group, observed):
    names = {
        "seat": "compete tabs interrupted lost_reply wire correlation fallback",
        "board": "native live navigation_control accessibility navigation collaboration signals controls limits conflicts privacy race reconnect",
        "extension": "archive",
    }[group].split()
    if sorted(names) != sorted(observed):
        raise SystemExit(f"{selected()} {group}: missing or repeated journey")
    print(selected(), group, "passed", *observed, flush=True)
