"""Check the units and first acknowledged frame before accepting an installation."""
from http.client import HTTPConnection, HTTPException
import json
from pathlib import Path
import subprocess
import sys
import time


PANEL = "epaper-dashboard.service"
WEB = "paperboard-web.service"
WATCH = "paperboard-restart.path"
FRAME = Path("/run/epaper-house/last.json")


def pid(unit):
    return int(subprocess.check_output(["systemctl", "show", "--property=MainPID",
                                        "--value", unit], text=True).strip())


def web_ready():
    connection = HTTPConnection("127.0.0.1", 10885, timeout=3)
    try:
        connection.request("GET", "/")
        return connection.getresponse().status == 200
    except (HTTPException, OSError):
        return False
    finally:
        connection.close()


def check(started):
    # On a Zero W, allow a minute boundary, a full init and a partial transfer.
    deadline = time.monotonic() + 150
    panel, web = pid(PANEL), pid(WEB)
    if not panel or not web:
        raise SystemExit("A dashboard process failed to start.")
    ready = False
    while time.monotonic() < deadline:
        if pid(PANEL) != panel or pid(WEB) != web:
            raise SystemExit("A dashboard process exited during startup.")
        if not ready:
            ready = web_ready()
        if ready and FRAME.is_file():
            try:
                meta = json.loads(FRAME.read_text())
                rendered = meta['rendered']
                parked = meta.get('sleepAt') if meta.get('sleeping') else meta.get('standbyAt')
                fresh = started <= rendered <= parked <= time.time() and not meta.get('fault')
            except (OSError, KeyError, ValueError, TypeError):
                fresh = False
            if fresh and web_ready():
                subprocess.run(["systemctl", "is-active", "--quiet", WATCH], check=True)
                watchdog = subprocess.check_output(["systemctl", "show", "--property=WatchdogUSec",
                                                     "--value", PANEL], text=True).strip()
                if watchdog in ("", "0", "0s", "infinity"):
                    raise SystemExit("The display watchdog is disabled.")
                return
        time.sleep(3)
    raise SystemExit("Timed out waiting for dashboard startup.")


if __name__ == "__main__":
    check(int(sys.argv[1]))
