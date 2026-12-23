"""A command goes through Home Assistant to a fake light of ha-testbed."""
import json
import os
import time
import urllib.request

import pytest

HA = os.environ.get("TESTBED_HA")
CONTROL = os.environ.get("TESTBED_CONTROL")
pytestmark = pytest.mark.skipif(not HA, reason="needs the ha-testbed container")


def http(url, body=None, token=""):
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {token}"}
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=10) as reply:
        return json.load(reply)


def test_a_light_receives_the_command():
    http(CONTROL + "/reset", {})
    token = http(CONTROL + "/token")["token"]
    http(HA + "/api/services/light/turn_on", {"entity_id": "light.bed_light"}, token)
    end = time.monotonic() + 5
    while not (commands := http(CONTROL + "/devices")["commands"]) and time.monotonic() < end:
        time.sleep(0.05)
    assert [(c["device"], json.loads(c["payload"])["state"]) for c in commands] == [("bed_light", "ON")]
