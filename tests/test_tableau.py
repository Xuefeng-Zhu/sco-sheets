"""The extract is a faithful replay of the planner, including the capacity override."""
import csv
import unittest
from bi.export import ROOT, scenarios


class TableauTest(unittest.TestCase):
    def test_export_and_decisions(self):
        with (ROOT / "bi/Decisions.csv").open() as source:
            reader = csv.reader(source)
            next(reader)
            rows = list(reader)
        self.assertEqual(rows, [list(map(str, r)) for r in scenarios()])
        cases = {(case, int(n)): (int(ready), int(gap), action)
                 for case, n, ready, gap, action, waiting in rows}
        self.assertEqual(len(cases), 102)
        for case, n, ready, gap, action, waiting in rows:
            self.assertEqual(int(ready) + int(waiting), 140)
            self.assertEqual(int(gap), max(0, 33 - int(n)))
        high = "Golden Oven · 18 packs"
        low = "Golden Oven · 12 packs"
        self.assertEqual(cases[high, 20], (129, 13, "Golden Oven Bakery"))
        self.assertEqual(cases[low, 20], (129, 13, "Split needed"))
        self.assertEqual(cases[high, 25], (131, 8, "Cocoa Ridge Chocolatiers"))
        self.assertEqual(cases[high, 33], (135, 0, "Target covered"))
        for n in range(51):
            self.assertEqual(cases[high, n][:2], cases[low, n][:2])
