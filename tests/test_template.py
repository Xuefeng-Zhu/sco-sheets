"""Verify the distributed workbook and the inputs behind both decisions."""
import csv
import posixpath
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures"


class TemplateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ZipFile(ROOT / "template" / "SCO-Sheets.xlsx") as xlsx:
            cls.strings = ["".join(si.itertext()) for si in ET.fromstring(xlsx.read("xl/sharedStrings.xml"))]
            cls.plan = ET.fromstring(xlsx.read("xl/worksheets/sheet1.xml"))
        cls.cells = {c.get("r"): c for c in cls.plan.findall(".//{*}c")}

    def value(self, ref):
        cell = self.cells[ref]
        value = cell.findtext("{*}v")
        return self.strings[int(value)] if cell.get("t") == "s" else value

    def test_lots(self):
        self.assertEqual(self.value("C19"), "Monday")
        self.assertEqual(self.plan.findtext(".//{*}dataValidation[@sqref='C19']/{*}formula1"), '"Friday,Monday"')
        self.assertIn('IF($C$19="Friday",D48,IF($C$19="Monday",D46', self.cells["D22"].findtext("{*}f"))
        for row, suffix in [(46, ""), (48, "-friday")]:
            lot = json.loads((FIX / f"PART004{suffix}.json").read_text())["lot"]
            self.assertEqual(float(self.value(f"D{row}")), lot["quantity"])
            self.assertEqual(self.value(f"F{row}"), lot["id"])

    def test_capacity(self):
        calls = {entry["supplier"]: entry for entry in json.loads((FIX / "base.json").read_text())["calls"]}
        with (ROOT / "data" / "capacity.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual({row["supplier_id"] for row in rows}, set(calls))
        self.assertEqual((self.value("D6"), self.value("G6")), ("129", "13"))
        self.assertIn("MATCH(MAX(G36:G39)", self.cells["B11"].findtext("{*}f"))
        for r, data in enumerate(rows, 36):
            supplier = calls[data["supplier_id"]]
            self.assertEqual(data["by_date"], "2026-12-14")
            self.assertEqual(data["supplier"], supplier["name"])
            self.assertEqual(self.value(f"B{r}"), supplier["name"])
            packs = int(data["extra_packs"])
            self.assertEqual(float(self.value(f"C{r}")), packs)
            rate = supplier["on_time_pct"] / 100 if packs >= 13 else 0
            self.assertAlmostEqual(float(self.value(f"G{r}")), rate)
        self.assertIn("Golden Oven Bakery", self.value("B11"))
        self.assertFalse(any(int(d["extra_packs"]) >= 13 for d in rows if d["supplier_id"] != "SUP-0002"))

    def test_capacity_chart_uses_live_planner_ranges(self):
        with ZipFile(ROOT / "template" / "SCO-Sheets.xlsx") as book:
            # Chart parts can be relative to the drawing or workbook.
            relationships = ET.fromstring(book.read("xl/drawings/_rels/drawing1.xml.rels"))
            target, = [r.get("Target") for r in relationships if r.get("Type").endswith("/chart")]
            part = posixpath.normpath(posixpath.join("/xl/drawings", target))
            chart = ET.fromstring(book.read(part.lstrip("/")))
            drawing = ET.fromstring(book.read("xl/drawings/drawing1.xml"))
        anchor = drawing.find(".//{*}from")
        self.assertEqual((anchor.findtext("{*}col"), anchor.findtext("{*}row")), ("1", "50"))
        for kind, columns in (("barChart", "CH"), ("lineChart", "D")):
            series = chart.findall(".//{*}" + kind + "/{*}ser")
            self.assertEqual(len(series), len(columns))
            for item, col in zip(series, columns):
                self.assertEqual(item.findtext("{*}cat//{*}f"), "Plan!$B$36:$B$39")
                self.assertEqual(item.findtext("{*}val//{*}f"), f"Plan!${col}$36:${col}$39")
        self.assertEqual(len(self.plan.findall(".//{*}drawing")), 1)
