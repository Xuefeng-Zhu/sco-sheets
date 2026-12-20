import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from deploy import sandcovery as deploy

BOX = "sbx_12345678-1234-7123-8123-123456789abc"
HOST = BOX[4:] + "-8788.sandcovery.app"
PREVIEW = {"url": "https://" + HOST + "/?sandcovery_preview=short_lived",
           "port": 8788, "machine_token": "preview_key"}
ENV = b"SCO_PASSWORD=never-export\nSHEETS_TOKEN=" + b"1"*64 + b"\n"


class Deployment(unittest.TestCase):
    def test_private_properties(self):
        values = deploy.properties(BOX, PREVIEW, ENV)
        self.assertEqual(values, {"BRIDGE_URL": "https://" + HOST + "/approve",
                                  "BRIDGE_TOKEN": "preview_key." + "1"*64})

    def test_wrong_host_port_or_key(self):
        for change in [dict(port=52773), dict(machine_token=""), dict(url="https://other.sandcovery.app"),
                       dict(url="https://" + HOST + ".example.org"), dict(url="http://" + HOST)]:
            with self.assertRaises(RuntimeError):
                deploy.properties(BOX, {**PREVIEW, **change}, ENV)
        with self.assertRaises(RuntimeError):
            deploy.properties(BOX, PREVIEW, b"SHEETS_TOKEN=short")

    def test_no_overwrite_or_print(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(deploy, "ROOT", Path(tmp)), \
                patch.object(deploy, "call", side_effect=[PREVIEW, ENV]*2), patch("builtins.print") as out:
            deploy.pair(BOX)
            path = Path(tmp)/".runtime"/(BOX+".json")
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(json.loads(path.read_text()), deploy.properties(BOX, PREVIEW, ENV))
            self.assertNotIn("preview_key", str(out.call_args_list))
            with self.assertRaises(FileExistsError):
                deploy.pair(BOX)

    def test_install_stages_only_required_files(self):
        with patch.object(deploy, "run", return_value="/tmp/sco-sheets.12345678"), \
                patch.object(deploy, "call") as upload:
            deploy.install(BOX)
            self.assertEqual([Path(c.args[3]).name for c in upload.call_args_list],
                             ["setup.sh", "install-ipm.sh", "module.xml", "API.cls", "Capacity.cls", "server.py",
                              "import-offers.sh", "offers.py", "capacity.csv", "install.sh"])
