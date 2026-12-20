# SCO Sheets

## TL;DR

**Can Sam afford six more orders?** Open the [sample](https://docs.google.com/spreadsheets/d/1keAllnHH4y1FlBwNBifB9wvwEyf0HBGfC5cUvdtIl1I/edit) or [download the workbook](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/template/SCO-Sheets.xlsx). On **Budget**, $92.60 buys 13 packs and reaches 135 orders. Try $75 in **Budget B6** on a copy. Sam can ship 134 for $68. Row 40 shows which customer still needs the next three packs. All quotes are simulated.

[Watch on YouTube (4:33)](https://www.youtube.com/watch?v=hfJIZl1BC-Y) · [Chapters and transcript](https://xuefeng-zhu.github.io/sco-sheets/video/) · [Download the MP4](https://github.com/Xuefeng-Zhu/sco-sheets/releases/download/v1.3.2/SCO-Sheets-1.3.3.mp4) · [English subtitles](https://github.com/Xuefeng-Zhu/sco-sheets/releases/download/v1.3.2/SCO-Sheets-1.3.3.srt)

Who can cover the last 13 candy cane packs for Monday? Open the [public demo](https://docs.google.com/spreadsheets/d/1keAllnHH4y1FlBwNBifB9wvwEyf0HBGfC5cUvdtIl1I/edit) and [make your own copy](https://docs.google.com/spreadsheets/d/1keAllnHH4y1FlBwNBifB9wvwEyf0HBGfC5cUvdtIl1I/copy), or import the [starter workbook](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/template/SCO-Sheets.xlsx) in Google Sheets. Set **Plan B6** to 20 and **C6** to 135. The warehouse can fill 129 orders. Another 13 packs would reach the target. Check **Orders → H** before promising dates. The two orders marked **Moves out** were due December 11 and 12. To try a split, change **Plan C37** to 12 and read **H36:H39**.

The formulas run on the included InterSystems Supply Chain Orchestrator snapshot without a sign-in to SCO. For a private approval test, install the [current script](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/apps-script/Code.gs) for refresh, comparison with ship-date priority, four custom functions and reviewed approvals. The optional [bridge](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/bridge/server.py) opens one Operations issue in a private SCO instance. It never receives goods, sends supplier messages or changes a purchase order.

![Workbook showing 20 extra packs, 129 ready orders and a gap of 13 packs](https://raw.githubusercontent.com/Xuefeng-Zhu/sco-sheets/main/docs/Plan.png)

## One-minute check for judges

Leave the order target at 135. Change just the yellow **Plan!B6** input in your copy. All four results work before you install the script.

| Extra packs | Ready | Waiting | More packs for 135 |
| ---: | ---: | ---: | ---: |
| 0 | 117 | 23 | 33 |
| 20 | 129 | 11 | 13 |
| 33 | 135 | 5 | 0 |
| 50 | 140 | 0 | 0 |

Return to **20**. In **Orders**, row 17 consumes the 20th pack. Row 18 needs two more. If Cocoa Ridge can only confirm 20, plan for 129 orders and flag the shortfall. To promise 135, first secure 33 usable packs. A truck in transit contributes nothing until its stock is usable.

![Orders column H highlights four orders moving in and two moving out at 20 packs](https://raw.githubusercontent.com/Xuefeng-Zhu/sco-sheets/main/docs/Orders.png)

**What changes for customers?** At 20 packs, shipping by date would fill 127 orders. Four later orders move in and two earlier orders move out. Orders B, C and H show the full IDs, promised dates and changes. Preview plan also lists those orders in date order before approval.

Orders H uses a comparison with ship-date priority from the [SCO snapshot](https://sco-mcp.developer.iris-cloud.app/rush/api/simulate_replenishment?strategy=most_orders&extra_packs=20). For each order the formula reads one character per pack count, from 0 through 50. D means displaced, G means gained and a dash means unchanged. A mismatched order ID, date or quantity triggers a refresh warning. The [live check](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/tests/curve.py) verifies all 51 comparisons. Apps Script recomputes the impact from the current API response before approval.

### What will the next order cost?

Keep **Plan B6** at 20 and **Plan C6** at 135. Change **Budget B6** or the four simulated quotes in **Budget C13:D16**. Freight applies once per used supplier. Capacity comes from **Plan C36:C39**. The budget covers new purchases only.

| Budget | Proposed purchase | Spend | Ready |
| ---: | --- | ---: | ---: |
| $0 | No purchase | $0 | 129 |
| $75 | Harvest Hollow, 10 packs | $68 | 134 |
| $100 | Golden Oven, 13 packs | $92.60 | 135 |

At $75 the warehouse could afford 11 packs. The eleventh would leave the next order two packs short, so the sheet proposes ten. Raising the budget to $92.60 changes the supplier and covers CUST004. Reduce Golden Oven's capacity to 12 at a $100 budget and compare the split of eight from Cocoa Ridge and five from Harvest Hollow for $95.

The formulas below the affected orders evaluate all 16 supplier combinations. Within each combination, take the cheapest units first after freight. Stop at the target, maximize complete orders within budget, then minimize spend for that count. **Per new order** divides the proposed cost by additional whole orders. For zero added orders it displays **n.a.** Customer IDs follow [the pinned contest orders](https://github.com/isc-chlangle/sc-developer-contest-setup/blob/90f15b90705043aab2cd79092db925acc3604a62/dataset/salesOrders.csv).

**Budget is a separate what-if calculation.** The Apps Script approval still checks Plan's capacity and on-time ranking against SCO. It sends no quotes, budget or split purchases. Change only the yellow inputs on Budget. Restore the sample budget to $100 after testing.

### Which supplier can cover the last 13 packs?

At 20 extra packs and a target of 135, **Plan!B11** recommends Golden Oven Bakery. It can offer 18 more by Monday. Cocoa Ridge has a better on-time rate but only eight extra packs available. Reduce **C37** from 18 to 12. Now no single supplier can cover the gap. **Call packs** suggests 8 from Cocoa Ridge and 5 from Harvest Hollow. Those 13 packs are a proposal only. Restore 18 and try **B6 = 25**. With just eight missing, Cocoa Ridge becomes the best eligible option. At 33 the call disappears.

The [four capacity estimates](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/data/capacity.csv) are a synthetic scenario created for this workbook. They model additional same-day capacity beyond B6, separate from the in-transit shipments. Rows 36–39 combine that input with the SCO on-time rates by supplier. Prefer one supplier who can cover the entire gap. Otherwise, allocate the remaining gap in descending on-time order up to each supplier’s limit. Ties follow row order. Plan B11 flags any uncovered quantity. Split calls are for review only. Send uses the supplier and additional quantity shown in B11. It stops if no single supplier qualifies or the target is already covered. By default, the [PyProd feed](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/docs/capacity.md) checks the workbook against the latest imported offers.

[Go to the capacity chart](https://docs.google.com/spreadsheets/d/1keAllnHH4y1FlBwNBifB9wvwEyf0HBGfC5cUvdtIl1I/edit#gid=1292013487&range=B51). On Plan, the pale bars show each supplier’s extra capacity and the dark bars show proposed calls. The orange line marks the gap to your target. At **B6 = 20, C6 = 135 and C37 = 12**, no bar reaches the 13-pack line. The two proposed calls together cover it.

![Split proposal with 8 packs from Cocoa Ridge and 5 from Harvest Hollow](https://raw.githubusercontent.com/Xuefeng-Zhu/sco-sheets/main/docs/Capacity.png)

[Compare all 102 Tableau scenarios](https://public.tableau.com/app/profile/frank.zhu7691/viz/SCOSheets-Whocancoverthegapto135orders/Mondaycapacity) · [Rebuild the extract](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/bi/README.md). Hover over 20 packs in each row to see why the call changes while the same 11 orders wait.

### Which lot should the picker take?

Switch **Plan!C19** between Friday and Monday. For PART004, Friday December 11 gives **93 units** expiring January 4. On December 14 that lot has exactly 21 days left and fails the strict shelf-life check. The next eligible lot has **50 units** expiring January 14. Only the lot lookup changes. The dispatch horizon stays Monday.

![Friday in C19 selects 93 units of gingerbread before Monday’s stricter cutoff](https://raw.githubusercontent.com/Xuefeng-Zhu/sco-sheets/main/docs/Friday.png)

## Try the planner

The shared sample has no bridge configured. For approval testing use a private copy, install this revision of Code.gs and use the matching bridge and IRIS module.

1. Open the starter workbook link above and choose **Download raw file** on GitHub. Upload the workbook to Drive, open it with Google Sheets and choose **File → Save as Google Sheets** if it is still an Excel file. Use the native copy. No Microsoft account is needed.
2. In **Extensions → Apps Script**, replace the default function in the new project with the full contents of Code.gs, save and reload the spreadsheet. Keep the original four tabs and headers. Use a fresh template if the layout or formulas have been edited.
3. Select **SCO Sheets → Refresh warehouse data**. On first use, review the Google consent screen for the current spreadsheet and external requests. Reads use the [public SCO MCP contest snapshot](https://sco-mcp.developer.iris-cloud.app/rush/). Refresh replaces the order inputs, supplier calls, lot picks, forecast and open humidity counts. It preserves your quantities and approval log.
4. Try 0, 20, 33 and 50 extra usable packs. The results are 117, 129, 135 and 140 ready. Choose **Preview plan** to see who gains and loses relative to shipping by date. At 20 packs, four orders move in and two move out, for a net gain of two. This policy can delay older orders. Review the ship dates before committing.
5. Choose **Review and approve in sheet** for a spreadsheet-only decision. Cancel makes no change. **Review and send to SCO** needs the private bridge below. Each action requires its own confirmation. Editors can change the log. Use the SCO issue ID to verify a warehouse action.

### How it works

The December 11, 2026 CrunchCo snapshot covers 140 committed orders through Monday December 14 at LOC-WARE-001. SCO reserves the 117 stock-only orders first. The remaining 23 lack only PART001. The sheet uses the queue delivered by SCO's most_orders strategy, with ties by date and ID. The running sum gives both the maximum order count for a quantity and the minimum quantity for a target. Keep the queue in its original order. The review rechecks the actual set of unlocked IDs against SCO, including after confirmation. The fixed layout rejects changed dimensions or a different planning horizon.

Each supplier row represents a separate alternative. Never sum their impacts. On-time rates come from the supplier KPI. Both lot picks require more than 21 days of shelf life on the selected day. The humidity section pairs the simulated forecast with open issues. The pinned SCO installation runs the delivery and weather cubes, Business KPIs, dashboard, IRIS REST API, weather integration and humidity issue creation. The sheet consumes those results and adds inverse planning and a reviewed write path.

| Formula | Result |
| --- | --- |
| `=SCO_SUPPLIER_ONTIME("Cocoa Ridge")` | 67.0% of received shipments on time |
| `=SCO_NEXT_LOT("PART004")` | Earliest eligible gingerbread lot ID for Monday |
| `=SCO_NEXT_LOT("PART004",C19)` | Lot ID for the selected Friday or Monday |
| `=SCO_HUMIDITY()` | 89% peak warehouse forecast |
| `=SCO_WHATIF("Candy Cane",20)` | 129 total ready orders |

Format the two rates as percentages. Custom functions read the public API when evaluated. Sheets can cache unchanged calls. The planner uses native formulas for immediate edits and a batch refresh for the warehouse data.

## How the Sheet uses InterSystems SCO

SCO Sheets shares the [SCO MCP backend at a fixed revision](https://github.com/Xuefeng-Zhu/sco-mcp/blob/9950f1372e3ac66295ab3f3f90287aed64151a6b/README.md). The spreadsheet calls its REST endpoints directly. No MCP client is required. The workbook adds target-to-quantity planning, a row-by-row allocation ledger and a review step that checks the affected orders again after confirmation. The [bridge](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/bridge/server.py) records a supplier follow-up once and checks uncertain outcomes before a retry.

| Warehouse question | Where to check | SCO implementation |
| --- | --- | --- |
| Who should Sam call? | Plan rows 12–17. Cocoa Ridge has 185 on-time receipts out of 276. Its 440-pack shipment was due December 9. | [Delivery cube](https://github.com/Xuefeng-Zhu/sco-mcp/blob/9950f1372e3ac66295ab3f3f90287aed64151a6b/src/Rush/DeliveryCube.cls), [purchase order matching](https://github.com/Xuefeng-Zhu/sco-mcp/blob/9950f1372e3ac66295ab3f3f90287aed64151a6b/src/Rush/Analytics.cls) and [supplier KPI](https://github.com/Xuefeng-Zhu/sco-mcp/blob/9950f1372e3ac66295ab3f3f90287aed64151a6b/src/Rush/SupplierKPI.cls) |
| Which gingerbread lot can ship? | Plan row 22. Friday gives 93 units. On Monday the first eligible lot has 50 units expiring January 14, 2027. A January 4 expiry leaves exactly 21 days and fails the rule. | [IRIS REST routes](https://github.com/Xuefeng-Zhu/sco-mcp/blob/9950f1372e3ac66295ab3f3f90287aed64151a6b/src/Rush/API.cls) and [next lot query](https://github.com/Xuefeng-Zhu/sco-mcp/blob/9950f1372e3ac66295ab3f3f90287aed64151a6b/src/Rush/Service.cls#L70-L85) |
| When should the team inspect dry storage? | Plan rows 24–32. Saturday at 75% is normal. Monday at 89% has an open issue. The contest forecast is simulated. | [Weather input](https://github.com/Xuefeng-Zhu/sco-mcp/blob/9950f1372e3ac66295ab3f3f90287aed64151a6b/src/Rush/Weather.cls), [mapping](https://github.com/Xuefeng-Zhu/sco-mcp/blob/9950f1372e3ac66295ab3f3f90287aed64151a6b/src/Rush/MapForecast.cls), [issue creation](https://github.com/Xuefeng-Zhu/sco-mcp/blob/9950f1372e3ac66295ab3f3f90287aed64151a6b/src/Rush/LoadForecast.cls) and [weather cube](https://github.com/Xuefeng-Zhu/sco-mcp/blob/9950f1372e3ac66295ab3f3f90287aed64151a6b/src/Rush/WeatherCube.cls) |
| What does the warehouse look like? | Compare Plan with the [SCO dashboard](https://sco-mcp.developer.iris-cloud.app/rush/) and [native DeepSee view](https://sco-mcp.developer.iris-cloud.app/rush/deepsee.png). | [Shift KPI](https://github.com/Xuefeng-Zhu/sco-mcp/blob/9950f1372e3ac66295ab3f3f90287aed64151a6b/src/Rush/ShiftKPI.cls) and [KPI registration](https://github.com/Xuefeng-Zhu/sco-mcp/blob/9950f1372e3ac66295ab3f3f90287aed64151a6b/src/Rush/Analytics.cls) |

## Run and test an isolated SCO backend

For a temporary hosted demo, follow the [Sandcovery installation, pairing and receipt checks](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/deploy/README.md). The instructions below cover the local alternative.

Use a disposable Linux x86-64 host with Git, Docker Compose v2 with `--wait`, curl, Bash, Python 3.9+ with SQLite, and either `sha256sum` or `shasum` for the IPM download. The setup needs root or `sudo` to set ownership of the new SCO database directory. Keep ports 52773, 8000 and 8787 on loopback. Run the setup on a fresh host only. Start in a directory where Git can create a new checkout. It installs and seeds the [pinned SCO MCP dependency](https://github.com/Xuefeng-Zhu/sco-mcp/tree/9950f1372e3ac66295ab3f3f90287aed64151a6b) using the official SCO Community 2026.1-1.7.3 image. The demo defaults are for disposable testing only.

```sh
git clone https://github.com/Xuefeng-Zhu/sco-sheets.git
cd sco-sheets
./setup.sh
export SCO_PASSWORD=SYS
python3 -m tests.curve
python3 -m tests.live --disposable
```

In v1.3.4, setup uses PyProd to deliver [the starting offers](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/data/capacity.csv) on first install. A repeat setup keeps a validated delivery. The approval service compares Plan C36:C39 with the last delivered file on each request. Missing, invalid or changed offers block approval. You can still explore the workbook offline. [Verify the 18 → 12 change on a running bridge](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/docs/capacity.md#verify-both-deliveries-on-disposable-sco) · [Clean installation transcript](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/docs/clean-install.md). [Replay the PyProd test](https://xuefeng-zhu.github.io/sco-sheets/pyprod/) with recorded output. Select **Limit cut to 12**, then **25 usable**. New offers require an explicit import. Update Plan separately in your copy.

The setup uses Docker Compose to launch SCO, its gateway, the simulated weather feed and the shared MCP service. The first test checks all 51 quantities and exact order IDs. The second starts a temporary loopback bridge, rejects bad credentials and a changed plan, creates a real test issue and verifies its ID on retry. Find it in the [local SCO dashboard](http://localhost:52773/rush/). Stop the stack with `(cd .runtime/sco-mcp && docker compose -p scosheets down)`.

### Run the approval bridge in Compose

After `./setup.sh`, run these commands from the Sheets checkout on the disposable Linux host. Choose either this service or the single-process test above. Both use port 8787. Use a separate checkout and a fresh Compose volume for each independent SCO database.

```sh
export SCO_PASSWORD=SYS
export SHEETS_TOKEN="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
docker compose up --build -d --wait bridge
python3 -m tests.curve
python3 -m tests.live --disposable --compose
docker compose down
unset SHEETS_TOKEN SCO_PASSWORD
```

The [Compose service](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/compose.yaml) runs as a non-root user and listens on Linux loopback only. It stores the SQLite ledger in the approvals volume. It mounts only the offers directory from the host, read-only. A new delivery takes effect without a container restart. The disposable test checks rejection of a bad token and a changed plan, posts a reviewed 20-pack plan, recreates the bridge, retries and verifies the same issue ID in SCO. It creates an Operations issue on first use. Keep the ledger with its database. Stop the SCO stack separately as above.

### Connect the send action

1. Use a private workbook with trusted editors only. All editors can change the bound script and access its Script Properties. Use a private SCO instance with the same contest data. Never expose the demo gateway or its default credentials. For non-disposable use replace the demo login with a restricted service account and harden the host first.
2. Set SCO_PASSWORD on the host and generate a random token with `openssl rand -hex 32`. Store it as SHEETS_TOKEN in the bridge environment. Run `python3 bridge/server.py`. Publish only POST /approve through an HTTPS reverse proxy with a valid certificate, request limits and no header logging. The standard library listener is for a controlled demo.
3. Under **Apps Script → Project Settings → Script Properties**, set BRIDGE_URL to the full HTTPS URL ending in /approve and BRIDGE_TOKEN to the same random token. Never store SCO credentials in a spreadsheet. The bridge accepts the pack count, target, ready count, four capacity limits, recommended supplier, additional quantity, reference shipment and unlocked order IDs. Reads still use the public contest API. The bridge recomputes the plan locally and rejects disagreement.
4. Choose **Review and send to SCO**, verify the destination and confirm. Check **Approvals** for the returned issue ID. Preserve .runtime/approvals.sqlite across restarts. The same supplier, shipment, product, site, deadline and additional quantity reuse one issue. A new quantity is a different call. Review any prior open requests before approving another quantity. If the initial issue lookup fails, retry the plan. The bridge reserves the key only after that lookup succeeds. If a write response is lost, the bridge checks open issues by exact description and refuses to resend an unresolved request. Reconcile such cases manually in SCO. Use one bridge process with persistent storage per installation.

[Clean installation and recalculation results](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/docs/clean-install.md) include the issue receipt before and after container recreation.

## Offline tests

Use Node 20+ and Python 3.9+ with SQLite. No package installation is required. The fixtures are recorded responses from the public contest API.

```sh
node --test tests/script.test.mjs
python3 -m unittest -v
```

For a formula recalculation regression test, install LibreOffice Calc and run `python3 -m tests.recalculate`. The test edits temporary copies of the distributed XLSX, removes the cached formula values and recalculates them in a fresh headless profile. It leaves your live spreadsheet untouched. Run `python3 -m tests.budget` for 78 further recalculations. An independent integer-cent solver checks total cost, supplier limits, complete orders and the minimum cost to reach the target.

## Install the SCO component with IPM

SCO Sheets 1.3.4 uses the unchanged 1.3.1 IRIS component. The normal setup runs [install-ipm.sh](https://github.com/Xuefeng-Zhu/sco-sheets/blob/v1.3.1/install-ipm.sh). To verify the packaged component separately, download the [1.3.1 IPM archive](https://github.com/Xuefeng-Zhu/sco-sheets/releases/download/v1.3.1/sco-sheets-1.3.1.tgz) to `/tmp/sco-sheets-1.3.1.tgz` or build an archive from this checkout with `python3 -m tarfile -c /tmp/sco-sheets-1.3.1.tgz iris module.xml`. Place it at that path inside the SCO container. In the IPM-enabled SC terminal of a disposable contest installation run

```objectscript
zpm "load /tmp/sco-sheets-1.3.1.tgz"
write !,"SHEETS-WEB=",##class(ScoSheets.API).Web(),!
```

Verify **Activate SUCCESS** and **SHEETS-WEB=1**. From the host with SCO_PASSWORD set, run `python3 -m tests.capacity`. Expect 102 matches. [Verification and sample issue receipts for v1.3.0](https://github.com/Xuefeng-Zhu/sco-sheets/blob/v1.3.0/docs/capacity.md).

## Bonus Table

SCO Sheets is available under the [MIT License](https://github.com/Xuefeng-Zhu/sco-sheets/blob/v1.3.1/LICENSE). SCO MCP supplies the order simulation. SCO Sheets owns the IPM module, capacity calculation and approval bridge.

| Bonus Title | Proof | Added |
| --- | --- | --- |
| Build Your Own Dataset | [Synthetic supplier capacities](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/data/capacity.csv) add `extra_packs` by supplier and date. At B6 = 20, reduce C37 from 18 to 12 to turn a single call into a split. [Capacity and quote inputs](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/docs/capacity.md#data-added-for-this-workbook). | + |
| Business Intelligence Visualization | [Interactive Tableau report](https://public.tableau.com/app/profile/frank.zhu7691/viz/SCOSheets-Whocancoverthegapto135orders/Mondaycapacity) compares 12 and 18 packs of supplier capacity across 51 SCO plans. Filter by capacity and hover at 20 packs. | + |
| Embedded Python | [ScoSheets.Capacity](https://github.com/Xuefeng-Zhu/sco-sheets/blob/v1.3.1/iris/ScoSheets/Capacity.cls) ranks eligible suppliers with SCO shipment and PO history. [Verify 102 scenarios](https://github.com/Xuefeng-Zhu/sco-sheets/blob/v1.3.1/tests/capacity.py). | + |
| Docker Container Usage | [Sheets bridge](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/compose.yaml) and [installation evidence](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/docs/clean-install.md). [SCO Compose configuration](https://github.com/Xuefeng-Zhu/sco-mcp/blob/9950f1372e3ac66295ab3f3f90287aed64151a6b/compose.yaml) pins SCO Community 2026.1-1.7.3. Run `./setup.sh` and `python3 -m tests.curve` with the environment above. | + |
| IPM Package Deployment | [1.3.1 archive](https://github.com/Xuefeng-Zhu/sco-sheets/releases/download/v1.3.1/sco-sheets-1.3.1.tgz), [module](https://github.com/Xuefeng-Zhu/sco-sheets/blob/v1.3.1/module.xml) and [installation check](https://github.com/Xuefeng-Zhu/sco-sheets/tree/v1.3.1#install-the-sco-component-with-ipm). | + |
| Online Demo | [View the working plan](https://docs.google.com/spreadsheets/d/1keAllnHH4y1FlBwNBifB9wvwEyf0HBGfC5cUvdtIl1I/edit) and make a copy to change B6 and C19. | + |
| Implement an InterSystems Community Idea | [DPI-I-1077](https://ideas.intersystems.com/ideas/DPI-I-1077). [Replay the rejected approval](https://xuefeng-zhu.github.io/sco-sheets/pyprod/) · [Docker run](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/docs/clean-install.md). [SupplierDrop and ApprovalInbox](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/pyprod/offers.py) deliver a dated CSV to the approval bridge. When Golden Oven drops from 18 to 12 packs, the bridge blocks the old request for 13. [Replay the rejection and the revised 8-pack call](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/docs/capacity.md#verify-the-decision-without-a-warehouse-write) or [run both file transfers](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/docs/capacity.md#verify-both-deliveries-on-disposable-sco). | + |
| Find a Bug in Supply Chain Orchestrator | Two SCO Workbench 1.1.0 reports with runnable examples. [#101](https://github.com/intersystems-community/sco-bug-reports/issues/101) shows how a quoted street shifts the city and country fields in the generated CSV service. [#102](https://github.com/intersystems-community/sco-bug-reports/issues/102) shows a KPI gauge drawing both 25% and 75% targets at 12 o’clock. | + |
| Complete the Survey | | |
| First Article on Developer Community | [How Many Packs Do We Need to Ship Six More Orders? Planning Monday’s Dispatch with SCO Sheets](https://community.intersystems.com/post/how-many-packs-do-we-need-ship-six-more-orders-planning-mondays-dispatch-sco-sheets) | + |
| Second Article on Developer Community | [Chinese translation · 多发 6 单还差多少包糖？用 SCO Sheets 安排周一发货](https://cn.community.intersystems.com/post/%E5%A4%9A%E5%8F%91-6-%E5%8D%95%E8%BF%98%E5%B7%AE%E5%A4%9A%E5%B0%91%E5%8C%85%E7%B3%96%EF%BC%9F%E7%94%A8-sco-sheets-%E5%AE%89%E6%8E%92%E5%91%A8%E4%B8%80%E5%8F%91%E8%B4%A7) | + |
| Video | [Watch SCO Sheets (4:33)](https://www.youtube.com/watch?v=hfJIZl1BC-Y). Change 20 packs to 33 in Google Sheets. At 2:00, the 1.3.3 workbook preview shows which customer waits on a $75 budget and how a $95 split order meets the target. Quotes are simulated. | + |
