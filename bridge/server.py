"""Single-site approval bridge. Run behind HTTPS on the local SCO host."""
import base64
import csv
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
IDS = ("SUP-0003", "SUP-0002", "SUP-0004", "SUP-0005")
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
    url = "http://127.0.0.1:52773/sheets/rank" if route == "rank" else ROOT + route
    req = Request(url, data=json.dumps(body).encode() if body else None, headers=headers)
    with build_opener(NoRedirect).open(req, timeout=15) as response:
        result = json.load(response)
    if "error" in result:
        raise Conflict("SCO rejected the request")
    return result


def proposal(plan, target, capacity, send=sco):
    """Only accept this contest horizon and the protected maximum-count policy."""
    if (plan["today"], plan["ship_by"], plan["location"], plan["product"],
        plan["basis"], plan["strategy"], plan["hold_lot"], plan["orders"],
        plan["gap"], plan["baseline_blocked"]) != (
            "2026-12-11", "2026-12-14", SITE, "PART001", "committed",
            "most_orders", "", 140, 50, 23):
        raise Conflict("Unexpected planning snapshot")
    calls = {c["supplier"]: c for c in plan["calls"]}
    costs = sorted(o["packs"] for o in plan["unlocked"] + plan["blocked_orders"])
    packs = plan["extra_packs"]
    if (len(plan["calls"]) != len(IDS) or set(calls) != set(IDS)
            or plan["ready"] != 117 + len(plan["unlocked"]) or plan["newly_blocked"]
            or len(costs) != 23 or sum(costs) != 50):
        raise Conflict("Review supplier and commitments again")
    ranked = send("rank", dict(packs=packs, target=target, costs=costs, capacity=capacity))
    if ranked["rates"] != [calls[k]["on_time_pct"] for k in IDS]:
        raise Conflict("Delivery history changed. Refresh and review again.")
    extra = max(0, sum(costs[:target - 117]) - packs)
    supplier = ranked["supplier"]
    if (extra != ranked["extra"] or not extra or supplier not in IDS
            or capacity[IDS.index(supplier)] < extra):
        raise Conflict("No single-supplier call to approve")
    return dict(packs=packs, target=target, ready=plan["ready"], extra=extra,
                supplier=supplier, capacity=capacity, shipment=calls[supplier]["shipment"],
                unlocked=sorted(x["id"] for x in plan["unlocked"]))


def read_offers(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != ["supplier_id", "supplier", "extra_packs", "by_date"]:
            raise ValueError("Unexpected supplier offer columns")
        rows = list(reader)
    offers = {}
    for row in rows:
        uid, raw = row["supplier_id"], row["extra_packs"]
        if (None in row or uid not in IDS or uid in offers or row["by_date"] != "2026-12-14"
                or not raw or not raw.isascii() or not raw.isdecimal() or int(raw) > 50):
            raise ValueError("Invalid supplier offer")
        offers[uid] = int(raw)
    if set(offers) != set(IDS):
        raise ValueError("Missing supplier offer")
    return [offers[k] for k in IDS]


DEFAULT_OFFERS = Path(__file__).resolve().parents[1] / ".runtime" / "offers" / "current-offers.csv"


def offers_file():
    return Path(os.environ.get("SHEETS_OFFERS_FILE", DEFAULT_OFFERS))


def check_offers(capacity):
    # Reopen on both checks so an atomic replacement during review is visible.
    try:
        current = read_offers(offers_file())
    except (OSError, KeyError, ValueError, csv.Error) as exc:
        raise Conflict("Cannot verify supplier offers") from exc
    if capacity != current:
        raise Conflict("Supplier offers changed. Review Plan C36:C39.")


def commit(payload, db, send=sco):
    if not isinstance(payload, dict):
        raise ValueError()
    packs, target, capacity = (payload.get(k) for k in ("packs", "target", "capacity"))
    if (type(packs) is not int or not 0 <= packs <= 50 or type(target) is not int
            or not 117 <= target <= 140 or type(payload.get("ready")) is not int
            or type(payload.get("extra")) is not int or type(capacity) is not list
            or len(capacity) != len(IDS) or any(type(c) is not int or not 0 <= c <= 50 for c in capacity)):
        raise ValueError()
    check_offers(capacity)
    plan = send(PREFIX + str(packs))
    expected = proposal(plan, target, capacity, send)
    if expected != payload:
        raise Conflict("Plan changed. Refresh and review again.")
    # Changing a what-if input without changing the actual call is a replay.
    supplier, extra = expected["supplier"], expected["extra"]
    call = next(c for c in plan["calls"] if c["supplier"] == supplier)
    fingerprint = [SITE, plan["ship_by"], plan["product"], supplier, call["shipment"], extra]
    key = hashlib.sha256(json.dumps(fingerprint).encode()).hexdigest()[:20]
    description = (f"SCO Sheets {key} | Call {call['name']} ({supplier}) for "
                   f"{extra} extra PART001 by Dec 14. Ref {call['shipment'][:8]}.")
    if len(description) > 128:
        raise Conflict("Supplier reference too long")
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
    check_offers(capacity)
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
