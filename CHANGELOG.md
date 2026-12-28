# Changelog

All notable changes to OpenCPS are recorded here. OpenCPS uses
[Semantic Versioning](https://semver.org/): `MAJOR.MINOR.PATCH`.

## [Unreleased]

### Changed

- Android builds use one fixed signing key (`android/keystore/opencps-release.jks`)
  for debug and release APKs. A new APK now installs over the old app and keeps
  its backups and other app data. The key and its passwords are documented in
  `README.md` under **Android signing key**.

## [1.2.0] - 2026-12-28

### Added

- Android app (`OpenCPS-1.2.0-android.apk`, Android 8.0 or newer): runs the same
  Python server and web interface in a WebView. It has its own USB serial driver
  for the CH340 cable, so no driver install is needed. Read and write work on the
  tablet without a computer. Source in `android/`.
- **Dot-Frequencies** shortcut block: the 15 VHF and UHF business "dot"
  channels (4 VHF and 11 UHF). The channel list and names match the `DOT-FREQ`
  group on the GD-88.
- New OpenCPS splash graphic, "OpenCPS for Linux/Android", for the desktop
  splash, the Android app and the top of `README.md`.

### Fixed

- Radio write from Android: the app now sends page 1 after the radio's 1.5 s
  setup time and reads the model answer that comes with page 1, instead of
  waiting for a separate banner that the radio does not send. The USB read
  stays open for the whole wait. A write from the tablet now completes and the
  read-back matches the image sent.
- The **Start writing** button is enabled again when a write fails.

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
