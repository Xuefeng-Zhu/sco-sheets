"""Read-only approval check on the second PyProd batch (Golden Oven reduced to 12)."""
import os
import sqlite3
from bridge.server import sco, proposal, commit, Conflict, PREFIX, read_offers

offers = read_offers(os.environ["SHEETS_OFFERS_FILE"])
assert offers == [8, 12, 12, 10]
plan = sco(PREFIX+"20")
stale = proposal(plan, 135, [8,18,12,10])
assert stale["supplier"] == "SUP-0002"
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
