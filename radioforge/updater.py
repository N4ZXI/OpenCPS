"""Self-update support for OpenCPS.

Updates come from the public GitHub releases of this project.  A release is a
tag such as ``v1.2.3``.  The archive can be a release ZIP asset or the ZIP
archive GitHub builds for the tag.  The installer replaces only program files
(``app.py``, ``radioforge/``, ``web/`` and the top-level docs); radio backups,
saved codeplugs and cached data are kept.  A copy of the replaced program
files is stored under ``data/update-backups/`` as a manual rollback.
"""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

GITHUB_REPO = "N4ZXI/OpenCPS"
GITHUB_RELEASES_URL = f"https://github.com/{GITHUB_REPO}/releases"
DEFAULT_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"

ALLOWED_DOWNLOAD_HOSTS = frozenset({
    "github.com",
    "api.github.com",
    "codeload.github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
})

MAX_ARCHIVE_BYTES = 25 * 1024 * 1024
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 40 * 1024 * 1024

ROOT_FILES = ("app.py", "requirements.txt", "README.md", "CHANGELOG.md", "LICENSE")
UPDATE_DIRS = ("radioforge", "web")
REQUIRED_FILES = ("app.py", "radioforge/__init__.py", "web/index.html", "web/app.js")

_VERSION_RE = re.compile(r"^[vV]?(\d+)\.(\d+)\.(\d+)(?:[-+].*)?$")
_SOURCE_VERSION_RE = re.compile(r'^__version__\s*=\s*["\']([^"\']+)["\']', re.MULTILINE)


class UpdateError(Exception):
    """An update problem with a message that can be shown to the user."""


def parse_version(tag: str) -> tuple[int, int, int]:
    match = _VERSION_RE.match(str(tag or "").strip())
    if not match:
        raise UpdateError(f"Unsupported version number: {tag!r}. Expected a tag like v1.2.3.")
    return tuple(int(part) for part in match.groups())  # type: ignore[return-value]


def is_newer(latest: str, current: str) -> bool:
    return parse_version(latest) > parse_version(current)


def version_from_source(source: str) -> str:
    match = _SOURCE_VERSION_RE.search(source)
    if not match:
        raise UpdateError("The update archive has no version number.")
    return match.group(1)


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _user_agent() -> str:
    try:
        from . import __version__

        return f"OpenCPS/{__version__}"
    except Exception:
        return "OpenCPS"


def check_for_update(current_version: str, api_url: str | None = None, timeout: float = 12.0) -> dict[str, Any]:
    """Ask GitHub for the latest published release and compare versions."""
    url = api_url or os.environ.get("OPENCPS_UPDATE_API_URL") or DEFAULT_API_URL
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": _user_agent(),
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(2_000_000)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise UpdateError("No published GitHub release was found for OpenCPS. Try again after the first release is published.") from exc
        if exc.code in (403, 429):
            raise UpdateError("GitHub's request limit was reached. Wait a few minutes and try again.") from exc
        raise UpdateError(f"GitHub answered with error {exc.code} while checking for updates.") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise UpdateError("Cannot reach GitHub to check for updates. Check the internet connection.") from exc
    try:
        release = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise UpdateError("GitHub sent an invalid answer.") from exc
    if not isinstance(release, dict):
        raise UpdateError("GitHub sent an invalid answer.")

    tag = str(release.get("tag_name") or "").strip()
    if not tag:
        raise UpdateError("The latest GitHub release has no version tag.")
    latest = tag.lstrip("vV")
    parse_version(latest)  # reject tags this tool cannot compare
    current = str(current_version).strip().lstrip("vV")
    available = is_newer(latest, current)

    download_url = ""
    asset_name = ""
    for asset in release.get("assets") or []:
        if not isinstance(asset, dict):
            continue
        name = str(asset.get("name") or "")
        url_value = str(asset.get("browser_download_url") or "")
        if name.lower().endswith(".zip") and url_value:
            download_url = url_value
            asset_name = name
            break
    if not download_url:
        download_url = str(release.get("zipball_url") or "")
        asset_name = f"OpenCPS-{tag}.zip"

    html_url = str(release.get("html_url") or "")
    if not html_url.startswith("https://github.com/"):
        html_url = GITHUB_RELEASES_URL

    return {
        "update_available": available,
        "current_version": current,
        "latest_version": latest,
        "latest_tag": tag,
        "release_name": str(release.get("name") or tag),
        "notes": str(release.get("body") or "").strip(),
        "published_at": str(release.get("published_at") or release.get("created_at") or ""),
        "release_url": html_url,
        "download_url": download_url,
        "asset_name": asset_name,
    }


def download_archive(
    url: str,
    allowed_hosts: set[str] | frozenset[str] | None = None,
    max_bytes: int = MAX_ARCHIVE_BYTES,
    timeout: float = 30.0,
) -> bytes:
    """Download an update ZIP, only from an allowed HTTPS host."""
    parsed = urllib.parse.urlparse(url)
    hosts = ALLOWED_DOWNLOAD_HOSTS if allowed_hosts is None else allowed_hosts
    host = parsed.hostname or ""
    if parsed.scheme == "https":
        pass
    elif parsed.scheme == "http" and allowed_hosts is not None:
        pass  # local test server explicitly allowed by the caller
    else:
        raise UpdateError("The update download link is not a secure web address.")
    if host not in hosts:
        raise UpdateError("The update download link is not a trusted GitHub address.")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": _user_agent(), "Accept": "application/zip, application/octet-stream"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            length = response.headers.get("Content-Length")
            if length and length.isdigit() and int(length) > max_bytes:
                raise UpdateError("The update archive is too large.")
            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = response.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise UpdateError("The update archive is too large.")
                chunks.append(chunk)
            return b"".join(chunks)
    except UpdateError:
        raise
    except urllib.error.HTTPError as exc:
        raise UpdateError(f"The update download failed with error {exc.code}.") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise UpdateError("Cannot download the update from GitHub. Check the internet connection.") from exc


def _update_members(archive: zipfile.ZipFile) -> list[tuple[str, zipfile.ZipInfo]]:
    """Return the allowed files in a release ZIP, without a single top folder."""
    infos = [info for info in archive.infolist() if not info.is_dir()]
    names = [info.filename.replace("\\", "/") for info in infos]
    prefix = ""
    if names and all("/" in name for name in names):
        first_parts = {name.split("/", 1)[0] for name in names}
        if len(first_parts) == 1:
            prefix = first_parts.pop() + "/"

    members: list[tuple[str, zipfile.ZipInfo]] = []
    total = 0
    for info, name in zip(infos, names):
        rel = name[len(prefix):] if prefix and name.startswith(prefix) else name
        parts = rel.split("/")
        if rel.startswith("/") or any(part in ("", ".", "..") for part in parts):
            raise UpdateError("The update archive contains an unsafe file path.")
        top = parts[0]
        allowed = (len(parts) == 1 and rel in ROOT_FILES) or (len(parts) > 1 and top in UPDATE_DIRS)
        if not allowed:
            continue
        if "__pycache__" in parts or rel.endswith(".pyc"):
            continue
        if info.file_size > MAX_FILE_BYTES:
            raise UpdateError(f"The update file {rel} is too large.")
        total += info.file_size
        if total > MAX_UNCOMPRESSED_BYTES:
            raise UpdateError("The update archive is too large after unpacking.")
        members.append((rel, info))
    return members


def install_release_zip(
    data: bytes,
    install_root: str | Path,
    expected_version: str | None = None,
    backup_dir: str | Path | None = None,
    current_version: str | None = None,
) -> dict[str, Any]:
    """Validate an update ZIP and copy its program files over ``install_root``."""
    root = Path(install_root).resolve()
    if not root.is_dir():
        raise UpdateError("The OpenCPS install folder was not found.")
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise UpdateError("The update file is not a valid ZIP archive.") from exc

    with archive:
        members = _update_members(archive)
        names = {rel for rel, _info in members}
        missing = [rel for rel in REQUIRED_FILES if rel not in names]
        if missing:
            raise UpdateError("The update archive is not a complete OpenCPS release (missing " + ", ".join(missing) + ").")
        files: dict[str, bytes] = {}
        for rel, info in members:
            try:
                files[rel] = archive.read(info)
            except (zipfile.BadZipFile, RuntimeError, OSError) as exc:
                raise UpdateError(f"The update file {rel} could not be read from the archive.") from exc

    try:
        source_version = version_from_source(files["radioforge/__init__.py"].decode("utf-8", "replace"))
        if expected_version is not None and parse_version(source_version) != parse_version(expected_version):
            raise UpdateError(f"The update archive contains version {source_version}, not {expected_version}.")
    except UnicodeDecodeError as exc:
        raise UpdateError("The update archive has an unreadable version file.") from exc

    # Catch a broken Python release before it replaces working files.
    for rel, content in files.items():
        if rel.endswith(".py"):
            try:
                compile(content, rel, "exec")
            except SyntaxError as exc:
                raise UpdateError(f"The update has a syntax error in {rel}: {exc.msg}") from exc

    # Keep a copy of the program files that this update replaces.
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    base_backup = Path(backup_dir) if backup_dir is not None else root / "data" / "update-backups"
    backup_path = base_backup / f"{stamp}-from-v{current_version or 'unknown'}"
    backed_up = 0
    for existing in root.rglob("*"):
        if not existing.is_file():
            continue
        rel = existing.relative_to(root).as_posix()
        parts = rel.split("/")
        allowed = (len(parts) == 1 and rel in ROOT_FILES) or (len(parts) > 1 and parts[0] in UPDATE_DIRS)
        if not allowed or "__pycache__" in parts or rel.endswith(".pyc"):
            continue
        destination = backup_path / rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(existing, destination)
        backed_up += 1

    for rel, content in sorted(files.items()):
        target = (root / rel).resolve()
        if target != root and root not in target.parents:
            raise UpdateError("The update archive contains an unsafe file path.")
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(target.name + f".update-{os.getpid()}.tmp")
        temporary.write_bytes(content)
        os.replace(temporary, target)

    return {
        "installed_version": source_version,
        "files": len(files),
        "backup": str(backup_path) if backed_up else "",
        "backed_up_files": backed_up,
    }


class UpdateService:
    """Runs update checks and installs in the background for the web API."""

    def __init__(
        self,
        install_root: str | Path,
        current_version: str,
        restart_fn: Callable[[], None] | None = None,
        api_url: str | None = None,
        allowed_download_hosts: set[str] | frozenset[str] | None = None,
        backup_dir: str | Path | None = None,
    ) -> None:
        self.install_root = Path(install_root)
        self.current_version = str(current_version).strip().lstrip("vV")
        self.restart_fn = restart_fn
        self.api_url = api_url
        self.allowed_download_hosts = allowed_download_hosts
        self.backup_dir = Path(backup_dir) if backup_dir is not None else None
        self._lock = threading.RLock()
        self._busy = False
        self._installing = False
        self.state = self._base_state("idle", "Press Check for updates to look for a new release.")

    def _base_state(self, status: str, message: str, **extra: Any) -> dict[str, Any]:
        state: dict[str, Any] = {
            "status": status,
            "message": message,
            "current_version": self.current_version,
            "latest_version": "",
            "update_available": False,
            "release_url": "",
            "notes": "",
            "published_at": "",
            "checked_at": "",
            "installed_version": "",
            "backup": "",
            "error": "",
        }
        state.update(extra)
        return state

    def status(self) -> dict[str, Any]:
        with self._lock:
            return dict(self.state)

    def _set(self, status: str, message: str, **extra: Any) -> dict[str, Any]:
        with self._lock:
            self.state.update(status=status, message=message, error="", **extra)
            return dict(self.state)

    def check(self) -> dict[str, Any]:
        with self._lock:
            if self._busy:
                return dict(self.state)
            self._busy = True
            self.state = self._base_state("checking", "Checking GitHub for the latest release…")
        try:
            release = check_for_update(self.current_version, api_url=self.api_url)
            available = bool(release["update_available"])
            message = (
                f"Version {release['latest_version']} is available."
                if available
                else f"You have the latest version (v{release['latest_version']})."
            )
            with self._lock:
                self.state = self._base_state(
                    "update_available" if available else "up_to_date",
                    message,
                    latest_version=release["latest_version"],
                    update_available=available,
                    release_url=release["release_url"],
                    notes=release["notes"],
                    published_at=release["published_at"],
                    checked_at=_now(),
                )
                return dict(self.state)
        except Exception as exc:  # UpdateError and unexpected network errors
            with self._lock:
                self.state = self._base_state("error", str(exc), error=str(exc), checked_at=_now())
                return dict(self.state)
        finally:
            with self._lock:
                self._busy = False

    def install_in_progress(self) -> bool:
        with self._lock:
            return self._installing

    def start_install(self) -> dict[str, Any]:
        with self._lock:
            if self._busy:
                raise UpdateError("An update check or install is already running.")
            self._busy = True
            self._installing = True
            self.state = self._base_state("checking", "Checking GitHub for the latest release…")
            initial = dict(self.state)
        try:
            thread = threading.Thread(target=self._install_worker, name="opencps-update", daemon=True)
            thread.start()
        except Exception:
            with self._lock:
                self._busy = False
                self._installing = False
            raise
        return initial

    def _install_worker(self) -> None:
        try:
            release = check_for_update(self.current_version, api_url=self.api_url)
            shared = {
                "latest_version": release["latest_version"],
                "update_available": bool(release["update_available"]),
                "release_url": release["release_url"],
                "notes": release["notes"],
                "published_at": release["published_at"],
                "checked_at": _now(),
            }
            if not release["update_available"]:
                self._set("up_to_date", f"You have the latest version (v{release['latest_version']}).", **shared)
                return
            latest = release["latest_version"]
            self._set("downloading", f"Downloading OpenCPS v{latest} from GitHub…", **shared)
            data = download_archive(release["download_url"], allowed_hosts=self.allowed_download_hosts)
            self._set("installing", f"Installing OpenCPS v{latest}…", **shared)
            result = install_release_zip(
                data,
                self.install_root,
                expected_version=latest,
                backup_dir=self.backup_dir,
                current_version=self.current_version,
            )
            self._set(
                "restarting",
                "Update installed. Restarting OpenCPS…",
                installed_version=result["installed_version"],
                backup=result["backup"],
                **shared,
            )
            if self.restart_fn is not None:
                time.sleep(1.2)
                self.restart_fn()
            else:
                self._set("done", "Update installed. Restart OpenCPS to use the new version.", installed_version=result["installed_version"], backup=result["backup"], **shared)
        except Exception as exc:
            with self._lock:
                self.state.update(status="error", message=str(exc), error=str(exc))
        finally:
            with self._lock:
                self._installing = False
                self._busy = False
