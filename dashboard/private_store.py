"""Local writes for classic providers, also usable by their standalone scripts."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
import os


@contextmanager
def private_file(path, *, binary=False):
    """Create with user-only permissions and replace only after a complete write."""
    path = Path(path)
    options = {"mode": "wb"} if binary else {"mode": "w", "encoding": "utf-8"}
    # Creating in the same directory keeps os.replace atomic on the Pi.
    stream = NamedTemporaryFile(dir=path.parent, prefix=".provider-", delete=False,
                                **options)
    try:
        with stream:
            yield stream
        os.replace(stream.name, path)
    finally:
        Path(stream.name).unlink(missing_ok=True)
