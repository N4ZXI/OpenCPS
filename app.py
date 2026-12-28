#!/usr/bin/env python3
"""OpenCPS local server: serves the browser UI and talks to the radio on the serial port."""

from __future__ import annotations

import argparse
import base64
import copy
import json
import mimetypes
import os
import re
import sys
import threading
import time
import traceback
import urllib.parse
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

mimetypes.add_type("image/webp", ".webp")

from radioforge import __version__, codec, repeaters, serial_link, shortcuts, updater
from radioforge import settings_defs as sd
from radioforge.util import clamp_name, format_mhz, parse_mhz, uid

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"
BACKUP_DIR = ROOT / "backups"
SAVED_DIR = ROOT / "saved"
DATA_DIR = ROOT / "data"
for _d in (BACKUP_DIR, SAVED_DIR, DATA_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def _restart_process() -> None:
    """Replace this server process with a fresh one running the new code."""
    os.chdir(ROOT)
    os.execv(sys.executable, [sys.executable, str(ROOT / "app.py"), *sys.argv[1:]])


_update_api_override = os.environ.get("OPENCPS_UPDATE_API_URL") or None
_update_allowed_hosts = None
if _update_api_override:
    _update_allowed_hosts = set(updater.ALLOWED_DOWNLOAD_HOSTS)
    _override_host = urllib.parse.urlparse(_update_api_override).hostname
    if _override_host:
        _update_allowed_hosts.add(_override_host)
UPDATE = updater.UpdateService(
    ROOT,
    __version__,
    restart_fn=_restart_process,
    api_url=_update_api_override,
    allowed_download_hosts=_update_allowed_hosts,
    backup_dir=DATA_DIR / "update-backups",
)




def _safe_filename(name: str, default: str) -> str:
    name = os.path.basename(str(name or "").strip()) or default
    name = re.sub(r"[^A-Za-z0-9._ ()+-]+", "_", name).strip(" .")
    return name or default


class AppState:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.cp: dict[str, Any] = codec.new_codeplug("gd88")
        self.base_image: bytes | None = None
        self.last_backup: str | None = None
        self.job: dict[str, Any] | None = None
        self.radio: dict[str, Any] = {"profile": None, "needs_refresh": False, "last_port": None}
        self._load_initial()

    def _load_initial(self) -> None:
        files = sorted(BACKUP_DIR.glob("*.bin"), key=lambda p: p.stat().st_mtime, reverse=True)
        for path in files:
            try:
                raw = path.read_bytes()
                self.cp = codec.decode_image(raw, source=f"Backup: {path.name}")
                self.base_image = raw
                self.last_backup = str(path)
                self.radio["profile"] = self.cp.get("profile")
                return
            except Exception:
                continue

    # -- helpers (call with lock held) --------------------------------------
    def base(self) -> bytes:
        if self.base_image is not None:
            return self.base_image
        return codec.blank_base(self.cp.get("profile", "gd88"))

    def build_image(self) -> bytes:
        image = codec.encode_codeplug(copy.deepcopy(self.cp), self.base())
        codec.validate_image(image)
        return image

    def mutate(self, fn) -> Any:
        with self.lock:
            if self.job and self.job.get("status") == "running":
                raise ValueError("A radio transfer is in progress. Wait for it to finish before editing.")
            if UPDATE.install_in_progress():
                raise ValueError("An update is being installed. Wait for OpenCPS to restart before editing.")
            try:
                result = fn(self.cp)
            except ValueError:
                raise
            codec.ensure_minimums(self.cp)
            codec.cleanup_refs(self.cp)
            # Validate the image now, so errors appear before the user writes to the radio.
            image = self.build_image()
            self.cp["dirty"] = True
            self.cp["meta"]["channels"] = len(codec.all_channels(self.cp))
            self.cp["meta"]["zones"] = len(self.cp["zones"])
            self.cp["meta"]["contacts"] = len(self.cp["contacts"])
            self.cp["meta"]["pages"] = len(image) // codec.PAGE_SIZE
            return result
        return None  # pragma: no cover

    def public_state(self) -> dict[str, Any]:
        with self.lock:
            cp = copy.deepcopy(self.cp)
            for ch in codec.all_channels(cp):
                ch.pop("_new", None)
            cp["dirty"] = bool(cp.get("dirty"))
            job = copy.deepcopy(self.job) if self.job else None
            if job and job.get("status") == "running":
                job.pop("result", None)
            return {
                "version": __version__,
                "codeplug": cp,
                "radio": {
                    "ports": serial_link.list_ports(),
                    "job": job,
                    "profile": self.radio.get("profile"),
                    "needs_refresh": self.radio.get("needs_refresh", False),
                    "last_port": self.radio.get("last_port"),
                },
                "meta": {
                    "settings": sd.metadata(),
                    "shortcuts": shortcuts.public_blocks(),
                    "tones": {
                        "ctcss": [f"{t:.1f}" for t in codec.TONES_HZ],
                        "dcs": codec.DCS_CODES,
                        "types": [{"value": k, "label": l} for k, l in [
                            ("off", "Off"), ("ctcss", "CTCSS tone"), ("dcs", "DCS code"), ("dcs_inv", "DCS inverted"),
                        ]],
                        "channelTypes": [{"value": k, "label": l} for k, l in zip(codec.CHANNEL_TYPES, [
                            "Analog (FM)", "Digital (DMR)", "Mixed — transmit analog", "Mixed — transmit digital",
                        ])],
                        "policies": [{"value": k, "label": l} for k, l in [
                            ("always", "Always"), ("cc_free", "When color code is free"), ("channel_free", "When channel is free"),
                        ]],
                        "contactTypes": [{"value": "group", "label": "Group (talkgroup)"}, {"value": "private", "label": "Private (single radio)"}, {"value": "all", "label": "All call"}],
                    },
                    "limits": {"maxChannels": codec.MAX_CHANNELS, "maxContacts": codec.MAX_CONTACTS, "pages": codec.MAX_PAGES},
                    "lastBackup": self.last_backup,
                    "backupName": Path(self.last_backup).name if self.last_backup else None,
                },
            }

    def start_job(self, kind: str, port: str) -> dict[str, Any]:
        with self.lock:
            if self.job and self.job.get("status") == "running":
                raise ValueError("A radio transfer is already running.")
            if kind == "write":
                # Build now, so validation errors come back immediately.
                image = self.build_image()
                if len(image) > codec.MAX_PAGES * codec.PAGE_SIZE:
                    raise ValueError("The codeplug is too large for the radio (over 255 pages).")
            else:
                image = b""
            job = {"id": uid("job"), "kind": kind, "status": "running", "done": 0, "total": 0,
                   "message": "Starting…", "started": time.time(), "port": port}
            self.job = job
        t = threading.Thread(target=self._run_job, args=(job, kind, port, image), daemon=True)
        t.start()
        return copy.deepcopy(job)

    def _set_job(self, **kw: Any) -> None:
        with self.lock:
            if self.job:
                self.job.update(kw)

    def _run_job(self, job: dict[str, Any], kind: str, port: str, image: bytes) -> None:
        try:
            if kind == "read":
                def progress(done: int, total: int) -> None:
                    self._set_job(done=done, total=total, message=f"Reading page {done} of {total}…")
                raw, profile = serial_link.read_memory(port, progress)
                stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
                cp_tmp = codec.decode_image(raw, source="Radio")
                fwid = re.sub(r"[^A-Za-z0-9]+", "-", cp_tmp["meta"].get("firmware_id") or "radio").strip("-")
                profile_tag = "DB25D" if profile == "db25d" else "GD88"
                path = BACKUP_DIR / f"{profile_tag}-{fwid}-{stamp}.bin"
                path.write_bytes(raw)
                with self.lock:
                    self.cp = cp_tmp
                    self.cp["dirty"] = False
                    self.cp["source"] = f"Read from radio ({port})"
                    self.base_image = raw
                    self.last_backup = str(path)
                    self.radio.update({"profile": profile, "needs_refresh": False, "last_port": port})
                    self.job.update(status="done", done=self.job.get("total", 0), message="Radio memory read.",
                                    result={"backup": str(path), "backupName": path.name, "pages": len(raw) // codec.PAGE_SIZE,
                                            "profile": profile})
            elif kind == "write":
                # Keep a safety copy of the image about to be replaced.
                stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
                pre = BACKUP_DIR / f"before-write-{stamp}.bin"
                pre.write_bytes(image)
                def progress(done: int, total: int) -> None:
                    self._set_job(done=done, total=total, message=f"Writing page {done} of {total}…")
                serial_link.write_memory(port, image, progress)
                with self.lock:
                    self.radio.update({"needs_refresh": True, "last_port": port})
                    self.cp["dirty"] = False
                    self.cp["meta"]["pages"] = len(image) // codec.PAGE_SIZE
                    self.job.update(status="done", done=self.job.get("total", 0),
                                    message="Write complete. The radio restarts now; wait about 30 seconds before reading it again.",
                                    result={"pages": len(image) // codec.PAGE_SIZE, "imageBackup": str(pre)})
            else:
                raise ValueError("Unknown job type.")
        except Exception as exc:
            with self.lock:
                self.job.update(status="error", message=str(exc))


STATE = AppState()


def _require(cond: bool, message: str) -> None:
    if not cond:
        raise ValueError(message)


def _find_channel(cp: dict[str, Any], cu: str) -> tuple[dict[str, Any], dict[str, Any], int, int]:
    for z, zone in enumerate(cp["zones"]):
        for i, ch in enumerate(zone["channels"]):
            if ch.get("uid") == cu:
                return cp["zones"][z], zone, z, i
    raise ValueError("Channel not found. Reload the page and try again.")


def _channels_in_order(cp: dict[str, Any], uids: list[str]) -> list[tuple[dict[str, Any], dict[str, Any], int, int]]:
    wanted = set(uids)
    found = []
    for z, zone in enumerate(cp["zones"]):
        for i, ch in enumerate(zone["channels"]):
            if ch.get("uid") in wanted:
                found.append((zone, cp["zones"][z], z, i))
    return found


def _free_channel_name(prefix: str, existing: list[str]) -> str:
    prefix = prefix[:8]
    for n in range(1, 1000):
        cand = f"{prefix} {n}"[:10]
        if cand not in existing:
            return cand
    return prefix[:10]


def _validate_setting_value(cp: dict[str, Any], d: sd.SettingDef, value: Any) -> Any:
    if d.kind == "flag":
        try:
            v = int(value)
        except (TypeError, ValueError):
            raise ValueError(f"{d.label}: choose On or Off.")
        if v not in (0, 1):
            raise ValueError(f"{d.label}: choose On or Off.")
        return v
    if d.kind in ("bits", "masked"):
        try:
            v = int(value)
        except (TypeError, ValueError):
            raise ValueError(f"{d.label}: choose one of the listed options.")
        if v not in [o[0] for o in d.options]:
            raise ValueError(f"{d.label}: choose one of the listed options.")
        return v
    if d.kind == "number":
        try:
            v = int(value)
        except (TypeError, ValueError):
            raise ValueError(f"{d.label}: enter a whole number.")
        if not (int(d.min or 0) <= v <= int(d.max or 255)):
            raise ValueError(f"{d.label}: enter a number from {d.min} to {d.max}.")
        return v
    if d.kind == "channel":
        if value in (None, "", "none"):
            return None
        if value == "current":
            return "current"
        if not any(ch.get("uid") == value for ch in codec.all_channels(cp)):
            raise ValueError(f"{d.label}: choose a channel from the list.")
        return value
    if d.kind == "degrees":
        try:
            v = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{d.label}: enter a number of degrees.")
        if not (0 <= v < float(d.max or 90)):
            raise ValueError(f"{d.label}: enter from 0 to less than {d.max} degrees.")
        return v
    if d.kind == "text":
        temp = bytearray(0x14000)
        sd.write_setting(temp, d, value)
        return str(value)
    raise ValueError(f"Unknown setting type for {d.label}.")


# ---------------------------------------------------------------------------
# API handlers
# ---------------------------------------------------------------------------
def api_state(_: dict[str, Any]) -> Any:
    return STATE.public_state()


def api_new(body: dict[str, Any]) -> Any:
    profile = body.get("profile", "gd88")
    _require(profile in ("gd88", "db25d"), "Unknown radio model.")
    with STATE.lock:
        _require(not (STATE.job and STATE.job.get("status") == "running"), "Wait for the radio transfer to finish.")
        STATE.cp = codec.new_codeplug(profile)
        STATE.cp["dirty"] = True
        STATE.base_image = None
        STATE.radio["profile"] = profile
        return {"message": {"gd88": "New GD-88 codeplug created.", "db25d": "New DB25-D codeplug created."}[profile]}


def api_open(body: dict[str, Any]) -> Any:
    filename = _safe_filename(body.get("filename", "file"), "file")
    try:
        raw = base64.b64decode(body.get("data_base64", ""), validate=False)
    except Exception:
        raise ValueError("The file could not be decoded.")
    _require(len(raw) > 0, "The file is empty.")
    if len(raw) > 30 * 1024 * 1024:
        raise ValueError("The file is too large.")
    with STATE.lock:
        _require(not (STATE.job and STATE.job.get("status") == "running"), "Wait for the radio transfer to finish.")
        lower = filename.lower()
        if lower.endswith(".bin"):
            cp = codec.decode_image(raw, source=f"File: {filename}")
            base = raw
        else:
            try:
                obj = json.loads(raw.decode("utf-8-sig"))
            except Exception:
                raise ValueError("This is not a .bin image or an OpenCPS/WebCPS JSON codeplug.")
            candidate = obj.get("codeplug") if isinstance(obj, dict) and "codeplug" in obj else obj
            if not isinstance(candidate, dict) or not all(k in candidate for k in ("zones", "contacts", "settings")):
                raise ValueError("This JSON file is not an OpenCPS codeplug project.")
            cp = codec.clean_codeplug(candidate)
            codec.ensure_minimums(cp)
            codec.cleanup_refs(cp)
            cp.setdefault("profile", "gd88")
            b64 = obj.get("base_image_b64") if isinstance(obj, dict) else None
            base = codec.blank_base(cp.get("profile", "gd88"))
            if b64:
                try:
                    decoded = base64.b64decode(b64)
                    codec.validate_image(decoded)
                    if codec.detect_profile(decoded) == cp.get("profile"):
                        base = decoded
                except Exception:
                    base = codec.blank_base(cp.get("profile", "gd88"))
            # Validate that the codeplug builds.
            codec.encode_codeplug(copy.deepcopy(cp), base)
        STATE.cp = cp
        STATE.base_image = base
        STATE.cp["dirty"] = False
        STATE.cp["source"] = f"File: {filename}"
        STATE.cp["meta"]["channels"] = len(codec.all_channels(STATE.cp))
        STATE.cp["meta"]["zones"] = len(STATE.cp["zones"])
        STATE.cp["meta"]["contacts"] = len(STATE.cp["contacts"])
        STATE.cp["meta"]["pages"] = len(STATE.build_image()) // codec.PAGE_SIZE
        STATE.radio["profile"] = STATE.cp.get("profile")
        return {"message": f"Opened {filename}: {len(STATE.cp['zones'])} zones, {len(codec.all_channels(STATE.cp))} channels, {len(STATE.cp['contacts'])} contacts."}


def api_save(body: dict[str, Any]) -> Any:
    fmt = body.get("format", "bin")
    _require(fmt in ("bin", "json"), "Choose .bin or .json format.")
    default = "my-codeplug.bin" if fmt == "bin" else "my-codeplug.opencps.json"
    filename = _safe_filename(body.get("filename", default), default)
    if fmt == "bin" and not filename.lower().endswith(".bin"):
        filename += ".bin"
    if fmt == "json" and not filename.lower().endswith(".json"):
        filename += ".json"
    with STATE.lock:
        image = STATE.build_image()
        cp = codec.clean_codeplug(STATE.cp)
        cp["dirty"] = False
        if fmt == "bin":
            data = image
        else:
            project = {
                "format": "opencps-project/1", "saved": datetime.now().isoformat(timespec="seconds"),
                "codeplug": cp, "base_image_b64": base64.b64encode(STATE.base()).decode("ascii"),
            }
            data = json.dumps(project, indent=1).encode("utf-8")
        path = SAVED_DIR / filename
        path.write_bytes(data)
        STATE.cp["dirty"] = False
        return {"path": str(path), "filename": filename, "size": len(data),
                "message": f"Saved {filename} ({len(data):,} bytes) in {SAVED_DIR}."}


def api_radio_read(body: dict[str, Any]) -> Any:
    port = str(body.get("port") or "").strip()
    _require(bool(port), "Choose a serial port.")
    return STATE.start_job("read", port)


def api_radio_write(body: dict[str, Any]) -> Any:
    port = str(body.get("port") or "").strip()
    _require(bool(port), "Choose a serial port.")
    return STATE.start_job("write", port)


def api_job(_: dict[str, Any]) -> Any:
    with STATE.lock:
        return {"job": copy.deepcopy(STATE.job) if STATE.job else None}


# -- self-update -------------------------------------------------------------
def api_update_status(_: dict[str, Any]) -> Any:
    return UPDATE.status()


def api_update_check(_: dict[str, Any]) -> Any:
    return UPDATE.check()


def api_update_install(_: dict[str, Any]) -> Any:
    with STATE.lock:
        if STATE.job and STATE.job.get("status") == "running":
            raise ValueError("A radio transfer is in progress. Wait for it to finish before installing an update.")
        if STATE.cp.get("dirty"):
            raise ValueError("You have unsaved codeplug changes. Save your codeplug before installing an update, because the update restarts OpenCPS.")
    try:
        return UPDATE.start_install()
    except updater.UpdateError as exc:
        raise ValueError(str(exc)) from exc


# -- identity & settings ----------------------------------------------------
def api_identity(body: dict[str, Any]) -> Any:
    def run(cp: dict[str, Any]) -> Any:
        name = str(body.get("radio_name", cp.get("radio_name", "")) or "")
        if len(name) > 16:
            raise ValueError("Radio name: at most 16 characters.")
        if any(ord(c) < 0x20 or ord(c) > 0x7E for c in name):
            raise ValueError("Radio name: use plain ASCII characters.")
        cp["radio_name"] = name
        try:
            dmr_id = int(body.get("dmr_id", cp.get("dmr_id", 0)) or 0)
        except (TypeError, ValueError):
            raise ValueError("DMR ID must be a whole number.")
        if not (0 <= dmr_id <= 0xFFFFFF):
            raise ValueError("DMR ID must be from 0 to 16777215.")
        cp["dmr_id"] = dmr_id
        return {"message": "Radio name and DMR ID updated."}
    return STATE.mutate(run)


def api_settings(body: dict[str, Any]) -> Any:
    values = body.get("values") or {}
    _require(isinstance(values, dict) and len(values) > 0, "No settings to save.")

    def run(cp: dict[str, Any]) -> Any:
        clean: dict[str, Any] = {}
        for sid, value in values.items():
            d = sd.BY_ID.get(sid)
            if not d:
                continue
            clean[sid] = _validate_setting_value(cp, d, value)
        cp.setdefault("settings", {}).update(clean)
        return {"message": f"Saved {len(clean)} setting(s).", "changed": list(clean)}
    return STATE.mutate(run)


# -- channels ---------------------------------------------------------------
def api_channel_update(body: dict[str, Any]) -> Any:
    data = body.get("channel") or {}
    cu = data.get("uid")
    _require(bool(cu), "Channel ID is missing.")

    def run(cp: dict[str, Any]) -> Any:
        _zone, _z, _zi, i = _find_channel(cp, cu)
        zone, _z2, _zi2, _i2 = _find_channel(cp, cu)
        clean = codec.validate_channel(data)
        clean["uid"] = cu
        if not clean.get("raw"):
            clean["raw"] = zone["channels"][i].get("raw", "")
        for key in ("contact", "rx_group", "scan_list"):
            ref = clean.get(key)
            if ref:
                pool = {"contact": cp["contacts"], "rx_group": cp["rx_groups"], "scan_list": cp["scan_lists"]}[key]
                if not any(x.get("uid") == ref for x in pool):
                    clean[key] = None
        zone["channels"][i] = clean
        return {"message": f"Saved channel '{clean['name']}'."}
    return STATE.mutate(run)


def api_channel_add(body: dict[str, Any]) -> Any:
    zone_uid = body.get("zone_uid")
    copy_from = body.get("copy_from")

    def run(cp: dict[str, Any]) -> Any:
        found = codec.find_zone(cp, zone_uid) if zone_uid else None
        if not found:
            raise ValueError("Choose a zone first.")
        zone = found[0]
        names = [c["name"] for c in zone["channels"]]
        if copy_from:
            src = _find_channel(cp, copy_from)[0]["channels"][_find_channel(cp, copy_from)[3]]
            ch = copy.deepcopy(src)
            ch["uid"] = uid("ch")
            ch["name"] = _free_channel_name((src["name"][:6] + " CP").strip(), names)
            ch["_new"] = True
        else:
            ch = codec.new_channel(_free_channel_name("CH", names), analog=True)
            ch["rx_mhz"] = "146.5200"
            ch["tx_mhz"] = "146.5200"
        zone["channels"].append(ch)
        return {"message": f"Added channel '{ch['name']}' to {zone['name']}.", "uid": ch["uid"], "zone_uid": zone["uid"]}
    return STATE.mutate(run)


def api_channel_delete(body: dict[str, Any]) -> Any:
    uids = list(dict.fromkeys(body.get("uids") or []))
    _require(len(uids) > 0, "Select at least one channel.")

    def run(cp: dict[str, Any]) -> Any:
        wanted = set(uids)
        removed = 0
        kept_one = 0
        for zone in cp["zones"]:
            before = len(zone["channels"])
            kept = [c for c in zone["channels"] if c.get("uid") not in wanted]
            if before > 0 and not kept:
                # A zone must keep at least one channel for the radio.
                kept = [zone["channels"][0]]
                kept_one += 1
            zone["channels"] = kept
            removed += before - len(zone["channels"])
        if removed == 0:
            raise ValueError("A zone must keep at least one channel. Add another channel before deleting the last one.")
        msg = f"Deleted {removed} channel(s)."
        if kept_one:
            msg += " One channel was kept in each zone that would otherwise be empty."
        return {"message": msg}
    return STATE.mutate(run)


def api_channel_move(body: dict[str, Any]) -> Any:
    uids = list(dict.fromkeys(body.get("uids") or []))
    direction = body.get("direction")
    _require(bool(uids), "Select at least one channel.")
    _require(direction in ("up", "down"), "Choose up or down.")

    def run(cp: dict[str, Any]) -> Any:
        locations = _channels_in_order(cp, uids)
        _require(len(locations) > 0, "The selected channels were not found.")
        zones = {z for _z, _z2, z, _i in locations}
        cur_zone = locations[0][0]
        _require(len(zones) == 1, "Select channels in one zone to move them up or down. Use 'Move to zone' for channels in different zones.")
        chans = cur_zone["channels"]
        sel = {i for _z, _z2, _z3, i in locations}
        # Up: walk from the top; down: walk from the bottom. After each swap,
        # update the selected index set so a moved block keeps its identity.
        order = range(len(chans)) if direction == "up" else range(len(chans) - 1, -1, -1)
        step = -1 if direction == "up" else 1
        moved = 0
        for i in order:
            if i not in sel:
                continue
            j = i + step
            if 0 <= j < len(chans) and j not in sel:
                chans[i], chans[j] = chans[j], chans[i]
                sel.remove(i)
                sel.add(j)
                moved += 1
        if moved == 0:
            edge = "top" if direction == "up" else "bottom"
            return {"message": f"Selected channels are already at the {edge} of {cur_zone['name']}."}
        return {"message": f"Moved {moved} channel(s) {direction}."}
    return STATE.mutate(run)


def api_channel_paste(body: dict[str, Any]) -> Any:
    items = body.get("channels") or []
    _require(isinstance(items, list) and len(items) > 0, "The clipboard is empty. Copy channels first.")
    zone_uid = body.get("zone_uid")
    zone_name = str(body.get("new_zone_name") or "Pasted").strip() or "Pasted"

    def run(cp: dict[str, Any]) -> Any:
        _require(len(codec.all_channels(cp)) + len(items) <= codec.MAX_CHANNELS, f"The radio holds at most {codec.MAX_CHANNELS} channels.")
        fresh = []
        for raw in items:
            ch = codec.validate_channel(raw)
            ch["uid"] = uid("ch")
            ch["raw"] = ""
            ch["_new"] = True
            for key in ("contact", "rx_group", "scan_list"):
                ref = ch.get(key)
                if ref:
                    pool = {"contact": cp["contacts"], "rx_group": cp["rx_groups"], "scan_list": cp["scan_lists"]}[key]
                    if not any(x.get("uid") == ref for x in pool):
                        ch[key] = None
            fresh.append(ch)
        if zone_uid:
            found = codec.find_zone(cp, zone_uid)
            if not found:
                raise ValueError("Target zone not found.")
            zone = found[0]
            zone["channels"].extend(fresh)
        else:
            zone = {"uid": uid("zn"), "name": shortcuts.unique_zone_name(cp, zone_name[:10]), "channels": fresh}
            cp["zones"].append(zone)
        return {"message": f"Pasted {len(fresh)} channel(s) into {zone['name']}.", "zone_uid": zone["uid"]}
    return STATE.mutate(run)


def api_channel_move_zone(body: dict[str, Any]) -> Any:
    uids = list(dict.fromkeys(body.get("uids") or []))
    target_uid = body.get("target_zone_uid")
    _require(bool(uids), "Select at least one channel.")
    _require(bool(target_uid), "Choose the destination zone.")

    def run(cp: dict[str, Any]) -> Any:
        found = codec.find_zone(cp, target_uid)
        if not found:
            raise ValueError("Destination zone not found.")
        target = found[0]
        wanted = set(uids)
        moving = [c for z in cp["zones"] for c in z["channels"] if c.get("uid") in wanted]
        _require(len(moving) > 0, "The selected channels were not found.")
        for zone in cp["zones"]:
            zone["channels"] = [c for c in zone["channels"] if c.get("uid") not in wanted]
        target["channels"].extend(moving)
        return {"message": f"Moved {len(moving)} channel(s) to {target['name']}."}
    return STATE.mutate(run)


def api_channel_clear_zone(body: dict[str, Any]) -> Any:
    zone_uid = body.get("zone_uid")

    def run(cp: dict[str, Any]) -> Any:
        found = codec.find_zone(cp, zone_uid)
        if not found:
            raise ValueError("Zone not found.")
        zone = found[0]
        zone["channels"] = [codec.new_channel("CH 1", analog=True)]
        return {"message": f"Cleared all channels in {zone['name']}."}
    return STATE.mutate(run)


# -- zones ------------------------------------------------------------------
def api_zone_add(body: dict[str, Any]) -> Any:
    name = clamp_name(str(body.get("name") or "New Zone").strip() or "New Zone", 10)

    def run(cp: dict[str, Any]) -> Any:
        _require(len(cp["zones"]) < 250, "Too many zones.")
        zone = {"uid": uid("zn"), "name": shortcuts.unique_zone_name(cp, name), "channels": [codec.new_channel("CH 1", analog=True)]}
        cp["zones"].append(zone)
        return {"message": f"Added zone '{zone['name']}'.", "uid": zone["uid"]}
    return STATE.mutate(run)


def api_zone_update(body: dict[str, Any]) -> Any:
    z_uid = body.get("uid")
    name = clamp_name(str(body.get("name") or "").strip(), 10)

    def run(cp: dict[str, Any]) -> Any:
        found = codec.find_zone(cp, z_uid)
        if not found:
            raise ValueError("Zone not found.")
        found[0]["name"] = name
        return {"message": f"Renamed zone to '{name}'."}
    return STATE.mutate(run)


def api_zone_delete(body: dict[str, Any]) -> Any:
    z_uid = body.get("uid")

    def run(cp: dict[str, Any]) -> Any:
        found = codec.find_zone(cp, z_uid)
        if not found:
            raise ValueError("Zone not found.")
        if len(cp["zones"]) == 1:
            raise ValueError("The radio needs at least one zone. Add another zone first.")
        n = len(found[0]["channels"])
        cp["zones"].pop(found[1])
        return {"message": f"Deleted zone '{found[0]['name']}' and its {n} channel(s)."}
    return STATE.mutate(run)


def api_zone_move(body: dict[str, Any]) -> Any:
    z_uid = body.get("uid")
    direction = body.get("direction")
    _require(direction in ("up", "down"), "Choose up or down.")

    def run(cp: dict[str, Any]) -> Any:
        found = codec.find_zone(cp, z_uid)
        if not found:
            raise ValueError("Zone not found.")
        i = found[1]
        j = i - 1 if direction == "up" else i + 1
        if 0 <= j < len(cp["zones"]):
            cp["zones"][i], cp["zones"][j] = cp["zones"][j], cp["zones"][i]
        return {"message": f"Moved zone {direction}."}
    return STATE.mutate(run)


# -- contacts ---------------------------------------------------------------
def api_contact_add(body: dict[str, Any]) -> Any:
    def run(cp: dict[str, Any]) -> Any:
        _require(len(cp["contacts"]) < codec.MAX_CONTACTS, f"The radio holds at most {codec.MAX_CONTACTS} contacts.")
        c = {"uid": uid("ct"), "name": "New TG", "dmr_id": 9, "type": "group", "raw": ""}
        cp["contacts"].append(c)
        return {"message": "Contact added. Edit its name, DMR ID and type.", "uid": c["uid"]}
    return STATE.mutate(run)


def api_contact_update(body: dict[str, Any]) -> Any:
    data = body.get("contact") or {}
    cu = data.get("uid")
    _require(bool(cu), "Contact ID is missing.")

    def run(cp: dict[str, Any]) -> Any:
        target = next((c for c in cp["contacts"] if c.get("uid") == cu), None)
        if not target:
            raise ValueError("Contact not found.")
        name = clamp_name(str(data.get("name") or ""), 10)
        try:
            dmr = int(data.get("dmr_id"))
        except (TypeError, ValueError):
            raise ValueError("DMR ID must be a whole number.")
        _require(1 <= dmr <= 0xFFFFFF, "DMR ID must be from 1 to 16777215.")
        ctype = data.get("type")
        _require(ctype in codec.CONTACT_TYPES, "Choose Group, Private or All call.")
        target.update({"name": name, "dmr_id": dmr, "type": ctype, "type_code": codec.CONTACT_TYPES[ctype]})
        return {"message": f"Saved contact '{name}'."}
    return STATE.mutate(run)


def api_contact_delete(body: dict[str, Any]) -> Any:
    uids = list(dict.fromkeys(body.get("uids") or []))
    _require(bool(uids), "Select at least one contact.")

    def run(cp: dict[str, Any]) -> Any:
        wanted = set(uids)
        before = len(cp["contacts"])
        cp["contacts"] = [c for c in cp["contacts"] if c.get("uid") not in wanted]
        removed = before - len(cp["contacts"])
        if not cp["contacts"]:
            cp["contacts"] = [{"uid": uid("ct"), "name": "TG 9 Local", "dmr_id": 9, "type": "group", "raw": ""}]
        return {"message": f"Deleted {removed} contact(s). Channels and RX groups that used them were updated."}
    return STATE.mutate(run)


# -- RX groups / scan lists -------------------------------------------------
def _list_pool(cp: dict[str, Any], kind: str) -> list[dict[str, Any]]:
    _require(kind in ("rx_groups", "scan_lists"), "Unknown list type.")
    return cp[kind]


def api_list_update(body: dict[str, Any]) -> Any:
    kind = body.get("kind")
    data = body.get("item") or {}
    lu = data.get("uid")

    def run(cp: dict[str, Any]) -> Any:
        pool = _list_pool(cp, kind)
        target = next((x for x in pool if x.get("uid") == lu), None)
        if not target:
            raise ValueError("List not found.")
        name = clamp_name(str(data.get("name") or ""), 10)
        if kind == "rx_groups":
            valid = {c["uid"] for c in cp["contacts"]}
            members = [m for m in dict.fromkeys(data.get("members") or []) if m in valid]
            _require(len(members) <= codec.RX_GROUP_MAX, f"An RX group holds at most {codec.RX_GROUP_MAX} contacts.")
            target.update({"name": name, "members": members})
        else:
            valid = {c["uid"] for c in codec.all_channels(cp)}
            members = [m for m in dict.fromkeys(data.get("members") or []) if m in valid]
            _require(len(members) <= codec.SCAN_LIST_MAX, f"A scan list holds at most {codec.SCAN_LIST_MAX} channels.")
            mode = data.get("tx_mode", "current")
            _require(mode in ("current", "last", "chosen"), "Choose a valid scan transmit option.")
            tx_ch = data.get("tx_channel") if mode == "chosen" else None
            if mode == "chosen":
                _require(tx_ch in valid, "Choose the channel to transmit on.")
            target.update({"name": name, "members": members, "talk_back": bool(data.get("talk_back")),
                           "tx_mode": mode, "tx_channel": tx_ch})
        return {"message": f"Saved list '{name}'."}
    return STATE.mutate(run)


def api_list_add(body: dict[str, Any]) -> Any:
    kind = body.get("kind")

    def run(cp: dict[str, Any]) -> Any:
        pool = _list_pool(cp, kind)
        _require(len(pool) < codec.LIST_COUNT, "All places for this kind of list are in use.")
        names = [x["name"] for x in pool]
        prefix = "RX Group" if kind == "rx_groups" else "Scan"
        n = len(names) + 1
        while f"{prefix} {n}"[:10] in names:
            n += 1
        if kind == "rx_groups":
            item = {"uid": uid("rg"), "name": f"{prefix} {n}"[:10], "members": []}
        else:
            item = {"uid": uid("sl"), "name": f"{prefix} {n}"[:10], "members": [], "talk_back": True, "tx_mode": "current", "tx_channel": None}
        pool.append(item)
        return {"message": f"Added '{item['name']}'.", "uid": item["uid"]}
    return STATE.mutate(run)


def api_list_delete(body: dict[str, Any]) -> Any:
    kind = body.get("kind")
    uids = list(dict.fromkeys(body.get("uids") or []))
    _require(bool(uids), "Select at least one list.")

    def run(cp: dict[str, Any]) -> Any:
        pool = _list_pool(cp, kind)
        wanted = set(uids)
        before = len(pool)
        cp[kind] = [x for x in pool if x.get("uid") not in wanted]
        return {"message": f"Deleted {before - len(cp[kind])} list(s). Channels that used them now have none."}
    return STATE.mutate(run)


def api_list_move(body: dict[str, Any]) -> Any:
    kind = body.get("kind")
    lu = body.get("uid")
    direction = body.get("direction")
    _require(direction in ("up", "down"), "Choose up or down.")

    def run(cp: dict[str, Any]) -> Any:
        pool = _list_pool(cp, kind)
        i = next((i for i, x in enumerate(pool) if x.get("uid") == lu), None)
        if i is None:
            raise ValueError("List not found.")
        j = i - 1 if direction == "up" else i + 1
        if 0 <= j < len(pool):
            pool[i], pool[j] = pool[j], pool[i]
        return {"message": f"Moved list {direction}."}
    return STATE.mutate(run)


# -- shortcuts / CSV / repeaters -------------------------------------------
def api_shortcut_apply(body: dict[str, Any]) -> Any:
    block_id = body.get("block_id")
    zone_uid = body.get("zone_uid") or None

    def run(cp: dict[str, Any]) -> Any:
        cp_before = len(codec.all_channels(cp))
        res = shortcuts.apply_block(cp, block_id, zone_uid)
        _require(len(codec.all_channels(cp)) <= codec.MAX_CHANNELS, f"The radio holds at most {codec.MAX_CHANNELS} channels.")
        return {"message": f"Added {res['added']} channels from {res['block']} to zone '{res['zone']['name']}'.", **res,
                "total_before": cp_before}
    return STATE.mutate(run)


def api_csv_import(body: dict[str, Any]) -> Any:
    kind = body.get("kind")
    _require(kind in ("channels", "contacts"), "Unknown CSV type.")
    text = str(body.get("text") or "")
    mode = body.get("mode", "append")

    def run(cp: dict[str, Any]) -> Any:
        if kind == "channels":
            res = shortcuts.import_channels_csv(cp, text, mode)
            _require(len(codec.all_channels(cp)) <= codec.MAX_CHANNELS, f"The radio holds at most {codec.MAX_CHANNELS} channels (import would exceed it).")
            return {"message": f"Imported {res['channels']} channels in {res['zones']} zone(s).", **res}
        res = shortcuts.import_contacts_csv(cp, text, mode)
        _require(len(cp["contacts"]) <= codec.MAX_CONTACTS, f"The radio holds at most {codec.MAX_CONTACTS} contacts (import would exceed it).")
        return {"message": f"Imported {res['contacts']} contacts." + (f" Skipped {res['skipped_duplicates']} duplicate DMR ID(s)." if res["skipped_duplicates"] else ""), **res}
    return STATE.mutate(run)


def api_repeaters_search(body: dict[str, Any]) -> Any:
    address = str(body.get("address") or "")
    modes = str(body.get("modes") or "addable")
    radius = float(body.get("radius_km") or (body.get("radius_mi") and float(body["radius_mi"]) * 1.60934) or 80)
    lat = body.get("lat")
    lon = body.get("lon")
    if lat is not None and lon is not None:
        try:
            lat, lon = float(lat), float(lon)
        except (TypeError, ValueError):
            raise ValueError("Latitude and longitude must be numbers.")
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Latitude must be -90 to 90 and longitude -180 to 180.")
    else:
        lat = lon = None
    limit = int(body.get("limit") or 120)
    return repeaters.search(address=address, lat=lat, lon=lon, radius_km=radius, modes=modes, limit=limit)


def api_repeaters_add(body: dict[str, Any]) -> Any:
    items = body.get("items") or []
    _require(isinstance(items, list) and len(items) > 0, "Select at least one repeater to add.")
    zone_uid = body.get("zone_uid") or None
    zone_name = body.get("zone_name") or None

    def run(cp: dict[str, Any]) -> Any:
        res = repeaters.add_repeaters(cp, items, zone_uid, zone_name)
        _require(len(codec.all_channels(cp)) <= codec.MAX_CHANNELS, f"The radio holds at most {codec.MAX_CHANNELS} channels.")
        msg = f"Added {res['added']} channel(s) from {len(items)} repeater(s) to zone '{res['zone']['name']}'."
        if res.get("warnings"):
            msg += " " + " ".join(res["warnings"])
        return {"message": msg, **res}
    return STATE.mutate(run)


# ---------------------------------------------------------------------------
# HTTP server
# ---------------------------------------------------------------------------
POST_ROUTES = {
    "/api/new": api_new,
    "/api/open": api_open,
    "/api/save": api_save,
    "/api/radio/read": api_radio_read,
    "/api/radio/write": api_radio_write,
    "/api/update/check": api_update_check,
    "/api/update/install": api_update_install,
    "/api/identity": api_identity,
    "/api/settings": api_settings,
    "/api/channels/update": api_channel_update,
    "/api/channels/add": api_channel_add,
    "/api/channels/delete": api_channel_delete,
    "/api/channels/move": api_channel_move,
    "/api/channels/paste": api_channel_paste,
    "/api/channels/move_zone": api_channel_move_zone,
    "/api/channels/clear_zone": api_channel_clear_zone,
    "/api/zones/add": api_zone_add,
    "/api/zones/update": api_zone_update,
    "/api/zones/delete": api_zone_delete,
    "/api/zones/move": api_zone_move,
    "/api/contacts/add": api_contact_add,
    "/api/contacts/update": api_contact_update,
    "/api/contacts/delete": api_contact_delete,
    "/api/lists/update": api_list_update,
    "/api/lists/add": api_list_add,
    "/api/lists/delete": api_list_delete,
    "/api/lists/move": api_list_move,
    "/api/shortcuts/apply": api_shortcut_apply,
    "/api/csv/import": api_csv_import,
    "/api/repeaters/search": api_repeaters_search,
    "/api/repeaters/add": api_repeaters_add,
}


class Handler(BaseHTTPRequestHandler):
    server_version = "OpenCPS/" + __version__

    def log_message(self, fmt: str, *args: Any) -> None:
        if "/api/" not in fmt % args or (self.command == "POST"):
            return
        super().log_message(fmt, *args)

    def _cors_headers(self) -> None:
        pass

    def _send(self, status: int, body: bytes, content_type: str, extra: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if extra:
            for k, v in extra.items():
                self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status: int, obj: Any) -> None:
        self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _error(self, status: int, message: str) -> None:
        self._json(status, {"ok": False, "error": message})

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path.rstrip("/") or "/"
        query = urllib.parse.parse_qs(parsed.query)
        try:
            if route == "/api/state":
                return self._json(200, {"ok": True, "data": api_state({})})
            if route == "/api/job":
                return self._json(200, {"ok": True, "data": api_job({})})
            if route == "/api/update/status":
                return self._json(200, {"ok": True, "data": api_update_status({})})
            if route == "/api/export/channels.csv":
                with STATE.lock:
                    cp = copy.deepcopy(STATE.cp)
                name = f"{(cp.get('radio_name') or 'radio').strip().replace(' ', '_') or 'radio'}-channels.csv"
                return self._send(200, shortcuts.channels_csv(cp).encode("utf-8-sig"), "text/csv; charset=utf-8",
                                  {"Content-Disposition": f'attachment; filename="{name}"'})
            if route == "/api/export/contacts.csv":
                with STATE.lock:
                    cp = copy.deepcopy(STATE.cp)
                name = f"{(cp.get('radio_name') or 'radio').strip().replace(' ', '_') or 'radio'}-contacts.csv"
                return self._send(200, shortcuts.contacts_csv(cp).encode("utf-8-sig"), "text/csv; charset=utf-8",
                                  {"Content-Disposition": f'attachment; filename="{name}"'})
            if route.startswith("/api/export/"):
                return self._error(404, "Unknown export.")
            return self._static(route)
        except Exception as exc:
            return self._error(400, str(exc))

    def do_POST(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path.rstrip("/")
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length > 40 * 1024 * 1024:
                return self._error(413, "The request is too large.")
            raw = self.rfile.read(length) if length else b"{"
            try:
                body = json.loads(raw.decode("utf-8")) if raw.strip() else {}
            except Exception:
                body = {}
            fn = POST_ROUTES.get(route)
            if not fn:
                return self._error(404, "Unknown API action.")
            result = fn(body if isinstance(body, dict) else {})
            return self._json(200, {"ok": True, "data": result})
        except ValueError as exc:
            return self._error(400, str(exc))
        except Exception as exc:
            traceback.print_exc()
            return self._error(500, f"Unexpected error: {exc}")

    def _static(self, route: str) -> None:
        rel = "index.html" if route == "/" else route.lstrip("/")
        if ".." in rel or rel.startswith("."):
            return self._error(404, "Not found.")
        path = (WEB_DIR / rel).resolve()
        if not str(path).startswith(str(WEB_DIR.resolve())) or not path.is_file():
            # Single-page app fallback
            path = (WEB_DIR / "index.html").resolve()
        ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json", "image/svg+xml"):
            ctype += "; charset=utf-8"
        extra = {"Cache-Control": "no-cache"}
        self._send(200, path.read_bytes(), ctype, extra)


def main() -> None:
    parser = argparse.ArgumentParser(description="OpenCPS: GD-88 / DB25-D programming tool")
    parser.add_argument("--host", default="127.0.0.1", help="Address to listen on (default: 127.0.0.1, local only)")
    parser.add_argument("--port", type=int, default=8765, help="Port (default: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="Do not open the browser")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.daemon_threads = True
    url = f"http://{args.host}:{args.port}/"
    print(f"OpenCPS {__version__} is running at {url}")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping OpenCPS.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
