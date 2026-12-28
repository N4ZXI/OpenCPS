"""Nearby repeaters: geocode an address and search the free HearHam directory.

Data: https://hearham.com/api/repeaters/v1 (free JSON API, cached for 7 days).
Address lookup: OpenStreetMap Nominatim (one request per new address, cached).
"""

from __future__ import annotations

import json
import math
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from .codec import CTCSS_TONES, find_zone, new_channel
from .shortcuts import unique_zone_name
from .util import format_mhz, parse_mhz, uid

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
HEARHAM_URL = "https://hearham.com/api/repeaters/v1"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "OpenCPS/0.1 (local radio programming tool; contact: local user)"
CACHE_SECONDS = 7 * 24 * 3600


def _load_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _save_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _http_json(url: str, timeout: float = 25.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def geocode(query: str) -> dict[str, Any]:
    """Turn an address, ZIP/postcode, city or 'lat, lon' into coordinates."""
    q = " ".join(str(query or "").split())
    if not q:
        raise ValueError("Enter an address, city, ZIP/postcode or latitude,longitude.")
    m = re.fullmatch(r"\s*(-?\d{1,2}(?:\.\d+)?)\s*[, ]\s*(-?\d{1,3}(?:\.\d+)?)\s*", q)
    if m:
        lat, lon = float(m.group(1)), float(m.group(2))
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Latitude must be -90 to 90 and longitude -180 to 180.")
        return {"lat": lat, "lon": lon, "label": f"{lat:.5f}, {lon:.5f}", "source": "coordinates"}
    cache_path = DATA_DIR / "geocode_cache.json"
    cache = _load_json(cache_path, {})
    key = q.lower()
    hit = cache.get(key)
    if hit and time.time() - hit.get("time", 0) < 90 * 24 * 3600:
        return {**hit["result"], "source": "cache"}
    url = NOMINATIM_URL + "?" + urllib.parse.urlencode({"format": "jsonv2", "limit": 1, "q": q})
    try:
        data = _http_json(url, timeout=15)
    except Exception as exc:
        raise ValueError(f"Address lookup failed ({exc}). Check the internet connection, or type latitude,longitude instead.") from None
    if not data:
        raise ValueError("That address was not found. Try a city and state/country, a postcode, or latitude,longitude.")
    best = data[0]
    result = {"lat": float(best["lat"]), "lon": float(best["lon"]), "label": best.get("display_name", q)}
    cache[key] = {"time": time.time(), "result": result}
    _save_json(cache_path, cache)
    return {**result, "source": "OpenStreetMap"}


def load_directory() -> list[dict[str, Any]]:
    """Return the HearHam repeater list, from cache when fresh."""
    cache_path = DATA_DIR / "hearham_cache.json"
    cached = _load_json(cache_path, None)
    if isinstance(cached, dict) and isinstance(cached.get("data"), list) and time.time() - cached.get("time", 0) < CACHE_SECONDS:
        return cached["data"]
    try:
        data = _http_json(HEARHAM_URL, timeout=45)
        if not isinstance(data, list):
            raise ValueError("unexpected response")
        _save_json(cache_path, {"time": time.time(), "data": data})
        return data
    except Exception as exc:
        if isinstance(cached, dict) and isinstance(cached.get("data"), list):
            return cached["data"]  # stale cache is better than nothing
        raise ValueError(f"Could not download the HearHam repeater directory ({exc}). Check the internet connection and try again.") from None


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def _ctcss_from_text(text: str) -> str:
    """Find a CTCSS tone in fields like '100.0', 'C/77.0' or 'NAC141/141.3'."""
    for tok in re.split(r"[/,; ]+", str(text or "")):
        try:
            value = float(tok)
        except ValueError:
            continue
        if any(abs(value - t) < 0.05 for t in CTCSS_TONES):
            return f"{value:.1f}"
    return ""


def _normalize(raw: dict[str, Any], lat: float, lon: float) -> dict[str, Any] | None:
    try:
        rlat, rlon = float(raw.get("latitude")), float(raw.get("longitude"))
    except (TypeError, ValueError):
        return None
    if not (-90 <= rlat <= 90 and -180 <= rlon <= 180):
        return None
    freq = raw.get("frequency")
    try:
        freq = int(float(freq))
    except (TypeError, ValueError):
        return None
    if not (136_000_000 <= freq <= 480_000_000):
        return None
    try:
        offset = int(float(raw.get("offset") or 0))
    except (TypeError, ValueError):
        offset = 0
    mode_raw = str(raw.get("mode") or "").strip()
    upper = mode_raw.upper().replace("-", "").replace(" ", "")
    is_dmr = "DMR" in upper
    is_fm = "FM" in upper or "ANALOG" in upper
    encode = str(raw.get("encode") or "").strip()
    decode = str(raw.get("decode") or "").strip()
    cc_match = re.search(r"CC\s*(\d{1,2})", encode.upper())
    color_code = min(15, max(0, int(cc_match.group(1)))) if cc_match else 1
    fm_tx_tone = _ctcss_from_text(encode)
    fm_rx_tone = _ctcss_from_text(decode) or fm_tx_tone
    callsign = " ".join(str(raw.get("callsign") or "RPT").split())
    modes = []
    if is_fm:
        modes.append("FM")
    if is_dmr:
        modes.append("DMR")
    return {
        "id": raw.get("id"),
        "callsign": callsign,
        "city": str(raw.get("city") or "").strip(),
        "mode": mode_raw,
        "modes": modes,
        "can_add": bool(modes),
        "frequency": freq,
        "frequency_mhz": format_mhz(freq),
        "offset": offset,
        "offset_mhz": f"{offset / 1_000_000:+.4f}".rstrip("0").rstrip(".") if offset else "0",
        "tx_frequency": freq + offset,
        "tx_mhz": format_mhz(freq + offset) if 136_000_000 <= freq + offset <= 480_000_000 else "",
        "tone": fm_tx_tone,
        "rx_tone": fm_rx_tone,
        "color_code": color_code,
        "dmr_cc_known": bool(cc_match),
        "operational": bool(raw.get("operational", 1)),
        "restriction": str(raw.get("restriction") or "").strip(),
        "notes": str(raw.get("notes") or raw.get("description") or "").strip()[:500],
        "lat": rlat,
        "lon": rlon,
        "distance_km": round(_haversine_km(lat, lon, rlat, rlon), 1),
        "distance_mi": round(_haversine_km(lat, lon, rlat, rlon) * 0.621371, 1),
    }


_MODE_FILTERS = {
    "all": lambda r: True,
    "fm": lambda r: "FM" in r["modes"],
    "dmr": lambda r: "DMR" in r["modes"],
    "addable": lambda r: r["can_add"],
}


def search(address: str = "", lat: float | None = None, lon: float | None = None, radius_km: float = 80,
           modes: str = "all", limit: int = 120) -> dict[str, Any]:
    if lat is None or lon is None:
        place = geocode(address)
        lat, lon = place["lat"], place["lon"]
    else:
        place = {"lat": lat, "lon": lon, "label": f"{lat:.5f}, {lon:.5f}", "source": "coordinates"}
    radius_km = max(1.0, min(1000.0, float(radius_km)))
    mode_key = modes if modes in _MODE_FILTERS else "all"
    directory = load_directory()
    found = []
    for raw in directory:
        item = _normalize(raw, lat, lon)
        if item is None or item["distance_km"] > radius_km:
            continue
        if not _MODE_FILTERS[mode_key](item):
            continue
        found.append(item)
    found.sort(key=lambda r: (r["distance_km"], r["callsign"]))
    total = len(found)
    return {
        "place": place,
        "radius_km": radius_km,
        "modes": mode_key,
        "total": total,
        "results": found[:max(1, min(500, int(limit)))],
        "source": "HearHam.com repeater directory",
        "note": "FM tones and DMR color codes come from the directory listing. Check the repeater's own page before you transmit.",
    }


def _channel_name(callsign: str, suffix: str = "") -> str:
    base = callsign.split("/")[0].split()[0].upper() if callsign else "RPT"
    base = "".join(ch for ch in base if ch.isalnum())[:10]
    if suffix and len(base) + len(suffix) > 10:
        base = base[:10 - len(suffix)]
    return (base or "RPT") + suffix


def _ensure_local_talkgroup(cp: dict[str, Any]) -> str:
    for c in cp["contacts"]:
        if str(c.get("name", "")).strip().lower() in ("tg 9 local", "tg9 local", "local", "tg 9"):
            return c["uid"]
    c = {"uid": uid("ct"), "name": "TG 9 Local", "dmr_id": 9, "type": "group", "raw": ""}
    cp["contacts"].append(c)
    return c["uid"]


def add_repeaters(cp: dict[str, Any], items: list[dict[str, Any]], zone_uid: str | None = None,
                  zone_name: str | None = None) -> dict[str, Any]:
    """Create analog/DMR channels from selected repeater results and add them to a zone."""
    if not items:
        raise ValueError("Select at least one repeater.")
    new_channels: list[dict[str, Any]] = []
    warnings: list[str] = []
    tg_uid: str | None = None
    for r in items:
        modes = r.get("modes") or []
        callsign = str(r.get("callsign") or "RPT")
        freq = r.get("frequency")
        if freq is None:
            hz = parse_mhz(r.get("frequency_mhz", ""))
            freq = hz
        try:
            freq = int(freq)
        except (TypeError, ValueError):
            raise ValueError(f"{callsign}: invalid frequency")
        try:
            offset = int(r.get("offset") or 0)
        except (TypeError, ValueError):
            offset = 0
        tx = freq + offset
        if not (136_000_000 <= freq <= 480_000_000) or not (136_000_000 <= tx <= 480_000_000):
            raise ValueError(f"{callsign}: frequency is outside the radio's 136-480 MHz range.")
        if "FM" in modes:
            c = new_channel(_channel_name(callsign), analog=True)
            c["rx_mhz"] = format_mhz(freq)
            c["tx_mhz"] = format_mhz(tx)
            c["power"] = "high"
            c["bandwidth"] = "narrow"
            tone = str(r.get("tone") or "").strip()
            rx_tone = str(r.get("rx_tone") or tone).strip()
            if tone and tone in [f"{t:.1f}" for t in CTCSS_TONES]:
                c["tx_tone_kind"] = "ctcss"
                c["tx_tone"] = tone
            if rx_tone and rx_tone in [f"{t:.1f}" for t in CTCSS_TONES]:
                c["rx_tone_kind"] = "ctcss"
                c["rx_tone"] = rx_tone
            new_channels.append(c)
        if "DMR" in modes:
            if tg_uid is None:
                tg_uid = _ensure_local_talkgroup(cp)
            c = new_channel(_channel_name(callsign, " D" if "FM" in modes else ""), analog=False)
            c["rx_mhz"] = format_mhz(freq)
            c["tx_mhz"] = format_mhz(tx)
            c["power"] = "high"
            c["bandwidth"] = "narrow"
            try:
                cc = int(r.get("color_code", 1))
            except (TypeError, ValueError):
                cc = 1
            cc = max(0, min(15, cc))
            c["rx_color_code"] = cc
            c["tx_color_code"] = cc
            c["rx_slot"] = 1
            c["tx_slot"] = 1
            c["use_slots"] = True
            c["tx_policy"] = "always"
            c["contact"] = tg_uid
            c["rx_group"] = None
            if not r.get("dmr_cc_known", True):
                warnings.append(f"{callsign}: no color code in the listing; set to CC 1. Check the repeater before use.")
            new_channels.append(c)
    if not new_channels:
        raise ValueError("The selected repeaters use modes this radio cannot transmit (choose FM or DMR repeaters).")
    for c in new_channels:
        c["uid"] = uid("ch")
        c["_new"] = True
    if zone_uid:
        found = find_zone(cp, zone_uid)
        if not found:
            raise ValueError("The target zone was not found.")
        zone = found[0]
        zone["channels"].extend(new_channels)
    else:
        name = unique_zone_name(cp, (zone_name or "Repeaters")[:10])
        zone = {"uid": uid("zn"), "name": name, "channels": new_channels}
        cp["zones"].append(zone)
    return {"zone": {"uid": zone["uid"], "name": zone["name"]}, "added": len(new_channels), "warnings": warnings}
