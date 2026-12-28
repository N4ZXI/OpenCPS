"""Entry point for the Android app: start the local OpenCPS server on loopback.

The Android app embeds CPython (Chaquopy).  The user interface is the same web
app as the desktop version; the WebView loads it from 127.0.0.1 on a free port.
"""

from __future__ import annotations

import socket
import threading


def start_server() -> int:
    """Start the OpenCPS HTTP server on a free loopback port and return the port."""
    import app as opencps_app
    from http.server import ThreadingHTTPServer

    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.bind(("127.0.0.1", 0))
    port = int(probe.getsockname()[1])
    probe.close()
    server = ThreadingHTTPServer(("127.0.0.1", port), opencps_app.Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, name="opencps-http", daemon=True).start()
    return port
