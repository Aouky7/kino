import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "kino" / "sync-market.py"


def write_plugin(path: Path, plugin_id: str, version: str) -> None:
    meta = {
        "pluginId": plugin_id,
        "pluginVersion": version,
        "guardSha256": "g" * 64,
        "compatibility": {"hostApiMin": 1, "hostApiMax": 1},
    }
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("plugin.json", json.dumps(meta))


class SyncMarketTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.market = root / "market"
        self.assets = root / "assets"
        self.market.mkdir()
        self.assets.mkdir()
        (self.market / "packages").mkdir()
        catalog = {
            "schemaVersion": 1,
            "name": "test",
            "updatedAt": "2026-01-01T00:00:00Z",
            "entries": [
                {
                    "id": "host",
                    "kind": "host",
                    "versions": [{
                        "version": "1.0.0",
                        "abi": "all",
                        "url": "https://raw.githubusercontent.com/Aouky7/kino-market/main/packages/Koreplay_Mobile_release-universal.apk",
                        "size": 1,
                        "sha256": "old",
                        "publishedAt": "2026-01-01T00:00:00Z",
                        "versionCode": 1000000,
                    }],
                },
                {
                    "id": "demo",
                    "kind": "plugin",
                    "versions": [{
                        "version": "1.0.0",
                        "abi": "arm64-v8a",
                        "url": "https://raw.githubusercontent.com/Aouky7/kino-market/main/packages/demo-arm64-v8a.koreplugin",
                        "size": 1,
                        "sha256": "old",
                        "publishedAt": "2026-01-01T00:00:00Z",
                        "minHostApi": 1,
                        "maxHostApi": 1,
                        "guardSha256": "old",
                    }],
                },
            ],
        }
        (self.market / "catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
        self.apk = self.assets / "Koreplay_Mobile_release-universal.apk"
        self.apk.write_bytes(b"host")
        write_plugin(self.assets / "demo-arm64-v8a.koreplugin", "demo", "1.0.1")

    def tearDown(self):
        self.tmp.cleanup()

    def run_sync(self, version="1.0.0"):
        return subprocess.run(
            [
                sys.executable, str(SCRIPT),
                "--market-dir", str(self.market),
                "--assets", str(self.assets),
                "--apk", str(self.apk),
                "--version", version,
            ],
            check=True,
            capture_output=True,
            text=True,
        )

    def test_updates_catalog_and_is_idempotent(self):
        first = self.run_sync()
        self.assertIn("kino-market updated", first.stdout)
        catalog = json.loads((self.market / "catalog.json").read_text(encoding="utf-8"))
        host = catalog["entries"][0]["versions"][0]
        demo = catalog["entries"][1]["versions"][0]
        self.assertEqual(host["sha256"], hashlib.sha256(b"host").hexdigest())
        self.assertEqual(demo["version"], "1.0.1")
        self.assertEqual(demo["guardSha256"], "g" * 64)
        self.assertTrue((self.market / "packages" / "demo-arm64-v8a.koreplugin").is_file())

        before = (self.market / "catalog.json").read_text(encoding="utf-8")
        second = self.run_sync()
        self.assertIn("already up to date", second.stdout)
        self.assertEqual(before, (self.market / "catalog.json").read_text(encoding="utf-8"))

    def test_python_311_requires_new_host_without_restricting_other_plugins(self):
        path = self.market / "catalog.json"
        catalog = json.loads(path.read_text(encoding="utf-8"))
        versions = []
        for abi in ("arm64-v8a", "armeabi-v7a"):
            versions.append({"abi": abi})
            with zipfile.ZipFile(self.assets / f"python-{abi}.koreplugin", "w") as archive:
                archive.writestr("plugin.json", json.dumps({
                    "pluginId": "python", "pluginVersion": "1.0.12", "guardSha256": "a" * 64,
                    "compatibility": {"hostApiMin": 1, "hostApiMax": 1, "pluginApi": 2},
                }))
        catalog["entries"].append({"id": "python", "kind": "plugin", "versions": versions})
        path.write_text(json.dumps(catalog), encoding="utf-8")
        self.run_sync("2.1.7")
        entries = json.loads(path.read_text(encoding="utf-8"))["entries"]
        self.assertNotIn("minHostVersion", entries[1]["versions"][0])
        self.assertEqual([v["minHostVersion"] for v in entries[2]["versions"]], ["2.1.7", "2.1.7"])
        self.assertIn("already up to date", self.run_sync("2.1.7").stdout)

    def test_rejects_package_missing_from_catalog(self):
        write_plugin(self.assets / "extra-arm64-v8a.koreplugin", "extra", "1.0.0")
        failed = subprocess.run(
            [
                sys.executable, str(SCRIPT),
                "--market-dir", str(self.market),
                "--assets", str(self.assets),
                "--apk", str(self.apk),
                "--version", "1.0.0",
            ],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("not present in catalog.json", failed.stderr)


if __name__ == "__main__":
    unittest.main()
