"""Cross-check the independent Tableau scenarios against Embedded Python on IRIS."""
from bi.export import scenarios
from bridge.server import PREFIX, sco


def main():
    base = sco(PREFIX+"0")
    costs = [o["packs"] for o in base["blocked_orders"]]
    suppliers = {c["supplier"]: c["name"] for c in base["calls"]}
    count = 0
    for label, packs, _, gap, action, _ in scenarios():
        limit = int(label.split()[3])
        result = sco("rank", dict(packs=packs, target=135, costs=costs, capacity=[8,limit,12,10]))
        expected = suppliers.get(result["supplier"], "Split needed" if gap else "Target covered")
        assert result["extra"] == gap and action == expected, (packs,limit,result,action)
        count += 1
    assert count == 102
    print("102/102 IRIS recommendations and gaps match the Tableau scenarios")


if __name__ == "__main__":
    main()
