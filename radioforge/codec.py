"""Codec for the Radioddity GD-88 and DB25-D codeplug image.

The two radios share the same CPS memory layout (the same offsets are used by
RT73-utils for the DB25-D/RT73 family and by WebCPS for the GD-88).  A codeplug
is a list of zones, each holding its own channels.  Channels, contacts, RX
groups and scan lists are packed records, so this module decodes an image into
a friendly model with stable IDs, and builds a complete image from that model.

Only known fields are written.  Bytes outside the codeplug structure are copied
from the source image.  Portions of the layout follow WebCPS (AGPL-3.0).
"""

from __future__ import annotations

import copy
from typing import Any

from . import settings_defs as sd
from .util import clamp_name, format_mhz, parse_mhz, uid

PAGE_SIZE = 2048
MAX_PAGES = 255
RECORD_LENGTH = 32
CONTACT_LENGTH = 16
CONTACTS = 0x1B400
ZONE_COUNT = 0x138F
CHANNEL_COUNT = 0x1391
CONTACT_COUNT = 0x1393
RX_GROUP_OFFSET = 0xE6BF
RX_GROUP_LENGTH = 210
RX_GROUP_MEMBERS = 0x0A
RX_GROUP_MAX = 100
SCAN_LIST_OFFSET = 0x13CF
SCAN_LIST_LENGTH = 216
SCAN_LIST_MEMBERS = 0x10
SCAN_LIST_MAX = 50
LIST_COUNT = 250
CURRENT_CHANNEL = 0xFFFFFFFF
MAX_CHANNELS = 4000
MAX_CONTACTS = 2000
MAX_HZ = 480_000_000
MIN_HZ = 136_000_000
GPS_CHANNEL = 0x1354
DIGITAL_APRS = [0x0E4B + i * 8 for i in range(8)]

CHANNEL_TYPES = ["analog", "digital", "both_tx_analog", "both_tx_digital"]
TONE_KINDS = ["off", "ctcss", "dcs", "dcs_inv"]
TX_POLICIES = {"always": 0, "cc_free": 2, "channel_free": 3}
TX_POLICY_BY_CODE = {0: "always", 2: "cc_free", 3: "channel_free"}
CONTACT_TYPES = {"group": 4, "private": 5, "all": 6}
CONTACT_TYPE_BY_CODE = {4: "group", 5: "private", 6: "all"}

CTCSS_TONES = [
    67.0, 69.3, 71.9, 74.4, 77.0, 79.7, 82.5, 85.4, 88.5, 91.5, 94.8, 97.4, 100.0, 103.5, 107.2,
    110.9, 114.8, 118.8, 123.0, 127.3, 131.8, 136.5, 141.3, 146.2, 151.4, 156.7, 159.8, 162.2,
    165.5, 167.9, 171.3, 173.8, 177.3, 179.9, 183.5, 186.2, 189.9, 192.8, 196.6, 199.5, 203.5,
    206.5, 210.7, 218.1, 225.7, 229.1, 233.6, 241.8, 250.3, 254.1,
]
DCS_STANDARD = [
    "023", "025", "026", "031", "032", "036", "043", "047", "051", "053", "054", "065", "071",
    "072", "073", "074", "114", "115", "116", "122", "125", "131", "132", "134", "143", "145",
    "152", "155", "156", "162", "165", "172", "174", "205", "212", "223", "225", "226", "243",
    "244", "245", "246", "251", "252", "255", "261", "263", "265", "266", "271", "274", "306",
    "311", "315", "325", "331", "332", "343", "346", "351", "356", "364", "365", "371", "411",
    "412", "413", "423", "431", "432", "445", "446", "452", "454", "455", "462", "464", "465",
    "466", "503", "506", "516", "523", "526", "532", "546", "565", "606", "612", "624", "627",
    "631", "632", "654", "662", "664", "703", "712", "723", "731", "732", "734", "743", "754",
]
TONES_HZ = [62.5] + CTCSS_TONES
DCS_CODES = sorted(DCS_STANDARD + ["017", "050", "645", "646"])

GD88_CODES = ("880", "EHRSAB", "EHPSAB", "EOPSAB")
DB25_CODES = ("EARSAB", "300UV", "DB25")

# Metadata fields in the fixed prefix: (offset, length, key, label)
INFO_FIELDS = [
    (0x00, 16, "factory", "Factory number"),
    (0x10, 16, "serial", "Serial number"),
    (0x20, 16, "model", "Model"),
    (0x30, 31, "firmware", "Firmware"),
    (0x50, 8, "range", "Frequency range"),
    (0x60, 16, "updated", "Updated"),
    (0x70, 16, "firmware_id", "Firmware ID"),
]


# ---------------------------------------------------------------------------
# Byte helpers
# ---------------------------------------------------------------------------
def u16(raw: bytes | bytearray, off: int) -> int:
    return int.from_bytes(raw[off:off + 2], "little")


def u32(raw: bytes | bytearray, off: int) -> int:
    return int.from_bytes(raw[off:off + 4], "little")


def put_u16(raw: bytearray, off: int, value: int) -> None:
    raw[off:off + 2] = (int(value) & 0xFFFF).to_bytes(2, "little")


def put_u32(raw: bytearray, off: int, value: int) -> None:
    raw[off:off + 4] = (int(value) & 0xFFFFFFFF).to_bytes(4, "little")


def decode_ascii(field: bytes) -> str:
    end = next((i for i, b in enumerate(field) if b in (0, 0xFF)), len(field))
    return "".join(chr(b) if 0x20 <= b < 0x7F else "?" for b in field[:end])


def decode_name(field: bytes) -> str:
    return decode_ascii(field[:10]).rstrip()


def encode_name(name: str) -> bytes:
    s = clamp_name(name, 10)
    return s.encode("ascii").ljust(10, b"\x00")


def decode_raw_name(field: bytes) -> str:
    """Name for display; may be empty."""
    end = next((i for i, b in enumerate(field) if b in (0, 0xFF)), len(field))
    return "".join(chr(b) if 0x20 <= b < 0x7F else "?" for b in field[:end])


def tone_value(kind: str, index: int) -> str:
    if kind == "off":
        return ""
    table = TONES_HZ if kind == "ctcss" else DCS_CODES
    if 0 <= index < len(table):
        if kind == "ctcss":
            return f"{table[index]:.1f}"
        return table[index]
    return f"#{index}"


def tone_index(kind: str, value: Any) -> int:
    if kind == "off":
        return 0
    s = str(value).strip()
    if s.startswith("#"):
        try:
            return int(s[1:])
        except ValueError:
            return 0
    if kind == "ctcss":
        try:
            hz = float(s.replace(" Hz", ""))
        except ValueError:
            raise ValueError(f"Unknown CTCSS tone: {value}")
        for i, t in enumerate(TONES_HZ):
            if abs(t - hz) < 0.01:
                return i
        raise ValueError(f"Unknown CTCSS tone: {value}")
    s = s.zfill(3)
    if s in DCS_CODES:
        return DCS_CODES.index(s)
    raise ValueError(f"Unknown DCS code: {value}")


# ---------------------------------------------------------------------------
# Image helpers
# ---------------------------------------------------------------------------
def zones_offset_after(contacts: int) -> int:
    kib = (contacts * CONTACT_LENGTH + 1023) // 1024
    return CONTACTS + ((kib + 1) if kib % 2 == 0 else kib) * 1024


def detect_profile(data: bytes) -> str | None:
    """Return 'gd88', 'db25d', or None when the image is not for these radios."""
    label = data[0x20:0x30].decode("ascii", "ignore") + " " + data[0x70:0x80].decode("ascii", "ignore")
    if any(code in label for code in DB25_CODES):
        return "db25d"
    if any(code in label for code in GD88_CODES):
        return "gd88"
    return None


def profile_label(profile: str) -> str:
    return "DB25-D" if profile == "db25d" else "GD-88"


def validate_image(data: bytes) -> tuple[str, int, int, int, int]:
    if len(data) == 0 or len(data) % PAGE_SIZE:
        raise ValueError("Not a radio image: the size is not a whole number of 2048-byte pages.")
    if len(data) > MAX_PAGES * PAGE_SIZE:
        raise ValueError("Image is longer than 255 pages; the radio cannot receive it.")
    profile = detect_profile(data)
    if not profile:
        raise ValueError("This image is not from a GD-88 or DB25-D (model name not found).")
    if len(data) < 0x14000:
        raise ValueError("Image is too small to hold a codeplug.")
    zones = u16(data, ZONE_COUNT)
    channels = u16(data, CHANNEL_COUNT)
    contacts = u16(data, CONTACT_COUNT)
    start = zones_offset_after(contacts)
    if zones == 0 or channels == 0 or contacts == 0 or start + (zones + channels) * RECORD_LENGTH > len(data):
        raise ValueError("The zone and channel table does not fit in this image (damaged or incomplete file).")
    # Check that zones and channels fit one after the other.
    nxt = start + zones * RECORD_LENGTH
    total = 0
    for z in range(zones):
        rec = start + z * RECORD_LENGTH
        first = u16(data, rec + 0x0D)
        count = u16(data, rec + 0x0F)
        off = start + (first - 1) * RECORD_LENGTH
        if count > 0 and off != nxt:
            raise ValueError("The zone and channel table is inconsistent (damaged file).")
        nxt += count * RECORD_LENGTH
        total += count
    if total != channels:
        raise ValueError("The channel count does not match the zones (damaged file).")
    return profile, zones, channels, contacts, start


# ---------------------------------------------------------------------------
# Decode
# ---------------------------------------------------------------------------
def decode_radio_ids_list(value: int, channel_by_number: dict[int, str]) -> Any:
    if value == 0:
        return None
    if value == CURRENT_CHANNEL:
        return "current"
    return channel_by_number.get(value)


def decode_image(data: bytes, source: str = "Radio") -> dict[str, Any]:
    profile, n_zones, n_channels, n_contacts, zstart = validate_image(data)
    cp: dict[str, Any] = {
        "format": "opencps-codeplug/1",
        "profile": profile,
        "source": source,
        "dirty": False,
        "meta": {},
        "radio_name": decode_ascii(data[0x80:0x90]).rstrip(),
        "dmr_id": int.from_bytes(data[0x90:0x93], "little"),
        "contacts": [],
        "rx_groups": [],
        "scan_lists": [],
        "zones": [],
        "settings": {},
        "warnings": [],
    }
    for off, length, key, _label in INFO_FIELDS:
        cp["meta"][key] = decode_ascii(data[off:off + length]).rstrip()

    # Contacts
    contact_id_uid: dict[int, str] = {}
    for i in range(n_contacts):
        off = CONTACTS + i * CONTACT_LENGTH
        rec = data[off:off + CONTACT_LENGTH]
        cu = uid("ct")
        cid = i + 1
        contact_id_uid[cid] = cu
        type_code = rec[2]
        cp["contacts"].append({
            "uid": cu,
            "name": decode_raw_name(rec[3:13]),
            "dmr_id": int.from_bytes(rec[13:16], "little"),
            "type": CONTACT_TYPE_BY_CODE.get(type_code, "group"),
            "type_code": type_code,
            "raw": rec.hex(),
        })

    # Channel number -> uid.  The high 16 bits of a channel reference are the
    # channel's own 1-based number (the same value stored in its record).
    number_uid: dict[int, str] = {}
    raw_channels: list[tuple[int, int, int, bytes, str]] = []  # (zone, index, offset, record, uid)
    for z in range(n_zones):
        zrec = data[zstart + z * RECORD_LENGTH:zstart + (z + 1) * RECORD_LENGTH]
        first = u16(zrec, 0x0D)
        count = u16(zrec, 0x0F)
        coff = zstart + (first - 1) * RECORD_LENGTH
        for i in range(count):
            crec = data[coff + i * RECORD_LENGTH:coff + (i + 1) * RECORD_LENGTH]
            number = (z + 1) + u16(crec, 0) * 0x10000
            cu = uid("ch")
            number_uid[number] = cu
            raw_channels.append((z, i, coff + i * RECORD_LENGTH, crec, cu))

    # RX groups and scan lists, compacted; remember old place -> uid.
    rx_place_uid: dict[int, str] = {}
    for place in range(1, LIST_COUNT + 1):
        off = RX_GROUP_OFFSET + (place - 1) * RX_GROUP_LENGTH
        rec = data[off:off + RX_GROUP_LENGTH]
        name = decode_raw_name(rec[0:10])
        if not name:
            continue
        members = []
        for i in range(RX_GROUP_MAX):
            mid = u16(rec, RX_GROUP_MEMBERS + i * 2)
            if mid:
                cu = contact_id_uid.get(mid)
                if cu:
                    members.append(cu)
        gu = uid("rg")
        rx_place_uid[place] = gu
        cp["rx_groups"].append({"uid": gu, "name": name, "_place": place, "members": members})

    scan_place_uid: dict[int, str] = {}
    for place in range(1, LIST_COUNT + 1):
        off = SCAN_LIST_OFFSET + (place - 1) * SCAN_LIST_LENGTH
        rec = data[off:off + SCAN_LIST_LENGTH]
        name = decode_raw_name(rec[0:10])
        if not name:
            continue
        members = []
        for i in range(SCAN_LIST_MAX):
            num = u32(rec, SCAN_LIST_MEMBERS + i * 4)
            if num:
                cu = number_uid.get(num)
                if cu:
                    members.append(cu)
        tx_code = rec[0x0B] & 0x0F
        tx_mode = "current" if tx_code == 0 else ("last" if tx_code == 4 else "chosen")
        chosen = u32(rec, 0x0C)
        su = uid("sl")
        scan_place_uid[place] = su
        cp["scan_lists"].append({
            "uid": su, "name": name, "_place": place, "members": members,
            "talk_back": bool(rec[0x0B] & 0x20), "tx_mode": tx_mode,
            "tx_channel": number_uid.get(chosen) if tx_mode == "chosen" else None,
        })

    # Channels in their zones
    zone_objs: list[dict[str, Any]] = []
    by_zone: dict[int, list[tuple[int, bytes, str]]] = {}
    for z, i, _off, rec, cu in raw_channels:
        by_zone.setdefault(z, []).append((i, rec, cu))
    for z in range(n_zones):
        zoff = zstart + z * RECORD_LENGTH
        zone_name = decode_raw_name(data[zoff + 3:zoff + 13])
        zone: dict[str, Any] = {"uid": uid("zn"), "name": zone_name or f"Zone {z + 1}", "channels": []}
        for _i, rec, cu in sorted(by_zone.get(z, [])):
            type_code = rec[0x14] >> 6
            contact_id = rec[0x1E] | ((rec[0x1F] & 0x0F) << 8)
            rx_kind = TONE_KINDS[rec[0x1A] & 3] if (rec[0x1A] & 3) < 4 else "off"
            tx_kind = TONE_KINDS[(rec[0x1A] >> 2) & 3]
            channel = {
                "uid": cu,
                "name": decode_name(rec[2:12]),
                "rx_mhz": format_mhz(u32(rec, 0x0C)),
                "tx_mhz": format_mhz(u32(rec, 0x10)),
                "type": CHANNEL_TYPES[type_code] if type_code < len(CHANNEL_TYPES) else "analog",
                "power": "high" if rec[0x14] & 0x20 else "low",
                "bandwidth": "wide" if rec[0x14] & 0x10 else "narrow",
                "rx_only": bool(rec[0x19] & 0x10),
                "rx_tone_kind": rx_kind,
                "rx_tone": tone_value(rx_kind, rec[0x1B]),
                "tx_tone_kind": tx_kind,
                "tx_tone": tone_value(tx_kind, rec[0x1C]),
                "rx_color_code": rec[0x15] & 0x0F,
                "tx_color_code": rec[0x1D] >> 4,
                "rx_slot": 2 if rec[0x14] & 0x01 else 1,
                "tx_slot": 2 if rec[0x1D] & 0x02 else 1,
                "use_slots": bool(rec[0x1D] & 0x05),
                "tx_policy": TX_POLICY_BY_CODE.get((rec[0x15] >> 5) & 3, "always"),
                "contact": contact_id_uid.get(contact_id) if contact_id else None,
                "rx_group": rx_place_uid.get(rec[0x17]),
                "scan_list": scan_place_uid.get(rec[0x18]),
                "raw": rec.hex(),
            }
            zone["channels"].append(channel)
        zone_objs.append(zone)
    cp["zones"] = zone_objs

    # Settings
    for d in sd.DEFS:
        try:
            value = sd.read_setting(data, d)
        except Exception:
            value = "" if d.kind == "text" else 0
        if d.kind == "channel":
            value = decode_radio_ids_list(int(value), number_uid)
        cp["settings"][d.id] = value

    cp["meta"]["channels"] = sum(len(z["channels"]) for z in cp["zones"])
    cp["meta"]["zones"] = len(cp["zones"])
    cp["meta"]["contacts"] = len(cp["contacts"])
    cp["meta"]["pages"] = len(data) // PAGE_SIZE
    return cp


# ---------------------------------------------------------------------------
# Blank / default codeplug
# ---------------------------------------------------------------------------
def blank_base(profile: str = "gd88") -> bytes:
    raw = bytearray(64 * PAGE_SIZE)
    model = "Radioddity DB25D" if profile == "db25d" else "Radioddity GD-88"
    raw[0x20:0x20 + len(model)] = model.encode("ascii")
    fwid = "DRS-300UV" if profile == "db25d" else "DRS-880plus"
    raw[0x70:0x70 + len(fwid)] = fwid.encode("ascii")
    raw[0x50:0x58] = b"F136-480"
    return bytes(raw)


def new_channel(name: str = "CH 1", analog: bool = True) -> dict[str, Any]:
    return {
        "uid": uid("ch"), "name": name[:10], "rx_mhz": "144.0000", "tx_mhz": "144.0000",
        "type": "analog" if analog else "digital", "power": "high", "bandwidth": "narrow",
        "rx_only": False, "rx_tone_kind": "off", "rx_tone": "", "tx_tone_kind": "off", "tx_tone": "",
        "rx_color_code": 1, "tx_color_code": 1, "rx_slot": 1, "tx_slot": 1,
        "use_slots": not analog, "tx_policy": "always", "contact": None, "rx_group": None,
        "scan_list": None, "raw": "", "_new": True,
    }


def new_codeplug(profile: str = "gd88") -> dict[str, Any]:
    cp: dict[str, Any] = {
        "format": "opencps-codeplug/1",
        "profile": profile,
        "source": "New codeplug",
        "dirty": False,
        "meta": {
            "model": "Radioddity DB25D" if profile == "db25d" else "Radioddity GD-88",
            "firmware": "", "firmware_id": "DRS-300UV" if profile == "db25d" else "DRS-880plus",
            "factory": "", "serial": "", "updated": "", "range": "F136-480",
        },
        "radio_name": "NEW RADIO",
        "dmr_id": 0,
        "contacts": [], "rx_groups": [], "scan_lists": [], "zones": [],
        "settings": {d.id: ("" if d.kind == "text" else 0) for d in sd.DEFS},
        "warnings": [],
    }
    cp["contacts"] = [{"uid": uid("ct"), "name": "TG 9 Local", "dmr_id": 9, "type": "group", "raw": ""}]
    tg = cp["contacts"][0]["uid"]
    cp["rx_groups"] = [{"uid": uid("rg"), "name": "Local", "members": [tg]}]
    cp["scan_lists"] = [{"uid": uid("sl"), "name": "All", "members": [], "talk_back": True, "tx_mode": "current", "tx_channel": None}]
    dmr = new_channel("DMR Local", analog=False)
    dmr.update({"contact": tg, "rx_group": cp["rx_groups"][0]["uid"], "tx_policy": "always"})
    fm = new_channel("CH 1", analog=True)
    cp["zones"] = [{"uid": uid("zn"), "name": "Zone 1", "channels": [fm, dmr]}]
    cp["settings"].update({"language": 0x10, "backlight": 0x08, "key_lock": 0, "squelch_a": 3, "squelch_b": 3, "gps_channel": None, "aprs_frequency": "144.3900"})
    for i in range(1, 9):
        cp["settings"][f"digital{i}_channel"] = "current"
    return cp


# ---------------------------------------------------------------------------
# Validation / normalization
# ---------------------------------------------------------------------------
def ensure_minimums(cp: dict[str, Any]) -> None:
    """The radio needs at least one contact, one zone and one channel per zone."""
    if not cp.get("contacts"):
        cp["contacts"] = [{"uid": uid("ct"), "name": "TG 9 Local", "dmr_id": 9, "type": "group", "raw": ""}]
    if not cp.get("zones"):
        cp["zones"] = [{"uid": uid("zn"), "name": "Zone 1", "channels": [new_channel("CH 1", analog=True)]}]
    for zone in cp["zones"]:
        if not zone.get("channels"):
            zone["channels"] = [new_channel("CH 1", analog=True)]
        if not str(zone.get("name", "")).strip():
            zone["name"] = "Zone"


def clean_channel_for_save(ch: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(ch)
    out.pop("_new", None)
    out.pop("_selected", None)
    return out


def validate_channel(ch: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize channel inputs. Returns a clean copy or raises ValueError."""
    c = copy.deepcopy(ch)
    c["name"] = clamp_name(c.get("name", "CH"), 10)
    rx = parse_mhz(c.get("rx_mhz"))
    tx = parse_mhz(c.get("tx_mhz"))
    if rx is None or not (MIN_HZ <= rx <= MAX_HZ):
        raise ValueError("RX frequency must be between 136.0000 and 480.0000 MHz.")
    if tx is None or not (MIN_HZ <= tx <= MAX_HZ):
        raise ValueError("TX frequency must be between 136.0000 and 480.0000 MHz.")
    c["rx_mhz"] = format_mhz(rx)
    c["tx_mhz"] = format_mhz(tx)
    if c.get("type") not in CHANNEL_TYPES:
        raise ValueError("Unknown channel type.")
    c["power"] = "high" if c.get("power") == "high" else "low"
    c["bandwidth"] = "wide" if c.get("bandwidth") == "wide" else "narrow"
    c["rx_only"] = bool(c.get("rx_only"))
    for side in ("rx", "tx"):
        kind = c.get(f"{side}_tone_kind", "off")
        if kind not in TONE_KINDS:
            raise ValueError("Unknown tone type.")
        c[f"{side}_tone_kind"] = kind
        c[f"{side}_tone"] = "" if kind == "off" else tone_value(kind, tone_index(kind, c.get(f"{side}_tone", "")))
    for side in ("rx", "tx"):
        try:
            cc = int(c.get(f"{side}_color_code", 1))
        except (TypeError, ValueError):
            raise ValueError("Color code must be a whole number from 0 to 15.")
        if not (0 <= cc <= 15):
            raise ValueError("Color code must be a whole number from 0 to 15.")
        c[f"{side}_color_code"] = cc
        slot = 2 if int(c.get(f"{side}_slot", 1)) == 2 else 1
        c[f"{side}_slot"] = slot
    c["use_slots"] = bool(c.get("use_slots"))
    if c.get("tx_policy") not in TX_POLICIES:
        raise ValueError("Unknown 'transmit when' option.")
    c.pop("_new", None)
    return c


def _same(a: Any, b: Any) -> bool:
    return a == b


def clean_codeplug(cp: dict[str, Any]) -> dict[str, Any]:
    """Deep copy of the model without UI-only fields, ready for encoding or saving."""
    out = copy.deepcopy(cp)
    for key in ("dirty", "warnings"):
        out.pop(key, None)
    for zone in out.get("zones", []):
        zone["channels"] = [clean_channel_for_save(c) for c in zone.get("channels", [])]
    for group in out.get("rx_groups", []):
        group.pop("_place", None)
    for scan in out.get("scan_lists", []):
        scan.pop("_place", None)
    for contact in out.get("contacts", []):
        contact.pop("_selected", None)
    out["format"] = "opencps-codeplug/1"
    return out


# ---------------------------------------------------------------------------
# Encode
# ---------------------------------------------------------------------------
def encode_codeplug(cp: dict[str, Any], base: bytes | None = None) -> bytes:
    """Build a complete radio memory image from the model."""
    ensure_minimums(cp)
    profile = cp.get("profile", "gd88")
    if base is None or len(base) < CONTACTS:
        base = blank_base(profile)
    prefix = bytearray(base[:CONTACTS])
    if len(prefix) < CONTACTS:
        prefix.extend(b"\x00" * (CONTACTS - len(prefix)))

    contacts = cp["contacts"]
    if len(contacts) > MAX_CONTACTS:
        raise ValueError(f"The radio holds at most {MAX_CONTACTS} contacts (this codeplug has {len(contacts)}).")
    zones = cp["zones"]
    total_channels = sum(len(z["channels"]) for z in zones)
    if total_channels > MAX_CHANNELS:
        raise ValueError(f"The radio holds at most {MAX_CHANNELS} channels (this codeplug has {total_channels}).")
    if total_channels == 0:
        raise ValueError("The radio needs at least one channel.")

    # Radio identity
    radio_name = str(cp.get("radio_name", "") or "")[:16]
    if any(ord(ch) < 0x20 or ord(ch) > 0x7E for ch in radio_name):
        raise ValueError("Radio name must use plain ASCII characters.")
    prefix[0x80:0x90] = radio_name.encode("ascii").ljust(16, b"\x00")
    dmr_id = int(cp.get("dmr_id", 0) or 0)
    if not (0 <= dmr_id <= 0xFFFFFF):
        raise ValueError("DMR ID must be from 0 to 16777215.")
    prefix[0x90:0x93] = dmr_id.to_bytes(3, "little")

    # Contact maps
    contact_uid_num: dict[str, int] = {}
    contact_records = bytearray(len(contacts) * CONTACT_LENGTH)
    for i, c in enumerate(contacts):
        cu = c.get("uid") or uid("ct")
        c["uid"] = cu
        contact_uid_num[cu] = i + 1
        raw = bytearray.fromhex(c.get("raw", "")) if c.get("raw") else bytearray(CONTACT_LENGTH)
        if len(raw) != CONTACT_LENGTH:
            raw = bytearray(CONTACT_LENGTH)
        try:
            dmr = int(c.get("dmr_id", 0))
        except (TypeError, ValueError):
            raise ValueError(f"Contact '{c.get('name', '')}': DMR ID must be a number.")
        if not (1 <= dmr <= 0xFFFFFF):
            raise ValueError(f"Contact '{c.get('name', '')}': DMR ID must be from 1 to 16777215.")
        ctype = c.get("type")
        type_code = CONTACT_TYPES.get(ctype, c.get("type_code") if c.get("type_code") in (4, 5, 6) else 4)
        rec = bytearray(CONTACT_LENGTH)
        rec[0:2] = (i + 1).to_bytes(2, "little")
        rec[2] = type_code
        rec[3:13] = encode_name(c.get("name", "") or f"TG {i + 1}")
        rec[13:16] = dmr.to_bytes(3, "little")
        contact_records[i * CONTACT_LENGTH:(i + 1) * CONTACT_LENGTH] = rec

    # Lists (compacted in model order)
    rx_groups = cp.get("rx_groups", [])[:LIST_COUNT]
    scan_lists = cp.get("scan_lists", [])[:LIST_COUNT]
    for group in rx_groups:
        if not group.get("uid"):
            group["uid"] = uid("rg")
    for scan in scan_lists:
        if not scan.get("uid"):
            scan["uid"] = uid("sl")
    for zone in zones:
        if not zone.get("uid"):
            zone["uid"] = uid("zn")
    rx_uid_place = {g["uid"]: i + 1 for i, g in enumerate(rx_groups)}
    scan_uid_place = {s["uid"]: i + 1 for i, s in enumerate(scan_lists)}

    # Channel numbers first (scan lists refer to them)
    zstart = zones_offset_after(len(contacts))
    channel_uid_num: dict[str, int] = {}
    next_rec = len(zones)  # zero-based record place after zone records
    model_uid: dict[str, str] = {}
    for z, zone in enumerate(zones):
        for i, ch in enumerate(zone["channels"]):
            cu = ch.get("uid") or uid("ch")
            ch["uid"] = cu
            channel_uid_num[cu] = (z + 1) + (i + 1) * 0x10000
            model_uid[cu] = f"{z}:{i}"
            next_rec += 1

    total_records = len(zones) + total_channels
    size = ((zstart + total_records * RECORD_LENGTH + PAGE_SIZE - 1) // PAGE_SIZE) * PAGE_SIZE
    if size > MAX_PAGES * PAGE_SIZE:
        raise ValueError("The codeplug is too large for the radio (over 255 pages).")
    out = bytearray(size)
    out[:CONTACTS] = prefix

    # Counts and contacts
    put_u16(out, CONTACT_COUNT, len(contacts))
    out[CONTACTS:CONTACTS + len(contact_records)] = contact_records

    # Zones and channels
    put_u16(out, ZONE_COUNT, len(zones))
    put_u16(out, CHANNEL_COUNT, total_channels)
    next_rec = len(zones)
    try:
        for z, zone in enumerate(zones):
            zoff = zstart + z * RECORD_LENGTH
            zrec = bytearray(RECORD_LENGTH)
            zrec[0:2] = (z + 1).to_bytes(2, "little")
            zrec[3:13] = encode_name(zone.get("name", "") or f"Zone {z + 1}")
            count = len(zone["channels"])
            zrec[0x0D:0x0F] = (next_rec + 1).to_bytes(2, "little")
            zrec[0x0F:0x11] = count.to_bytes(2, "little")
            out[zoff:zoff + RECORD_LENGTH] = zrec
            for i, ch in enumerate(zone["channels"]):
                c = validate_channel(ch)
                # Keep normalized values in the working model
                ch.update({k: v for k, v in c.items() if k != "raw"})
                raw_hex = ch.get("raw") or ""
                rec = bytearray.fromhex(raw_hex) if raw_hex else bytearray()
                if len(rec) != RECORD_LENGTH:
                    rec = bytearray(RECORD_LENGTH)
                    put_u32(rec, 0x0C, 144_000_000)
                    put_u32(rec, 0x10, 144_000_000)
                    rec[0x14] = 0x40
                    rec[0x19] = 0x10
                    rec[0x1D] = 0x15
                # Make a new-style clean record for bitfields, but keep unknown bits.
                rec[0:2] = (i + 1).to_bytes(2, "little")
                rec[2:12] = encode_name(c["name"])
                put_u32(rec, 0x0C, parse_mhz(c["rx_mhz"]))  # type: ignore[arg-type]
                put_u32(rec, 0x10, parse_mhz(c["tx_mhz"]))  # type: ignore[arg-type]
                type_bits = CHANNEL_TYPES.index(c["type"]) << 6
                rec[0x14] = (rec[0x14] & 0x0E) | type_bits | (0x20 if c["power"] == "high" else 0) | (0x10 if c["bandwidth"] == "wide" else 0) | (1 if c["rx_slot"] == 2 else 0)
                rec[0x15] = (rec[0x15] & 0x90) | (TX_POLICIES[c["tx_policy"]] << 5) | c["rx_color_code"]
                rec[0x17] = rx_uid_place.get(ch.get("rx_group"), 0) if ch.get("rx_group") else 0
                rec[0x18] = scan_uid_place.get(ch.get("scan_list"), 0) if ch.get("scan_list") else 0
                rec[0x19] = (rec[0x19] & 0xEF) | (0x10 if c["rx_only"] else 0)
                rx_kind = TONE_KINDS.index(c["rx_tone_kind"])
                tx_kind = TONE_KINDS.index(c["tx_tone_kind"])
                rec[0x1A] = (rec[0x1A] & 0xF0) | (tx_kind << 2) | rx_kind
                rec[0x1B] = tone_index(c["rx_tone_kind"], c["rx_tone"]) if rx_kind else 0
                rec[0x1C] = tone_index(c["tx_tone_kind"], c["tx_tone"]) if tx_kind else 0
                rec[0x1D] = (rec[0x1D] & 0x08) | (c["tx_color_code"] << 4) | (2 if c["tx_slot"] == 2 else 0) | (0x05 if c["use_slots"] else 0)
                contact_num = contact_uid_num.get(ch.get("contact"), 0) if ch.get("contact") else 0
                rec[0x1E] = contact_num & 0xFF
                rec[0x1F] = (rec[0x1F] & 0xF0) | ((contact_num >> 8) & 0x0F)
                coff = zstart + next_rec * RECORD_LENGTH
                out[coff:coff + RECORD_LENGTH] = rec
                next_rec += 1
    except ValueError as exc:
        raise ValueError(str(exc)) from None

    # RX groups
    out[RX_GROUP_OFFSET:RX_GROUP_OFFSET + LIST_COUNT * RX_GROUP_LENGTH] = b"\x00" * (LIST_COUNT * RX_GROUP_LENGTH)
    for i, group in enumerate(rx_groups):
        off = RX_GROUP_OFFSET + i * RX_GROUP_LENGTH
        rec = bytearray(RX_GROUP_LENGTH)
        rec[0:10] = encode_name(group.get("name", "") or f"Group {i + 1}")
        members: list[int] = []
        for cu in group.get("members", []):
            num = contact_uid_num.get(cu)
            if num and num not in members:
                members.append(num)
        for j, num in enumerate(members[:RX_GROUP_MAX]):
            rec[RX_GROUP_MEMBERS + j * 2:RX_GROUP_MEMBERS + j * 2 + 2] = num.to_bytes(2, "little")
        out[off:off + RX_GROUP_LENGTH] = rec

    # Scan lists
    out[SCAN_LIST_OFFSET:SCAN_LIST_OFFSET + LIST_COUNT * SCAN_LIST_LENGTH] = b"\x00" * (LIST_COUNT * SCAN_LIST_LENGTH)
    for i, scan in enumerate(scan_lists):
        off = SCAN_LIST_OFFSET + i * SCAN_LIST_LENGTH
        rec = bytearray(SCAN_LIST_LENGTH)
        rec[0:10] = encode_name(scan.get("name", "") or f"Scan {i + 1}")
        members = []
        for cu in scan.get("members", []):
            num = channel_uid_num.get(cu)
            if num and num not in members:
                members.append(num)
        for j, num in enumerate(members[:SCAN_LIST_MAX]):
            rec[SCAN_LIST_MEMBERS + j * 4:SCAN_LIST_MEMBERS + j * 4 + 4] = num.to_bytes(4, "little")
        mode = scan.get("tx_mode", "current")
        if mode not in ("current", "last", "chosen"):
            mode = "current"
        code = {"current": 0, "last": 4, "chosen": 8}[mode]
        rec[0x0B] = (0x20 if scan.get("talk_back") else 0) | code
        chosen = channel_uid_num.get(scan.get("tx_channel"), 0) if mode == "chosen" and scan.get("tx_channel") else 0
        if mode == "chosen" and not chosen:
            rec[0x0B] &= 0xF0  # chosen channel is missing: fall back to current
        put_u32(rec, 0x0C, chosen)
        out[off:off + SCAN_LIST_LENGTH] = rec

    # Settings: start from the known layout of the source image, apply user values
    settings = cp.get("settings", {})
    for d in sd.DEFS:
        if d.kind == "channel":
            raw_val = settings.get(d.id)
            if raw_val == "current":
                num = CURRENT_CHANNEL
            elif raw_val is None or raw_val == "":
                num = 0
            else:
                num = channel_uid_num.get(raw_val, 0)
            sd.write_setting(out, d, num)
        elif d.id in settings:
            try:
                sd.write_setting(out, d, settings[d.id])
            except ValueError as exc:
                raise ValueError(str(exc)) from None
    return bytes(out)


# ---------------------------------------------------------------------------
# Channel / zone / contact operations
# ---------------------------------------------------------------------------
def all_channels(cp: dict[str, Any]) -> list[dict[str, Any]]:
    return [ch for zone in cp["zones"] for ch in zone["channels"]]


def find_channel(cp: dict[str, Any], channel_uid: str) -> tuple[dict[str, Any], int, int] | None:
    for z, zone in enumerate(cp["zones"]):
        for i, ch in enumerate(zone["channels"]):
            if ch.get("uid") == channel_uid:
                return zone, z, i
    return None


def find_zone(cp: dict[str, Any], zone_uid: str) -> tuple[dict[str, Any], int] | None:
    for i, zone in enumerate(cp["zones"]):
        if zone.get("uid") == zone_uid:
            return zone, i
    return None


def cleanup_refs(cp: dict[str, Any]) -> None:
    """Remove references to contacts, groups, lists and channels that no longer exist."""
    contact_uids = {c["uid"] for c in cp.get("contacts", [])}
    rx_uids = {g["uid"] for g in cp.get("rx_groups", [])}
    scan_uids = {s["uid"] for s in cp.get("scan_lists", [])}
    channel_uids = {c["uid"] for c in all_channels(cp)}
    for g in cp.get("rx_groups", []):
        g["members"] = [m for m in g.get("members", []) if m in contact_uids]
    for s in cp.get("scan_lists", []):
        s["members"] = [m for m in s.get("members", []) if m in channel_uids]
        if s.get("tx_channel") not in channel_uids:
            s["tx_channel"] = None
            if s.get("tx_mode") == "chosen":
                s["tx_mode"] = "current"
    for ch in all_channels(cp):
        if ch.get("contact") not in contact_uids:
            ch["contact"] = None
        if ch.get("rx_group") not in rx_uids:
            ch["rx_group"] = None
        if ch.get("scan_list") not in scan_uids:
            ch["scan_list"] = None
    settings = cp.get("settings", {})
    for d in sd.DEFS:
        if d.kind == "channel" and settings.get(d.id) not in (None, "", "current") and settings.get(d.id) not in channel_uids:
            settings[d.id] = None
