# Monday capacity

[Interact with the Tableau report](https://public.tableau.com/app/profile/frank.zhu7691/viz/SCOSheets-Whocancoverthegapto135orders/Mondaycapacity)

Which supplier should Sam call to reach 135 orders? Each bar shows orders still waiting out of 140. Hover to see the remaining gap in packs, the ready count and the next call. Use **Capacity scenario** to compare Golden Oven at 12 and 18 packs. Select a supplier in the color legend to highlight the quantities where that call makes sense.

At **20 packs** the warehouse is 13 packs short of 135 orders. Golden Oven can cover the gap if it can supply 18. At 12, no supplier can fill it alone. At **25 packs** Cocoa Ridge qualifies and has the best on-time rate. At **33 packs** five orders still wait but the target is met.

## Rebuild

Run `python3 bi/export.py` from the repository root. The [exporter](export.py) combines the [recorded SCO most-orders queue and supplier rates](../tests/fixtures/base.json) with the [simulated capacity input](../data/capacity.csv). It calculates the cumulative pack cost of each additional order, then chooses the highest on-time rate among suppliers that can cover the remaining gap. The two rows of the chart use separate alternative scenarios. Do not sum them.

[Decisions.csv](Decisions.csv) contains 51 quantities for each capacity level. In Tableau, convert Usable packs to a discrete dimension and put it on Columns. Place Capacity scenario followed by SUM(Waiting) on Rows, Next call on Color, Orders ready on Detail and Gap to 135 on Tooltip. Show the Capacity scenario filter. The published report uses a static extract.
