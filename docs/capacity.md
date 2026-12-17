# From a supplier offer to a reviewed SCO issue

Sam has 20 usable packs and needs another 13 to reach 135 ready orders. A shipment of 440 packs in transit tells him nothing about how many extra packs Cocoa Ridge can supply by Monday. SCO Sheets treats those as two different quantities. It uses the reference shipment to identify whom to call and the shortage to say how many additional packs to request.

## Verify the calculation

Run `./setup.sh` on the disposable Linux host described in the README. The installer loads the Sheets module in SC and registers the authenticated, loopback-only POST /sheets/rank route. The approval bridge submits four capacities, a target, the usable quantity and the 23 pack costs from local SCO. Embedded Python computes the shortfall and queries SCO shipments, shipment lines and purchase orders. Each receipt counts once, through December 11, only if it has a promised arrival and a matching supplier order. Only a supplier covering the entire gap qualifies. The highest on-time rate wins, with workbook row order breaking ties.

The sheet can explore scenarios offline. For a write, the bound script checks B11, the target, ready count and exact unlocked IDs before and after the dialog. The bridge requires agreement with local SCO and the IRIS result. A missing package, stale plan, split or covered target stops the write. The sole mutation is an Operations issue for an operator to follow up.

## Optional supplier file delivery

[Community Opportunity DPI-I-1077](https://ideas.intersystems.com/ideas/DPI-I-1077) asks for examples of inbound and outbound PyProd adapters. [SheetsFeed.Offers](../pyprod/offers.py) moves a supplier CSV from a drop directory to a separate approval inbox. The [one-batch importer](../import-offers.sh) verifies the pinned SDK checksum, starts the production in an idle USER namespace, copies the delivered bytes back to the host, compares them with the input, validates all four supplier IDs, the Monday date and integer limits, then atomically replaces the last valid CSV. It stops its own production. SC continues to serve warehouse data.

Use a trusted host and synthetic data. Both external folders are simulated inside the disposable SCO container. No Google credentials are required. This example is separate from the Sam in Slack callback scorecard, which also uses DPI-I-1077.

After setup, with SCO_PASSWORD set, run from the repository root.

```sh
./import-offers.sh
export SHEETS_OFFERS_FILE="$PWD/.runtime/current-offers.csv"
python3 -m tests.live --disposable
sed 's/,18,/,12,/' data/capacity.csv > .runtime/tight.csv
./import-offers.sh .runtime/tight.csv
python3 -m tests.offers
```

The first run opens or reuses one test issue. The second delivery reduces Golden Oven from 18 to 12. The old request now fails before any SCO write. Sam can update C37 to 12 and see that no single supplier covers 13. With B6 at 25, Cocoa Ridge can cover the remaining eight.

To use this check on subsequent approvals, launch `python3 bridge/server.py` in the same shell with SHEETS_TOKEN configured. The host process reads the file on each request. Leave SHEETS_OFFERS_FILE unset for manual scenario planning. Compose and the standard Sandcovery service default to manual inputs. This batch importer does not edit the Google Sheet or monitor future deliveries. If an import fails, the last validated batch stays in place. Verify the latest successful import before enabling writes.

## Isolated run on December 17, 2026

On a fresh x86-64 Sandcovery machine, IPM loaded both the source and the 1.3.0 archive. Each reported Activate SUCCESS and SHEETS-WEB=1. All 51 ready counts and order sets matched SCO. All 102 recommendations and gaps matched the Tableau scenarios. The two PyProd outputs were [8, 18, 12, 10] and [8, 12, 12, 10].

| B6 | C37 | Target | Result |
| ---: | ---: | ---: | --- |
| 20 | 18 | 135 | Golden Oven Bakery, 13 extra, issue `4b1589a5-a516-41ef-95fb-8b67abc1b82b` |
| 20 | 12 | 135 | Split needed. The bridge refused a stale request. |
| 25 | 12 | 135 | Cocoa Ridge Chocolatiers, 8 extra, issue `d3bbb6c2-f503-46c9-b6c6-a1c764f51eaa` |
| 20 | 18 | 129 | Target already covered. HTTP 409 on attempted approval. |

The first issue was read back through SCO and reused after the Compose bridge was recreated. The second came from the bridge's commit function with the reduced offer file. Replaying it returned the same ID. The test database was destroyed with the machine. These are test receipts. Apps Script was exercised separately in a local test harness.
