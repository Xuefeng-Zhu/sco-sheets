import json
import sqlite3
import unittest
from pathlib import Path
from bridge.server import proposal, commit, Conflict, PREFIX


class Approval(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.plan = json.loads(Path("tests/fixtures/20.json").read_text())
        self.body = proposal(self.plan, 135)
        self.issues = []

    def send(self, route, body=None):
        if route == PREFIX+"20":
            return self.plan
        if route == "list_issues":
            return dict(local=True, issues=self.issues)
        self.assertEqual(route, "create_issue")
        self.issues.append(dict(**body, id="one", category="Operations"))
        return dict(id="one", status="open")

    def test_replay(self):
        self.assertFalse(commit(self.body, self.db, self.send)["reused"])
        self.assertTrue(commit(dict(self.body, target=140), self.db, self.send)["reused"])
        self.assertEqual(len(self.issues), 1)

    def test_stale(self):
        for changed in [dict(ready=130),dict(shipment="other"),dict(unlocked=[])]:
            with self.assertRaises(Conflict):
                commit({**self.body, **changed}, self.db, self.send)
        for invalid in [True, 0, -1, 51, 1.2]:
            with self.assertRaises(ValueError):
                commit(dict(self.body, packs=invalid), self.db, self.send)
        self.assertFalse(self.issues)

    def test_lost_response(self):
        def lose(route, body=None):
            result = self.send(route, body)
            if body:
                raise TimeoutError()
            return result
        with self.assertRaises(TimeoutError):
            commit(self.body, self.db, lose)
        self.assertTrue(commit(self.body, self.db, self.send)["reused"])
        self.assertEqual(len(self.issues), 1)

    def test_unknown_outcome(self):
        def offline(route, body=None):
            if body:
                raise TimeoutError()
            return self.send(route)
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
