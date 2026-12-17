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
    ("capacity", 20, 12, 129, 13, "No single supplier covers the gap"),
    ("partial", 25, 18, 131, 8, "Cocoa Ridge Chocolatiers"),
    ("covered", 33, 18, 135, 0, "Target covered. No extra call."),
)


def scenario(path, packs, cap):
    with ZipFile(SOURCE) as source, ZipFile(path, "w") as output:
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename.startswith("xl/worksheets/sheet") and entry.filename.endswith(".xml"):
                xml = data.decode()
                if entry.filename == "xl/worksheets/sheet1.xml":
                    for ref, value in (("B6", packs), ("C37", cap)):
                        pattern = rf'(<c [^>]*r="{ref}"[^>]*><v>)[^<]*(</v>)'
                        xml, count = re.subn(pattern, rf'\g<1>{value}\g<2>', xml)
                        assert count == 1, ref
                xml = re.sub(r'(</f>|<f [^>]*/>)<v>[^<]*</v>', r'\1', xml)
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
