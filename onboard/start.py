"""Paperboard's local launcher. Only the system OpenSSH client handles login."""

import argparse
from contextlib import suppress
import hashlib
import http.client
import ipaddress
import json
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tarfile
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


HERE = Path(__file__).resolve().parent
BUNDLE = HERE / "dashboard.tar.gz"
LOOPBACK = "127.0.0.1"
PORT = 10885
CONFIG_URL = f"http://{LOOPBACK}:{PORT}/"
USERNAME = re.compile(r"[a-z_][a-z0-9_-]{0,31}")
LABEL = r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
LAN_NAME = re.compile(rf"{LABEL}(?:\.local)?", re.IGNORECASE | re.ASCII)


class SetupError(Exception):
    """Only fixed, non-sensitive messages may be displayed in the browser."""


def valid_host(name):
    if not re.fullmatch(r"[0-9.]+", name):
        return bool(LAN_NAME.fullmatch(name)) and name.lower() != "localhost"
    try:
        ip = ipaddress.IPv4Address(name)
    except ValueError:
        return False
    return ip.is_private and not (ip.is_loopback or ip.is_unspecified or ip.is_reserved)


def identity_choices():
    # The browser can only submit an index into this local list. Neither key
    # contents nor paths are accepted from HTTP. OpenSSH reads the selected key.
    choices = [("Default key or password", None)]
    if os.environ.get("EPAPER_KEY"):
        key = Path(os.environ["EPAPER_KEY"]).expanduser()
        if not key.is_absolute() or not key.is_file() or key.suffix == ".pub":
            raise SetupError("EPAPER_KEY must point to an existing local private key.")
        choices.insert(0, ("Key from this launcher", key))
    for public in sorted((Path.home() / ".ssh").glob("*.pub")):
        key = public.with_suffix("")
        if (key.is_file() and not key.is_symlink() and
                re.fullmatch(r"[\w.-]{1,80}", key.name, re.ASCII) and
                key not in (p for _, p in choices)):
            choices.append((key.name, key))
    return choices


def check_bundle(stream):
    """Validate a prebuilt, tracked-source tarball. Never walk local project files."""
    installer = False
    with tarfile.open(fileobj=stream, mode="r:gz") as archive:
        for entry in archive:
            path = PurePosixPath(entry.name)
            if (path.is_absolute() or ".." in path.parts or "\\" in entry.name
                    or not (entry.isfile() or entry.isdir())
                    or any(name in path.parts for name in (".git", ".ssh", ".venv", "__pycache__"))
                    or path.name in {"dashboard_config.json", "config.env", ".env", "token.json",
                                     "auth.json", "credentials.json", "roborock_session.pkl"}
                    or path.name.startswith((".provider-", "Paperboard-profiles", "Paperboard-Home"))
                    or path.name in {"hub.json","hub-live.json","news-settings.json","news-cache.json","github-client-id"}
                    or path.name.endswith(("_token.json", "_creds.json", ".pem", ".key", ".log"))):
                raise SetupError("Unsafe file in the installation bundle. Extract a fresh release.")
            if entry.isfile() and str(path) == "device/install-device.sh":
                installer = True
    if not installer:
        raise SetupError("The installation bundle is missing its installer. Extract a fresh release.")
    stream.seek(0)
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(131072), b""):
        digest.update(block)
    stream.seek(0)
    return digest.hexdigest()


def remote_script(digest):
    # Only a SHA-256 hex digest is interpolated. All installer output stays on
    # stderr in the console. Stdout is reserved for the stage protocol.
    script = """set -eu
echo authenticated
"""
    if digest:
        script += """if ! grep -aq 'Raspberry Pi' /proc/device-tree/model; then echo board; exit 1; fi
if ! sudo -n true 2>/dev/null; then echo sudo; exit 1; fi
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
cd "$stage"
echo upload
cat > source.tar.gz
echo 'DIGEST  source.tar.gz' | sha256sum -c - --status || { echo checksum; exit 1; }
tar -xzf source.tar.gz
echo install
bash device/install-device.sh
cd /
rm -rf -- "$stage"
trap - EXIT
""".replace("DIGEST", digest)
    # Periodic writes ensure that the remote shell exits if the client vanishes.
    return script + """echo waiting
while sleep 10; do echo alive; done"""


def ssh_command(executable, host, user, key, digest):
    args = [executable, "-T", "-F", "none", "-o", "StrictHostKeyChecking=ask",
            "-o", "ExitOnForwardFailure=yes", "-o", "ConnectTimeout=12",
            "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=3",
            "-L", f"{LOOPBACK}:{PORT}:{LOOPBACK}:{PORT}"]
    if key:
        args.extend(["-o", "IdentitiesOnly=yes", "-i", str(key)])
    return [*args, "-l", user, host, remote_script(digest)]


def wait_for_config(process):
    for _ in range(20):
        if process.poll() is not None:
            break
        client = http.client.HTTPConnection(LOOPBACK, PORT, timeout=3)
        try:
            client.request("GET", "/api/session")
            response = client.getresponse()
            if response.status == 200:
                session = json.loads(response.read(2048))
                if (isinstance(session, dict) and session.get("local") is True
                        and session.get("signedIn") is True and process.poll() is None):
                    return
        except (OSError, ValueError, http.client.HTTPException):
            pass
        finally:
            client.close()
        time.sleep(1)
    raise SetupError("The configurator did not answer. Check the Pi service or install the dashboard first.")


def stop(process):
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


class Launcher:
    def __init__(self, ssh, auto_open=True):
        self.ssh = ssh
        self.auto_open = auto_open
        self.keys = identity_choices()
        self.token = secrets.token_urlsafe(32)
        self.changed = threading.Condition()
        self.process = None
        self.phase = "idle"
        self.mode = ""
        self.message = ""
        self.progress = 0

    def defaults(self):
        host = os.environ.get("EPAPER_HOST", "epaper.local")
        user = os.environ.get("EPAPER_USER", "")
        return {"host": host if valid_host(host) else "epaper.local",
                "user": user if USERNAME.fullmatch(user) else "",
                "keys": [name for name, _ in self.keys], "bundled": BUNDLE.is_file()}

    def state(self):
        return {"phase": self.phase, "mode": self.mode, "message": self.message,
                "progress": self.progress}

    def update(self, phase, message="", progress=0):
        with self.changed:
            self.phase, self.message, self.progress = phase, message, progress
            self.changed.notify_all()

    def start(self, request):
        if set(request) != {"host", "user", "key", "mode"}:
            raise SetupError("Check the connection fields.")
        host, user, key, mode = (request[k] for k in ("host", "user", "key", "mode"))
        if not isinstance(host, str) or not valid_host(host):
            raise SetupError("Enter a Pi hostname, .local name or private IPv4 address.")
        if not isinstance(user, str) or not USERNAME.fullmatch(user) or user == "root":
            raise SetupError("Enter the non-root username you chose in Raspberry Pi Imager.")
        if (type(key) is not int or not 0 <= key < len(self.keys)
                or mode not in ("connect", "install")):
            raise SetupError("Check the connection options.")
        with self.changed:
            if self.phase not in ("idle", "error"):
                raise SetupError("A connection is already active.")
            self.mode = mode
            self.update("lookup")
            threading.Thread(target=self.run, args=(host, user, self.keys[key][1]),
                             daemon=True).start()

    def disconnect(self):
        with self.changed:
            if self.phase != "ready":
                raise SetupError("Wait for setup to finish before disconnecting.")
            self.update("closing")
            process = self.process
        stop(process)

    def run(self, host, user, key):
        stream = process = None
        error = ""
        try:
            if self.mode == "install":
                if not BUNDLE.is_file():
                    raise SetupError("Extract the full ZIP so dashboard.tar.gz is beside start.py.")
                stream = BUNDLE.open("rb")
            digest = check_bundle(stream) if stream else None
            try:
                socket.getaddrinfo(host, 22, type=socket.SOCK_STREAM)
            except socket.gaierror:
                raise SetupError("Pi name not found. Check Wi-Fi and try its IP from your router.") from None
            self.update("login")
            print(f"\nConnecting to {user}@{host}. Check the host fingerprint before accepting.", flush=True)
            args = ssh_command(self.ssh, host, user, key, digest)
            # A real console remains attached so OpenSSH can prompt directly.
            process = subprocess.Popen(args, env={**os.environ, "SSH_ASKPASS_REQUIRE": "never"},
                                       stdin=subprocess.PIPE if stream else subprocess.DEVNULL,
                                       stdout=subprocess.PIPE)
            self.process = process
            self.follow(process, stream)
        except SetupError as exc:
            error = str(exc)
        except (OSError, EOFError, tarfile.TarError, subprocess.SubprocessError):
            error = "Could not complete setup. Check the ZIP, OpenSSH and the setup window."
        finally:
            with suppress(OSError):
                stop(process)
            if process:
                process.stdout.close()
                if process.stdin:
                    with suppress(OSError):
                        process.stdin.close()
            if stream:
                stream.close()
            self.process = None
            self.update("error" if error else "idle", error)

    def follow(self, process, stream):
        errors = {
            b"board": "This host did not identify as a Raspberry Pi. Check the address.",
            b"sudo": "The Pi account needs passwordless sudo for installation. Check sudo -n true on the Pi.",
            b"checksum": "Upload verification failed. Check the ZIP and retry.",
        }
        for line in iter(lambda: process.stdout.readline(4096), b""):
            event = line.strip()
            if event in errors:
                raise SetupError(errors[event])
            if event == b"authenticated" and self.phase == "login":
                self.update("verified")
            elif event == b"upload" and stream and self.phase == "verified":
                self.update("upload")
                shutil.copyfileobj(stream, process.stdin, 65536)
                process.stdin.close()
            elif event == b"install" and self.phase == "upload":
                self.update("install")
            elif event.startswith(b"PAPERBOARD_STAGE ") and self.phase == "install":
                number = event.split()[1]
                if number.isdigit() and len(number) <= 3 and int(number) <= 100:
                    self.update("install", progress=int(number))
                    print(f"Installing Paperboard ({int(number)}%)", flush=True)
            elif event.startswith((b"Dashboard address ", b"Certificate SHA-256 ")):
                # The LAN address and fingerprint stay in the local terminal.
                print("".join(chr(n) for n in event if 32 <= n < 127), flush=True)
            elif event == b"waiting" and self.phase == ("install" if stream else "verified"):
                self.update("waiting")
                wait_for_config(process)
                self.update("ready")
                if self.auto_open:
                    with suppress(webbrowser.Error, OSError):
                        webbrowser.open_new_tab(CONFIG_URL)
        if self.phase == "closing":
            return
        if self.phase == "login":
            raise SetupError("SSH could not connect. Check the setup window, login and local port 10885.")
        if self.phase == "ready":
            raise SetupError("SSH disconnected. Connect again to reopen the configurator.")
        raise SetupError("Installation stopped. Check the setup window for the failed step.")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(15)
        self.app = self.server.app

    def headers_for(self, status, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; "
                         "object-src 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()

    def reply(self, status, data):
        self.headers_for(status, "application/json")
        self.wfile.write(json.dumps(data).encode())

    def allowed(self, api=False):
        address = f"{LOOPBACK}:{self.server.server_port}"
        origin = self.headers.get("Origin")
        if self.headers.get_all("Host") != [address] or self.headers.get(
                "Sec-Fetch-Site", "none") not in ("none", "same-origin"):
            return False
        if (origin or self.command == "POST") and origin != "http://" + address:
            return False
        return not api or secrets.compare_digest(
            self.headers.get("X-Paperboard", "").encode(), self.app.token.encode())

    def do_GET(self):
        if not self.allowed(self.path.startswith("/api/")):
            return self.reply(403, {})
        if self.path == "/api/defaults":
            return self.reply(200, self.app.defaults())
        if self.path == "/api/events":
            return self.events()
        assets = {"/": ("index.html", "text/html; charset=utf-8"),
                  "/setup.css": ("setup.css", "text/css"),
                  "/setup.js": ("setup.js", "text/javascript"),
                  "/coast.svg": ("coast.svg", "image/svg+xml")}
        if self.path not in assets:
            return self.reply(404, {})
        name, content_type = assets[self.path]
        body = (HERE / name).read_bytes()
        self.headers_for(200, content_type)
        self.wfile.write(body.replace(b"__TOKEN__", self.app.token.encode()))

    def events(self):
        self.headers_for(200, "application/x-ndjson")
        try:
            while True:
                with self.app.changed:
                    state = self.app.state()
                self.wfile.write(json.dumps(state).encode() + b"\n")
                self.wfile.flush()
                with self.app.changed:
                    self.app.changed.wait_for(lambda: self.app.state() != state, timeout=10)
        except OSError:
            pass  # Browser left the setup page. Keep the tunnel active.

    def do_POST(self):
        if not self.allowed(api=True):
            return self.reply(403, {})
        if self.headers.get("Content-Type") != "application/json" or "Transfer-Encoding" in self.headers:
            return self.reply(415, {})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1024:
                return self.reply(400, {})
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                return self.reply(400, {})
            if self.path == "/api/start":
                self.app.start(body)
            elif self.path == "/api/disconnect" and not body:
                self.app.disconnect()
            else:
                return self.reply(404, {})
        except SetupError as exc:
            return self.reply(400, {"error": str(exc)})
        except (TypeError, ValueError):
            return self.reply(400, {})
        self.reply(200, {})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true", help="print the URL without opening tabs")
    parser.add_argument("--install", action="store_true",
                        help="update the Pi specified by EPAPER_HOST, EPAPER_USER and EPAPER_KEY")
    args = parser.parse_args()
    ssh = shutil.which("ssh")
    if os.name == "nt":
        native = Path(os.environ["SystemRoot"]) / "System32" / "OpenSSH" / "ssh.exe"
        if native.is_file():
            ssh = str(native)
    if not ssh:
        sys.exit("Install the OpenSSH Client optional feature in Windows or your system's openssh-client.")
    try:
        app = Launcher(ssh, not args.no_browser)
    except SetupError as exc:
        sys.exit(str(exc))
    with ThreadingHTTPServer((LOOPBACK, 0), Handler) as httpd:
        httpd.app = app
        url = f"http://{LOOPBACK}:{httpd.server_port}/"
        print(f"Paperboard setup  {url}\nKeep this window open. Press Ctrl+C to finish.", flush=True)
        try:
            if args.install:
                if not all(os.environ.get(k) for k in ("EPAPER_HOST","EPAPER_USER","EPAPER_KEY")):
                    sys.exit("Specify EPAPER_HOST, EPAPER_USER and EPAPER_KEY or use the interactive setup page.")
                try:
                    app.start(dict(mode="install", key=0, host=os.environ["EPAPER_HOST"],
                                   user=os.environ["EPAPER_USER"]))
                except SetupError as exc:
                    sys.exit(str(exc))
                with app.changed:
                    app.changed.wait_for(lambda: app.phase in ("verified","upload","install","waiting","ready","error"))
                    if app.phase=="error":
                        sys.exit(app.message)
            if app.auto_open and app.phase!="ready":
                threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
            httpd.serve_forever()
        except KeyboardInterrupt:
            stop(app.process)


if __name__ == "__main__":
    main()
