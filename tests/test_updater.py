"""Tests for radioforge.updater (no radio, no real GitHub access needed)."""

from __future__ import annotations

import io
import json
import tempfile
import threading
import time
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from radioforge import updater


def make_zip(version: str, *, top: str = "", extra: dict[str, str] | None = None) -> bytes:
    files = {
        "app.py": "# app " + version + "\nprint('ok')\n",
        "radioforge/__init__.py": f'__version__ = "{version}"\n',
        "radioforge/updater.py": "# updater\n",
        "web/index.html": "<!doctype html><title>" + version + "</title>\n",
        "web/app.js": "// app " + version + "\n",
        "web/styles.css": "body {}\n",
        "README.md": "# OpenCPS " + version + "\n",
        "requirements.txt": "pyserial>=3.5\n",
        "LICENSE": "license\n",
    }
    if extra:
        files.update(extra)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, text in files.items():
            archive.writestr(top + name, text)
    return buffer.getvalue()


class FakeReleaseServer:
    """Small local HTTP server that serves one release JSON and one ZIP."""

    def __init__(self, release: dict, archive: bytes) -> None:
        self.release = release
        self.archive = archive
        self.requests: list[str] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args) -> None:  # keep test output clean
                pass

            def do_GET(self) -> None:  # noqa: N802
                outer.requests.append(self.path)
                if self.path == "/latest":
                    body = json.dumps(outer.release).encode("utf-8")
                    ctype = "application/json"
                elif self.path == "/update.zip":
                    body = outer.archive
                    ctype = "application/zip"
                else:
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.server.server_address[1]}"

    def __enter__(self) -> "FakeReleaseServer":
        self.thread.start()
        return self

    def __exit__(self, *_exc) -> None:
        self.server.shutdown()
        self.server.server_close()


class VersionTests(unittest.TestCase):
    def test_version_compare(self) -> None:
        self.assertEqual(updater.parse_version("v1.2.3"), (1, 2, 3))
        self.assertEqual(updater.parse_version("1.10.0"), (1, 10, 0))
        self.assertEqual(updater.parse_version("v2.0.0-rc1"), (2, 0, 0))
        self.assertTrue(updater.is_newer("1.0.1", "1.0.0"))
        self.assertTrue(updater.is_newer("1.10.0", "1.9.9"))
        self.assertFalse(updater.is_newer("1.0.0", "v1.0.0"))
        self.assertFalse(updater.is_newer("0.9.9", "1.0.0"))
        with self.assertRaises(updater.UpdateError):
            updater.parse_version("latest")


class CheckAndDownloadTests(unittest.TestCase):
    def test_check_for_update_uses_zipball_when_no_asset(self) -> None:
        release = {
            "tag_name": "v1.2.0",
            "name": "OpenCPS 1.2.0",
            "body": "Changes",
            "html_url": "https://github.com/N4ZXI/OpenCPS/releases/tag/v1.2.0",
            "published_at": "2026-12-28T00:00:00Z",
            "zipball_url": "https://api.github.com/repos/N4ZXI/OpenCPS/zipball/v1.2.0",
            "assets": [],
        }
        with FakeReleaseServer(release, make_zip("1.2.0")) as server:
            result = updater.check_for_update("1.0.0", api_url=server.base_url + "/latest")
        self.assertTrue(result["update_available"])
        self.assertEqual(result["latest_version"], "1.2.0")
        self.assertEqual(result["download_url"], release["zipball_url"])
        self.assertEqual(result["notes"], "Changes")

    def test_check_prefers_zip_asset_and_handles_up_to_date(self) -> None:
        release = {
            "tag_name": "v1.0.0",
            "body": "",
            "zipball_url": "https://api.github.com/repos/N4ZXI/OpenCPS/zipball/v1.0.0",
            "assets": [{"name": "OpenCPS-1.0.0.zip", "browser_download_url": "https://github.com/N4ZXI/OpenCPS/releases/download/v1.0.0/OpenCPS-1.0.0.zip"}],
        }
        with FakeReleaseServer(release, b"") as server:
            result = updater.check_for_update("1.0.0", api_url=server.base_url + "/latest")
        self.assertFalse(result["update_available"])
        self.assertEqual(result["download_url"], release["assets"][0]["browser_download_url"])

    def test_download_rejects_untrusted_host(self) -> None:
        with self.assertRaises(updater.UpdateError):
            updater.download_archive("https://example.com/update.zip")


class InstallTests(unittest.TestCase):
    def make_install(self, root: Path) -> None:
        (root / "radioforge").mkdir(parents=True)
        (root / "web").mkdir()
        (root / "data").mkdir()
        (root / "backups").mkdir()
        (root / "app.py").write_text("# old app\nprint('old')\n", encoding="utf-8")
        (root / "radioforge" / "__init__.py").write_text('__version__ = "1.0.0"\n', encoding="utf-8")
        (root / "web" / "index.html").write_text("old html\n", encoding="utf-8")
        (root / "web" / "app.js").write_text("// old app\n", encoding="utf-8")
        (root / "README.md").write_text("old readme\n", encoding="utf-8")
        (root / "data" / "cache.json").write_text('{"keep": true}', encoding="utf-8")
        (root / "backups" / "radio.bin").write_bytes(b"radio backup")

    def test_install_updates_program_keeps_user_data_and_makes_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "OpenCPS"
            self.make_install(root)
            archive = make_zip("1.2.0", top="N4ZXI-OpenCPS-abc123/", extra={"web/other.txt": "new"})
            result = updater.install_release_zip(archive, root, expected_version="1.2.0", current_version="1.0.0")
            self.assertEqual(result["installed_version"], "1.2.0")
            self.assertIn('__version__ = "1.2.0"', (root / "radioforge" / "__init__.py").read_text(encoding="utf-8"))
            self.assertIn("1.2.0", (root / "web" / "index.html").read_text(encoding="utf-8"))
            self.assertEqual((root / "data" / "cache.json").read_text(encoding="utf-8"), '{"keep": true}')
            self.assertEqual((root / "backups" / "radio.bin").read_bytes(), b"radio backup")
            backup = Path(result["backup"])
            self.assertTrue((backup / "radioforge" / "__init__.py").is_file())
            self.assertIn('__version__ = "1.0.0"', (backup / "radioforge" / "__init__.py").read_text(encoding="utf-8"))
            self.assertTrue((backup / "web" / "app.js").is_file())
            self.assertFalse((root / ".git").exists())

    def test_install_rejects_wrong_version_missing_files_and_unsafe_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "OpenCPS"
            self.make_install(root)
            with self.assertRaises(updater.UpdateError):
                updater.install_release_zip(make_zip("1.2.0"), root, expected_version="1.3.0")
            # A zip without app.py is not a complete release.
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w") as archive:
                archive.writestr("radioforge/__init__.py", '__version__ = "1.2.0"\n')
            with self.assertRaises(updater.UpdateError):
                updater.install_release_zip(buffer.getvalue(), root, expected_version="1.2.0")
            # A path that escapes the install folder must be refused.
            with self.assertRaises(updater.UpdateError):
                updater.install_release_zip(make_zip("1.2.0", extra={"../escape.txt": "bad"}), root, expected_version="1.2.0")
            # Nothing was overwritten by the failed installs.
            self.assertIn('__version__ = "1.0.0"', (root / "radioforge" / "__init__.py").read_text(encoding="utf-8"))

    def test_service_check_install_and_restart_callback(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "OpenCPS"
            self.make_install(root)
            archive = make_zip("1.1.0", top="N4ZXI-OpenCPS-test/")
            restarted = threading.Event()
            with FakeReleaseServer({}, archive) as server:
                release = {
                    "tag_name": "v1.1.0",
                    "name": "OpenCPS 1.1.0",
                    "body": "Update notes",
                    "html_url": "https://github.com/N4ZXI/OpenCPS/releases/tag/v1.1.0",
                    "published_at": "2026-12-28T00:00:00Z",
                    "assets": [{"name": "OpenCPS-1.1.0.zip", "browser_download_url": server.base_url + "/update.zip"}],
                }
                server.release = release
                service = updater.UpdateService(
                    root,
                    "1.0.0",
                    restart_fn=restarted.set,
                    api_url=server.base_url + "/latest",
                    allowed_download_hosts={"127.0.0.1"},
                )
                checked = service.check()
                self.assertEqual(checked["status"], "update_available")
                self.assertEqual(checked["latest_version"], "1.1.0")
                service.start_install()
                deadline = time.time() + 10
                while time.time() < deadline and not restarted.is_set():
                    time.sleep(0.02)
                self.assertTrue(restarted.is_set(), service.status())
                state = service.status()
                self.assertEqual(state["status"], "restarting")
                self.assertEqual(state["installed_version"], "1.1.0")
                self.assertIn("/update.zip", server.requests)
            self.assertIn('__version__ = "1.1.0"', (root / "radioforge" / "__init__.py").read_text(encoding="utf-8"))
            self.assertTrue((root / "data" / "update-backups").is_dir())


if __name__ == "__main__":
    unittest.main()
