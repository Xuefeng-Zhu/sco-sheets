"""Recalculate the actual exported template with LibreOffice, without touching the original."""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

SOURCE = Path(__file__).resolve().parents[1] / "template" / "SCO-Sheets.xlsx"
CASES = (
    ("baseline", 20, 18, 129, 13, "Golden Oven Bakery"),
    ("capacity", 20, 12, 129, 13, "Split 13 packs"),
    ("partial", 25, 18, 131, 8, "Cocoa Ridge Chocolatiers"),
    ("insufficient", 0, 0, 117, 33, "Capacity short by 3 packs"),
    ("covered", 33, 18, 135, 0, "Target covered. No extra call."),
)


def scenario(path, packs, cap, budget=None, overrides=None):
    with ZipFile(SOURCE) as source, ZipFile(path, "w") as output:
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename.startswith("xl/worksheets/sheet") and entry.filename.endswith(".xml"):
                xml = data.decode()
                updates = {"sheet1.xml": {"B6": packs, "C37": cap},
                           "sheet4.xml": {} if budget is None else {"B6": budget}}
                name = entry.filename.rsplit("/", 1)[-1]
                for ref, value in {**updates.get(name, {}), **(overrides or {}).get(name, {})}.items():
                    pattern = rf'(<(?:x:)?c [^>]*r="{ref}"[^>]*>)(?:<((?:x:)?v)>[^<]*</\2>)'
                    xml, count = re.subn(pattern, lambda m: m[1] + (
                        f"<{m[2]}>{value}</{m[2]}>" if value is not None else ""), xml)
                    assert count == 1, ref
                xml = re.sub(r'(</(?:x:)?f>|<(?:x:)?f [^>]*/>)<(?:x:)?v>[^<]*</(?:x:)?v>', r'\1', xml)
                data = xml.encode()
            output.writestr(entry, data)


def check(path, packs, cap, ready, gap, expected):
    with ZipFile(path) as book:
        plan = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
        strings = ["".join(si.itertext()) for si in ET.fromstring(book.read("xl/sharedStrings.xml"))]
    def read(ref):
        cell = plan.find(f".//{{*}}c[@r='{ref}']")
        value = cell.findtext("{*}v")
        assert cell.get("t") != "e", (ref, value)
        return strings[int(value)] if cell.get("t") == "s" else value
    values = [float(read(key)) for key in ("B6", "C37", "D6", "G6")]
    assert values == [packs, cap, ready, gap], values
    assert expected in read("B11"), read("B11")
    proposed = [int(float(read(f"H{r}"))) for r in range(36,40)]
    assert proposed == {(20,18):[0,13,0,0],(20,12):[8,0,5,0],(25,18):[8,0,0,0],
                        (0,0):[8,0,12,10],(33,18):[0,0,0,0]}[packs,cap], proposed
    if packs == 20:
        assert "127 ready" in read("B10")
        with ZipFile(path) as book:
            orders = ET.fromstring(book.read("xl/worksheets/sheet2.xml"))
        def order_cell(ref):
            cell = orders.find(f".//{{*}}c[@r='{ref}']")
            val = cell.findtext("{*}v")
            return strings[int(val)] if cell.get("t") == "s" else val
        moved = {order_cell(f"B{r}") for r in range(6,29) if order_cell(f"H{r}")=="Moves out"}
        assert moved == {"7e794f03-e6cc-460f-9b90-50519840aaa2", "ee05a91c-f442-4a86-847b-0d0cd7c277d9"}, moved
    print(f"B6={packs} C37={cap} ready={ready} gap={gap} | {read('B11')}")


def main():
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        raise SystemExit("Install LibreOffice Calc and add soffice to PATH")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        out = root / "recalculated"
        out.mkdir()
        files = []
        for name, packs, cap, *_ in CASES:
            files.append(root / (name + ".xlsx"))
            scenario(files[-1], packs, cap)
        subprocess.run([exe, "-env:UserInstallation=" + (root / "profile").as_uri(),
                        "--headless", "--convert-to", "xlsx", "--outdir", str(out), *files],
                       check=True, timeout=90, stdout=subprocess.DEVNULL)
        for name, *args in CASES:
            check(out / (name + ".xlsx"), *args)


if __name__ == "__main__":
    main()
