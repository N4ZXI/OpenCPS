# Changelog

All notable changes to OpenCPS are recorded here. OpenCPS uses
[Semantic Versioning](https://semver.org/): `MAJOR.MINOR.PATCH`.

## [1.1.0] - 2026-12-28

### Added

- Opening splash with the OpenCPS graphic at half size, centered on the screen,
  that stays for at least 4 seconds while the app loads.
- Single-file Linux installer `OpenCPS-1.1.0-installer.run`: installs into
  `~/.local/share/OpenCPS`, bundles `pyserial`, adds an applications-menu
  launcher and the `opencps` command. Build files in `packaging/`.
- OpenCPS banner graphic at the top of `README.md`.

## [1.0.0] - 2026-12-28

First public release.

### Added

- Local browser tool for the Radioddity GD-88 and DB25-D: channels, zones,
  DMR contacts, DMR IDs, RX group lists, scan lists, radio settings and
  shortcut blocks (MURS, GMRS, NOAA Weather, 2 m and 70 cm calling).
- Read and write over the USB programming cable, with checksum verification
  and automatic safety backups in `backups/`. Verified on a real GD-88.
- CSV import/export for channels and contacts, nearby repeater search
  (HearHam and OpenStreetMap Nominatim), and `.bin` / `.json` save and open.
- Self-update in **Settings → Updates**: check the latest public GitHub
  release, download it, verify the archive, back up the current program
  files to `data/update-backups/`, install, and restart. User data in
  `backups/`, `saved/` and `data/` is kept.
- Project version source in `radioforge/__init__.py`, release tags `vX.Y.Z`,
  and this changelog.
- Unit tests for the updater in `tests/test_updater.py`.
- GNU Affero General Public License v3.0 (`LICENSE`).
