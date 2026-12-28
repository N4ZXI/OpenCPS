#!/usr/bin/env python3
"""Build the single-file OpenCPS installer: dist/OpenCPS-<version>-installer.run.

The installer is a shell script with a gzip-compressed tar payload appended.
It contains the program files, the web UI, and a copy of the pure-Python
pyserial package, so the target computer needs only Python 3.10 or newer.
"""

from __future__ import annotations

import gzip
import hashlib
import io
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from radioforge import __version__  # noqa: E402

INCLUDE_FILES = ("app.py", "requirements.txt", "README.md", "CHANGELOG.md", "LICENSE")
INCLUDE_DIRS = ("radioforge", "web")
SKIP_DIRS = {"__pycache__"}
SKIP_SUFFIXES = (".pyc", ".pyo")


def _skip(path: Path) -> bool:
    return any(part in SKIP_DIRS for part in path.parts) or path.name.endswith(SKIP_SUFFIXES)


def _add_path(tar: tarfile.TarFile, path: Path, arcname: str) -> None:
    if _skip(path):
        return
    tar.add(path, arcname=arcname, recursive=False)
    if path.is_dir():
        for child in sorted(path.iterdir()):
            _add_path(tar, child, f"{arcname}/{child.name}")


def _find_serial() -> tuple[Path, str]:
    try:
        import serial
    except ImportError as exc:
        raise SystemExit("pyserial is not installed. Install it first: python3 -m pip install pyserial") from exc
    package_dir = Path(serial.__file__).resolve().parent
    license_text = "pyserial is distributed under the Python Software Foundation License.\n"
    candidates = [
        Path("/usr/share/doc/python3-serial/copyright"),
        package_dir.parent / f"pyserial-{getattr(serial, 'VERSION', '')}.dist-info" / "LICENSE",
    ]
    for candidate in candidates:
        if candidate.is_file():
            license_text = candidate.read_text(encoding="utf-8", errors="replace")
            break
    return package_dir, license_text


def build() -> Path:
    template = (ROOT / "packaging" / "installer.sh.in").read_text(encoding="utf-8")
    header = template.replace("@VERSION@", __version__)
    if not header.endswith("\n"):
        header += "\n"

    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buffer, mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w") as tar:
            for name in INCLUDE_FILES:
                _add_path(tar, ROOT / name, name)
            for name in INCLUDE_DIRS:
                _add_path(tar, ROOT / name, name)
            serial_dir, serial_license = _find_serial()
            _add_path(tar, serial_dir, "vendor/serial")
            data = serial_license.encode("utf-8")
            info = tarfile.TarInfo("vendor/pyserial-LICENSE.txt")
            info.size = len(data)
            info.mode = 0o644
            info.mtime = 0
            tar.addfile(info, io.BytesIO(data))

    out = ROOT / "dist" / f"OpenCPS-{__version__}-installer.run"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = buffer.getvalue()
    out.write_bytes(header.encode("utf-8") + payload)
    out.chmod(0o755)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"Built {out.relative_to(ROOT)} ({out.stat().st_size:,} bytes)")
    print(f"SHA-256: {digest}")
    return out


if __name__ == "__main__":
    build()
