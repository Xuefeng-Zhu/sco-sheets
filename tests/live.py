"""Exercise the HTTP bridge on a disposable SCO installation only."""
import json
import os
import secrets
import subprocess
import sys
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from bridge.server import PREFIX, proposal, sco

compose = sys.argv[1:] == ["--disposable", "--compose"]
if not compose and sys.argv[1:] != ["--disposable"]:
    raise SystemExit("Pass --disposable to create one test Operations issue")
if compose:
    if len(os.environ.get("SHEETS_TOKEN", "")) < 32:
        raise SystemExit("Use the same SHEETS_TOKEN as the running Compose service")
else:
    os.environ["SHEETS_TOKEN"] = secrets.token_hex(32)
plan = sco(PREFIX + "20")
body = proposal(plan, 135, [8,18,12,10])
assert body["ready"] == 129 and body["supplier"] == "SUP-0002" and body["extra"] == 13
other = proposal(sco(PREFIX+"25"), 135, body["capacity"])
assert other["supplier"] == "SUP-0003" and other["extra"] == 8
assert sco(PREFIX + "33")["ready"] == 135
assert sco(PREFIX + "50")["ready"] == 140
assert sco("list_issues")["local"]
def post(data, token=os.environ["SHEETS_TOKEN"]):
    req = Request("http://127.0.0.1:8787/approve", json.dumps(data).encode(),
                  {"Authorization":"Bearer " + token,"Content-Type":"application/json"})
    try:
        with urlopen(req,timeout=50) as response:
            return json.load(response)
    except HTTPError as exc:
        return exc.code

proc = None if compose else subprocess.Popen([sys.executable,"bridge/server.py"])
try:
    for _ in range(30):
        time.sleep(.1)
        assert proc is None or proc.poll() is None
        try:
            assert post(body, "wrong") == 401
            break
        except URLError:
            continue
    else:
        raise RuntimeError("No bridge")
    assert post({**body, "ready":130}) == 409
    assert post({**body, "supplier":"SUP-0003"}) == 409
    assert post({**body, "capacity":[8,12,12,10]}) == 409
    # A higher offer still covers 13 and keeps the same supplier. Only the
    # delivered-file check distinguishes this from a valid request.
    assert post({**body, "capacity":[8,19,12,10]}) == 409
    print("Unconfirmed 19-pack offer rejected (409), even with the same supplier")
    assert post({**body, "target":129}) == 409
    first = post(body)
    if compose:
        subprocess.run(["docker", "compose", "up", "-d", "--force-recreate", "--wait", "bridge"], check=True)
    second = post(body)
    print("First / replay", first, second, flush=True)
    assert first["id"] == second["id"] and second["reused"]
    rows = [i for i in sco("list_issues")["issues"] if i["id"] == first["id"]]
    assert len(rows)==1 and rows[0]["category"]=="Operations"
    assert "Golden Oven Bakery (SUP-0002) for 13 extra" in rows[0]["description"]
    print(rows[0]["description"])
finally:
    if proc is not None:
        proc.terminate()
        proc.wait()
