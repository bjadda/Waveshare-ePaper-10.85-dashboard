"""One-shot Home Assistant still import for an authenticated editor session.

This module has no collector, camera URL parameter, disk writes or image cache.
The only camera request consumes a short-lived choice from explicit discovery.
"""
import io
import json
import re
import secrets
import threading
import time
from contextlib import contextmanager

from PIL import Image, ImageOps

from dashboard import hub_auth, hub_sources


_ENTITY = re.compile(r"camera\.[a-z0-9_]{1,220}")
_MIME = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}
_LIMIT = 4 * 1024 * 1024
_PIXELS = 8 * 1024 * 1024
_TICKETS = {}
_LOCK = threading.Lock()
_RETRY = "Open the camera list again and choose a camera."
_CONNECT = "Check the existing Home Assistant sign-in and camera permissions."
_UNAVAILABLE = "No supported still was returned. Check the camera and try again."
_TOO_BIG = "Choose a still up to 4 MiB and 8.4 megapixels."


class _InputError(Exception):
    """Messages here contain no identifiers, provider responses or addresses."""


def _list(rows, session, version):
    if not isinstance(rows, list):
        raise _InputError(_CONNECT)
    choices, labels = {}, []
    for row in rows:
        if not isinstance(row, dict) or row.get("state") == "unavailable":
            continue
        entity = row.get("entity_id")
        if not isinstance(entity, str) or not _ENTITY.fullmatch(entity) or entity in choices.values():
            continue
        attrs = row.get("attributes")
        label = hub_sources._text(attrs.get("friendly_name"), 48) if isinstance(attrs, dict) else ""
        if (not label or hub_sources._SENSITIVE.search(label) or not label.isprintable()
                or re.search(r"[^\w ()'-]|_|[a-zA-Z0-9]{16,}|\d{6,}", label)):
            label = f"Camera {len(labels)+1}"
        key = secrets.token_urlsafe(24)
        choices[key] = entity
        labels.append(dict(id=key, label=label))
        if len(labels) == 128:
            break
    now = time.monotonic()
    with _LOCK:
        for key in list(_TICKETS):
            if key == session or _TICKETS[key][0] <= now:
                del _TICKETS[key]
        if len(_TICKETS) >= 24:
            _TICKETS.pop(next(iter(_TICKETS)))
        _TICKETS[session] = (now + 120, version, choices)
    return {"cameras": labels}


def _consume(session, version, key):
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{32}", key):
        raise _InputError(_RETRY)
    with _LOCK:
        until, stamp, choices = _TICKETS.get(session, (0, None, {}))
        if stamp != version or until <= time.monotonic() or key not in choices:
            raise _InputError(_RETRY)
        del _TICKETS[session]  # One selection per list, even on a failed capture.
        return choices[key]


def _paired_origin(home):
    """Use the existing paired helper's own host, CA and refresh logic.

    Older helpers expose a JSON-only get() and keep their authorized requests
    session in .r. Observe its authenticated API root response, without
    inspecting private files, extracting tokens or accepting a caller URL.
    """
    origins = []

    def check(response, *args, **kwargs):
        if 300 <= response.status_code < 400:
            response.close()
            raise _InputError(_CONNECT)
        if response.status_code == 200 and response.url.endswith("/api/"):
            origin = hub_auth._origin(response.url[:-5])
            if response.url == origin + "/api/" and not response.history:
                origins.append(origin)

    if not home.r.verify or home.r.trust_env:
        raise _InputError(_CONNECT)
    hooks = home.r.hooks["response"]
    hooks.append(check)
    try:
        home.get("/api/")
    finally:
        hooks.remove(check)
    if len(origins) != 1:
        raise _InputError(_CONNECT)
    return origins[0]


@contextmanager
def _connection(app, config):
    if not config.get("hub_ha", True):
        raise _InputError(_CONNECT)
    settings = config["integrations"]["homeassistant"]
    if config["house"]["paired"]:
        if not app.paperboard.paired():
            raise _InputError(_CONNECT)
        home = app.paperboard.home_client(config)
        with home.r as session:
            yield session, _paired_origin(home)
    else:
        if not settings.get("token"):
            raise _InputError(_CONNECT)
        base = hub_auth._origin(settings["base_url"])
        home = app.paperboard.home_client(config)
        with home.http as session:
            if hub_auth.oauth(config):
                session.headers["Authorization"] = "Bearer " + home._access()
            yield session, base


def _reject_redirect(response, *args, **kwargs):
    # Requests can drain a redirect body while preparing a hypothetical next
    # request even with allow_redirects=False. Refuse it before that happens.
    if 300 <= response.status_code < 400:
        response.close()
        raise _InputError(_CONNECT)


def _read(app, config, entity=None):
    # The entity comes only from _consume(). Never follow entity_picture,
    # source URLs, proxy paths supplied by the caller, or HTTP redirects.
    if entity is not None and not _ENTITY.fullmatch(entity):
        raise _InputError(_RETRY)
    path = "/api/camera_proxy/" + entity if entity else "/api/states"
    limit = _LIMIT if entity else 12 * 1024 * 1024
    headers = {"Accept": ", ".join(_MIME) if entity else "application/json",
               "Accept-Encoding": "identity", "Cache-Control": "no-store"}
    with _connection(app, config) as (session, base):
        with session.get(base + path, headers=headers, stream=True, timeout=(4, 10),
                         allow_redirects=False, hooks={"response": _reject_redirect}) as response:
            if response.status_code in (401, 403):
                raise _InputError(_CONNECT)
            if response.status_code != 200 or response.history:
                raise _InputError(_UNAVAILABLE if entity else _CONNECT)
            mime = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if entity and mime not in _MIME:
                raise _InputError(_UNAVAILABLE)
            if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                raise _InputError(_UNAVAILABLE if entity else _CONNECT)
            if int(response.headers.get("Content-Length", 0)) > limit:
                raise _InputError(_TOO_BIG if entity else _CONNECT)
            data = bytearray()
            stop = time.monotonic() + 15
            for chunk in response.iter_content(32768):
                if time.monotonic() > stop:
                    raise TimeoutError
                if len(data) + len(chunk) > limit:
                    raise _InputError(_TOO_BIG if entity else _CONNECT)
                data.extend(chunk)
    return _jpeg(data, mime) if entity else json.loads(data)


def _jpeg(data, mime):
    """Bound decoded memory on the Zero W and strip EXIF, profiles and comments."""
    with Image.open(io.BytesIO(data), formats=(_MIME[mime],)) as image:
        if image.width * image.height > _PIXELS or max(image.size) > 8192:
            raise _InputError(_TOO_BIG)
        if getattr(image, "is_animated", False):
            raise _InputError(_UNAVAILABLE)
        image.draft("RGB", (1600, 1600))
        image.thumbnail((1600, 1600))
        frame = ImageOps.exif_transpose(image).convert("RGB")
        frame.info.clear()
        buf = io.BytesIO()
        frame.save(buf, "JPEG", quality=90)
        if buf.tell() > _LIMIT:
            raise _InputError(_TOO_BIG)
        return buf.getvalue()


def request(app, handler, config, action, req):
    """Run only after Studio's auth, same-origin, revision and version checks."""
    header = handler.headers.get("Cookie", "")
    session = "loopback" if handler.server.local else app.ACCESS.key(header)
    version = (req["revision"], req["version"])
    keys = {"version", "revision"} if action == "cameras" else {"version", "revision", "id"}
    if not handler.server.local and action == "cameras" and "password" in req:
        keys.add("password")
    if not session or set(req) != keys:
        return 400, {"error": _RETRY}, "application/json"
    if not handler.server.local:
        # A pairing code can establish a short setup session but cannot unlock
        # cameras. Require a recent password check for this browser alone.
        access = app.ACCESS.confirm_camera(header, req.get("password"))
        if access == "expired":
            return 401, {"error": "Sign in first."}, "application/json"
        if access != "ok":
            if action == "cameras":
                return 200, {"cameraAuth": access}, "application/json"
            return 403, {"error": _RETRY}, "application/json"
    if not app.CHECK.acquire(blocking=False):
        return 429, {"error": "Wait for the previous connection check."}, "application/json"
    try:
        if action == "cameras":
            return 200, _list(_read(app, config), session, version), "application/json"
        entity = _consume(session, version, req["id"])
        return 200, _read(app, config, entity), "image/jpeg"
    except _InputError as error:
        return 422, {"error": str(error)}, "application/json"
    except Exception:
        # Requests, image decoders and legacy clients can include private
        # identifiers and addresses in exceptions. Never log or echo them.
        return 422, {"error": _CONNECT if action == "cameras" else _UNAVAILABLE}, "application/json"
    finally:
        app.CHECK.release()
