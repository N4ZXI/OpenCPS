"""Shortcut channel blocks and CSV import/export."""

from __future__ import annotations

import csv
import io
import re
from typing import Any

from .codec import (
    CTCSS_TONES, DCS_CODES, TONES_HZ, find_zone, new_channel, tone_index, tone_value, validate_channel,
)
from .util import format_mhz, parse_mhz, uid


def _ch(name: str, rx: str, tx: str | None = None, *, power: str = "high", wide: bool = False,
        tone: str = "", rx_only: bool = False) -> dict[str, Any]:
    c = new_channel(name[:10], analog=True)
    c["rx_mhz"] = format_mhz(parse_mhz(rx) or 0)  # type: ignore[arg-type]
    c["tx_mhz"] = format_mhz(parse_mhz(tx or rx) or 0)  # type: ignore[arg-type]
    c["power"] = power
    c["bandwidth"] = "wide" if wide else "narrow"
    c["rx_only"] = rx_only
    if tone:
        c["tx_tone_kind"] = "ctcss"
        c["tx_tone"] = tone
    return c


def _gmrs() -> list[dict[str, Any]]:
    chans: list[dict[str, Any]] = []
    interstitial = ["462.5625", "462.5875", "462.6125", "462.6375", "462.6625", "462.6875", "462.7125"]
    for i, f in enumerate(interstitial, 1):
        chans.append(_ch(f"GMRS {i}", f, power="high"))
    for i, f in enumerate(["467.5625", "467.5875", "467.6125", "467.6375", "467.6625", "467.6875", "467.7125"], 8):
        chans.append(_ch(f"GMRS {i}", f, power="low"))
    outputs = ["462.5500", "462.5750", "462.6000", "462.6250", "462.6500", "462.6750", "462.7000", "462.7250"]
    inputs = ["467.5500", "467.5750", "467.6000", "467.6250", "467.6500", "467.6750", "467.7000", "467.7250"]
    for i, f in enumerate(outputs, 15):
        chans.append(_ch(f"GMRS {i}", f, power="high"))
    # Channels 23-30: the repeater input frequencies, set for simplex use.
    for i, f in enumerate(inputs, 1):
        chans.append(_ch(f"GMRS IN{i}", f, power="high"))
    # The eight repeater channels: receive on the output, transmit on the input.
    for i, (tx, rx) in enumerate(zip(inputs, outputs), 1):
        chans.append(_ch(f"GMRS RPT{i}", rx, tx, power="high"))
    return chans


def _dots() -> list[dict[str, Any]]:
    # The 15 standard VHF and UHF business "dot" channels (the GD-88 DOT-FREQ list).
    return [
        _ch("Red Dot", "151.6250", wide=True), _ch("Purple", "151.9550", wide=True),
        _ch("Blue", "154.5700", wide=True), _ch("Green", "154.6000", wide=True),
        _ch("White", "462.5750", wide=True), _ch("Black", "462.6250", wide=True),
        _ch("Orange", "462.6750", wide=True), _ch("Brown", "464.5000", wide=True),
        _ch("Yellow", "464.5500", wide=True), _ch("J", "467.7625", wide=True),
        _ch("K", "467.8125", wide=True), _ch("S-Silver", "467.8500", wide=True),
        _ch("S-Gold", "467.8750", wide=True), _ch("S-Red", "467.9000", wide=True),
        _ch("S-Blue", "467.9250", wide=True),
    ]


BLOCKS: dict[str, dict[str, Any]] = {
    "murs": {
        "id": "murs", "title": "MURS", "zone": "MURS", "badge": "5 channels",
        "description": "Multi-Use Radio Service: the 5 VHF business/community channels.",
        "note": "Narrow FM, low power. MURS is a US service with a 2 W power limit; check the rules for your country.",
        "channels": [
            _ch("MURS 1", "151.8200", power="low"), _ch("MURS 2", "151.8800", power="low"),
            _ch("MURS 3", "151.9400", power="low"), _ch("MURS 4", "154.5700", power="low"),
            _ch("MURS 5", "154.6000", power="low"),
        ],
    },
    "gmrs": {
        "id": "gmrs", "title": "GMRS", "zone": "GMRS", "badge": "38 channels",
        "description": "Channels 1-22, the 8 repeater inputs (23-30) as simplex, and the 8 repeater channels.",
        "note": "Channels 8-14 are low power. GMRS needs a valid licence in the US. Repeater channels have no tone set: add your local repeater's tone in the channel editor. Inputs 23-30 are set to simplex (RX = TX) as requested; add a receive frequency and tone to use them through a repeater.",
        "channels": _gmrs(),
    },
    "weather": {
        "id": "weather", "title": "NOAA Weather", "zone": "Weather", "badge": "7 channels",
        "description": "The 7 US NOAA Weather Radio channels.",
        "note": "Receive only, narrow FM, low power. In most of the US, WX1-WX7 are the same seven frequencies everywhere.",
        "channels": [
            _ch("WX1", "162.4000", power="low", rx_only=True), _ch("WX2", "162.4250", power="low", rx_only=True),
            _ch("WX3", "162.4500", power="low", rx_only=True), _ch("WX4", "162.4750", power="low", rx_only=True),
            _ch("WX5", "162.5000", power="low", rx_only=True), _ch("WX6", "162.5250", power="low", rx_only=True),
            _ch("WX7", "162.5500", power="low", rx_only=True),
        ],
    },
    "calling_2m": {
        "id": "calling_2m", "title": "2 m Calling", "zone": "2m Calling", "badge": "5 channels",
        "description": "146.520 MHz national simplex calling plus widely used 2 m simplex spots.",
        "note": "Wide FM simplex, high power. 146.520 MHz is the North American 2 m calling frequency; listen before you call.",
        "channels": [
            _ch("2M CALL", "146.5200", wide=True), _ch("2M 146.55", "146.5500", wide=True),
            _ch("2M 146.58", "146.5800", wide=True), _ch("2M 147.52", "147.5200", wide=True),
            _ch("2M 147.54", "147.5400", wide=True),
        ],
    },
    "calling_440": {
        "id": "calling_440", "title": "70 cm Calling", "zone": "70cm Call", "badge": "5 channels",
        "description": "446.000 MHz national simplex calling plus popular 70 cm simplex spots.",
        "note": "Wide FM simplex, high power. 446.000 MHz is the North American 70 cm calling frequency; listen before you call.",
        "channels": [
            _ch("70CM CALL", "446.0000", wide=True), _ch("70CM .025", "446.0250", wide=True),
            _ch("70CM .050", "446.0500", wide=True), _ch("70CM .075", "446.0750", wide=True),
            _ch("70CM .500", "446.5000", wide=True),
        ],
    },
    "dots": {
        "id": "dots", "title": "Dot-Frequencies", "zone": "DOT-FREQ", "badge": "15 channels",
        "description": "The 15 VHF and UHF business \"dot\" channels: 4 VHF and 11 UHF simplex frequencies.",
        "note": "Wide FM simplex, high power. In the US, the business band needs a Part 90 licence, except Blue and Green (also MURS, 2 W) and White, Black and Orange (GMRS). Check the rules for your country.",
        "channels": _dots(),
    },
}
BLOCK_ORDER = ["murs", "gmrs", "weather", "calling_2m", "calling_440", "dots"]


def public_blocks() -> list[dict[str, Any]]:
    return [
        {k: b[k] for k in ("id", "title", "zone", "badge", "description", "note")} | {"count": len(b["channels"]), "preview": [
            {"name": c["name"], "rx_mhz": c["rx_mhz"], "tx_mhz": c["tx_mhz"], "rx_only": c["rx_only"]} for c in b["channels"][:6]
        ]}
        for b in (BLOCKS[k] for k in BLOCK_ORDER)
    ]


def unique_zone_name(cp: dict[str, Any], wanted: str) -> str:
    existing = {z["name"] for z in cp["zones"]}
    if wanted not in existing:
        return wanted[:10]
    n = 2
    while True:
        suffix = f" {n}"
        candidate = wanted[:10 - len(suffix)] + suffix
        if candidate not in existing:
            return candidate
        n += 1


def add_channels_to_zone(cp: dict[str, Any], channels: list[dict[str, Any]], zone_uid: str | None = None,
                         new_zone_name: str | None = None) -> tuple[dict[str, Any] | None, int]:
    """Append channels to an existing zone or a new zone. Returns (zone, number added)."""
    fresh = []
    for ch in channels:
        copy_ch = dict(ch)
        copy_ch["uid"] = uid("ch")
        copy_ch["_new"] = True
        fresh.append(copy_ch)
    if not fresh:
        return None, 0
    if zone_uid:
        found = find_zone(cp, zone_uid)
        if not found:
            raise ValueError("The target zone was not found.")
        zone = found[0]
        zone["channels"].extend(fresh)
        return zone, len(fresh)
    name = unique_zone_name(cp, new_zone_name or "New Zone")
    zone = {"uid": uid("zn"), "name": name, "channels": fresh}
    cp["zones"].append(zone)
    return zone, len(fresh)


def apply_block(cp: dict[str, Any], block_id: str, zone_uid: str | None = None) -> dict[str, Any]:
    block = BLOCKS.get(block_id)
    if not block:
        raise ValueError("Unknown shortcut block.")
    zone_wanted = unique_zone_name(cp, block["zone"]) if not zone_uid else None
    zone, added = add_channels_to_zone(cp, block["channels"], zone_uid, zone_wanted)
    assert zone is not None
    return {"zone": {"uid": zone["uid"], "name": zone["name"]}, "added": added, "block": block["title"]}


# ---------------------------------------------------------------------------
# CSV
# ---------------------------------------------------------------------------
CHANNEL_COLUMNS = [
    "zone", "position", "channel_number", "name", "rx_mhz", "tx_mhz", "type", "power", "bandwidth",
    "rx_only", "rx_tone_type", "rx_tone", "tx_tone_type", "tx_tone", "rx_color_code", "tx_color_code",
    "rx_slot", "tx_slot", "use_slots", "tx_policy", "contact", "rx_group", "scan_list",
]


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.strip().lower()).strip("_")


def _tone_parts(kind: str, value: str) -> tuple[str, str]:
    kind = (kind or "").strip().lower().replace("_", "").replace("-", "")
    value = (value or "").strip()
    if kind in ("off", "none", "") and value == "":
        return "off", ""
    if kind in ("dcsinv", "dcsinverted", "dcsinvert", "inverteddcs", "dcs_inv"):
        return "dcs_inv", value.lstrip("DdNn")
    if kind in ("dcs", "digitalcoded", "digitalcoded squelch"):
        return "dcs", value.lstrip("Dd")
    if kind in ("ctcss", "pl", "tone"):
        return "ctcss", value.replace(" Hz", "").replace("hz", "").strip()
    # Guess from the value when the type column gives no usable type.
    v = value.upper()
    if v.startswith("D") and len(v) == 4 and v[1:].isdigit():
        return ("dcs_inv" if v.startswith("DN") or v.endswith("N") else "dcs"), v[1:].rstrip("N").lstrip("D")
    if re.fullmatch(r"\d{3}", value) and value.zfill(3) in DCS_CODES:
        return "dcs", value.zfill(3)
    try:
        hz = float(value.replace(" Hz", ""))
        if any(abs(hz - t) < 0.05 for t in TONES_HZ):
            return "ctcss", f"{hz:.1f}"
    except ValueError:
        pass
    return "off", ""


def channels_csv(cp: dict[str, Any]) -> str:
    contact_name = {c["uid"]: c["name"] for c in cp.get("contacts", [])}
    rx_name = {g["uid"]: g["name"] for g in cp.get("rx_groups", [])}
    scan_name = {s["uid"]: s["name"] for s in cp.get("scan_lists", [])}
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(CHANNEL_COLUMNS)
    n = 0
    for zone in cp["zones"]:
        for pos, ch in enumerate(zone["channels"], 1):
            n += 1
            w.writerow([
                zone["name"], pos, n, ch["name"], ch["rx_mhz"], ch["tx_mhz"], ch["type"], ch["power"],
                ch["bandwidth"], "yes" if ch.get("rx_only") else "no",
                ch.get("rx_tone_kind", "off"), ch.get("rx_tone", ""), ch.get("tx_tone_kind", "off"), ch.get("tx_tone", ""),
                ch.get("rx_color_code", 1), ch.get("tx_color_code", 1), ch.get("rx_slot", 1), ch.get("tx_slot", 1),
                "yes" if ch.get("use_slots") else "no", ch.get("tx_policy", "always"),
                contact_name.get(ch.get("contact"), ""), rx_name.get(ch.get("rx_group"), ""), scan_name.get(ch.get("scan_list"), ""),
            ])
    return buf.getvalue()


_CHANNEL_ALIASES = {
    "zone": ["zone", "zone_name", "bank"],
    "name": ["name", "channel_name", "channel"],
    "rx_mhz": ["rx_mhz", "rx_frequency", "receive_frequency", "rx_freq", "rx"],
    "tx_mhz": ["tx_mhz", "tx_frequency", "transmit_frequency", "tx_freq", "tx"],
    "type": ["type", "mode", "channel_type"],
    "power": ["power", "tx_power", "output_power"],
    "bandwidth": ["bandwidth", "wide_narrow", "band", "channel_bandwidth"],
    "rx_only": ["rx_only", "receive_only"],
    "rx_tone_type": ["rx_tone_type", "rx_tone_kind", "decode_type"],
    "rx_tone": ["rx_tone", "rx_tone_value", "rx_ctcss", "rx_dcs", "decode", "rx_pl"],
    "tx_tone_type": ["tx_tone_type", "tx_tone_kind", "encode_type"],
    "tx_tone": ["tx_tone", "tx_tone_value", "tx_ctcss", "tx_dcs", "encode", "tx_pl"],
    "rx_color_code": ["rx_color_code", "color_code", "colour_code", "cc", "rx_cc"],
    "tx_color_code": ["tx_color_code", "tx_colour_code", "tx_cc"],
    "rx_slot": ["rx_slot", "rx_time_slot", "rx_timeslot"],
    "tx_slot": ["tx_slot", "tx_time_slot", "time_slot", "timeslot", "slot"],
    "use_slots": ["use_slots", "use_time_slots", "double_slot", "dmr_simplex"],
    "tx_policy": ["tx_policy", "transmit_when", "admit_criteria"],
    "contact": ["contact", "tx_contact", "transmit_contact", "talkgroup", "contact_name"],
    "rx_group": ["rx_group", "receive_group", "rx_group_list"],
    "scan_list": ["scan_list", "scanlist"],
}


def _bool(v: Any) -> bool:
    return str(v).strip().lower() in ("1", "yes", "true", "on", "y", "x")


def import_channels_csv(cp: dict[str, Any], text: str, mode: str = "append") -> dict[str, Any]:
    """Import channels from CSV.

    mode = replace: every zone and channel in the radio is replaced.
    mode = append: channels are appended to zones with the same name, or added as new zones.
    """
    text = text.lstrip("\ufeff")
    rows = list(csv.reader(io.StringIO(text)))
    if len(rows) < 2:
        raise ValueError("The CSV file has no channel rows.")
    header = [_norm(c) for c in rows[0]]
    col: dict[str, int] = {}
    for key, aliases in _CHANNEL_ALIASES.items():
        for alias in aliases:
            if alias in header:
                col[key] = header.index(alias)
                break
    if "name" not in col or "rx_mhz" not in col:
        raise ValueError("CSV needs at least 'name' and 'rx_mhz' columns. Export channels from this tool to get a template.")
    contact_by_name = {c["name"]: c["uid"] for c in cp.get("contacts", [])}
    rx_by_name = {g["name"]: g["uid"] for g in cp.get("rx_groups", [])}
    scan_by_name = {s["name"]: s["uid"] for s in cp.get("scan_lists", [])}
    parsed: list[tuple[str, dict[str, Any]]] = []
    errors: list[str] = []
    for line_no, row in enumerate(rows[1:], 2):
        if not any(cell.strip() for cell in row):
            continue
        def cell(key: str) -> str:
            i = col.get(key)
            return row[i].strip() if i is not None and i < len(row) else ""
        try:
            c = new_channel((cell("name") or f"CH {line_no}")[:10], analog=True)
            c["rx_mhz"] = cell("rx_mhz") or "144.0000"
            c["tx_mhz"] = cell("tx_mhz") or c["rx_mhz"]
            typ = cell("type").lower().replace(" ", "_").replace("-", "_")
            type_map = {
                "": "analog", "fm": "analog", "analog": "analog", "analogue": "analog", "am": "analog",
                "dmr": "digital", "digital": "digital", "digital_dmr": "digital", "dmr_digital": "digital",
                "both_tx_analog": "both_tx_analog", "mixed_tx_analog": "both_tx_analog",
                "both_tx_digital": "both_tx_digital", "mixed_tx_digital": "both_tx_digital",
            }
            if typ not in type_map:
                raise ValueError(f"unknown type '{cell('type')}'")
            c["type"] = type_map[typ]
            c["use_slots"] = c["type"] != "analog"
            power = cell("power").lower()
            c["power"] = "low" if power in ("low", "lo", "l", "2.5w", "2w", "1w", "0.5w") else "high"
            bw = cell("bandwidth").lower().replace(" ", "")
            c["bandwidth"] = "narrow" if bw in ("narrow", "12.5", "12.5khz", "nfm", "11k") else ("wide" if bw in ("wide", "25", "25khz", "wfm", "20k") else "narrow")
            c["rx_only"] = _bool(cell("rx_only"))
            for side in ("rx", "tx"):
                kind, value = _tone_parts(cell(f"{side}_tone_type"), cell(f"{side}_tone"))
                c[f"{side}_tone_kind"] = kind
                c[f"{side}_tone"] = value
                if kind != "off":
                    # Validate now, with a useful line number.
                    try:
                        c[f"{side}_tone"] = tone_value(kind, tone_index(kind, value))
                    except ValueError as exc:
                        raise ValueError(str(exc))
            cc = cell("rx_color_code") or cell("tx_color_code") or "1"
            try:
                cc_i = int(float(cc))
            except ValueError:
                raise ValueError(f"color code '{cc}' is not a number")
            c["rx_color_code"] = cc_i
            c["tx_color_code"] = int(float(cell("tx_color_code") or cc_i))
            slot = cell("tx_slot") or cell("rx_slot") or "1"
            slot_i = 2 if "2" in slot else 1
            c["rx_slot"] = slot_i
            c["tx_slot"] = slot_i
            if cell("use_slots") != "":
                c["use_slots"] = _bool(cell("use_slots"))
            pol = cell("tx_policy").lower().replace(" ", "_")
            pol_map = {"": "always", "always": "always", "cc_free": "cc_free", "color_code_free": "cc_free",
                       "polite_to_cc": "cc_free", "channel_free": "channel_free", "polite_to_all": "channel_free"}
            c["tx_policy"] = pol_map.get(pol, "always")
            c["contact"] = contact_by_name.get(cell("contact")) if cell("contact") else None
            c["rx_group"] = rx_by_name.get(cell("rx_group")) if cell("rx_group") else None
            c["scan_list"] = scan_by_name.get(cell("scan_list")) if cell("scan_list") else None
            c = validate_channel(c)
            c["uid"] = uid("ch")
            parsed.append((cell("zone") or "Imported", c))
        except ValueError as exc:
            errors.append(f"Line {line_no}: {exc}")
    if errors:
        raise ValueError("CSV import failed; nothing was changed.\n" + "\n".join(errors[:12]))
    if not parsed:
        raise ValueError("The CSV file has no usable channel rows.")
    if mode not in ("append", "replace"):
        raise ValueError("Unknown import mode.")
    if mode == "replace":
        cp["zones"] = []
    by_zone: dict[str, dict[str, Any]] = {}
    for zone_name, c in parsed:
        key = zone_name[:10]
        if key not in by_zone:
            existing = next((z for z in cp["zones"] if z["name"] == key), None) if mode == "append" else None
            if existing is None:
                existing = {"uid": uid("zn"), "name": key or "Imported", "channels": []}
                cp["zones"].append(existing)
            by_zone[key] = existing
        by_zone[key]["channels"].append(c)
    return {"channels": len(parsed), "zones": len(by_zone)}


CONTACT_COLUMNS = ["id", "name", "dmr_id", "type"]


def contacts_csv(cp: dict[str, Any]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(CONTACT_COLUMNS)
    for i, c in enumerate(cp.get("contacts", []), 1):
        w.writerow([i, c["name"], c["dmr_id"], c.get("type", "group")])
    return buf.getvalue()


def import_contacts_csv(cp: dict[str, Any], text: str, mode: str = "append") -> dict[str, Any]:
    """Import contacts. Accepts id/name/dmr_id/type plus common RadioID / CPEditor headings."""
    text = text.lstrip("\ufeff")
    rows = list(csv.reader(io.StringIO(text)))
    if len(rows) < 2:
        raise ValueError("The CSV file has no contact rows.")
    header = [_norm(c) for c in rows[0]]
    def find(*names: str) -> int | None:
        for name in names:
            if name in header:
                return header.index(name)
        return None
    c_id = find("dmr_id", "radio_id", "contact_id", "id", "digital_id", "user")
    c_name = find("name", "contact_name", "callsign", "call_sign")
    c_type = find("type", "call_type", "contact_type")
    first = find("first_name", "firstname")
    last = find("last_name", "lastname")
    if c_id is None or c_name is None:
        raise ValueError("Contacts CSV needs 'dmr_id' and 'name' columns (or RadioID.net style 'RADIO_ID' and 'CALLSIGN').")
    parsed: list[dict[str, Any]] = []
    errors: list[str] = []
    seen: set[int] = set()
    for line_no, row in enumerate(rows[1:], 2):
        if not any(cell.strip() for cell in row):
            continue
        def cell(i: int | None) -> str:
            return row[i].strip() if i is not None and i < len(row) else ""
        try:
            dmr = int(float(cell(c_id)))
            if not (1 <= dmr <= 0xFFFFFF):
                raise ValueError("DMR ID must be from 1 to 16777215")
            name = cell(c_name)
            if first is not None or last is not None:
                extra = (cell(first) + " " + cell(last)).strip()
                if extra and extra != name:
                    name = f"{name} {extra}".strip()
            name = name[:10]
            if not name:
                raise ValueError("name is empty")
            if any(ord(ch) < 0x20 or ord(ch) > 0x7E for ch in name):
                raise ValueError("name must use plain ASCII characters")
            typ = cell(c_type).lower().replace(" ", "_")
            if typ in ("", "group", "group_call", "talkgroup"):
                ct = "group"
            elif typ == "all_call":
                ct = "all"
            elif typ in ("private", "private_call", "single", "individual", "subscriber", "unit"):
                ct = "private"
            elif typ == "4":
                ct = "group"
            elif typ == "5":
                ct = "private"
            elif typ == "6":
                ct = "all"
            else:
                raise ValueError(f"unknown contact type '{cell(c_type)}'")
            seen.add(dmr)
            parsed.append({"uid": uid("ct"), "name": name, "dmr_id": dmr, "type": ct, "raw": ""})
        except ValueError as exc:
            errors.append(f"Line {line_no}: {exc}")
    if errors:
        raise ValueError("Contact import failed; nothing was changed.\n" + "\n".join(errors[:12]))
    if not parsed:
        raise ValueError("The CSV file has no usable contacts.")
    if mode not in ("append", "replace"):
        raise ValueError("Unknown import mode.")
    if mode == "replace":
        cp["contacts"] = []
    existing = {c["dmr_id"] for c in cp["contacts"]}
    added = 0
    for c in parsed:
        if c["dmr_id"] in existing:
            continue
        cp["contacts"].append(c)
        added += 1
    return {"contacts": added, "skipped_duplicates": len(parsed) - added}
