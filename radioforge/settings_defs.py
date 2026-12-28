"""Setting definitions for the GD-88 / DB25-D codeplug.

Only known fields are written. Every other byte is preserved from the image
that was read from the radio or opened from a file.

Storage layouts and option codes follow the WebCPS GD-88 codec (AGPL-3.0,
https://github.com/sardylan/webcps), which was checked against a real radio.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class SettingDef:
    id: str
    group: str
    tab: str
    label: str
    offset: int
    kind: str  # flag | bits | masked | number | channel | text | degrees
    bit: int = 0
    width: int = 0
    mask: int = 0
    length: int = 0
    options: tuple[tuple[int, str], ...] = ()
    min: int | None = None
    max: int | None = None
    max_len: int = 0
    unit: str = ""
    help: str = ""
    certain: bool = True


DEFS: list[SettingDef] = []


def _add(*args: Any, **kwargs: Any) -> None:
    DEFS.append(SettingDef(*args, **kwargs))


def flag(sid: str, group: str, tab: str, offset: int, bit: int, label: str, help: str = "") -> None:
    _add(sid, group, tab, label, offset, "flag", bit=bit, min=0, max=1, help=help)


def bits(sid: str, group: str, tab: str, offset: int, bit: int, width: int, label: str,
         options: list[tuple[int, str]] | tuple[tuple[int, str], ...], help: str = "",
         certain: bool = True) -> None:
    _add(sid, group, tab, label, offset, "bits", bit=bit, width=width, options=tuple(options), help=help, certain=certain)


def masked(sid: str, group: str, tab: str, offset: int, mask: int, label: str,
           options: list[tuple[int, str]] | tuple[tuple[int, str], ...], help: str = "") -> None:
    _add(sid, group, tab, label, offset, "masked", mask=mask, options=tuple(options), help=help)


def number(sid: str, group: str, tab: str, offset: int, length: int, label: str,
           mn: int, mx: int, unit: str = "", help: str = "") -> None:
    _add(sid, group, tab, label, offset, "number", length=length, min=mn, max=mx, unit=unit, help=help)


def channel(sid: str, group: str, tab: str, offset: int, label: str, help: str = "") -> None:
    _add(sid, group, tab, label, offset, "channel", length=4, help=help)


def text(sid: str, group: str, tab: str, offset: int, length: int, max_len: int, label: str,
         numeric: bool = False, help: str = "") -> None:
    _add(sid, group, tab, label, offset, "text", length=length, max_len=max_len,
         help=help, max=1 if numeric else None, min=0 if numeric else None)


def degrees(sid: str, group: str, tab: str, offset: int, limit: int, label: str, help: str = "") -> None:
    _add(sid, group, tab, label, offset, "degrees", length=4, min=0, max=limit, help=help)


ON_OFF = [(0, "Off"), (1, "On")]
STEPS_0_9 = [(i, str(i)) for i in range(10)]

# ---------------------------------------------------------------------------
# Radio
# ---------------------------------------------------------------------------
g, t = "Radio basics", "radio"
masked("language", g, t, 0x95, 0x10, "Language", [(0x10, "English"), (0, "Chinese")])
masked("backlight", g, t, 0x95, 0x28, "Backlight", [(0, "Off"), (0x08, "On"), (0x20, "Auto")])
masked("key_lock", g, t, 0x95, 0x44, "Key lock", [(0, "Off"), (0x04, "Auto"), (0x40, "Manual"), (0x44, "Manual and auto")])
bits("end_tone_type", g, t, 0x1381, 0, 2, "End tone type", [(0, "55 Hz"), (1, "120°"), (2, "180°"), (3, "240°")])
bits("scan_mode", g, t, 0x137d, 0, 2, "Scan mode", [(0, "Carrier (CO)"), (1, "Time (TO)"), (2, "Search (SE)")])
bits("recording", g, t, 0x1380, 0, 2, "Voice recording", [(0, "Off"), (1, "TX"), (2, "RX"), (3, "TX and RX")])

g = "Squelch, power and limits"
bits("squelch_a", g, t, 0x93, 0, 4, "Squelch level (VFO A)", [(i, str(i)) for i in range(10)],
     "Higher values need a stronger signal to open the speaker. 0 opens the squelch.")
bits("squelch_b", g, t, 0x93, 4, 4, "Squelch level (VFO B)", [(i, str(i)) for i in range(10)])
flag("busy_lockout", g, t, 0xa6, 7, "Busy channel lockout", "Blocks transmit while the channel is busy.")
bits("tot", g, t, 0x134f, 0, 8, "Transmit time limit (TOT)",
     [(0, "Off")] + [(i, f"{i * 10} s") for i in range(1, 50)],
     "Stops a long transmission. A value of 0 turns the limit off.")
flag("vox", g, t, 0xa6, 6, "VOX", "Hands-free transmit, controlled by your voice.")
bits("vox_sensitivity", g, t, 0xa6, 0, 4, "VOX sensitivity", [(i, str(i)) for i in range(12)])
flag("power_saving", g, t, 0x96, 2, "Power saving")
bits("power_saving_ratio", g, t, 0x96, 3, 2, "Power saving ratio", [(0, "1 : 1"), (1, "1 : 2"), (2, "1 : 4")])
bits("power_saving_delay", g, t, 0xa3, 0, 8, "Power saving delay", [(i, f"{i} s") for i in range(10, 61)])
flag("roaming", g, t, 0x137b, 0, "Roaming")
bits("roaming_mode", g, t, 0x1375, 0, 2, "Roaming mode", [(0, "Auto"), (1, "Manual"), (2, "Strongest signal first")])
bits("roaming_rssi", g, t, 0x1376, 0, 8, "Roaming signal level", [(i, f"-{90 + i} dBm") for i in range(36)])
number("connect_check", g, t, 0x1377, 1, "Connection check timer", 0, 255, "s")
number("repeater_check", g, t, 0x1378, 1, "Repeater check timer", 0, 255, "s")

# ---------------------------------------------------------------------------
# DMR and digital functions
# ---------------------------------------------------------------------------
g, t = "DMR call settings", "dmr"
bits("group_hang", g, t, 0x1350, 0, 8, "Group call hang time",
     [(i, f"{i * 500} ms") for i in range(15)] + [(15, "30 s"), (16, "60 s")],
     "How long the radio stays in a group call after you release PTT.")
bits("private_hang", g, t, 0x1351, 0, 4, "Private call hang time",
     [(i, f"{i * 500} ms") for i in range(15)],
     "How long the radio stays in a private call after you release PTT.")
flag("dtmf_on", g, t, 0x1363, 0, "DTMF")
bits("dtmf_volume", g, t, 0x1373, 0, 4, "DTMF volume", [(0, "Off")] + [(i, str(i)) for i in range(1, 13)])
bits("dtmf_duration", g, t, 0x1371, 0, 8, "DTMF tone length", [(i, f"{i * 10} ms") for i in range(5, 51)])
bits("dtmf_interval", g, t, 0x1372, 0, 8, "DTMF tone interval", [(i, f"{i * 10} ms") for i in range(5, 51)])
bits("dtmf_delay", g, t, 0x1370, 0, 8, "Delay before DTMF", [(i, f"{i * 10} ms") for i in range(5, 51)])

g = "Remote control and safety"
bits("remote_monitor_duration", g, t, 0x0fac, 0, 8, "Remote monitor length",
     [(0, "10 s")] + [(i, f"{(i + 1) * 10} s") for i in range(1, 12)])
flag("remote_monitor_accept", g, t, 0x0fad, 7, "Accept remote monitor")
flag("remote_detect_accept", g, t, 0x0fad, 5, "Accept radio detection")
flag("remote_revive_accept", g, t, 0x0fad, 4, "Accept radio enable")
flag("remote_kill_accept", g, t, 0x0fad, 6, "Accept radio disable")
flag("call_alert_accept", g, t, 0x0fad, 3, "Accept call alert")
flag("man_down", g, t, 0x1384, 0, "Man down alarm")
number("man_down_interval", g, t, 0x1352, 1, "Man down delay", 0, 255, "min")
number("man_down_angle", g, t, 0x1358, 1, "Man down tilt angle", 0, 90, "°")
number("man_down_duration", g, t, 0x1359, 1, "Man down alarm length", 0, 255, "s")
bits("encryption_level", g, t, 0x122e, 0, 8, "Voice encryption level",
     [(0, "Off"), (1, "Low"), (2, "Medium"), (3, "High"), (4, "Enhanced"), (5, "AES-256")],
     "Sets the voice scrambling/encryption level the radio offers. Only use encryption where it is permitted.")

g = "GPS and digital APRS"
flag("gps_on", g, t, 0x137a, 0, "GPS")
bits("gps_interval", g, t, 0x1353, 0, 8, "GPS update interval",
     [(0, "Off")] + [(i, f"{i * 10} s") for i in range(1, 6)] + [(i, f"{(i - 5)} min") for i in range(6, 256)])
channel("gps_channel", g, t, 0x1354, "GPS channel", "Channel used for GPS/APRS data.")
text("dtmf_code", g, t, 0x1364, 11, 11, "DTMF code")

# Digital APRS channels 1..8
_APRS_DIGITAL_HELP = "Position reports sent as DMR data. Choose the channel, destination DMR ID, call type and time slot."
for _n in range(1, 9):
    _o = 0x0E4B + (_n - 1) * 8
    channel(f"digital{_n}_channel", g, t, _o, f"Digital APRS {_n}: channel", _APRS_DIGITAL_HELP)
    number(f"digital{_n}_id", g, t, _o + 4, 3, f"Digital APRS {_n}: destination DMR ID", 0, 0xFFFFFF, "", _APRS_DIGITAL_HELP)
    bits(f"digital{_n}_type", g, t, _o + 7, 2, 1, f"Digital APRS {_n}: call type", [(0, "Private"), (1, "Group")], _APRS_DIGITAL_HELP)
    bits(f"digital{_n}_slot", g, t, _o + 7, 0, 2, f"Digital APRS {_n}: time slot", [(0, "Current"), (1, "TS1"), (2, "TS2")], _APRS_DIGITAL_HELP)
    flag(f"digital{_n}_ptt", g, t, _o + 7, 3, f"Digital APRS {_n}: send with PTT", _APRS_DIGITAL_HELP)

# ---------------------------------------------------------------------------
# APRS (analog)
# ---------------------------------------------------------------------------
g, t = "APRS beacon", "aprs"
bits("aprs_power", g, t, 0x0ea1, 0, 1, "APRS TX power", [(0, "Low"), (1, "High")])
bits("aprs_tx_delay", g, t, 0x0e9f, 0, 8, "APRS TX delay", [(i, f"{i * 20} ms") for i in range(13)])
bits("aprs_prewave", g, t, 0x0ea0, 0, 8, "APRS prewave time", [(i, f"{i * 10} ms") for i in range(26)])
bits("aprs_ssid", g, t, 0x0ea4, 0, 8, "Your APRS SSID", [(i, str(i)) for i in range(16)])
bits("aprs_dest_ssid", g, t, 0x0ea3, 0, 8, "Destination SSID", [(i, str(i)) for i in range(16)])
flag("aprs_tone", g, t, 0x0ea2, 0, "APRS tone")
bits("aprs_beacon", g, t, 0x0e8e, 0, 1, "Beacon position", [(1, "GPS"), (0, "Fixed position")])
bits("aprs_ns", g, t, 0x0e8f, 0, 1, "Latitude hemisphere", [(0, "North"), (1, "South")])
bits("aprs_ew", g, t, 0x0e90, 0, 1, "Longitude hemisphere", [(0, "East"), (1, "West")])
number("aprs_manual_interval", g, t, 0x0e8b, 1, "Manual TX interval", 0, 255, "s")
bits("aprs_auto_interval", g, t, 0x0e8c, 0, 8, "Automatic TX interval", [(i, f"{i * 30} s") for i in range(18)])
text("aprs_frequency", g, t, 0x0e99, 4, 9, "APRS frequency (MHz)", help="In MHz, for example 144.390. Range 136-174 or 400-480 MHz.")
text("aprs_callsign", g, t, 0x0eab, 6, 6, "Your callsign")
text("aprs_destination", g, t, 0x0ea5, 6, 6, "Destination callsign")
text("aprs_symbol_table", g, t, 0x0eb1, 1, 1, "APRS symbol table")
text("aprs_symbol", g, t, 0x0eb2, 1, 1, "APRS symbol")
text("aprs_path", g, t, 0x0eb3, 20, 19, "Signal path")
text("aprs_text", g, t, 0x0ec7, 60, 59, "Text sent")
degrees("aprs_latitude", g, t, 0x0e91, 90, "Fixed latitude (degrees)")
degrees("aprs_longitude", g, t, 0x0e95, 180, "Fixed longitude (degrees)")

# ---------------------------------------------------------------------------
# Buttons
# ---------------------------------------------------------------------------
BUTTONS = [
    (0x00, "Undefined"), (0x01, "High/low power"), (0x02, "Backlight"), (0x03, "Key lock"),
    (0x04, "VOX"), (0x05, "Change zone"), (0x06, "Scan"), (0x07, "Scan mode"),
    (0x08, "Repeater/talkaround"), (0x09, "Emergency alarm"), (0x0A, "Encryption"),
    (0x0B, "Contacts"), (0x0C, "Messages"), (0x0D, "Enable a radio"), (0x0E, "Detect a radio"),
    (0x0F, "Disable a radio"), (0x10, "Remote monitor"), (0x11, "Monitor"),
    (0x12, "Permanent monitor"), (0x13, "1750 Hz tone"), (0x1B, "GPS"), (0x26, "Man down"),
    (0x2C, "Recording"), (0x31, "DTMF"), (0x34, "Roaming"), (0x35, "Relay"),
    (0x36, "Relay monitor"), (0x3E, "Promiscuous mode"), (0xFF, "Not used"),
]
g, t = "Programmable keys", "buttons"
bits("long_press", g, t, 0xc1, 0, 8, "Long press length", [(i, f"{(i + 1) / 2:.1f} s") for i in range(10)])
for _n in range(1, 5):
    bits(f"p{_n}_short", g, t, 0xc1 + _n * 2, 0, 8, f"P{_n} short press", BUTTONS)
    bits(f"p{_n}_long", g, t, 0xc0 + _n * 2, 0, 8, f"P{_n} long press", BUTTONS)

# ---------------------------------------------------------------------------
# Other / tones / LEDs / microphone
# ---------------------------------------------------------------------------
g, t = "Tones and indicators", "other"
bits("profile", g, t, 0xa7, 0, 1, "Tone profile", [(0, "Standard"), (1, "Silent")])
flag("key_tone", g, t, 0xab, 7, "Key tone")
bits("key_tone_volume", g, t, 0xab, 0, 4, "Key tone volume", [(i, str(i)) for i in range(1, 14)])
flag("boot_tone", g, t, 0x95, 1, "Power-on tone")
bits("sms_tone", g, t, 0xa8, 0, 4, "Message tone", [(0, "Off")] + [(i, str(i)) for i in range(1, 6)])
bits("private_tone", g, t, 0xa9, 0, 4, "Private call tone", [(0, "Off")] + [(i, str(i)) for i in range(1, 6)], certain=False)
bits("group_tone", g, t, 0xaa, 0, 4, "Group call tone", [(0, "Off")] + [(i, str(i)) for i in range(1, 6)], certain=False)
flag("hang_up_tone", g, t, 0x12d8, 0, "End of call tone")
flag("battery_tone", g, t, 0xac, 7, "Low battery tone")
bits("battery_tone_volume", g, t, 0xac, 0, 4, "Low battery tone volume", [(i, str(i)) for i in range(1, 14)])
flag("led_all", g, t, 0xad, 4, "All LED indicators")
flag("led_tx", g, t, 0xad, 3, "TX LED")
flag("led_rx", g, t, 0xad, 2, "RX LED")
flag("led_scan", g, t, 0xad, 1, "Scan LED")
flag("led_battery", g, t, 0xad, 0, "Low battery LED")
flag("mic_gain_1", g, t, 0xa4, 7, "Microphone gain 1")
bits("mic_level_1", g, t, 0xa4, 0, 3, "Microphone gain 1 level", [(i, f"{i * 4} dB") for i in range(6)])
flag("mic_gain_2", g, t, 0xa5, 7, "Microphone gain 2")
bits("mic_level_2", g, t, 0xa5, 0, 5, "Microphone gain 2 level", [(i, f"{i} dB") for i in range(32)])
bits("mic_level_analog", g, t, 0x12ea, 0, 5, "Analog microphone gain", [(i, f"{i} dB") for i in range(1, 32)])

# ---------------------------------------------------------------------------
# Menu visibility (what the radio's own menu shows)
# ---------------------------------------------------------------------------
_MENU_FLAGS: list[tuple[str, int, int, str]] = [
    ("show_contact_list", 0xae, 0, "Contact list"), ("show_new_contact", 0xae, 1, "New contact"),
    ("show_manual_dial", 0xae, 2, "Manual dial"), ("show_ham_contacts", 0xae, 3, "Digital contacts"),
    ("show_ham_groups", 0xae, 4, "Digital groups"), ("show_call_alert", 0xba, 1, "Call alert"),
    ("show_radio_check", 0xba, 0, "Radio check"), ("show_radio_enable", 0xba, 4, "Radio enable"),
    ("show_radio_disable", 0xba, 3, "Radio disable"), ("show_radio_monitor", 0xba, 2, "Radio monitor"),
    ("show_write", 0xaf, 0, "Write a message"), ("show_quick_messages", 0xaf, 1, "Quick messages"),
    ("show_inbox", 0xaf, 2, "Inbox"), ("show_outbox", 0xaf, 3, "Outbox"), ("show_drafts", 0xaf, 4, "Drafts"),
    ("show_outgoing", 0xb0, 0, "Dialled numbers"), ("show_received", 0xb0, 1, "Received calls"),
    ("show_missed", 0xb0, 2, "Missed calls"), ("show_scan_list", 0xb1, 1, "Scan list"),
    ("show_scan_mode", 0xb1, 2, "Scan mode"), ("show_scan_on_off", 0xb1, 0, "Scan on/off"),
    ("show_roaming", 0xb1, 3, "Roaming on/off"), ("show_language", 0xb3, 0, "Language"),
    ("show_key_lock", 0xb3, 1, "Key lock"), ("show_backlight", 0xb3, 2, "Backlight"),
    ("show_leds", 0xb3, 3, "LEDs"), ("show_local_repeat", 0xbc, 0, "Local repeat"),
    ("show_display_mode", 0xb3, 4, "Display mode"), ("show_vox", 0xb3, 5, "VOX"),
    ("show_channel_switch", 0xb3, 6, "Channel switch"), ("show_factory_reset", 0xb3, 7, "Factory reset"),
    ("show_vfo", 0xbb, 0, "VFO"), ("show_sfr", 0xbd, 1, "SFR"), ("show_timeout", 0xb5, 0, "Transmission time limit"),
    ("show_power", 0xb5, 1, "Power"), ("show_slot_repeat", 0xb5, 2, "Slot repeat"),
    ("show_end_tone", 0xbd, 0, "End tone type"), ("show_busy_lockout", 0xb5, 6, "Busy channel lockout"),
    ("show_squelch", 0xb5, 4, "Squelch level"), ("show_signalling", 0xb5, 7, "Signalling"),
    ("show_bandwidth", 0xb5, 5, "Wide/narrow band"), ("show_sleep", 0xb5, 3, "Sleep mode"),
    ("show_encryption", 0xb4, 0, "Encryption"), ("show_profiles", 0xb6, 0, "Tone profiles"),
    ("show_key_tone", 0xb6, 1, "Key tone"), ("show_message_tone", 0xb6, 3, "Message tone"),
    ("show_power_on_tone", 0xb6, 7, "Power-on tone"), ("show_private_tone", 0xb6, 4, "Private call tone"),
    ("show_group_tone", 0xb6, 5, "Group call tone"), ("show_call_tone", 0xb6, 6, "Call tone"),
    ("show_gps", 0xb7, 0, "GPS"), ("show_fm_radio", 0xb7, 2, "FM radio"), ("show_time", 0xb7, 3, "Time"),
    ("show_dtmf", 0xb7, 4, "DTMF"), ("show_headset", 0xb7, 5, "Headset and speaker"),
    ("show_aprs", 0xb7, 6, "APRS"), ("show_record_set", 0xb8, 0, "Recording settings"),
    ("show_record_list", 0xb8, 1, "Recording list"), ("show_record_clear", 0xb8, 2, "Clear recordings"),
    ("show_record_space", 0xb8, 3, "Recording space"), ("show_radio_id", 0xb9, 0, "Radio ID"),
    ("show_rx_groups", 0xb9, 1, "RX groups"), ("show_zone_list", 0xb2, 0, "Zone list"),
    ("show_channel_contact", 0xb9, 2, "Channel contact"), ("show_version", 0xb9, 3, "Version"),
]
for _sid, _off, _bit, _label in _MENU_FLAGS:
    flag(_sid, "Menu visibility", "menu", _off, _bit, _label)

BY_ID: dict[str, SettingDef] = {d.id: d for d in DEFS}
TABS = ["radio", "dmr", "aprs", "buttons", "other", "menu"]
TAB_LABELS = {"radio": "Radio", "dmr": "DMR", "aprs": "APRS", "buttons": "Buttons", "other": "Other", "menu": "Menu"}
GROUP_HELP = {
    "Radio basics": "Basic display, key lock and scan behaviour.",
    "Squelch, power and limits": "Squelch levels, transmit time limit, VOX, power saving and DMR roaming.",
    "DMR call settings": "Call hang times and DTMF. Color codes and time slots are set per channel in the Channels editor.",
    "Remote control and safety": "Remote control commands, man-down alarm and voice encryption.",
    "GPS and digital APRS": "GPS reporting and position reports sent over DMR. Digital APRS entries refer to channels by name; if you move channels, the link follows.",
    "APRS beacon": "Analog APRS settings: frequency, callsign, path, symbol, fixed position and beacon timing.",
    "Programmable keys": "What each programmable key does on a short press and a long press.",
    "Tones and indicators": "Key beeps, call tones, LED indicators and microphone gain.",
    "Menu visibility": "Choose which entries the radio shows in its own menu. Turn off entries you do not need to make the radio easier to use.",
}


def read_setting(raw: bytes, d: SettingDef) -> Any:
    b = raw[d.offset] if d.offset < len(raw) else 0
    if d.kind == "flag":
        return 1 if (b >> d.bit) & 1 else 0
    if d.kind == "bits":
        return (b >> d.bit) & ((1 << d.width) - 1)
    if d.kind == "masked":
        return b & d.mask
    if d.kind == "number":
        return int.from_bytes(raw[d.offset:d.offset + d.length], "little")
    if d.kind == "channel":
        return int.from_bytes(raw[d.offset:d.offset + 4], "little")
    if d.kind == "text":
        if d.id == "aprs_frequency":
            from .util import format_mhz
            return format_mhz(int.from_bytes(raw[d.offset:d.offset + 4], "little") * 10)
        field = raw[d.offset:d.offset + d.length]
        end = next((i for i, x in enumerate(field) if x == 0), len(field))
        return field[:end].decode("ascii", "replace").rstrip("\x00 ")
    if d.kind == "degrees":
        return round(int.from_bytes(raw[d.offset:d.offset + 4], "little") / 100000.0, 5)
    raise ValueError(f"unknown setting kind {d.kind}")


def write_setting(raw: bytearray, d: SettingDef, value: Any) -> None:
    if d.kind == "flag":
        raw[d.offset] = (raw[d.offset] & ~(1 << d.bit)) | ((1 if value else 0) << d.bit)
    elif d.kind == "bits":
        mask = ((1 << d.width) - 1) << d.bit
        raw[d.offset] = (raw[d.offset] & ~mask) | ((int(value) << d.bit) & mask)
    elif d.kind == "masked":
        raw[d.offset] = (raw[d.offset] & ~d.mask) | (int(value) & d.mask)
    elif d.kind == "number":
        n = max(0, min((1 << (8 * d.length)) - 1, int(value)))
        raw[d.offset:d.offset + d.length] = n.to_bytes(d.length, "little")
    elif d.kind == "channel":
        n = int(value) & 0xFFFFFFFF
        raw[d.offset:d.offset + 4] = n.to_bytes(4, "little")
    elif d.kind == "text":
        if d.id == "aprs_frequency":
            from .util import parse_mhz
            hz = parse_mhz(str(value))
            if hz is None or hz % 10:
                raise ValueError("APRS frequency must be a valid MHz value with 10 Hz steps")
            if not (136_000_000 <= hz <= 174_000_000 or 400_000_000 <= hz <= 480_000_000):
                raise ValueError("APRS frequency must be in 136-174 or 400-480 MHz")
            raw[d.offset:d.offset + 4] = (hz // 10).to_bytes(4, "little")
        else:
            text_value = str(value)
            limit = d.max_len or d.length
            if len(text_value) > limit:
                raise ValueError(f"{d.label}: at most {limit} characters")
            if any(ord(c) < 0x20 or ord(c) > 0x7E for c in text_value):
                raise ValueError(f"{d.label}: use plain ASCII characters")
            raw[d.offset:d.offset + d.length] = text_value.encode("ascii")[:d.length].ljust(d.length, b"\x00")
    elif d.kind == "degrees":
        v = float(value)
        if not (0 <= v < d.max):
            raise ValueError(f"{d.label}: from 0 to less than {d.max}")
        raw[d.offset:d.offset + 4] = int(round(v * 100000)).to_bytes(4, "little")
    else:
        raise ValueError(f"unknown setting kind {d.kind}")


def metadata() -> dict[str, Any]:
    """Setting metadata for the browser UI."""
    out: dict[str, Any] = {"tabs": [], "groupHelp": GROUP_HELP}
    for tab in TABS:
        groups: dict[str, list[dict[str, Any]]] = {}
        for d in DEFS:
            if d.tab != tab:
                continue
            groups.setdefault(d.group, []).append({
                "id": d.id, "kind": d.kind, "label": d.label,
                "options": [{"value": v, "label": s} for v, s in d.options],
                "min": d.min, "max": d.max, "unit": d.unit, "maxLen": d.max_len,
                "help": d.help or GROUP_HELP.get(d.group, d.label), "certain": d.certain,
            })
        for group, items in groups.items():
            out["tabs"].append({
                "id": f"{tab}:{group}", "tab": tab, "label": GROUP_HELP.get(group, group) and group,
                "help": GROUP_HELP.get(group, ""), "items": items,
            })
    return out
