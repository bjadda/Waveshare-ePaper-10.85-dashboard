"""Atomic owner-only storage shared by the device and standalone providers."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
import os
import stat


def check_owner(info, *, directory=False):
    """Accept only an actual directory or a private regular file for this user."""
    kind = stat.S_ISDIR(info.st_mode) if directory else (
        stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    if not kind or (hasattr(os, 'geteuid') and info.st_uid != os.geteuid()):
        raise PermissionError("Check Paperboard file ownership and remove unexpected links before upgrading.")


def _check_target(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    check_owner(info)


def sync_directory(directory):
    """Persist the rename on the Pi. Windows does not support directory fsync."""
    if hasattr(os, "O_DIRECTORY"):
        fd = os.open(directory, os.O_DIRECTORY | os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


@contextmanager
def private_file(path, *, binary=False):
    """Create with user-only permissions and replace only after a complete write."""
    path = Path(path)
    _check_target(path)
    options = {"mode": "wb"} if binary else {"mode": "w", "encoding": "utf-8"}
    # Creating in the same directory keeps os.replace atomic on the Pi.
    stream = NamedTemporaryFile(dir=path.parent, prefix=".provider-", delete=False,
                                **options)
    try:
        with stream:
            yield stream
            stream.flush()
            os.fsync(stream.fileno())
        _check_target(path)
        os.replace(stream.name, path)
        sync_directory(path.parent)
    finally:
        Path(stream.name).unlink(missing_ok=True)
