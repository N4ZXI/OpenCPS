![OpenCPS for Linux and Android — Open-Source Radio Programming & Configuration Suite](web/opencps-splash.webp)

# OpenCPS

A Linux and Android programming tool for the **Radioddity GD-88** handheld and its companion mobile radio, the **Radioddity DB25-D**. It runs a small local web server and opens a browser interface. No cloud account or build step is needed.

Project home: <https://github.com/N4ZXI/OpenCPS> · License: AGPL-3.0 · Current version: 1.2.0

## Install (single-file installer)

Download the installer or the Android app from the [latest release](https://github.com/N4ZXI/OpenCPS/releases/latest):

- **Installer file:** `OpenCPS-1.2.0-installer.run`
- **Android app:** `OpenCPS-1.2.0-android.apk`

Install for your user, with no administrator rights:

1. Download `OpenCPS-1.2.0-installer.run`.
2. If your browser removes the execute permission, right-click the file, open **Properties → Permissions**, and enable **Allow executing file as program**. You can also skip this step.
3. Double-click the file and choose **Run**, or run `bash OpenCPS-1.2.0-installer.run`.

The installer sets up OpenCPS in `~/.local/share/OpenCPS`, adds **OpenCPS** to the applications menu, and installs the `opencps` command in `~/.local/bin`. It bundles `pyserial`, so you do not need `pip install`. When you install again, it keeps `backups/`, `saved/` and `data/`.

To install in another folder: `bash OpenCPS-1.2.0-installer.run --dir /path/to/OpenCPS`.

Start **OpenCPS** from the applications menu, or run `opencps` (or `~/.local/share/OpenCPS/opencps`). Self-update in **Settings → Updates** works with the installed copy.

## Requirements

- Linux with a USB programming cable (the GD-88 cable uses a CH340 USB-serial chip).
- Python 3.10 or newer.
- `pyserial` (`python3 -m pip install -r requirements.txt`).
- A modern browser (Chrome, Chromium or Firefox).
- Your user must be able to open the serial port. On most distributions add yourself to the `dialout` group, then log out and in again:
  `sudo usermod -aG dialout "$USER"`

## Start from source

```bash
python3 -m pip install -r requirements.txt
python3 app.py
```

The tool starts at `http://127.0.0.1:8765/` and opens the browser. It listens only on the local computer.

Options:

```bash
python3 app.py --port 8800        # use another port
python3 app.py --no-browser       # do not open a browser
python3 app.py --host 127.0.0.1   # local only (default)
```

On start, the newest radio image in `backups/` is loaded automatically. If there is no backup, a new blank codeplug is shown.

## Versioning and releases

OpenCPS uses Semantic Versioning (`MAJOR.MINOR.PATCH`). Each public release is tagged `vX.Y.Z` on GitHub: <https://github.com/N4ZXI/OpenCPS/releases>. The version number comes from `radioforge/__init__.py`; release notes are in [CHANGELOG.md](CHANGELOG.md). The `main` branch is the stable branch.

### Self-update

Open **Settings → Updates** and press **Check for updates**. OpenCPS asks GitHub for the latest release of `N4ZXI/OpenCPS`.

- If a newer release exists, the release notes and **Download and install** are shown.
- Installing downloads the release archive, checks the version and required files, makes a rollback copy of the program files in `data/update-backups/`, replaces the program files and restarts OpenCPS.
- Radio backups (`backups/`), saved files (`saved/`) and cached data (`data/`) are kept.
- Save your codeplug before installing. Install is refused while a radio transfer runs or while the codeplug has unsaved changes.
- Internet access to GitHub is needed. To test against a different release API, set `OPENCPS_UPDATE_API_URL` before starting the server.

You can also update a git clone by hand with `git pull`, or download a release archive from GitHub and replace the program files. Keep your `backups/`, `saved/` and `data/` folders.

## Android tablet or phone

Download `OpenCPS-1.2.0-android.apk` from the [latest release](https://github.com/N4ZXI/OpenCPS/releases/latest) (Android 8.0 or newer, arm64 and armv7). The app runs the same Python server and web interface inside the app and shows them in a full-screen WebView, with the same opening splash as the desktop app.

**No USB driver install is needed.** The APK contains its own USB serial driver for the CH340 chip in the GD-88 cable (and for CP2102, FTDI and PL2303 cables). Android sees the cable as `Ch34x USB serial`; the app opens it directly with USB host permission.

Install and use:

1. Copy `OpenCPS-1.2.0-android.apk` to the tablet, or run `adb install -r OpenCPS-1.2.0-android.apk`. Allow install from unknown apps if Android asks. To update, install the new APK the same way without uninstalling first: the app's data, including `backups/`, is kept. If Android says the signatures do not match, the APK was signed with another key; see [Android signing key](#android-signing-key).
2. Connect the programming cable to the tablet with a USB-C adapter (the tablet must support USB host).
3. Turn the radio on and leave it on a normal channel, not in a menu.
4. Open **OpenCPS** and press **Read radio**, choose `Ch34x USB serial`, and press **Start reading**.
5. Tap **OK** when Android asks **Allow OpenCPS to access USB Serial?**.
6. If Android asks **Open Meshtastic to handle USB Serial?**, tap **Cancel** and do not tick "Always open". Meshtastic can take the port from OpenCPS.
7. A read takes about 20–40 seconds. A backup is saved in the app's `backups/` folder. **Save a copy** can export files to the tablet's Downloads folder.
8. To write, tap **Write radio**, tick the confirmation box and press **Start writing**. The app saves a safety copy in `backups/` first and checks the radio's checksum at the end. A write takes about 40 seconds. The radio restarts by itself. Wait about 30 seconds, then read it again and compare.

Build from source with Gradle 8.7 or newer, JDK 17 or newer, and an Android SDK that has platform 35:

```bash
cd android
gradle :app:assembleDebug
```

The build copies `app.py`, `radioforge/` and `web/` into the APK. Chaquopy downloads Python 3.11 for the build. Set `ANDROID_HOME` to your Android SDK, or write `sdk.dir=/path/to/android-sdk` in `android/local.properties`.

### Android signing key

Every OpenCPS Android build, debug or release, is signed with one fixed key. The key is in `android/keystore/opencps-release.jks` and `android/app/build.gradle.kts` uses it for both build types. Keep this key for all future releases.

| Item | Value |
| --- | --- |
| Keystore file | `android/keystore/opencps-release.jks` |
| Keystore password | `opencps` |
| Key alias | `opencps` |
| Key password | `opencps` |
| Certificate SHA-256 | `A2:E2:E2:64:F3:F2:01:D2:9A:04:ED:63:F6:1B:B4:46:CA:5D:27:C1:EF:99:E2:69:BC:68:EF:B0:D7:ED:72:2F` |

Because the key is the same in every build, a new APK installs over the old app with `adb install -r` or a normal file install. Android keeps the app's `backups/`, `saved/` and `data/` folders. Do not uninstall the app to update it. Uninstalling deletes these folders.

This key was the first key that signed the OpenCPS Android app (version 1.1.0 on the test tablet). Releases up to 1.2.0 were built with a temporary key, so those APKs do not install over 1.1.0. Releases after the signing-key change do.

The keystore is public in this repository on purpose, so anyone can build an APK that updates an installed OpenCPS app. It is not a secret and gives no access to user data. Use it only to sign OpenCPS, not for other apps.

To check the key in an APK:

```bash
apksigner verify --print-certs OpenCPS-1.2.0-android.apk
```

## First use with the radio

1. Plug the cable into the radio and the computer. Turn the radio on and leave it on a channel, not in a menu.
2. Press **Read radio**, choose the serial port (normally `/dev/ttyUSB0`), and press **Start reading**. A full read takes about 20 seconds. The tool checks the radio's checksum and saves the image in `backups/`.
3. Edit channels, zones, DMR data, shortcuts, repeaters or settings.
4. Press **Save** and keep a `.bin` copy. A `.json` project can also be saved and opened later.
5. Press **Write radio**. Before sending, the tool saves a safety copy in `backups/before-write-….bin`, writes the whole memory, and checks the radio's checksum. A write takes about 40 seconds. The radio restarts by itself. Wait about 30 seconds before reading it again.

Removed channels are not written. Channels are packed inside their zones with no gaps, and the encoder clears the leftover channel data, so deleted channel numbers are not occupied on the radio. Each zone always keeps at least one channel.

## Features

### Channels

- A grid of channels for the selected zone, with zone tabs.
- Select one or many channels with checkboxes or by clicking rows.
- **Edit**, **Copy**, **Paste**, **Move up**, **Move down**, **Move to zone**, and **Delete**.
- Add a channel, or double-click a row to edit it.
- Channel editor: name, type (FM, DMR, mixed), power, bandwidth, receive-only, RX/TX frequency, CTCSS/DCS tones, RX/TX color code, RX/TX time slot, use time slots, transmit policy, contact, RX group and scan list.
- Every field has a **?** explanation window. Help opened from an editor returns to the same editor without losing your edits.

### Shortcut blocks

Add a ready-made set of channels in one step, either into a new zone or at the end of an existing zone:

| Block | Channels | Contents |
| --- | --- | --- |
| MURS | 5 | The five US VHF MURS channels. |
| GMRS | 38 | Channels 1–22, the eight repeater input frequencies as simplex (23–30), and the eight repeater channels. |
| NOAA Weather | 7 | The seven US weather channels, receive only. |
| 2 m Calling | 5 | 146.520 MHz national simplex calling frequency plus common 2 m simplex spots. |
| 70 cm Calling | 5 | 446.000 MHz national simplex calling frequency plus common 70 cm simplex spots. |
| Dot-Frequencies | 15 | The VHF and UHF business "dot" channels: Red Dot, Purple, Blue, Green, White, Black, Orange, Brown, Yellow, J, K, S-Silver, S-Gold, S-Red and S-Blue. The same list as the DOT-FREQ group on a GD-88. |

Each block shows a preview before you add it. Existing channels are not changed. Check the rules for your country and set local repeater tones under Channels.

### Zones (banks)

Add, rename, reorder and delete zones, or open the zone's channels. Zones and channels are stored in radio order.

### DMR

- **Contacts**: add, edit, delete, search, reorder, import and export talkgroups, private radio IDs and all-call contacts. Each contact has a name, DMR ID and type.
- **RX group lists**: pick the contacts a digital channel listens for.
- **Scan lists**: pick scanned channels and the scan transmit option.
- **DMR guide**: plain-language help for contacts, RX groups, color codes, time slots and a hotspot example.
- Color code and time slots are fields on each digital channel. Your own radio name and DMR ID are under **Overview → Radio identity**.

### Repeaters nearby

Enter an address, city, ZIP/postcode or `latitude,longitude`, choose a radius, and press **Find repeaters**. Results come sorted by distance. Select FM and/or DMR repeaters and press **Add selected as channels**; choose a new zone or an existing zone.

- FM repeaters get the output as RX, input as TX, and the listed tone when available.
- DMR repeaters get RX/TX, color code, TS1/TS1, and the contact `TG 9 Local`. If no color code is listed, CC 1 is assumed and a warning is shown.
- Modes the radio cannot use (D-STAR, YSF, P25, NXDN and so on) are shown as not supported and cannot be added.

Address lookup uses OpenStreetMap Nominatim. Repeater listings come from the free HearHam directory (`https://hearham.com/api/repeaters/v1`). Responses are cached in `data/` for a week for repeaters and for address lookups, so a new search needs internet access. Listings can be out of date: check the repeater's own page or your local frequency coordinator before transmitting.

### Settings

Tabs for Radio, DMR, APRS, Buttons, Other and Menu, plus **Updates**. Changes are kept as a draft and saved together with **Save changes** or thrown away with **Discard**. Every setting has a **?** explanation. Settings marked *check on radio* have a less certain meaning; check how the radio behaves after writing. The **Updates** tab checks for and installs new OpenCPS releases; see [Self-update](#self-update).

### Save, open, new

- **Save** writes a `.bin` radio image or `.json` OpenCPS project to `saved/`.
- **Open** loads a `.bin` image or `.json` project from this computer.
- **New** starts a new codeplug for a GD-88 or a DB25-D.

### CSV import and export

Buttons are in the Channels shortcut panel and the DMR contacts toolbar.

- **Channels CSV columns**: `zone, position, channel_number, name, rx_mhz, tx_mhz, type, power, bandwidth, rx_only, rx_tone_type, rx_tone, tx_tone_type, tx_tone, rx_color_code, tx_color_code, rx_slot, tx_slot, use_slots, tx_policy, contact, rx_group, scan_list`. Export a file first to get the exact template.
- **Contacts CSV columns**: `id, name, dmr_id, type`. RadioID.net-style headings (`RADIO_ID`, `CALLSIGN`) are also accepted where supported.
- Import modes: **Append** adds to zones/contacts with the same name or creates new ones; **Replace** deletes all existing zones and channels (or contacts) first. Import changes only the codeplug in the tool until you write to the radio.

## Files and folders

| Path | Purpose |
| --- | --- |
| `app.py` | Local HTTP server, API and radio jobs. |
| `radioforge/codec.py` | GD-88/DB25-D memory image decode/encode and model operations. |
| `radioforge/serial_link.py` | Serial cable protocol: identify, read, write, checksum. |
| `radioforge/settings_defs.py` | Setting definitions, read/write rules and help text. |
| `radioforge/shortcuts.py` | MURS, GMRS, weather, calling and dot-frequency blocks and CSV import/export. |
| `radioforge/repeaters.py` | Geocoding and HearHam repeater search/add. |
| `radioforge/updater.py` | GitHub release check, download, safe install and rollback copy. |
| `web/` | Browser UI (HTML, CSS and JavaScript; no build step). |
| `web/opencps-splash.webp` | OpenCPS banner for the README, the desktop opening splash and the Android app. |
| `android/` | Android app project: WebView, USB serial bridge (Java) and Chaquopy Python entry point. |
| `android/keystore/opencps-release.jks` | Fixed Android signing key for all debug and release builds. |
| `packaging/` | Build script and template for the single-file installer (`python3 packaging/build_installer.py`). |
| `tests/` | Updater tests (`python3 -m unittest discover tests`). |
| `backups/` | Radio backups and pre-write safety copies (`.bin`). Not in git. |
| `saved/` | Files saved with **Save a copy**. Not in git. |
| `data/` | Cached HearHam/geocoding responses and update rollback copies. Not in git. |
| `CHANGELOG.md` | Release notes and version history. |
| `LICENSE` | GNU Affero General Public License v3.0. |

## Compatibility and limits

- **GD-88**: tested with a real radio running firmware `B49E.D6T.EOPSAB.018` (63 memory pages, 129,024 bytes, 11 zones and 379 channels in the original backup). Read, decode and byte-identical re-encode are verified against that backup. Read and write are verified from the Linux app and from the Android app on a tablet; after a write, the read-back matches the image sent.
- **DB25-D**: the mobile companion uses the same codeplug layout and serial protocol. The tool has GD-88 and DB25-D profiles, but it has **not been tested on a real DB25-D**. Read the original codeplug first, keep a backup, and check the result on the radio before relying on it.
- The published channel layout is 16 zones × 250 channels; newer firmware accepts larger codeplugs (the tool allows up to 4,000 channels and 255 pages). The tool warns when the loaded codeplug is bigger than the published layout.
- Contact names and channel/zone names are limited to 10 plain ASCII characters; the zone name limit is 10 characters.
- Unknown bytes from the source image are kept. A `.json` project stores the source image so it can be re-edited.

## Safety

- Writing replaces the radio's whole memory: channels, zones, contacts, RX groups, scan lists and settings.
- Always keep a `.bin` backup. The tool saves a copy before every write, but keep your own copy too.
- Keep the cable connected and the radio on until a transfer ends.
- If a transfer is interrupted, wait a few seconds and read again. Every read and write is verified with the radio's checksum.
- Transmitting on some frequencies needs a licence. Shortcut blocks do not grant any operating permission; check the rules for your country.

## Credits

- WebCPS (`sardylan/webcps`, AGPL-3.0) was used as a technical reference for the GD-88 memory layout and serial protocol.
- RT73-utils (GPL-3.0) was used to confirm that the DB25-D/RT73 uses the same offsets.
- Repeater data: HearHam (`https://hearham.com`). Geocoding: OpenStreetMap Nominatim.
- Icons are inline SVG drawn in the UI; no third-party frontend framework is used.

## License

OpenCPS is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version. See [LICENSE](LICENSE).

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
