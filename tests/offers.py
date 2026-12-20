"""Read-only approval check on the second PyProd batch (Golden Oven reduced to 12)."""
import os
import sqlite3
import json
import sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from bridge.server import sco, proposal, commit, Conflict, PREFIX, read_offers, offers_file

offers = read_offers(offers_file())
assert offers == [8, 12, 12, 10]
plan = sco(PREFIX+"20")
stale = proposal(plan, 135, [8,18,12,10])
assert stale["supplier"] == "SUP-0002"
if sys.argv[1:] == ["--compose"]:
    # A stale batch must fail even when the original request was recorded.
    request = Request("http://127.0.0.1:8787/approve", json.dumps(stale).encode(),
                      {"Authorization": "Bearer " + os.environ["SHEETS_TOKEN"],
                       "Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=15):
            raise AssertionError("Running bridge accepted the old offer")
    except HTTPError as exc:
        assert exc.code == 409 and "offers changed" in json.load(exc)["error"]
    print("Running Compose bridge refused the previous batch (409)")
with sqlite3.connect(":memory:") as db:
    def no_write(route, body=None):
        raise AssertionError("Stale offer should stop before any request")
    try:
        commit(stale, db, no_write)
        raise AssertionError("Accepted a stale offer")
    except Conflict as exc:
        assert "offers changed" in str(exc)
try:
    proposal(plan, 135, offers)
    raise AssertionError("Expected a split")
except Conflict as exc:
    assert "No single-supplier" in str(exc)
choice = proposal(sco(PREFIX+"25"), 135, offers)
assert (choice["supplier"], choice["extra"]) == ("SUP-0003", 8)
print("Stale call refused. At 20 packs split required. At 25 call SUP-0003 for 8.")
