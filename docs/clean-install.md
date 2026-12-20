# SCO Sheets approval checks · December 20, 2026

[Sheets source tested on main](https://github.com/Xuefeng-Zhu/sco-sheets/tree/8c843650f4dc8242207abd6d474f4da31c932f62) · [PyProd import](../import-offers.sh) · [Approval checks](../tests/live.py) · [Replacement batch](../tests/offers.py)

The test used a new SCO database on disposable x86-64 Linux after stopping the Sam test stack. The first delivery allowed 13 Golden Oven packs. A claim of 19 available packs instead of 18 failed even though the same supplier could cover the order. A valid retry reused the original issue after recreating the bridge.

The second CSV reduced Golden Oven to 12. With the same bridge container running, the old 13-pack request received HTTP 409. The 20-pack scenario now needed a split. At 25 usable packs, the calculation recommended eight from Cocoa Ridge. The test restored the original CSV and verified its contents.

## Reproduce the check

Use the [setup prerequisites](../README.md#run-and-test-an-isolated-sco-backend) and a fresh checkout of the tested commit. Run only on disposable SCO. This creates a test Operations issue in that database. No Google Sheet or external supplier is contacted.

```sh
./setup.sh
export SCO_PASSWORD=SYS
export SHEETS_TOKEN="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
docker compose up --build -d --wait bridge
python3 -m tests.curve
python3 -m tests.capacity
python3 -m tests.live --disposable --compose
id=$(docker compose ps -q bridge)
sed 's/,18,/,12,/' data/capacity.csv > .runtime/tight.csv
./import-offers.sh .runtime/tight.csv
python3 -m tests.offers --compose
test "$id" = "$(docker compose ps -q bridge)"
./import-offers.sh
cmp data/capacity.csv .runtime/offers/current-offers.csv
test "$id" = "$(docker compose ps -q bridge)"
docker compose down
unset SHEETS_TOKEN SCO_PASSWORD
```

## Selected output

The timestamps are UTC. Build progress and container lifecycle logs are omitted. The harness printed the final container and file checks after each comparison passed. Issue IDs vary by installation.

```text
Docker Compose version v2.39.4
Sun Dec 20 19:54:43 UTC 2026
Linux x86_64
Python 3.9.25
SHEETS-WEB=1
Validated PyProd delivery for Plan C36:C39 [8, 18, 12, 10]
51/51 totals, order sets and priority comparisons match SCO
102/102 IRIS recommendations and gaps match the Tableau scenarios
Unconfirmed 19-pack offer rejected (409), even with the same supplier
First / replay {'id': '5556c58b-6dc6-499e-9b63-d27cb48ff4ba', 'reused': False} {'id': '5556c58b-6dc6-499e-9b63-d27cb48ff4ba', 'reused': True}
SCO Sheets 602c347f0a24cc3055b5 | Call Golden Oven Bakery (SUP-0002) for 13 extra PART001 by Dec 14. Ref a4d7b9fc.
Validated PyProd delivery for Plan C36:C39 [8, 12, 12, 10]
Running Compose bridge refused the previous batch (409)
Stale call refused. At 20 packs split required. At 25 call SUP-0003 for 8.
Same bridge container after CSV replacement
Validated PyProd delivery for Plan C36:C39 [8, 18, 12, 10]
Original offers restored
Sun Dec 20 19:56:22 UTC 2026
```

## SCO Sheets · December 17 clean installation

[Source tested](https://github.com/Xuefeng-Zhu/sco-sheets/tree/0c209f1e941730d907256b4191826dfd1066c1e7) · [Command output](https://github.com/Xuefeng-Zhu/sco-sheets/blob/main/docs/compose-output.txt)

A disposable x86-64 Linux machine used Docker Compose v2.39.4. Sam's containers were stopped first. A separate checkout and Compose project created a fresh SCO database for Sheets. No Google credentials or personal workbook were involved.

1. Clone this repository, check out the tested revision and run `./setup.sh` from the project root. Use root or sudo for the new data directory and sha256sum or shasum to verify the IPM installer.
2. Follow [Run the approval bridge in Compose](https://github.com/Xuefeng-Zhu/sco-sheets#run-the-approval-bridge-in-compose). The bridge became healthy. All 51 quantities from 0 through 50 matched both the count and the set of order IDs returned by SCO.
3. The HTTP test rejected invalid authentication and a changed plan. A 20-pack request for 129 ready orders created Operations issue `66acfb2d-be71-4ea4-b497-7d25cc48aebd`. After the container was recreated, the retry returned the same ID with `reused=True`. SQLite held one issue. The test verified the ID against SCO.
4. The machine was destroyed. The issue belonged only to that disposable database. A new installation will issue a new ID.

## Recalculation in LibreOffice Calc

Run `python3 -m tests.recalculate` with Calc on PATH. The test clears cached formula results on temporary copies of the distributed workbook and reads the calculated outputs. The target stays at 135.

| B6 | C37 | Ready | Gap | B11 result |
| ---: | ---: | ---: | ---: | --- |
| 20 | 18 | 129 | 13 | Golden Oven Bakery |
| 20 | 12 | 129 | 13 | No single supplier |
| 25 | 18 | 131 | 8 | Cocoa Ridge Chocolatiers |
| 33 | 18 | 135 | 0 | No extra call |
