"""Exercise the release verifier without Git, network or a Windows runtime."""
import contextlib
import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import warnings
import zipfile

from tools import check_package as verify


def archive(items):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_DEFLATED) as bundle:
        for name, data in items:
            bundle.writestr(name, data)
    return stream.getvalue()


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.portable = root / 'Paperboard.zip'
        self.windows = root / 'Paperboard-Windows-x64.zip'
        self.embed = root / 'python-embed.zip'
        runtime = {'python.exe': b'python', 'python314.zip': b'library'}
        self.embed.write_bytes(archive(runtime.items()))
        self.pin = hashlib.sha256(self.embed.read_bytes()).hexdigest()
        self.commit = '1' * 40
        self.sources = {n: (n + '\n').encode() for n in verify.FILES}
        self.sources['package.py'] = verify.BUILDER.read_bytes().replace(b'\r\n', b'\n')
        self.sources['Start Dashboard.cmd'] = b'@echo off\r\nrun\n'
        self.sources['README.md'] = b'Install on a Pi\n'
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode='w:gz') as tar:
            entry = tarfile.TarInfo('device/install-device.sh')
            code = b'#!/bin/sh\n'
            entry.size = len(code)
            tar.addfile(entry, io.BytesIO(code))
        self.device = stream.getvalue()
        self.base = {n: self.sources[n] for n in verify.FILES}
        self.base['Start Dashboard.cmd'] = b'@echo off\r\nrun\r\n'
        self.base['dashboard.tar.gz'] = self.device
        self.base['README.txt'] = self.sources['README.md']
        self.base['VERSION.txt'] = (self.commit + '\n').encode()
        self.all = {**self.base, **{'runtime/' + n: data for n, data in runtime.items()}}
        self.portable.write_bytes(archive(self.base.items()))
        self.windows.write_bytes(archive(self.all.items()))
        for mock in (patch.object(verify, 'git', side_effect=self.git),
                     patch.object(verify, 'EMBED', self.pin)):
            mock.start()
            self.addCleanup(mock.stop)

    def git(self, *args):
        if args == ('rev-parse', 'HEAD'):
            return (self.commit + '\n').encode()
        if args == ('archive', '--format=tar.gz', self.commit, '--', *verify.DEVICE):
            return self.device
        prefix = self.commit + ':onboard/'
        if len(args) == 2 and args[0] == 'show' and args[1].startswith(prefix):
            return self.sources[args[1][len(prefix):]]
        self.fail('Unexpected git command')

    def test_portable_works_alone_and_windows_matches_pin(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            verify.check(self.portable)
            verify.check(self.windows, self.embed)
        for path in (self.portable, self.windows):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertIn(f'{path.name} {digest} OK', output.getvalue())

    def test_every_member_checked_even_when_length_unchanged(self):
        for name, payload in self.all.items():
            with self.subTest(name=name):
                changed = bytes([payload[0] ^ 1]) + payload[1:]
                modified = {**self.all, name: changed}
                self.windows.write_bytes(archive(modified.items()))
                with self.assertRaisesRegex(ValueError, 'Content mismatch'):
                    verify.check(self.windows, self.embed)

    def test_portable_requires_exact_line_endings_and_revision(self):
        for name, payload in [('Start Dashboard.cmd', self.sources['Start Dashboard.cmd']),
                              ('VERSION.txt', self.commit.encode())]:
            self.portable.write_bytes(archive({**self.base, name: payload}.items()))
            with self.assertRaisesRegex(ValueError, 'Content mismatch'):
                verify.check(self.portable)

    def test_windows_requires_the_original_embed_archive(self):
        with self.assertRaisesRegex(ValueError, '--embed'):
            verify.check(self.windows)
        self.embed.write_bytes(self.embed.read_bytes() + b'changed')
        with self.assertRaisesRegex(ValueError, 'SHA-256 pin'):
            verify.check(self.windows, self.embed)

    def test_manifest_and_pin_from_same_revision(self):
        self.sources['package.py'] += b'\n# Different builder\n'
        with self.assertRaisesRegex(ValueError, 'committed source'):
            verify.check(self.windows, self.embed)

    def test_no_unnamed_variants_or_mixing(self):
        with self.assertRaisesRegex(ValueError, 'Paperboard.zip'):
            verify.check(self.windows.with_name('another.zip'))
        self.portable.write_bytes(self.windows.read_bytes())
        self.windows.write_bytes(archive(self.base.items()))
        for path in (self.portable, self.windows):
            with self.assertRaisesRegex(ValueError, 'member list'):
                verify.check(path, self.embed)

    def test_exact_manifest_including_runtime(self):
        items = list(self.all.items())
        for altered in [items[:-1], items + [('runtime/other', b'')],
                        items + [items[-1]], items[::-1],
                        [('start dashboard.cmd', items[0][1])] + items[1:],
                        items[:-1] + [('runtime/Python314.zip', items[-1][1])]]:
            with warnings.catch_warnings():
                warnings.filterwarnings('ignore', message='Duplicate name')
                self.windows.write_bytes(archive(altered))
            with self.assertRaisesRegex(ValueError, 'member list'):
                verify.check(self.windows, self.embed)

    def test_reject_links_comments_and_extra_bytes(self):
        clean = self.portable.read_bytes()
        items = list(self.base.items())
        link = zipfile.ZipInfo(items[0][0])
        link.external_attr = 0o120777 << 16
        link.compress_type = zipfile.ZIP_DEFLATED
        linked = archive([(link, items[0][1])] + items[1:])
        commented = io.BytesIO(clean)
        with zipfile.ZipFile(commented, 'a') as bundle:
            bundle.comment = b'unexpected'
        for raw in (linked, commented.getvalue(), clean + b'extra', b'extra' + clean):
            self.portable.write_bytes(raw)
            with self.assertRaises(ValueError):
                verify.check(self.portable)

    def test_scans_trusted_source_even_when_digest_matches(self):
        marker = b'-----BEGIN ' + b'PRIVATE KEY-----'
        self.sources['README.md'] = self.base['README.txt'] = marker
        self.portable.write_bytes(archive(self.base.items()))
        with self.assertRaisesRegex(ValueError, 'credential-like content in README.txt') as error:
            verify.check(self.portable)
        self.assertNotIn(marker.decode(), str(error.exception))
