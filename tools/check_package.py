"""Compare release members with one committed revision and a pinned runtime.

Portable builds need only the checkout. Supply the original CPython ZIP via
--embed to verify a Windows installer. No installer or runtime is executed.
"""
import argparse
import hashlib
import io
from pathlib import Path
import re
import sys
import tarfile
import zipfile

BUILDER = Path(__file__).resolve().parents[1] / 'onboard' / 'package.py'
sys.path.insert(0, str(BUILDER.parent))
try:
    from package import DEVICE, EMBED, FILES, git
    from start import SetupError, check_bundle
finally:
    sys.path.pop(0)

PORTABLE = 'Paperboard.zip'
WINDOWS = 'Paperboard-Windows-x64.zip'

PATTERN = re.compile(
    rb'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|'
    rb'(?:gh[pousr]_[A-Za-z0-9]{32,}|github_pat_[A-Za-z0-9_]{60,})|'
    rb'[a-z0-9-]+\.apps\.googleusercontent\.com|'
    rb'["\x27]?(?:clientSecret|client_secret|refresh_token|access_token)["\x27]?\s*[:=]\s*["\x27][a-zA-Z0-9._+-]{15,}["\x27]',
    re.IGNORECASE)


def scan(name, data):
    if PATTERN.search(data):
        raise ValueError(f'Review credential-like content in {name}')


def _source(commit):
    # FILES, DEVICE and the runtime pin must come from the same revision.
    # Ignore only the line-ending conversion made by Windows checkouts.
    builder = git('show', f'{commit}:onboard/package.py')
    if builder.replace(b'\r\n', b'\n') != BUILDER.read_bytes().replace(b'\r\n', b'\n'):
        raise ValueError('The package manifest or builder differs from committed source')
    expected = {}
    for name in FILES:
        content = git('show', f'{commit}:onboard/{name}')
        if name.endswith('.cmd'):
            content = content.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
        expected[name] = content
    expected['dashboard.tar.gz'] = git('archive', '--format=tar.gz', commit, '--', *DEVICE)
    expected['README.txt'] = git('show', f'{commit}:onboard/README.md')
    expected['VERSION.txt'] = (commit + '\n').encode('ascii')
    return expected


def _runtime(embed):
    if embed is None:
        raise ValueError('Windows verification requires --embed with the pinned CPython ZIP')
    raw = Path(embed).read_bytes()
    if hashlib.sha256(raw).hexdigest() != EMBED:
        raise ValueError('The CPython ZIP differs from the SHA-256 pin in onboard/package.py')
    # Use the bytes that were just checked. Never take the runtime manifest
    # from the installer being verified or from a local Python installation.
    with zipfile.ZipFile(io.BytesIO(raw)) as runtime:
        return {'runtime/' + item.filename: runtime.read(item) for item in runtime.infolist()}


def _verify_members(raw, expected):
    with zipfile.ZipFile(io.BytesIO(raw)) as bundle:
        # The builder always writes these regular files in manifest order.
        # Reject duplicate names, extra paths, symlinks, ZIP comments and
        # unexplained bytes between members or after the central directory.
        if bundle.namelist() != list(expected) or bundle.comment:
            raise ValueError('Unexpected installer member list')
        offset = 0
        for item in bundle.infolist():
            if (item.orig_filename != item.filename or item.extra or item.comment
                    or item.flag_bits or item.external_attr != (0o600 << 16)
                    or item.compress_type != zipfile.ZIP_DEFLATED or item.header_offset != offset):
                raise ValueError('Unexpected installer member metadata')
            header = item.FileHeader()
            if raw[offset:offset+len(header)] != header:
                raise ValueError('Inconsistent installer headers')
            offset += len(header) + item.compress_size
            reference = expected[item.filename]
            if (item.file_size != len(reference)
                    or hashlib.sha256(bundle.read(item)).digest() != hashlib.sha256(reference).digest()):
                raise ValueError(f'Content mismatch in {item.filename}')
        directory_bytes = sum(zipfile.sizeCentralDir + len(name.encode('ascii')) for name in expected)
        if offset != bundle.start_dir or offset + directory_bytes + zipfile.sizeEndCentDir != len(raw):
            raise ValueError('Unexpected data outside installer members')


def check(path, embed=None):
    path = Path(path)
    if path.name not in (PORTABLE, WINDOWS):
        raise ValueError('Expected Paperboard.zip or Paperboard-Windows-x64.zip')
    commit = git('rev-parse', 'HEAD').decode('ascii').strip()
    expected = _source(commit)
    if path.name == WINDOWS:
        expected.update(_runtime(embed))
    raw = path.read_bytes()
    _verify_members(raw, expected)
    # Only inspect names and bytes already matched to trusted inputs. Runtime
    # binaries are verified by the upstream ZIP pin and per-member hashes.
    for name in (*FILES, 'README.txt', 'VERSION.txt'):
        scan(name, expected[name])
    data = expected['dashboard.tar.gz']
    check_bundle(io.BytesIO(data))
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for item in tar:
            if item.isfile():
                scan(item.name, tar.extractfile(item).read())
    print(path.name, hashlib.sha256(raw).hexdigest(), 'OK')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installers', type=Path, nargs='+')
    parser.add_argument('--embed', type=Path, help='The original CPython Windows x64 embeddable ZIP')
    args = parser.parse_args()
    try:
        for filename in args.installers:
            check(filename, args.embed)
    except (ValueError, SetupError) as error:
        parser.error(str(error))
    except (OSError, zipfile.BadZipFile, tarfile.TarError):
        parser.error('Cannot read the installer or its reference files')
