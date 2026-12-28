from pathlib import Path

EDITS = {
    ".gitignore": [
        (
            "# Local tools and logs\n",
            "# Build output\ndist/\n\n# Local tools and logs\n",
        ),
    ],
    "radioforge/__init__.py": [
        ('__version__ = "1.0.0"', '__version__ = "1.1.0"'),
    ],
    "app.py": [
        (
            "from radioforge import __version__, codec, repeaters, serial_link, shortcuts, updater",
            'mimetypes.add_type("image/webp", ".webp")\n\nfrom radioforge import __version__, codec, repeaters, serial_link, shortcuts, updater',
        ),
    ],
    "web/index.html": [
        (
            '    <div class="boot-screen">\n      <div class="boot-mark">OC</div>\n      <div class="boot-text">Starting OpenCPS…</div>\n    </div>',
            '    <div class="boot-screen">\n      <img class="boot-splash" src="/opencps-splash.webp" width="800" height="450" alt="OpenCPS for Linux — Open-Source Radio Programming &amp; Configuration Suite">\n      <div class="boot-text">Starting OpenCPS…</div>\n    </div>',
        ),
    ],
    "web/styles.css": [
        (
            ".boot-screen { min-height: 100vh; display: grid; place-content: center; justify-items: center; gap: 14px; }",
            ".boot-screen { min-height: 100vh; min-height: 100dvh; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 18px; padding: 24px; text-align: center; }\n.boot-splash { display: block; width: 800px; max-width: 100%; height: auto; border-radius: 18px; box-shadow: 0 22px 60px -28px rgba(15, 23, 32, .55); }",
        ),
    ],
    "README.md": [
        (
            "# OpenCPS\n\nA Linux programming tool",
            "![OpenCPS for Linux — Open-Source Radio Programming & Configuration Suite](web/opencps-splash.webp)\n\n# OpenCPS\n\nA Linux programming tool",
        ),
        (
            "Project home: <https://github.com/N4ZXI/OpenCPS> · License: AGPL-3.0 · Current version: 1.0.0\n\n## Requirements",
            "Project home: <https://github.com/N4ZXI/OpenCPS> · License: AGPL-3.0 · Current version: 1.1.0\n\n## Install (single-file installer)\n\nDownload the installer from the [latest release](https://github.com/N4ZXI/OpenCPS/releases/latest):\n\n- **Installer file:** `OpenCPS-1.1.0-installer.run`\n\nInstall for your user, with no administrator rights:\n\n1. Download `OpenCPS-1.1.0-installer.run`.\n2. If your browser removes the execute permission, right-click the file, open **Properties → Permissions**, and enable **Allow executing file as program**. You can also skip this step.\n3. Double-click the file and choose **Run**, or run `bash OpenCPS-1.1.0-installer.run`.\n\nThe installer sets up OpenCPS in `~/.local/share/OpenCPS`, adds **OpenCPS** to the applications menu, and installs the `opencps` command in `~/.local/bin`. It bundles `pyserial`, so you do not need `pip install`. When you install again, it keeps `backups/`, `saved/` and `data/`.\n\nTo install in another folder: `bash OpenCPS-1.1.0-installer.run --dir /path/to/OpenCPS`.\n\nStart **OpenCPS** from the applications menu, or run `opencps` (or `~/.local/share/OpenCPS/opencps`). Self-update in **Settings → Updates** works with the installed copy.\n\n## Requirements",
        ),
        (
            "## Start\n\n```bash\npython3 -m pip install -r requirements.txt\npython3 app.py\n```",
            "## Start from source\n\n```bash\npython3 -m pip install -r requirements.txt\npython3 app.py\n```",
        ),
        (
            "| `radioforge/updater.py` | GitHub release check, download, safe install and rollback copy. |\n| `web/` | Browser UI (HTML, CSS and JavaScript; no build step). |",
            "| `radioforge/updater.py` | GitHub release check, download, safe install and rollback copy. |\n| `web/` | Browser UI (HTML, CSS and JavaScript; no build step). |\n| `web/opencps-splash.webp` | OpenCPS banner for the README and opening splash. |\n| `packaging/` | Build script and template for the single-file installer (`python3 packaging/build_installer.py`). |",
        ),
    ],
    "CHANGELOG.md": [
        (
            "## [1.0.0] - 2026-12-28",
            "## [1.1.0] - 2026-12-28\n\n### Added\n\n- Opening splash with the OpenCPS graphic at half size, centered on the screen,\n  that stays for at least 4 seconds while the app loads.\n- Single-file Linux installer `OpenCPS-1.1.0-installer.run`: installs into\n  `~/.local/share/OpenCPS`, bundles `pyserial`, adds an applications-menu\n  launcher and the `opencps` command. Build files in `packaging/`.\n- OpenCPS banner graphic at the top of `README.md`.\n\n## [1.0.0] - 2026-12-28",
        ),
    ],
}

for name, edits in EDITS.items():
    path = Path(name)
    text = path.read_text(encoding="utf-8")
    for old, new in edits:
        if old not in text:
            raise SystemExit(f"Patch target not found in {name}: {old[:60]!r}")
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")
    print("Patched", name)
