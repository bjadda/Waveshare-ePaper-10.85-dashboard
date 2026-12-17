"""Migration and at-rest invariants. All paths are inside isolated fixtures."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import os
import shutil
import stat
import unittest

from dashboard import access, dashboard_config, dashboard_defaults, hub, private_store
from device import prepare


class PrivateStorageTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.base = self.home / 'paperboard'
        self.keys = self.base / 'keys'
        self.old = self.base / 'releases' / '20251010T100000Z-00000001'
        self.new = self.old.with_name('20251011T110000Z-00000002')
        self.archive = self.old.with_name('20251009T090000Z-00000000')
        for path in (self.old, self.new, self.archive, self.keys):
            path.mkdir(parents=True)
            path.chmod(0o755)
        for target, name, value in ((prepare, 'ROOT', self.new), (prepare, 'AUTH', self.keys)):
            controller = patch.object(target, name, value)
            controller.start()
            self.addCleanup(controller.stop)
        controller = patch.object(Path, 'home', return_value=self.home)
        controller.start()
        self.addCleanup(controller.stop)

    def assert_private(self, path):
        self.assertTrue(path.exists())
        if os.name == 'posix':
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o700 if path.is_dir() else 0o600)
            self.assertEqual(path.stat().st_uid, os.geteuid())

    def test_previous_settings_and_rollback_are_preserved(self):
        for name in prepare.PRIVATE_FILES:
            (self.old / name).write_bytes(b'saved')
            (self.old / name).chmod(0o644)
            (self.archive / name).write_bytes(b'old')
            (self.archive / name).chmod(0o644)
        (self.old / 'unrelated').write_bytes(b'unrelated')
        prepare.stage_settings(self.old)
        for directory in (self.base, self.base / 'releases', self.new, self.old, self.archive):
            self.assert_private(directory)
        for name in prepare.PRIVATE_FILES:
            for directory in self.new, self.old, self.archive:
                self.assert_private(directory / name)
                self.assertEqual((directory / name).read_bytes(), b'old' if directory == self.archive else b'saved')
        self.assertFalse((self.new / 'unrelated').exists())

    def test_fresh_install_then_import_legacy_without_touching_legacy(self):
        source = self.home / 'dashboard'
        prepare.stage_settings(source)
        self.assertEqual(list(self.new.iterdir()), [])
        source.mkdir()
        legacy = source / 'token.json'
        legacy.write_bytes(b'legacy')
        original = legacy.stat()
        prepare.stage_settings(source)
        self.assertEqual(legacy.stat().st_mode, original.st_mode)
        self.assertEqual(legacy.read_bytes(), b'legacy')
        self.assertEqual((self.new / 'token.json').read_bytes(), b'legacy')
        self.assert_private(self.new / 'token.json')

    def test_permissions_repaired_without_rotating_existing_credentials(self):
        for name in [*prepare.KEY_FILES, 'gh-' + 'a'*32 + '.json', 'ha-' + 'b'*32 + '.json']:
            item = self.keys / name
            item.write_bytes(b'keep')
            item.chmod(0o644)
        prepare.secure_keys()
        self.assert_private(self.keys)
        for item in self.keys.iterdir():
            self.assert_private(item)
            self.assertEqual(item.read_bytes(), b'keep')

    @unittest.skipUnless(shutil.which('openssl'), 'OpenSSL is installed on the target Pi')
    def test_certificate_preparation_keeps_existing_identity(self):
        with patch.object(prepare, 'network', return_value=('example', [])), patch('builtins.print'):
            prepare.certificate()
            existing = {p.name:p.read_bytes() for p in self.keys.iterdir()}
            self.assertEqual(set(existing), {'device.key', 'device.pem', 'device.json'})
            prepare.certificate()
            self.assertEqual({p.name:p.read_bytes() for p in self.keys.iterdir()}, existing)
        for file in self.keys.iterdir():
            self.assert_private(file)

    def test_reject_links_and_foreign_owners_before_touching_contents(self):
        with patch.object(os, 'geteuid', create=True, return_value=1001):
            for kind, count, uid in [(stat.S_IFREG, 1, 1002), (stat.S_IFLNK, 1, 1001),
                                     (stat.S_IFREG, 2, 1001), (stat.S_IFIFO, 1, 1001)]:
                with self.assertRaises(PermissionError):
                    private_store.check_owner(SimpleNamespace(st_mode=kind, st_nlink=count, st_uid=uid))
        with self.assertRaises(ValueError):
            prepare.stage_settings(self.home / 'unrelated')
        outside = self.home / 'do-not-touch'
        outside.write_bytes(b'keep')
        linked = self.old / 'hub.json'
        linked.hardlink_to(outside)
        with self.assertRaises(PermissionError):
            prepare.stage_settings(self.old)
        with self.assertRaises(PermissionError):
            access.atomic(linked, 'wrong')
        self.assertEqual(outside.read_bytes(), b'keep')
        self.assertFalse((self.new / 'hub.json').exists())
        if os.name == 'posix':
            outside.chmod(0o644)
            (self.keys / 'device.key').symlink_to(outside)
            with self.assertRaises(PermissionError):
                prepare.secure_keys()
            self.assertEqual(stat.S_IMODE(outside.stat().st_mode), 0o644)

    def test_config_hub_and_access_use_durable_owner_only_writes(self):
        defaults = dashboard_defaults.dashboard_config_defaults()
        doc = hub.load(self.new)
        doc['bindings'] = {'grid': 'sensor.demo'}
        with patch.object(private_store, 'sync_directory', wraps=private_store.sync_directory) as sync:
            dashboard_config.save_config(self.new, {}, defaults)
            hub.save(self.new, doc)
            access.atomic(self.keys / 'sessions.json', '{}')
            self.assertEqual(sync.call_count, 3)
        self.assertEqual(hub.load(self.new), doc)
        for path in (self.new / 'dashboard_config.json', self.new / 'hub.json', self.keys / 'sessions.json'):
            self.assert_private(path)

    def test_failed_sync_leaves_old_data_and_no_temporary_files(self):
        target = self.new / 'password.json'
        target.write_bytes(b'keep')
        with patch('os.fsync', side_effect=OSError('disk failure')), self.assertRaises(OSError):
            access.atomic(target, 'updated')
        self.assertEqual(target.read_bytes(), b'keep')
        self.assertEqual(list(self.new.iterdir()), [target])
