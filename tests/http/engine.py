"""Common engine selection for the public application journeys."""
from contextlib import contextmanager
import json
import os
import re

VERSIONS = {"chromium": "145.0.7632.6", "firefox": "162.0.1"}


def selected():
    name = os.environ.get("PULSE_BROWSER", "chromium")
    if name not in VERSIONS:
        raise SystemExit("PULSE_BROWSER must be chromium or firefox")
    return name


@contextmanager
def launch(pw):
    name = selected()
    # A second macOS sandbox prevents Firefox from starting its content
    # sandbox. The offline harness starts its pinned driver on loopback.
    endpoint = os.environ.get("PULSE_FIREFOX_WS")
    if name == "firefox" and endpoint:
        proxy = os.environ.get("PULSE_FIREFOX_PROXY", "")
        if (os.environ.get("PULSE_OFFLINE") != "1" or
                not re.fullmatch(r"ws://127[.]0[.]0[.]1:\d{1,5}/[0-9a-f]{48}", endpoint) or
                not re.fullmatch(r"http://127[.]0[.]0[.]1:\d{1,5}", proxy)):
            raise SystemExit("Expected private loopback Firefox controls")
        options = dict(headless=True, proxy=dict(server=proxy, bypass="localhost,127.0.0.1,[::1]"))
        instance = pw.firefox.connect(endpoint, timeout=60000, headers={
            "x-playwright-launch-options": json.dumps(options)})
    else:
        instance = getattr(pw, name).launch(timeout=60000)
    with instance as browser:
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
