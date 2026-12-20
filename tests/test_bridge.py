import json
import os
from types import SimpleNamespace
from unittest.mock import patch
import sqlite3
import tempfile
import unittest
from pathlib import Path
from bridge.server import proposal, commit, Conflict, PREFIX, read_offers


class Approval(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.plan = json.loads(Path("tests/fixtures/20.json").read_text())
        self.body = proposal(self.plan, 135, [8,18,12,10], self.send)
        self.issues = []
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.feed = Path(temp.name) / "current-offers.csv"
        self.deliver(self.body["capacity"])
        defaults = patch("bridge.server.DEFAULT_OFFERS", self.feed)
        defaults.start()
        self.addCleanup(defaults.stop)
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("SHEETS_OFFERS_FILE", None)

    def deliver(self, limits):
        rows = Path("data/capacity.csv").read_text().splitlines()
        for i, limit in enumerate(limits, start=1):
            parts = rows[i].split(",")
            parts[2] = str(limit)
            rows[i] = ",".join(parts)
        self.feed.write_text("\n".join(rows) + "\n")

    def test_default_feed_required_before_any_sco_call(self):
        def no_request(*args):
            self.fail("SCO called before the capacity check")
        self.feed.unlink()
        with self.assertRaisesRegex(Conflict, "Cannot verify"):
            commit(self.body, self.db, no_request)
        self.deliver([8, 19, 12, 10])
        with self.assertRaisesRegex(Conflict, "offers changed"):
            commit(self.body, self.db, no_request)
        duplicate = self.feed.read_text().replace("supplier,", "extra_packs,", 1)
        self.feed.write_text(duplicate)
        with self.assertRaisesRegex(Conflict, "Cannot verify"):
            commit(self.body, self.db, no_request)
        self.assertFalse(self.issues)

    def send(self, route, body=None):
        if route == "rank":
            # Execute the Embedded Python body with receipt counts in place of IRIS.
            src = Path("iris/ScoSheets/Capacity.cls").read_text().split("[ Language = python ]\n{\n")[1].split("\n}")[0]
            rows = [(c["supplier"],1000,round(10*c["on_time_pct"])) for c in self.plan["calls"]]
            ns = {}
            with patch.dict("sys.modules", iris=SimpleNamespace(sql=SimpleNamespace(exec=lambda sql: rows))):
                exec("def rank(request):\n"+src,ns)
                return json.loads(ns["rank"](json.dumps(body)))
        if route == PREFIX + str(self.plan["extra_packs"]):
            return self.plan
        if route == "list_issues":
            return dict(local=True, issues=self.issues)
        self.assertEqual(route, "create_issue")
        self.issues.append(dict(**body, id="one", category="Operations"))
        return dict(id="one", status="open")

    def test_replay(self):
        self.assertFalse(commit(self.body, self.db, self.send)["reused"])
        self.deliver([8,19,12,10])
        self.assertTrue(commit(dict(self.body, capacity=[8,19,12,10]), self.db, self.send)["reused"])
        self.assertEqual(len(self.issues), 1)

    def test_capacity(self):
        self.plan["calls"].reverse()
        commit(self.body, self.db, self.send)
        self.assertIn("Golden Oven Bakery (SUP-0002) for 13 extra", self.issues[0]["description"])
        for k, qty in enumerate([13,18,12,10]):
            caps = [0] * 4
            caps[k] = max(qty, 13)
            choice = proposal(self.plan, 135, caps, self.send)
            self.assertEqual(choice["supplier"], ["SUP-0003","SUP-0002","SUP-0004","SUP-0005"][k])
            self.deliver(caps)
            commit(choice, self.db, self.send)
        self.assertEqual(len(self.issues), 4)
        self.deliver(self.body["capacity"])
        for change in [dict(supplier="SUP-0003"), dict(extra=12), dict(target=130),
                       dict(capacity=[8,12,12,10]), dict(target=129)]:
            with self.assertRaises(Conflict):
                commit({**self.body, **change}, self.db, self.send)
        for bad in [[8,True,12,10], [8,51,12,10], [8], None]:
            with self.assertRaises(ValueError):
                commit(dict(self.body,capacity=bad), self.db, self.send)
        self.assertEqual(len(self.issues), 4)

    def test_delivered_offers_change_the_approval(self):
        # Replay the files at the approval inbox without starting a production.
        baseline = Path("data/capacity.csv").read_text()
        with tempfile.TemporaryDirectory() as tmp:
            feed = Path(tmp) / "current-offers.csv"
            with patch.dict("os.environ", SHEETS_OFFERS_FILE=str(feed)):
                feed.write_text(baseline)
                original = proposal(self.plan, 135, read_offers(feed), self.send)
                self.assertEqual((original["supplier"], original["extra"]), ("SUP-0002", 13))

                # A second delivery arrives after the operator opened the dialog.
                incoming = feed.with_name("next.csv")
                incoming.write_text(baseline.replace(",18,", ",12,"))
                incoming.replace(feed)
                with self.assertRaisesRegex(Conflict, "offers changed"):
                    commit(original, self.db, lambda *_: self.fail("Unexpected SCO request"))
                limits = read_offers(feed)
                self.assertEqual(limits, [8, 12, 12, 10])
                with self.assertRaisesRegex(Conflict, "No single-supplier"):
                    proposal(self.plan, 135, limits, self.send)
                self.assertFalse(self.issues)

                # The same reduced offers support a different call at 25 usable packs.
                self.plan = json.loads(Path("tests/fixtures/25.json").read_text())
                revised = proposal(self.plan, 135, limits, self.send)
                self.assertEqual((revised["supplier"], revised["extra"]), ("SUP-0003", 8))
                self.assertFalse(commit(revised, self.db, self.send)["reused"])
                self.assertTrue(commit(revised, self.db, self.send)["reused"])
                self.assertEqual(len(self.issues), 1)
                self.assertIn("Cocoa Ridge Chocolatiers (SUP-0003) for 8 extra",
                              self.issues[0]["description"])

    def test_supplier_update_during_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            feed = Path(tmp)/"latest.csv"
            original = Path("data/capacity.csv").read_text()
            with patch.dict("os.environ", SHEETS_OFFERS_FILE=str(feed)):
                for bad in [None, original*2, original.replace(",18,",",99,"),
                            original.replace("12-14","12-15"), "invalid"]:
                    if bad is not None:
                        feed.write_text(bad)
                    with self.assertRaises(Conflict):
                        commit(self.body, self.db, self.send)
                feed.write_text(original)
                def change(route, body=None):
                    if route == "list_issues":
                        feed.write_text(original.replace(",18,",",12,"))
                    return self.send(route, body)
                with self.assertRaisesRegex(Conflict, "offers changed"):
                    commit(self.body, self.db, change)
                self.assertFalse(self.issues)
                feed.write_text(original)
                self.assertFalse(commit(self.body, self.db, self.send)["reused"])

    def test_stale(self):
        for changed in [dict(ready=130),dict(shipment="other"),dict(unlocked=[])]:
            with self.assertRaises(Conflict):
                commit({**self.body, **changed}, self.db, self.send)
        for invalid in [True, -1, 51, 1.2]:
            with self.assertRaises(ValueError):
                commit(dict(self.body, packs=invalid), self.db, self.send)
        self.assertFalse(self.issues)

    def test_lost_response(self):
        def lose(route, body=None):
            result = self.send(route, body)
            if route == "create_issue":
                raise TimeoutError()
            return result
        with self.assertRaises(TimeoutError):
            commit(self.body, self.db, lose)
        self.assertTrue(commit(self.body, self.db, self.send)["reused"])
        self.assertEqual(len(self.issues), 1)

    def test_unknown_outcome(self):
        def offline(route, body=None):
            if route == "create_issue":
                raise TimeoutError()
            return self.send(route, body)
        with self.assertRaises(TimeoutError):
            commit(self.body, self.db, offline)
        with self.assertRaises(Conflict):
            commit(self.body, self.db, self.send)
        self.assertFalse(self.issues)

    def test_failed_lookup_is_retryable(self):
        def offline(route, body=None):
            if route == "list_issues":
                raise TimeoutError()
            return self.send(route, body)
        with self.assertRaises(TimeoutError):
            commit(self.body, self.db, offline)
        self.assertEqual(self.db.execute("SELECT count(*) FROM requests").fetchone()[0], 0)
        self.assertFalse(commit(self.body, self.db, self.send)["reused"])
        self.assertTrue(commit(self.body, self.db, self.send)["reused"])
        self.assertEqual(len(self.issues), 1)

    def test_read_only_then_local(self):
        def readonly(route, body=None):
            return {"local":False} if route=="list_issues" else self.send(route, body)
        with self.assertRaisesRegex(Conflict, "local SCO"):
            commit(self.body, self.db, readonly)
        self.assertFalse(commit(self.body, self.db, self.send)["reused"])
        self.assertEqual(len(self.issues), 1)
