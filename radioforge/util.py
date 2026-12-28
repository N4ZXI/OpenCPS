"""Small shared helpers."""

from __future__ import annotations

import re
import uuid
from typing import Any


def uid(prefix: str = "id") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def parse_mhz(text: Any) -> int | None:
    """Parse a frequency in MHz into Hz, or None."""
    s = str(text).strip().replace(",", ".")
    m = re.fullmatch(r"(\d{1,3})(?:\.(\d{0,6}))?", s)
    if not m:
        return None
    whole, frac = m.group(1), (m.group(2) or "")
    return int(whole) * 1_000_000 + int(frac.ljust(6, "0") or 0)


def format_mhz(hz: int) -> str:
    """Format Hz as MHz with 4 decimals, or 5 when a finer step needs it."""
    frac = f"{hz % 1_000_000:06d}"[:5]
    return f"{hz // 1_000_000}.{frac[:-1] if frac.endswith('0') else frac}"


def clamp_name(name: Any, max_len: int = 10) -> str:
    s = "".join(c if 0x20 <= ord(c) < 0x7F else "?" for c in str(name))[:max_len]
    if not s.strip():
        raise ValueError("Name cannot be empty")
    return s
