"""Public RSS/Atom headlines. Only the collector starts a background reader.

Keep subscriptions in the device's private Hub document. Only plain display
fields enter the reading snapshot. Never fetch article pages or media.
"""
import html
import http.client
import ipaddress
import re
import socket
import ssl
import threading
import time
import xml.etree.ElementTree as ET
from contextlib import closing
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import parse_qsl, quote, urlencode, urljoin, urlsplit, urlunsplit


REFRESH = 20 * 60
EXPIRE = 6 * 3600
ARTICLE_AGE = 7 * 86400
MAX_BYTES = 1024 * 1024
TIMEOUT = 12
MAX_FEEDS = 6
DEFAULT = {"feeds": [], "topic": ""}
_BAD_URL = "Choose a public HTTPS feed on port 443 without passwords or access tokens."
_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_CREDENTIAL = re.compile(r"(?:token|password|passwd|signature|secret|credential|auth|"
                         r"api[-_]?key|^(?:key|sig|jwt|session|code|access)$)", re.I)
_DNS_SLOT = threading.BoundedSemaphore(1)
_SPECIAL = tuple(map(ipaddress.ip_network, (
    # Include special-use blocks misclassified as global by some older Pi OS runtimes.
    "192.0.0.0/24", "192.88.99.0/24", "2001::/23", "2001:db8::/32", "3fff::/20",
)))
_UNICAST_V6 = ipaddress.ip_network("2000::/3")


def _url(value, *, article=False):
    """Accept public DNS names only. Validate again at each redirect."""
    if (not isinstance(value, str) or not 1 <= len(value) <= 2048
            or not value.isprintable() or re.search(r'[\s\\<>"\x60]', value)):
        raise ValueError(_BAD_URL)
    try:
        u = urlsplit(value)
        host = u.hostname or ""
        port = u.port
    except ValueError:
        raise ValueError(_BAD_URL) from None
    labels = host.split(".")
    if (u.scheme != "https" or port not in (None, 443)
            or u.netloc.lower() not in (host, host + ":443")
            or not host.isascii() or len(host) > 253 or len(labels) < 2
            or not all(_LABEL.fullmatch(label) for label in labels)
            or not re.fullmatch(r"[a-z]{2,63}|xn--[a-z0-9-]+", labels[-1])
            or labels[-1] in ("localhost", "local", "localdomain", "internal", "lan", "home",
                              "invalid", "test", "example", "onion", "arpa", "corp")
            or (u.fragment and not article)):
        raise ValueError(_BAD_URL)
    try:
        pairs = parse_qsl(u.query, keep_blank_values=True, max_num_fields=48)
    except ValueError:
        raise ValueError(_BAD_URL) from None
    if any(_CREDENTIAL.search(k) for k, _ in pairs):
        raise ValueError(_BAD_URL)
    query = quote(u.query, safe="=&;,/+%:?!$'()*@")
    if article:
        query = urlencode([(k, v) for k, v in pairs if not k.lower().startswith("utm_")
                           and k.lower() not in ("fbclid", "gclid")])
    path = quote(u.path or "/", safe="/%:!$&'()*+,;=@")
    result = urlunsplit(("https", host, path, query, ""))
    if len(result) > 2048:
        raise ValueError(_BAD_URL)
    return result


def validate(feeds, topic=""):
    """No network calls during onboarding, settings changes or previews."""
    if not isinstance(feeds, list) or len(feeds) > MAX_FEEDS:
        raise ValueError("Choose up to six news feeds.")
    if not isinstance(topic, str) or len(topic) > 64 or not topic.isprintable():
        raise ValueError("Enter up to 64 characters for topics.")
    feeds = list(dict.fromkeys(_url(url) for url in feeds))
    return {"feeds": feeds, "topic": topic.strip() if feeds else ""}


def _remaining(deadline):
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError
    return left


def _resolve(host, deadline):
    """Bound resolver waits even if the system resolver stalls on the Pi."""
    if not _DNS_SLOT.acquire(timeout=_remaining(deadline)):
        raise TimeoutError
    rows = []

    def lookup():
        try:
            rows.extend(socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP))
        except OSError:
            pass
        finally:
            _DNS_SLOT.release()

    worker = threading.Thread(target=lookup, daemon=True)
    try:
        worker.start()
    except RuntimeError:
        _DNS_SLOT.release()
        raise
    worker.join(_remaining(deadline))
    if worker.is_alive() or not rows:
        raise OSError("Name lookup unavailable.")
    ipv4, ipv6 = [], []
    for family, _, _, _, addr in rows:
        ip = ipaddress.ip_address(addr[0])
        # Require global unicast. Exclude tunneled/translated v4 destinations
        # and ambiguous mixed public/private DNS results on all Python versions.
        if (not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_loopback
                or ip.is_link_local or ip.is_unspecified or ip.is_private
                or any(ip in net for net in _SPECIAL)
                or (ip.version == 6 and (ip.is_site_local or ip.ipv4_mapped or ip.sixtofour
                                         or ip.teredo or ip not in _UNICAST_V6))
                or family not in (socket.AF_INET, socket.AF_INET6)):
            raise ValueError(_BAD_URL)
        (ipv4 if family == socket.AF_INET else ipv6).append((family, str(ip)))
    # Try the other family before trying multiple addresses on a broken route.
    return ipv4[:1] + ipv6[:1] + ipv4[1:] + ipv6[1:]


def _connect(host, deadline):
    addresses = _resolve(host, deadline)
    for family, ip in addresses[:4]:
        sock = socket.socket(family, socket.SOCK_STREAM)
        try:
            sock.settimeout(min(3, _remaining(deadline)))
            sock.connect((ip, 443))
            return sock
        except OSError:
            sock.close()
    raise OSError("Feed host unavailable.")


def _abort(sock):
    try:
        sock.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass


def _request(url, deadline):
    u = urlsplit(url)
    ctx = ssl.create_default_context()
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    # Connect directly to the validated numeric address and retain the
    # original DNS name for Host, SNI and certificate verification.
    with _connect(u.hostname, deadline) as raw:
        raw.settimeout(_remaining(deadline))
        with ctx.wrap_socket(raw, server_hostname=u.hostname) as sock:
            sock.settimeout(_remaining(deadline))
            # A socket timeout alone cannot stop a slow trickle of bytes.
            timer = threading.Timer(_remaining(deadline), _abort, args=(sock,))
            timer.daemon = True
            timer.start()
            try:
                path = urlunsplit(("", "", u.path, u.query, ""))
                message = (f"GET {path} HTTP/1.1\r\nHost: {u.hostname}\r\n"
                           "User-Agent: Paperboard/1\r\nAccept-Encoding: identity\r\n"
                           "Accept: application/rss+xml, application/atom+xml, application/xml, text/xml\r\n"
                           "Connection: close\r\n\r\n")
                sock.sendall(message.encode("ascii"))
                with closing(http.client.HTTPResponse(sock)) as response:
                    response.begin()
                    if response.status in (301, 302, 303, 307, 308):
                        target = response.getheader("Location")
                        if not target:
                            raise ValueError("Missing redirect.")
                        return _url(urljoin(url, target)), None
                    if (response.status != 200 or (response.length or 0) > MAX_BYTES
                            or response.getheader("Content-Encoding", "identity").lower() != "identity"):
                        raise ValueError("Unsupported feed response.")
                    payload = response.read(MAX_BYTES + 1)
                    _remaining(deadline)
                    if len(payload) > MAX_BYTES:
                        raise ValueError("Feed too large.")
                    return url, payload
            finally:
                timer.cancel()


def _download(url):
    deadline = time.monotonic() + TIMEOUT
    for _ in range(4):
        url, data = _request(_url(url), deadline)
        if data is not None:
            return url, data
    raise ValueError("Too many feed redirects.")


def _name(node):
    return node.tag.rsplit("}", 1)[-1].lower()


def _child(node, *tags):
    for child in node:
        if _name(child) in tags:
            return "".join(child.itertext()).strip()[:2048]
    return ""


def _plain(text, limit):
    text = re.sub(r"<[^<>]*>", " ", html.unescape(text[:2048]))
    text = "".join(ch if ch.isprintable() and ch not in "<>" else " " for ch in text)
    return " ".join(text.split())[:limit].rstrip()


def _date(value):
    try:
        try:
            stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            stamp = parsedate_to_datetime(value)
        if not stamp.tzinfo:
            stamp = stamp.replace(tzinfo=timezone.utc)
        return int(stamp.timestamp())
    except (ValueError, TypeError, OverflowError, OSError):
        return 0


def _article(item, feed):
    for child in item:
        if _name(child) != "link" or child.get("rel", "alternate") != "alternate":
            continue
        link = (child.get("href") or child.text or "").strip()
        if link:
            return _url(urljoin(feed, link), article=True)
    # An RSS guid is often an opaque identifier rather than a permalink.
    return _url(_child(item, "guid"), article=True)


def parse(feed, data):
    """Parse UTF-8 XML only. Refuse DTDs and bound nesting and node counts."""
    if len(data) > MAX_BYTES or b"\0" in data:
        raise ValueError("Invalid feed size or encoding.")
    source = data.decode("utf-8-sig")
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", source, re.I):
        raise ValueError("DTD and entity declarations are unsupported.")
    parser = ET.XMLPullParser(events=("start", "end"))
    depth = count = 0
    root = None
    for i in range(0, len(source), 8192):
        parser.feed(source[i:i + 8192])
        for event, node in parser.read_events():
            if event == "start":
                if root is None:
                    root = node
                count += 1
                depth += 1
                if depth > 32 or count > 16000:
                    raise ValueError("Feed too complex.")
            else:
                depth -= 1
    parser.close()
    if root is None or _name(root) not in ("rss", "feed", "rdf"):
        raise ValueError("Expected RSS or Atom.")
    channel = next((x for x in root if _name(x) == "channel"), root)
    publisher = _plain(_child(channel, "title"), 48) or urlsplit(feed).hostname[:48]
    rows = []
    for item in channel if _name(root) == "rss" else root:
        if _name(item) not in ("item", "entry"):
            continue
        title = _plain(_child(item, "title"), 180)
        if not title:
            continue
        try:
            url = _article(item, feed)
        except ValueError:
            continue
        date = _child(item, "published", "pubdate", "date") or _child(item, "updated")
        tags = " ".join(_plain(x.get("term") or x.text or "", 48)
                        for x in item if _name(x) == "category")[:256]
        rows.append(dict(title=title, source=publisher, url=url, ts=_date(date), tags=tags))
        if len(rows) == 100:
            break
    return rows


def _headlines(entries, topic, now):
    terms = [t.strip().casefold() for t in topic.split(",") if t.strip()]
    rows = []
    seen = set()
    for item in sorted(entries, key=lambda item: -item["ts"]):
        if item["ts"] and not -300 <= now - item["ts"] < ARTICLE_AGE:
            continue
        title = item["title"].casefold()
        if title in seen or item["url"] in seen:
            continue
        if terms and not any(t in title or t in item["tags"].casefold() for t in terms):
            continue
        seen.update((title, item["url"]))
        rows.append({key: item[key] for key in ("title", "source", "url", "ts")})
        if len(rows) == 12:
            break
    return rows


class FeedCache:
    """One daemon worker, one in-memory cache per display service."""

    def __init__(self):
        self.lock = threading.Lock()
        self.entries = {}
        self.worker = None

    def _refresh(self, due):
        for url, entry in due:
            with self.lock:
                if self.entries.get(url) is not entry:
                    continue
            try:
                rows = parse(*_download(url))
            except Exception:
                # Never emit private subscription URLs, raw content or errors.
                # A malformed feed must not prevent the next source updating.
                rows = None
            with self.lock:
                entry.update(attempt=int(time.time()), failed=rows is None)
                if rows is not None:
                    entry.update(ts=entry["attempt"], rows=rows)

    def sample(self, settings, now):
        feeds = settings["feeds"]
        with self.lock:
            self.entries = {url: self.entries.get(url, {}) for url in feeds}
            for entry in self.entries.values():
                if entry.get("ts") and not -60 <= now - entry["ts"] < EXPIRE:
                    entry.pop("ts")
                    entry.pop("rows")
            due = [(url, entry) for url, entry in self.entries.items()
                   if not entry or not 0 <= now - entry["attempt"] < REFRESH]
            if due and (self.worker is None or not self.worker.is_alive()):
                self.worker = threading.Thread(target=self._refresh, args=(due,), daemon=True)
                self.worker.start()
            entries = [e for e in self.entries.values() if e.get("ts") and -60 <= now - e["ts"] < EXPIRE]
            good = sum(not e["failed"] for e in entries)
            items = [row for e in entries for row in e["rows"]]
            last = min((e["ts"] for e in entries), default=0)
            pending = any(not e for e in self.entries.values())
        rows = _headlines(items, settings["topic"], now)
        if not feeds:
            state = "disconnected"
        elif good == len(feeds):
            state = "live" if rows else "empty"
        elif good:
            state = "partial"
        elif entries:
            state = "cached"
        else:
            state = "pending" if pending else "unavailable"
        return dict(news=rows, newsStatus=dict(state=state, ts=last))


cache = FeedCache()
