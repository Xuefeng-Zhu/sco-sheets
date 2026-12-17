"""Single-site approval bridge. Run behind HTTPS on the local SCO host."""
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import Request, HTTPRedirectHandler, build_opener

SITE = "LOC-WARE-001"
ROOT = "http://127.0.0.1:52773/rush/api/"
PREFIX = "simulate_replenishment?strategy=most_orders&extra_packs="


class Conflict(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def sco(route, body=None):
    login = "superuser:" + os.environ["SCO_PASSWORD"]
    headers = {"Authorization": "Basic " + base64.b64encode(login.encode()).decode(),
               "Content-Type": "application/json"}
    req = Request(ROOT + route, data=json.dumps(body).encode() if body else None, headers=headers)
    with build_opener(NoRedirect).open(req, timeout=15) as response:
        result = json.load(response)
    if "error" in result:
        raise Conflict("SCO rejected the request")
    return result


def proposal(plan, target):
    """Only accept this contest horizon and the protected maximum-count policy."""
    if (plan["today"], plan["ship_by"], plan["location"], plan["product"],
        plan["basis"], plan["strategy"], plan["hold_lot"], plan["orders"],
        plan["gap"], plan["baseline_blocked"]) != (
            "2026-12-11", "2026-12-14", SITE, "PART001", "committed",
            "most_orders", "", 140, 50, 23):
        raise Conflict("Unexpected planning snapshot")
    call = plan["calls"][0]
    if (call["supplier"] != "SUP-0003" or call["packs"] < plan["extra_packs"]
            or plan["ready"] != 117 + len(plan["unlocked"]) or plan["newly_blocked"]):
        raise Conflict("Review supplier and commitments again")
    return dict(packs=plan["extra_packs"], target=target, ready=plan["ready"],
                shipment=call["shipment"], unlocked=sorted(x["id"] for x in plan["unlocked"]))


def commit(payload, db, send=sco):
    if not isinstance(payload, dict):
        raise ValueError()
    packs, target = payload.get("packs"), payload.get("target")
    if (type(packs) is not int or not 1 <= packs <= 50 or type(target) is not int
            or not 117 <= target <= 140 or type(payload.get("ready")) is not int):
        raise ValueError()
    expected = proposal(send(PREFIX + str(packs)), target)
    if expected != payload:
        raise Conflict("Plan changed. Refresh and review again.")
    # A target is a planning aid. Changing it alone must not duplicate a call.
    fingerprint = {k: v for k, v in expected.items() if k != "target"}
    key = hashlib.sha256(json.dumps(fingerprint, sort_keys=True).encode()).hexdigest()[:20]
    description = (f"SCO Sheets {key} | Call Cocoa Ridge re {expected['shipment'][:8]}. "
                   f"Confirm {packs} PART001 by Dec 14 for {expected['ready']}/140 orders.")
    db.execute("CREATE TABLE IF NOT EXISTS requests (ref TEXT PRIMARY KEY, issue TEXT)")
    # A failed read must not consume the one opportunity to POST. Recheck
    # after the lookup in case another worker acquired the key meanwhile.
    known = db.execute("SELECT issue FROM requests WHERE ref=?", (key,)).fetchone()
    if known and known[0]:
        return {"id": known[0], "reused": True}
    issues = send("list_issues")
    if not issues.get("local"):
        raise Conflict("Write-enabled local SCO required")
    matches = [i["id"] for i in issues["issues"] if i["location"] == SITE
               and i["category"] == "Operations" and i["description"] == description]
    if len(matches) > 1 or (matches and not matches[0]):
        raise Conflict("Ambiguous issue lookup. Reconcile in SCO before retrying.")
    # Commit the reservation before a potentially ambiguous network write.
    with db:
        fresh = db.execute("INSERT OR IGNORE INTO requests VALUES (?,NULL)", (key,)).rowcount
        known = db.execute("SELECT issue FROM requests WHERE ref=?", (key,)).fetchone()[0]
    if known:
        return {"id": known, "reused": True}
    if matches:
        uid = matches[0]
    elif not fresh:
        raise Conflict("Unconfirmed write. Reconcile in SCO before retrying.")
    else:
        reply = send("create_issue", dict(location=SITE, description=description))
        if reply.get("status") != "open" or not reply.get("id"):
            raise Conflict("Check SCO before retrying")
        uid = reply["id"]
    with db:
        db.execute("UPDATE requests SET issue=? WHERE ref=?", (uid, key))
    return {"id": uid, "reused": bool(matches)}


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, result):
        payload = json.dumps(result).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self):
        if self.path != "/approve":
            return self.respond(404, {})
        if not hmac.compare_digest(self.headers.get("Authorization", "").encode(),
                                   ("Bearer " + os.environ["SHEETS_TOKEN"]).encode()):
            return self.respond(401, {})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096 or self.headers.get_content_type() != "application/json":
                raise ValueError()
            data = json.loads(self.rfile.read(length))
        except ValueError:
            return self.respond(400, {})
        try:
            result = commit(data, self.server.db)
        except ValueError:
            return self.respond(400, {})
        except Conflict as exc:
            return self.respond(409, {"error": str(exc)})
        except Exception:
            return self.respond(502, {"error": "Check SCO before retrying"})
        self.respond(200, result)


if __name__ == "__main__":
    if len(os.environ.get("SHEETS_TOKEN", "")) < 32 or not os.environ.get("SCO_PASSWORD"):
        raise SystemExit("Set a random SHEETS_TOKEN of at least 32 characters and SCO_PASSWORD")
    os.umask(0o077)
    state = Path(__file__).resolve().parents[1] / ".runtime"
    state.mkdir(exist_ok=True)
    with HTTPServer(("127.0.0.1", 8787), Handler) as server:
        server.db = sqlite3.connect(state / "approvals.sqlite")
        server.serve_forever()
