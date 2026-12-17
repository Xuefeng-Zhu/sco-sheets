# SCO Sheets · December 17 clean installation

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
