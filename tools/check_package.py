"""Verify the release contents before upload. Never print a matching secret."""
import hashlib
import io
from pathlib import Path
import re
import sys
import tarfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'onboard'))
from package import DEVICE, FILES, git
from start import check_bundle

PATTERN = re.compile(
    rb'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|'
    rb'(?:gh[pousr]_[A-Za-z0-9]{32,}|github_pat_[A-Za-z0-9_]{60,})|'
    rb'[a-z0-9-]+\.apps\.googleusercontent\.com|'
    rb'["\x27]?(?:clientSecret|client_secret|refresh_token|access_token)["\x27]?\s*[:=]\s*["\x27][a-zA-Z0-9._+-]{15,}["\x27]',
    re.IGNORECASE)


def scan(name, data):
    if PATTERN.search(data):
        raise ValueError(f'Review credential-like content in {name}')


def check(path):
    with zipfile.ZipFile(path) as bundle:
        expected = set(FILES) | {'README.txt', 'VERSION.txt', 'dashboard.tar.gz'}
        actual = [n for n in bundle.namelist() if not n.startswith('runtime/')]
        if set(actual) != expected or len(actual) != len(expected) or bundle.testzip():
            raise ValueError('Unexpected installer contents')
        if bundle.read('VERSION.txt').strip() != git('rev-parse', 'HEAD').strip():
            raise ValueError('Source version does not match')
        for name in expected - {'dashboard.tar.gz'}:
            scan(name, bundle.read(name))
        data = bundle.read('dashboard.tar.gz')
        check_bundle(io.BytesIO(data))
        if data != git('archive', '--format=tar.gz', 'HEAD', '--', *DEVICE):
            raise ValueError('Device archive differs from the tracked source')
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            for item in tar:
                if item.isfile():
                    scan(item.name, tar.extractfile(item).read())
        print(path.name, hashlib.sha256(path.read_bytes()).hexdigest(), 'OK')


if __name__ == '__main__':
    for filename in sys.argv[1:]:
        check(Path(filename))
