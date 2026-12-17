"""Systemd supervision. Only main-loop progress may feed the display watchdog."""
import os
import socket
import time

_last_ping = None


def notify(ready=False):
    global _last_ping
    address = os.environ.get('NOTIFY_SOCKET')
    if not address:
        return False
    now = time.monotonic()
    if not ready and _last_ping is not None and 0 <= now - _last_ping < 8:
        return True
    if address.startswith('@'):
        address = '\0' + address[1:]
    # A failed notification must never prevent the controller powering off.
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
            sock.settimeout(0.25)
            sock.sendto(b'READY=1\nWATCHDOG=1' if ready else b'WATCHDOG=1', address)
        _last_ping = now
        return True
    except OSError:
        return False
