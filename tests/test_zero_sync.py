"""Use a simulated select bank. Never open a GPIO or SPI device."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from lib.waveshare_epd import zero_sync as sync


class Bank(sync.SelectPair):
    def __init__(self, pending):
        super().__init__(None, pending)
        self.values = {sync.GPFSEL0: 0o11 << 21, sync.GPFSEL1: 0o44,
                       sync.GPLEV0: 0x180}
        self.writes = []

    def _read(self, offset):
        return self.values[offset]

    def _write(self, offset):
        self.writes.append(offset)
        if offset == sync.GPCLR0:
            self.values[sync.GPLEV0] &= ~0x180
        elif offset == sync.GPSET0:
            self.values[sync.GPLEV0] |= 0x180
        else:
            raise AssertionError(offset)


class SharedRefreshTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.marker = Path(tmp.name) / 'refresh-selected'
        self.bank = Bank(self.marker)
        self.spi = Mock(mode=0)

    def test_both_selected_for_exactly_one_byte(self):
        def clock(data):
            self.assertTrue(self.marker.exists())
            self.assertEqual(self.bank.values[sync.GPLEV0], 0)
            self.bank.values[sync.GPLEV0] |= sync.CE0
        self.spi.writebytes.side_effect = clock
        self.bank.refresh(self.spi)
        self.spi.writebytes.assert_called_once_with([0x12])
        self.assertEqual(self.bank.writes, [0x28, 0x1c])
        self.assertEqual(self.bank.values[sync.GPLEV0], 0x180)
        self.assertFalse(self.marker.exists())

    def test_wrong_pin_functions_busy_bus_or_wrong_mode_never_write(self):
        for register, value in ((sync.GPFSEL0, 0), (sync.GPFSEL1, 0),
                                (sync.GPLEV0, 0x100), (sync.GPLEV0, 0x180 | sync.CLOCK),
                                (sync.GPLEV0, 0x180 | sync.DC)):
            with patch.dict(self.bank.values, {register: value}), self.assertRaises(OSError):
                self.bank.refresh(self.spi)
        self.spi.mode = 1
        with self.assertRaises(OSError):
            self.bank.refresh(self.spi)
        self.spi.writebytes.assert_not_called()
        self.assertEqual(self.bank.writes, [])

    def test_release_on_spi_failure_or_unexpected_select_change(self):
        def release_early(data):
            self.bank.values[sync.GPLEV0] = sync.CE1
        for error in (TimeoutError(), OSError(), release_early):
            self.spi.writebytes.side_effect = error
            with self.assertRaises(OSError):
                self.bank.refresh(self.spi)
            self.assertFalse(self.marker.exists())
            self.assertEqual(self.bank.values[sync.GPLEV0], 0x180)

    def test_recover_only_an_abandoned_transfer(self):
        self.bank.registers = Mock()
        with patch.object(sync, 'PENDING', self.marker), \
                patch.object(sync, 'open_pair', return_value=self.bank) as probe:
            sync.recover_selects()
            probe.assert_not_called()
            self.marker.touch()
            self.bank.values[sync.GPLEV0] = 0
            sync.recover_selects()
            probe.assert_called_once_with(recovery=True)
            self.assertFalse(self.marker.exists())
            self.assertEqual(self.bank.writes, [0x1c])
            self.bank.registers.close.assert_called_once()

    def test_retry_recovers_selects_before_power_and_refuses_unowned_low_pin(self):
        self.bank.values[sync.GPLEV0] = 0
        with self.assertRaises(OSError):
            self.bank.prepare()
        self.assertEqual(self.bank.writes, [])
        self.marker.touch()
        self.bank.prepare()
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.bank.values[sync.GPLEV0], 0x180)
        self.marker.touch()
        self.bank.values[sync.GPLEV0] = 0
        with patch.object(self.bank, '_write'), self.assertRaises(OSError):
            self.bank.prepare()
        self.assertTrue(self.marker.exists())

    def test_unsupported_board_or_opt_out_does_not_map_registers(self):
        with patch.object(sync, 'MODEL') as model, patch.object(sync.os, 'open') as op, \
                patch.object(sync, 'PENDING', self.marker), \
                patch.dict(os.environ, PAPERBOARD_SERVICE='1', PAPERBOARD_SYNC_REFRESH='1'):
            model.read_bytes.return_value = b'Raspberry Pi Zero 2 W Rev 1.0\x00'
            self.assertIsNone(sync.open_pair())
            model.read_bytes.assert_called_once()
            model.reset_mock()
            with patch.dict(os.environ, PAPERBOARD_SYNC_REFRESH='0'):
                self.assertIsNone(sync.open_pair())
            with patch.dict(os.environ, PAPERBOARD_SERVICE='0'):
                self.assertIsNone(sync.open_pair())
            model.read_bytes.assert_not_called()
            op.assert_not_called()

    def test_register_writes_touch_only_select_mask(self):
        memory = bytearray(4096)
        pair = sync.SelectPair(memory)
        for offset in (sync.GPCLR0, sync.GPSET0):
            pair._write(offset)
            self.assertEqual(pair._read(offset), 0x180)
        self.assertEqual(sum(memory), 2 * (0x80 + 1))
