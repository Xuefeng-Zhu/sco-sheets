# From a supplier offer to a reviewed SCO issue

Sam has 20 usable packs and needs another 13 to reach 135 ready orders. A shipment of 440 packs in transit tells him nothing about how many extra packs Cocoa Ridge can supply by Monday. SCO Sheets treats those as two different quantities. It uses the reference shipment to identify whom to call and the shortage to say how many additional packs to request.

## Data added for this workbook

The [four supplier offers](../data/capacity.csv) add a dated capacity table to the contest snapshot. Each row uses `supplier_id` to match SCO history. The `supplier` column names the supplier for the reader. `extra_packs` limits how many additional packs the supplier can provide by `by_date` (December 14). The limits exclude stock already counted in Plan B6. They are synthetic inputs, independent of SCO shipment quantities.

Plan C36:C39 starts at 8, 18, 12 and 10 packs. At 20 usable packs, a target of 135 leaves a gap of 13. Reduce Golden Oven from 18 to 12 and the call becomes a split. Budget C13:D16 adds simulated unit prices and freight per supplier. At a $100 budget the split buys eight from Cocoa Ridge and five from Harvest Hollow for $95. Freight applies once per supplier. Only Plan supports a reviewed single-supplier approval.

## Verify the calculation

Run `./setup.sh` on the disposable Linux host described in the README. The installer loads the Sheets module in SC and registers the authenticated, loopback-only POST /sheets/rank route. The approval bridge submits four capacities, a target, the usable quantity and the 23 pack costs from local SCO. Embedded Python computes the shortfall and queries SCO shipments, shipment lines and purchase orders. Each receipt counts once, through December 11, only if it has a promised arrival and a matching supplier order. Only a supplier covering the entire gap qualifies. The highest on-time rate wins, with workbook row order breaking ties.

The sheet can explore scenarios offline. For a write, the bound script checks B11, the target, ready count and exact unlocked IDs before and after the dialog. The bridge requires agreement with local SCO and the IRIS result. A missing package, stale plan, split or covered target stops the write. The sole mutation is an Operations issue for an operator to follow up.

## Default supplier file delivery

[Community Opportunity DPI-I-1077](https://ideas.intersystems.com/ideas/DPI-I-1077) asks for examples of inbound and outbound PyProd adapters. [SheetsFeed.Offers](../pyprod/offers.py) moves a supplier CSV from a drop directory to a separate approval inbox. The [one-batch importer](../import-offers.sh) verifies the pinned SDK checksum, starts the production in an idle USER namespace, copies the delivered bytes back to the host, compares them with the input, validates all four supplier IDs, the Monday date and integer limits, then atomically replaces the last valid CSV. It stops its own production. SC continues to serve warehouse data.

Use a trusted host and synthetic data. Both external folders are simulated inside the disposable SCO container. No Google credentials are required. This example is separate from the Sam in Slack callback scorecard, which also uses DPI-I-1077.

### Verify the decision without a warehouse write

This feed answers **Can I still approve the quantity on screen?** The supplier provides four dated limits in [capacity.csv](../data/capacity.csv). The PyProd service SupplierDrop sends the CSV to the ApprovalInbox operation. The [bridge](../bridge/server.py) reads the resulting file before contacting SCO and checks again after looking up existing issues, before reserving a new write. The consumer uses supplier IDs, the delivery date and pack limits. It needs no call history, reply scores or Slack session.

| Change | What the planner shows | What the bridge permits |
| --- | --- | --- |
| 20 usable, Golden Oven offers 18 | 129 ready. Ask Golden Oven for 13. | A matching single call can proceed after review. |
| A replacement file lowers the offer to 12 while that request is open | The open sheet still shows the old 18 until the operator updates C37. | Reject the old request before the first SCO call. |
| C37 updated to 12, still 20 usable | Review 8 from Cocoa Ridge and 5 from Harvest Hollow. | No single call covers 13. No issue is sent. |
| Same file, 25 usable | 131 ready. Ask Cocoa Ridge for 8. | After review, a retry reuses the original issue. |

Run from the repository root with Node 20+ and Python 3.9+ with SQLite.

```sh
python3 -m unittest -v tests.test_bridge.Approval.test_delivered_offers_change_the_approval tests.test_bridge.Approval.test_supplier_update_during_review
node --test --test-name-pattern='split proposal' tests/script.test.mjs
```

The [offline approval tests](../tests/test_bridge.py) replace the CSV in a temporary directory, run the Embedded Python calculation with recorded rates, and store test issues in memory. The [Apps Script check](../tests/script.test.mjs) exercises the split decision separately. These checks cover the consumers. The commands below run the actual IRIS file adapters.

### Verify both deliveries on disposable SCO

Start with the [Compose instructions](../README.md#run-the-approval-bridge-in-compose) on main. Keep the bridge running after `python3 -m tests.live --disposable --compose`, with both variables still set. That test creates or reuses one disposable Operations issue for 13 Golden Oven packs.

```sh
sed 's/,18,/,12,/' data/capacity.csv > .runtime/tight.csv
./import-offers.sh .runtime/tight.csv
python3 -m tests.offers --compose
./import-offers.sh
```

The second batch reduces Golden Oven from 18 to 12. The same bridge must reject the original request with HTTP 409 even if the issue is already in its ledger. Set C37 to 12 to explore the split at 20 usable packs. At 25 usable packs, Cocoa Ridge can cover the remaining eight. The last command restores the original delivery. Restore C37 to 18 in your copy before approving against that batch. [See the test results](clean-install.md).

The host bridge reads `.runtime/offers/current-offers.csv` by default. `SHEETS_OFFERS_FILE` can point to another validated file. Compose mounts the directory at `/offers` so the non-root reader sees atomic replacements. If the file is missing, unreadable or invalid, approval stops. If a new import fails, the last valid file remains in place. Check the import result before resuming approvals. Updates are explicit batches. The importer does not watch suppliers or change cells in Google Sheets.

### Upgrading an existing bridge

If you previously used `.runtime/current-offers.csv`, import the latest approved source with `./import-offers.sh /path/to/offers.csv` before restarting the bridge. For the standalone process, run `unset SHEETS_OFFERS_FILE` if it still points to the old path. Rebuild Compose once to pick up the directory mount. Later imports need no restart.

## Isolated run on December 17, 2026

On a fresh x86-64 Sandcovery machine, IPM loaded both the source and the 1.3.0 archive. Each reported Activate SUCCESS and SHEETS-WEB=1. All 51 ready counts and order sets matched SCO. All 102 recommendations and gaps matched the Tableau scenarios. The two PyProd outputs were [8, 18, 12, 10] and [8, 12, 12, 10].

| B6 | C37 | Target | Result |
| ---: | ---: | ---: | --- |
| 20 | 18 | 135 | Golden Oven Bakery, 13 extra, issue `4b1589a5-a516-41ef-95fb-8b67abc1b82b` |
| 20 | 12 | 135 | Split needed. The bridge refused a stale request. |
| 25 | 12 | 135 | Cocoa Ridge Chocolatiers, 8 extra, issue `d3bbb6c2-f503-46c9-b6c6-a1c764f51eaa` |
| 20 | 18 | 129 | Target already covered. HTTP 409 on attempted approval. |

The first issue was read back through SCO and reused after the Compose bridge was recreated. The second came from the bridge's commit function with the reduced offer file. Replaying it returned the same ID. The test database was destroyed with the machine. These are test receipts. Apps Script was exercised separately in a local test harness.
