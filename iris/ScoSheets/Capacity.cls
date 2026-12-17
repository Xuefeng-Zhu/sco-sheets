/// Evaluate a single-supplier call against the Dec 11 SCO snapshot.
Class ScoSheets.Capacity Extends %RegisteredObject
{
ClassMethod Rank(request As %String) As %String [ Language = python ]
{
    import json
    import iris

    data = json.loads(request)
    ids = ("SUP-0003", "SUP-0002", "SUP-0004", "SUP-0005")
    caps, costs = data["capacity"], data["costs"]
    target, packs = data["target"], data["packs"]
    if (type(target) is not int or not 117 <= target <= 140
            or type(packs) is not int or not 0 <= packs <= 50
            or type(caps) is not list or len(caps) != len(ids)
            or any(type(c) is not int or not 0 <= c <= 50 for c in caps)
            or type(costs) is not list or len(costs) != 23
            or any(type(c) is not int or c < 1 for c in costs) or sum(costs) != 50):
        return json.dumps({"error": "Invalid planning inputs"})
    needed = sum(sorted(costs)[:target - 117])
    extra = max(0, needed - packs)
    # Match only received shipments with a PO from the same supplier.
    # EXISTS prevents counting multi-line shipments more than once.
    rows = iris.sql.exec("""
        SELECT s.supplierId, COUNT(*),
               SUM(CASE WHEN s.deliveredDateTime <= s.committedTimeOfArrival THEN 1 ELSE 0 END)
        FROM SC_Data.SupplyShipment s
        WHERE s.deliveredDateTime IS NOT NULL AND s.deliveredDateTime <> ''
          AND s.deliveredDateTime < '2026-12-12' AND s.committedTimeOfArrival IS NOT NULL
          AND s.committedTimeOfArrival <> ''
          AND EXISTS (SELECT 1 FROM SC_Data.SupplyShipmentLine l
                      JOIN SC_Data.PurchaseOrder p ON p.uid=l.purchaseOrderId
                      WHERE l.supplyShipmentId=s.uid AND p.supplierId=s.supplierId)
        GROUP BY s.supplierId
    """)
    rates = {uid: round(100 * int(ok) / int(n), 1) for uid, n, ok in rows}
    if not all(uid in rates for uid in ids):
        return json.dumps({"error": "Missing delivery history"})
    eligible = [uid for uid, cap in zip(ids, caps) if 0 < extra <= cap and rates[uid] > 0]
    winner = max(eligible, key=rates.get, default="")
    return json.dumps({"supplier": winner, "extra": extra, "rates": [rates[k] for k in ids]})
}
}
