# SCO Sheets

## TL;DR

How many candy cane packs should Sam ask Cocoa Ridge to expedite? Open the [starter workbook](template/SCO-Sheets.xlsx) in Google Sheets. Set **Plan B6** to 20 and **C6** to 135. The warehouse can fill 129 orders. Another 13 packs would reach the target. See **Orders** for each commitment and its cumulative cost in packs.

The formulas run on the included InterSystems Supply Chain Orchestrator snapshot without a sign-in to SCO. Install the [bound script](apps-script/Code.gs) for refresh, comparison with ship-date priority, four custom functions and reviewed approvals. The optional [bridge](bridge/server.py) opens one Operations issue in a private SCO instance. It never receives goods, sends supplier messages or changes a purchase order.

## Try the planner

1. Upload the template to Drive, open it with Google Sheets and choose **File → Save as Google Sheets** if it is still an Excel file. Use the native copy. No Microsoft account is needed.
2. In **Extensions → Apps Script**, replace the default function in the new project with the full contents of Code.gs, save and reload the spreadsheet. Keep the original three tabs and headers. Use a fresh template if the layout or formulas have been edited.
3. Select **SCO Sheets → Refresh warehouse data**. On first use, review the Google consent screen for the current spreadsheet and external requests. Reads use the [public SCO MCP contest snapshot](https://sco-mcp.developer.iris-cloud.app/rush/). Refresh replaces the order inputs, supplier calls, lot picks, forecast and open humidity counts. It preserves your quantities and approval log.
4. Try 0, 20, 33 and 50 extra usable packs. The results are 117, 129, 135 and 140 ready. Choose **Preview plan** to see who gains and loses relative to shipping by date. At 20 packs, four orders move in and two move out, for a net gain of two. This policy can delay older orders. Review the ship dates before committing.
5. Choose **Review and approve in sheet** for a spreadsheet-only decision. Cancel makes no change. **Review and send to SCO** needs the private bridge below. Each action requires its own confirmation. The log is editable spreadsheet history, not an authenticated audit trail.

### How it works

The December 11, 2026 CrunchCo snapshot covers 140 committed orders through Monday December 14 at LOC-WARE-001. SCO reserves the 117 stock-only orders first. The remaining 23 lack only PART001. The sheet uses the queue delivered by SCO's most_orders strategy, with ties by date and ID. The running sum gives both the maximum order count for a quantity and the minimum quantity for a target. Keep the queue in its original order. The review rechecks the actual set of unlocked IDs against SCO, including after confirmation. The fixed layout rejects changed dimensions or a different planning horizon.

Each supplier row represents a separate alternative. Never sum their impacts. On-time rates come from the supplier KPI. Both lot picks exclude inventory expiring within 21 days of Monday, including January 4. The humidity section pairs the simulated forecast with open issues. The pinned SCO installation runs the delivery and weather cubes, Business KPIs, dashboard, IRIS REST API, weather integration and humidity issue creation. The sheet consumes those results and adds inverse planning and a reviewed write path.

| Formula | Result |
| --- | --- |
| `=SCO_SUPPLIER_ONTIME("Cocoa Ridge")` | 67.0% of received shipments on time |
| `=SCO_NEXT_LOT("PART004")` | Earliest eligible gingerbread lot ID for Monday |
| `=SCO_HUMIDITY()` | 89% peak warehouse forecast |
| `=SCO_WHATIF("Candy Cane",20)` | 129 total ready orders |

Format the two rates as percentages. Custom functions read the public API when evaluated. Sheets can cache unchanged calls. The planner uses native formulas for immediate edits and a batch refresh for the warehouse data.

## Run and test an isolated SCO backend

For a temporary hosted demo, follow the [Sandcovery installation, pairing and receipt checks](deploy/README.md). The instructions below cover the local alternative.

Use a disposable Linux x86-64 host with Git, Docker Compose v2, curl, Bash and Python 3.9+ with SQLite. Keep ports 52773, 8000 and 8787 on loopback. Run the setup on a fresh host only. It installs and seeds the [pinned SCO MCP dependency](https://github.com/Xuefeng-Zhu/sco-mcp/tree/9950f1372e3ac66295ab3f3f90287aed64151a6b) using the official SCO Community 2026.1-1.7.3 image. The demo defaults are for disposable testing only.

```sh
./setup.sh
export SCO_PASSWORD=SYS
python3 -m tests.curve
python3 -m tests.live --disposable
```

The first test checks all 51 quantities and exact order IDs. The second starts a temporary loopback bridge, rejects bad credentials and a changed plan, creates a real test issue and verifies its ID on retry. Find it in the [local SCO dashboard](http://localhost:52773/rush/). Stop the stack with `(cd .runtime/sco-mcp && docker compose -p scosheets down)`.

### Connect the send action

1. Use a private workbook with trusted editors only. All editors can change the bound script and access its Script Properties. Use a private SCO instance with the same contest data. Never expose the demo gateway or its default credentials. For non-disposable use replace the demo login with a restricted service account and harden the host first.
2. Set SCO_PASSWORD on the host and generate a random token with `openssl rand -hex 32`. Store it as SHEETS_TOKEN in the bridge environment. Run `python3 bridge/server.py`. Publish only POST /approve through an HTTPS reverse proxy with a valid certificate, request limits and no header logging. The standard library listener is for a controlled demo.
3. Under **Apps Script → Project Settings → Script Properties**, set BRIDGE_URL to the full HTTPS URL ending in /approve and BRIDGE_TOKEN to the same random token. Never store SCO credentials in a spreadsheet. The bridge accepts only the pack count, target, ready count, shipment ID and unlocked order IDs. Reads still use the public contest API. The bridge recomputes the plan locally and rejects disagreement.
4. Choose **Review and send to SCO**, verify the destination and confirm. Check **Approvals** for the returned issue ID. Preserve .runtime/approvals.sqlite across restarts. A repeated plan reuses its issue even if the target changes. If a response is lost, the bridge checks open issues by exact description and refuses to resend an unresolved request. Reconcile such cases manually in SCO. Use one bridge process with persistent storage per installation.

## Offline tests

Use Node 20+ and Python 3.9+ with SQLite. No package installation is required. The fixtures are recorded responses from the public contest API.

```sh
node --test tests/script.test.mjs
python3 -m unittest -v
```
