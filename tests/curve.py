"""Read-only check of the whole order queue versus SCO."""
from bridge.server import PREFIX, sco
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import re

with ZipFile(Path(__file__).resolve().parents[1] / "template/SCO-Sheets.xlsx") as book:
    sheet = ET.fromstring(book.read("xl/worksheets/sheet2.xml"))
codes = {}
for row in range(6, 29):
    formula = sheet.findtext(f".//{{*}}c[@r='H{row}']/{{*}}f")
    order = re.search(r'"([0-9a-f-]{36})"', formula)[1]
    codes[order] = re.search(r'MID\("([-GD]{51})"', formula)[1]


base = sco(PREFIX+"0")
queue = base["blocked_orders"]
assert len(queue) == 23 and base["ready"] == 117
assert set(codes) == {row["id"] for row in queue}
for n in range(51):
    plan = sco(PREFIX+str(n))
    comparison = next(c for c in plan["comparison"] if c["strategy"] == "most_orders")
    for flag, field in (("D", "displaced"), ("G", "gained")):
        assert {oid for oid, flags in codes.items() if flags[n] == flag} == set(comparison[field]), (n,field)
    total = 0
    selected = set()
    for row in queue:
        total += row["packs"]
        if total <= n:
            selected.add(row["id"])
    assert selected == {row["id"] for row in plan["unlocked"]}, n
    assert plan["ready"] == 117+len(selected), n
print("51/51 totals, order sets and priority comparisons match SCO")
