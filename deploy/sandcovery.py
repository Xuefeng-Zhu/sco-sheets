"""Deploy, verify or pair SCO Sheets on one caller-selected Sandcovery box."""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
from urllib.parse import urlsplit
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]

# Read directly from both stores. A zero exit must mean a matching open
# Operations issue and ledger entry, even if the caller supplied a stale ID.
VERIFY = """
import sqlite3
from bridge.server import sco, SITE, PREFIX
plan = sco(PREFIX + "20")
issues = sco("list_issues")
if not issues.get("local") or plan["orders"] != 140 or plan["ready"] != 129:
    raise SystemExit("Unexpected SCO demo data or writes disabled")
print("SCO ready. 20 packs unlock", plan["additional_ready"], "orders.")
if wanted:
    db = sqlite3.connect("file:.runtime/approvals.sqlite?mode=ro", uri=True)
    refs = db.execute("SELECT ref FROM requests WHERE issue=?", (wanted,)).fetchall()
    found = [r for r in issues["issues"] if r["id"] == wanted
             and r["category"] == "Operations" and r["location"] == SITE]
    if len(refs) != 1 or len(found) != 1 or not found[0]["description"].startswith(
            "SCO Sheets " + refs[0][0] + " | "):
        raise SystemExit("No matching open issue and receipt on this box")
    print("Verified open Operations issue", wanted, found[0]["description"])
"""


def call(box, command, *args, data=b""):
    result = subprocess.run(
        ["sandcovery", "sandboxes", command, "--sandbox_id", box, *args],
        input=data, capture_output=True, timeout=660)
    if result.returncode:
        raise RuntimeError(f"{command} failed. Check your login and box status.")
    return result.stdout if command == "downloadFile" else json.loads(result.stdout)


def run(box, command):
    result = call(box, "execSandbox", "--timeout_seconds", "600", "--command", command)
    if result["exit_code"]:
        raise RuntimeError("Remote check or setup failed. Inspect the service and /var/log/sco-sheets-setup.log.")
    return result["stdout"].strip()


def install(box):
    stage = run(box, "test ! -e /opt/sco-sheets && test ! -e /opt/sco-sheets-data && "
                     "test -z \"$(docker ps -aq)\" && mktemp -d /tmp/sco-sheets.XXXXXXXX")
    if not re.fullmatch(r"/tmp/sco-sheets\.[a-zA-Z0-9]{8}", stage):
        raise RuntimeError("Expected a private staging directory")
    for name in ("setup.sh", "install-ipm.sh", "module.xml",
                 "iris/ScoSheets/API.cls", "iris/ScoSheets/Capacity.cls", "bridge/server.py",
                 "import-offers.sh", "pyprod/offers.py", "data/capacity.csv", "deploy/install.sh"):
        path = ROOT / name
        call(box, "uploadFile", "--path", stage + "/" + path.name, data=path.read_bytes())
    run(box, f"bash {stage}/install.sh >/var/log/sco-sheets-setup.log 2>&1")


def properties(box, preview, env):
    host = box[4:] + "-8788.sandcovery.app"
    url = urlsplit(preview["url"])
    if (url.scheme, url.netloc, preview["port"]) != ("https", host, 8788):
        raise RuntimeError("Preview does not belong to the selected box and port")
    key = re.search(rb"^SHEETS_TOKEN=([a-f0-9]{64})$", env, re.MULTILINE)
    machine = preview.get("machine_token")
    if not key or not machine or not re.fullmatch(r"[a-zA-Z0-9_-]+", machine):
        raise RuntimeError("Expected both private tokens")
    return {"BRIDGE_URL": "https://" + host + "/approve",
            "BRIDGE_TOKEN": machine + "." + key.group(1).decode()}


def pair(box):
    preview = call(box, "getPortPreview", "--port", "8788")
    env = call(box, "downloadFile", "--path", "/opt/sco-sheets/bridge.env")
    values = properties(box, preview, env)
    directory = ROOT / ".runtime"
    directory.mkdir(mode=0o700, exist_ok=True)
    path = directory / (box + ".json")
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as file:
        json.dump(values, file, indent=2)
    print("Private Script Properties saved to", path)
    print("After pairing, remove this file. Never share it or commit it.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["install", "check", "pair"])
    parser.add_argument("box")
    parser.add_argument("--issue", type=UUID, help="Open issue ID from Approvals, for check only")
    args = parser.parse_args()
    box = args.box
    if not re.fullmatch(r"sbx_[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}", box):
        parser.error("Expected an explicit sandbox ID")
    if args.issue and args.action != "check":
        parser.error("--issue requires check")
    os.umask(0o077)
    info = call(box, "getSandbox")
    if (info["id"], info["status"], info["provider"], info["slug"]) != (
            box, "running", "ec2", "ec2/4x8"):
        raise RuntimeError("Expected the selected running ec2/4x8 box")
    print(box, "expires", info["expires_at"])
    if args.action == "install":
        install(box)
    verify = "wanted = " + repr(str(args.issue) if args.issue else None) + "\n" + VERIFY
    print(run(box, "set -e; systemctl is-active sco-sheets; "
                   "test \"$(curl -s -o /dev/null -w '%{http_code}' -X POST "
                   "http://127.0.0.1:8788/approve)\" = 401; "
                   "cd /opt/sco-sheets; set -a; . ./bridge.env; python3 -B -c " + shlex.quote(verify)))
    if args.action == "pair":
        pair(box)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.TimeoutExpired, ValueError, KeyError) as exc:
        sys.exit(str(exc))
