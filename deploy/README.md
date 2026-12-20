# Run a private Sandcovery demo

Use this path to replace an expired demo. It uses one fresh, disposable Amazon Linux EC2 box. The CLI helper never creates, extends or destroys a machine. The Google Sheet stays in Drive when the box expires. Its approval rows remain, but their issue IDs refer to the original SCO installation. A new installation starts with a fresh database and duplicate protection ledger.

## Provision and install

1. Check your available allowance and estimated cost in Sandcovery before launching. Use a dedicated **ec2/4x8** Linux x64 box with Docker enabled and only port **8788** selected for the private preview. Select a supported lifetime within your allowance. Leave the database, web gateway and MCP ports private.
2. On your computer use Python 3.9+ with the [Sandcovery CLI](https://www.sandcovery.com/docs/api) signed in and on PATH. From the repository root set BOX to the ID shown for that fresh box. Never use an existing project host.
3. Run these commands, replacing the example ID with yours.

```sh
export BOX=sbx_your_sandbox_uuid
python3 deploy/sandcovery.py install "$BOX"
python3 deploy/sandcovery.py pair "$BOX"
```

Installation runs the pinned [setup script](../setup.sh), installs the ScoSheets IPM module, imports the initial supplier CSV with PyProd, starts the bridge as a dedicated system user, and limits requests to POST /approve through nginx. On a setup error inspect /var/log/sco-sheets-setup.log and the sco-sheets systemd journal on the box. The installer refuses an existing stack. Use check for an already deployed box.

For later deliveries, run `./import-offers.sh /path/to/validated-source.csv` from `/opt/sco-sheets-data` on that disposable host. The service reads `.runtime/offers/current-offers.csv` under that directory on every approval. Match the four Plan inputs to the new limits before sending.

## Connect the Sheet

Open the private file .runtime/$BOX.json locally. Under **Extensions → Apps Script → Project Settings → Script Properties** in the private workbook, replace BRIDGE_URL and BRIDGE_TOKEN together, then save. The URL uses the preview origin and /approve. The token combines Sandcovery's machine grant with a random bridge key. A signed browser preview URL has a shorter lifetime and cannot replace these properties.

Delete the local pairing file after copying the values. The helper refuses to overwrite an existing one. Keep the workbook private, since editors can read script properties. Before sharing a template outside the team, use the clean [starter workbook](../template/SCO-Sheets.xlsx) and [script source](../apps-script/Code.gs) with no credentials.

## Check an approval

Run the first command to check the service, unauthenticated rejection, write capability and 20-pack simulation. To verify a confirmed approval, copy its ID from column G on **Approvals** and use the second command. It checks the bridge receipt and the matching open Operations issue in SCO. Both checks are read-only.

```sh
python3 deploy/sandcovery.py check "$BOX"
python3 deploy/sandcovery.py check "$BOX" --issue "$ISSUE_ID"
```

For a full demo, select **Plan**, set B6 to 20 and C6 to 135, then choose **SCO Sheets → Review and send to SCO**. Verify that the destination contains your sandbox UUID. Selecting **Yes** creates a Golden Oven Bakery follow-up for the 13 extra packs still needed. The 20 assumed packs already support 129 ready orders. Try B6 at 25 for a Cocoa Ridge follow-up for eight. B6 at 33 or insufficient capacity for a single call stops Send. Repeating that approval on the same deployment should return the original ID. A closed issue no longer appears in the open-issue check.

When the demo ends, stop your dedicated box in Sandcovery or let it expire. Remove the two script properties or replace them during the next pairing. The planner and public snapshot reads work independently.
