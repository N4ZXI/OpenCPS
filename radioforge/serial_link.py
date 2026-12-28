"""Serial link to a Radioddity GD-88 / DB25-D through its programming cable.

Protocol (115200 baud, 8N1, DTR and RTS on):
  * host sends a 31-byte "Flash Read " request with an address and page count,
  * radio answers with a text that names its model and holds page counts at
    bytes 18 and 20,
  * each "Read" (4 bytes) returns one 2048-byte page; after the last page a
    final "Read" returns "ChecksumR" and a big-endian 32-bit sum of all bytes,
  * "Flash Write" starts a transfer in the other direction. The radio shows
    "Flash Write" and needs about 1.5 s before it takes the first page. Page 1
    is answered with the model banner and "Write"; each further 2048-byte page
    is answered with "Write", the last with "Check", then the rest of the
    "ChecksumW" label and a 32-bit sum follow. A short pause between pages keeps
    the radio from missing the next page.

The first request after opening a port can be swallowed by the radio.  It is
normal to send the read request again when no answer arrives.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any, Callable

from . import codec

try:  # Android app only: USB serial goes through the Java USB bridge.
    from java import jclass as _jclass  # type: ignore
    _USB_BRIDGE = _jclass("com.n4zxi.opencps.UsbBridge")
except Exception:  # desktop: use pyserial
    _USB_BRIDGE = None

PAGE_SIZE = codec.PAGE_SIZE
ADDRESS = 0x003C0000
BAUD = 115200
# A page reply can take about a second while the radio writes flash.
PAGE_TIMEOUT = 10.0
# The radio needs a little time between pages (seen on a GD-88, EOPSAB.018).
PAGE_PAUSE = 0.05
# After the write request the radio erases and shows "Flash Write". It takes
# page 1 only after about 1.5 s; a page sent later still gets a "Write" answer
# but is not written.
WRITE_SETUP = 1.5


class RadioError(Exception):
    """A transfer error with a message that can be shown to the user."""


def _serial():
    try:
        import serial  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise RadioError("pyserial is not installed. Run: pip install -r requirements.txt") from exc
    return serial


def list_ports() -> list[dict[str, str]]:
    if _USB_BRIDGE is not None:
        try:
            raw = json.loads(str(_USB_BRIDGE.listPortsJson()))
        except Exception:
            raw = []
        return [
            {"device": str(p.get("device", "")), "label": str(p.get("label", "")), "description": str(p.get("description", ""))}
            for p in raw if isinstance(p, dict) and p.get("device")
        ]
    serial = _serial()
    from serial.tools import list_ports as lp
    out = []
    for p in lp.comports():
        # Skip the many built-in /dev/ttyS* motherboard ports; USB programming
        # cables show up as ttyUSB, ttyACM, ttyAMA or rfcomm.
        if re.fullmatch(r"/dev/ttyS\d+", p.device):
            continue
        out.append({"device": p.device, "label": f"{p.device} — {p.description}", "description": p.description or ""})
    # Put likely programming cables first.
    out.sort(key=lambda p: (0 if any(k in p["description"].lower() for k in ("ch340", "cp210", "ftdi", "usb serial", "uart")) else 1, p["device"]))
    return out


def read_request(address: int = ADDRESS, pages: int = 0xFF) -> bytes:
    return b"Flash Read " + address.to_bytes(4, "big") + b"\x00\x00" + pages.to_bytes(2, "big") + bytes(12)


def write_request(address: int, pages: int, more: bytes = b"") -> bytes:
    return b"Flash Write" + address.to_bytes(4, "big") + b"\x00\x00" + pages.to_bytes(2, "big") + bytes(12) + more


def _text(b: bytes) -> str:
    return b.decode("ascii", "replace")


def profile_from_answer(answer: str) -> str | None:
    if any(code in answer for code in codec.DB25_CODES):
        return "db25d"
    if any(code in answer for code in codec.GD88_CODES):
        return "gd88"
    return None


class _AndroidSerial:
    """Minimal pyserial-like port for the Android USB bridge."""

    def __init__(self) -> None:
        self.port = ""
        self.baudrate = BAUD
        self.timeout = 5.0
        self.write_timeout = 5
        self._open = False

    def open(self) -> None:
        if _USB_BRIDGE is None:
            raise RadioError("USB serial is only available in the Android app.")
        try:
            _USB_BRIDGE.open(str(self.port), int(self.baudrate), int((self.timeout or 5.0) * 1000))
        except RadioError:
            raise
        except Exception as exc:
            raise RadioError(str(exc)) from exc
        self._open = True

    def close(self) -> None:
        if self._open:
            try:
                _USB_BRIDGE.close()
            except Exception:
                pass
            self._open = False

    def reset_input_buffer(self) -> None:
        if self._open:
            try:
                _USB_BRIDGE.resetInput()
            except Exception:
                pass

    def read(self, count: int) -> bytes:
        if not self._open:
            return b""
        need = max(1, min(int(count), 4096))
        timeout = self.timeout if self.timeout and self.timeout > 0 else 5.0
        end = time.time() + timeout
        buf = bytearray()
        while len(buf) < need:
            left = end - time.time()
            if left <= 0:
                break
            # One long USB read: a 1 s window ends right when the radio's answer arrives.
            ms = max(1, min(30000, int(left * 1000)))
            started = time.time()
            try:
                data = _USB_BRIDGE.read(need - len(buf), ms)
            except RadioError:
                raise
            except Exception as exc:
                raise RadioError(str(exc)) from exc
            if data is not None and len(data) > 0:
                buf += bytes(data)
            elif time.time() - started < 0.05:
                # The bridge returned at once with no data; wait a little.
                time.sleep(0.02)
        return bytes(buf)

    def write(self, data: bytes) -> int:
        if not self._open:
            return 0
        try:
            _USB_BRIDGE.write(bytes(data), int((self.write_timeout or 5) * 1000))
        except RadioError:
            raise
        except Exception as exc:
            raise RadioError(str(exc)) from exc
        return len(data)

    def flush(self) -> None:
        pass


class Cable:
    """An open serial port with helpers for exact-length reads and idle-delimited answers."""

    def __init__(self, port: str, timeout: float = 5.0):
        if _USB_BRIDGE is not None:
            self.s: Any = _AndroidSerial()
            self.s.port = port
            self.s.timeout = timeout
        else:
            serial = _serial()
            self.s = serial.Serial()
            self.s.port = port
            self.s.baudrate = BAUD
            self.s.bytesize = serial.EIGHTBITS
            self.s.parity = serial.PARITY_NONE
            self.s.stopbits = serial.STOPBITS_ONE
            self.s.timeout = timeout
            self.s.write_timeout = 5
            self.s.dtr = True
            self.s.rts = True
        self.port = port
        self.s.open()
        self.s.reset_input_buffer()

    def close(self) -> None:
        try:
            self.s.close()
        except Exception:
            pass

    def __enter__(self) -> "Cable":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def read_exact(self, count: int, timeout: float | None = None) -> bytes:
        old = self.s.timeout
        if timeout is not None:
            self.s.timeout = timeout
        try:
            end = time.time() + (timeout if timeout is not None else (old or 5))
            buf = b""
            while len(buf) < count:
                chunk = self.s.read(count - len(buf))
                if chunk:
                    buf += chunk
                if time.time() > end:
                    break
            if len(buf) != count:
                raise RadioError(f"The radio stopped sending: expected {count} bytes, got {len(buf)}.")
            return buf
        finally:
            self.s.timeout = old

    def read_answer(self, first_timeout: float = 5.0, idle: float = 0.5, max_len: int = 512) -> bytes:
        """Read an answer that has no length: it ends at the first short silence."""
        old = self.s.timeout
        try:
            self.s.timeout = first_timeout
            first = self.s.read(1)
            if not first:
                return b""
            out = bytearray(first)
            self.s.timeout = idle
            while len(out) < max_len:
                chunk = self.s.read(1)
                if not chunk:
                    break
                out += chunk
            return bytes(out)
        finally:
            self.s.timeout = old

    def write(self, data: bytes) -> None:
        self.s.write(data)
        self.s.flush()

    def start_request(self, request: bytes, wanted: Callable[[str], bool], what: str,
                      first_timeout: float = 4.0, later_timeout: float = 2.0) -> str:
        """Send a request and wait for a useful answer. The first one may be lost."""
        for attempt in range(5):
            self.write(request)
            ans = self.read_answer(first_timeout=first_timeout if attempt == 0 else later_timeout, idle=0.5)
            text = _text(ans)
            if text and wanted(text):
                return text
            if attempt == 0:
                time.sleep(0.1)
            else:
                time.sleep(0.8)
        raise RadioError(f"No answer from the radio ({what}). Check that it is on, not in a menu, and the cable is fully seated. If a transfer was interrupted, wait a few seconds and try again.")


def identify(cable: Cable) -> dict[str, Any]:
    """Ask the radio who it is. Leaves it ready for the page requests of a read."""
    text = cable.start_request(read_request(), lambda t: "Read" in t and profile_from_answer(t) is not None,
                               "no model answer")
    answer = text.encode("ascii", "replace")
    pages = (answer[18] if len(answer) > 18 else 0) + (answer[20] if len(answer) > 20 else 0)
    if pages == 0:
        raise RadioError("The radio answered, but did not report a valid memory size.")
    profile = profile_from_answer(text)
    return {"profile": profile, "pages": pages, "answer": text}


def read_memory(port: str, on_progress: Callable[[int, int], None] | None = None) -> tuple[bytes, str]:
    """Read the complete codeplug. Returns (image bytes, profile)."""
    try:
        with Cable(port) as cable:
            info = identify(cable)
            pages = info["pages"]
            if pages > codec.MAX_PAGES:
                raise RadioError(f"The radio reported {pages} pages, more than this tool can handle (255).")
            image = bytearray()
            for p in range(pages):
                page = None
                for attempt in range(4):
                    cable.write(b"Read")
                    chunk = b""
                    try:
                        chunk = cable.read_exact(PAGE_SIZE, timeout=PAGE_TIMEOUT)
                    except RadioError:
                        # A leftover answer can be the 13-byte trailer of an interrupted transfer.
                        extra = cable.s.read(64)
                        chunk += extra
                    if len(chunk) >= PAGE_SIZE:
                        page = chunk[:PAGE_SIZE]
                        break
                    if chunk.startswith(b"ChecksumR"):
                        continue  # stale trailer: ask again
                    time.sleep(0.2)
                if page is None:
                    raise RadioError(f"The radio stopped sending at page {p + 1} of {pages}. Check the cable and try again.")
                image += page
                if on_progress:
                    on_progress(p + 1, pages)
            # Final read: checksum
            trailer = b""
            for _ in range(4):
                cable.write(b"Read")
                try:
                    trailer = cable.read_exact(13, timeout=PAGE_TIMEOUT)
                except RadioError:
                    trailer = b""
                if trailer.startswith(b"ChecksumR"):
                    break
            if not trailer.startswith(b"ChecksumR"):
                raise RadioError("The memory arrived without its checksum. The cable may be loose; read again.")
            total = int.from_bytes(trailer[9:13], "big")
            actual = sum(image) & 0xFFFFFFFF
            if total != actual:
                raise RadioError("The memory arrived damaged (checksum mismatch). Check the cable and read again.")
            return bytes(image), str(info["profile"])
    except RadioError:
        raise
    except Exception as exc:
        name = type(exc).__name__
        if "Permission" in name or "Access" in str(exc):
            raise RadioError(f"Cannot open {port}: permission denied. Add your user to the dialout group, then log out and in again.") from exc
        if "Busy" in name or "busy" in str(exc).lower():
            raise RadioError(f"Cannot open {port}: another program is using the port. Close it and try again.") from exc
        if "FileNotFound" in name or "No such file" in str(exc):
            raise RadioError(f"Cannot open {port}: the port does not exist. Check that the cable is connected.") from exc
        raise RadioError(f"Cable error: {exc}") from exc


def write_memory(port: str, image: bytes, on_progress: Callable[[int, int], None] | None = None) -> None:
    """Write a complete codeplug image to the radio."""
    codec.validate_image(image)
    if len(image) % PAGE_SIZE or len(image) > codec.MAX_PAGES * PAGE_SIZE:
        raise RadioError("This image cannot be written: it must be a whole number of pages, at most 255 pages.")
    pages = len(image) // PAGE_SIZE
    try:
        with Cable(port) as cable:
            req = write_request(ADDRESS, pages)
            # Send the request once: a further request sent during the erase would be taken for
            # page data. The radio answers with its banner only together with page 1.
            cable.write(req)
            time.sleep(WRITE_SETUP)
            total_sum = 0
            for p in range(pages):
                page = image[p * PAGE_SIZE:(p + 1) * PAGE_SIZE]
                total_sum = (total_sum + sum(page)) & 0xFFFFFFFF
                cable.write(page)
                if p == 0:
                    # Page 1 is answered with the model banner ("  Write_2M_...") and then
                    # "Write"; the ack may come in the same answer or right after it.
                    text = _text(cable.read_answer(first_timeout=5.0, idle=0.5))
                    if "Write_2M_" in text:
                        reply = "Write" if text.endswith("Write") else _text(cable.read_exact(5, timeout=3.0))
                    else:
                        reply = text[:5]
                else:
                    reply = _text(cable.read_exact(5, timeout=PAGE_TIMEOUT))
                last = p == pages - 1
                if last and reply == "Write":
                    reply = _text(cable.read_exact(5, timeout=PAGE_TIMEOUT))
                if reply != ("Check" if last else "Write"):
                    raise RadioError(f"The radio refused the data at page {p + 1} of {pages}. Write again; the radio may now hold incomplete data.")
                if last:
                    # After "Check" the radio sends the rest of "ChecksumW"
                    # ("sumW") and then the 32-bit sum, big-endian.
                    tail = cable.read_exact(8, timeout=PAGE_TIMEOUT)
                    got = int.from_bytes(tail[4:8], "big")
                    if got != total_sum:
                        raise RadioError("The radio received the data damaged (checksum mismatch). Write again.")
                if on_progress:
                    on_progress(p + 1, pages)
                if not last:
                    time.sleep(PAGE_PAUSE)
            # Let the last bytes leave before closing the port.
            time.sleep(0.3)
    except RadioError:
        raise
    except Exception as exc:
        if "Permission" in type(exc).__name__:
            raise RadioError(f"Cannot open {port}: permission denied. Add your user to the dialout group, then log out and in again.") from exc
        raise RadioError(f"Cable error during write: {exc}") from exc
