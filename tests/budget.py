"""Run with python3 -m tests.budget. Compare Calc with integer-cent optimization."""
from pathlib import Path
import shutil
import subprocess
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from .recalculate import scenario

QUOTES = [(450, 1500), (520, 2500), (480, 2000), (560, 2600)]


def prices(limits, quotes):
    # Independently enumerate whole pack counts by supplier. Freight applies once.
    cost = {0: 0}
    for limit, (price, freight) in zip(limits, quotes):
        updated = cost.copy()
        for prev, amount in cost.items():
            for n in range(1, limit + 1):
                q = n + prev
                updated[q] = min(updated.get(q, float('inf')), amount + n * price + freight)
        cost = updated
    return cost


def read(book, sheet):
    strings = ["".join(si.itertext()) for si in ET.fromstring(book.read("xl/sharedStrings.xml"))]
    values = {}
    for cell in ET.fromstring(book.read(f"xl/worksheets/sheet{sheet}.xml")).findall(".//{*}c"):
        val = cell.findtext("{*}v")
        assert cell.get("t") != "e", (book.filename, cell.get("r"), val)
        values[cell.get("r")] = strings[int(val)] if cell.get("t") == "s" else val
    return values


def verify(path, inputs):
    with ZipFile(path) as book:
        budget = read(book, 4)
        orders = read(book, 2)
        thresholds = [int(float(orders[f"E{i}"])) for i in range(6, 29)]
    if inputs is None:
        assert budget["H18"] == "1" and not budget.get("D6") and not budget.get("F6"), path
        return
    packs, target, funds, limits, quotes = inputs
    cost = prices(limits, quotes)
    required = max(0, ([0] + thresholds)[target-117] - packs)
    affordable = max(n for n, amount in cost.items() if amount <= funds and n <= required)
    ready = 117 + sum(v <= packs + affordable for v in thresholds)
    bought = max(0, ([0] + thresholds)[ready-117] - packs)
    qty = [int(float(budget[f"F{i}"])) for i in range(13, 17)]
    actual = sum(n * p + (fee if n else 0) for n, (p, fee) in zip(qty, quotes))
    assert all(0 <= n <= cap for n, cap in zip(qty, limits)), path
    assert sum(qty) == bought and actual == cost[bought] <= funds, (path, qty, bought, actual)
    assert round(float(budget["F6"]) * 100) == actual, path
    assert int(float(budget["D6"])) == ready, path
    if required in cost:
        assert round(float(budget["B9"]) * 100) == cost[required], path
    else:
        assert budget["B9"] == "Beyond capacity", path
    added = ready - 117 - sum(v <= packs for v in thresholds)
    assert sum(budget[f"H{i}"] == "Newly ready" for i in range(23, 46)) == added
    if added:
        assert abs(float(budget["G6"]) - actual / 100 / added) < 1e-7
    else:
        assert budget["G6"] == "n.a."


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        out = root / 'out'
        out.mkdir()
        cases = {}

        def case(packs=20, target=135, funds=10000, limits=(8, 18, 12, 10), quotes=QUOTES, bad=None):
            path = root / f"case{len(cases):03}.xlsx"
            plan = {"C6": target, **{f"C{i}": n for i, n in enumerate(limits, 36)}}
            budget = {f"{col}{i}": n / 100 for i, pair in enumerate(quotes, 13)
                      for col, n in zip("CD", pair)}
            if bad:
                (plan if bad[0] == 1 else budget)[bad[1]] = bad[2]
            scenario(path, packs, limits[1], funds / 100,
                     {"sheet1.xml": plan, "sheet4.xml": budget})
            cases[path] = None if bad else (packs, target, funds, limits, quotes)

        for n in range(51):
            case(packs=n)
        for amount in (0, 1, 5099, 5100, 6799, 6800, 7500, 9259, 9260):
            case(funds=amount)
        case(limits=(8,12,12,10))
        case(limits=(0,0,0,0))
        case(target=140, packs=0)
        case(target=117)
        case(quotes=[(0,0)] * 4, funds=0)
        case(quotes=[(500,1000)] * 4)
        case(quotes=[(500,0),(520,0),(480,3000),(20,0)])
        for bad in [(4,"B6",None),(4,"B6",-1),(4,"B6",0.001),(4,"C13",None),
                    (4,"D15",None),(4,"C14",-1),(1,"C37",None),(1,"C36",3.5),
                    (1,"C39",51),(1,"B6",None),(1,"C6",None)]:
            case(bad=bad)

        subprocess.run([shutil.which("soffice") or "libreoffice",
                        "-env:UserInstallation=" + (root / "profile").as_uri(),
                        "--headless", "--convert-to", "xlsx", "--outdir", str(out), *cases],
                       check=True, timeout=240, stdout=subprocess.DEVNULL)
        for path, inputs in cases.items():
            verify(out / path.name, inputs)
        print(f"Verified {len(cases)} recalculated budgets, including all 51 stock inputs.")


if __name__ == "__main__":
    main()
