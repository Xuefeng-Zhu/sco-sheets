"""Read-only check of the whole order queue versus SCO."""
from bridge.server import PREFIX, sco

base = sco(PREFIX+"0")
queue = base["blocked_orders"]
assert len(queue) == 23 and base["ready"] == 117
for n in range(51):
    plan = sco(PREFIX+str(n))
    total = 0
    selected = set()
    for row in queue:
        total += row["packs"]
        if total <= n:
            selected.add(row["id"])
    assert selected == {row["id"] for row in plan["unlocked"]}, n
    assert plan["ready"] == 117+len(selected), n
print("51/51 totals and order sets match SCO")
