"""Exercise the Pi display path without a GPIO chip or SPI devices."""

import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

from PIL import Image


# The vendor driver detects the board and allocates its pins at import time.
gpio = Mock()
gpio.InputDevice.return_value.value = 1
with patch.dict(sys.modules, gpiozero=gpio, spidev=SimpleNamespace(SpiDev=Mock)), \
        patch("subprocess.Popen") as probe:
    probe.return_value.communicate.return_value = ("Raspberry Pi Zero W", None)
    from lib.waveshare_epd import epd10in85 as driver

hardware = driver.epdconfig
hardware.delay_ms = Mock()


class ZeroDisplayTests(unittest.TestCase):
    def setUp(self):
        self.panel = driver.EPD()

    def test_packed_pixels_and_portrait_rotation(self):
        # Use asymmetric marks to distinguish a clockwise rotation from a counterclockwise one.
        expected = b"\x7f" + b"\xff" * (170 * 480 - 2) + b"\xfd"
        landscape = Image.new("1", (1360, 480), 1)
        landscape.putpixel((0, 0), 0)
        landscape.putpixel((1358, 479), 0)
        portrait = Image.new("L", (480, 1360), 255)
        portrait.putpixel((479, 0), 0)
        portrait.putpixel((0, 1358), 0)
        self.assertEqual(self.panel.getbuffer(landscape), expected)
        self.assertEqual(self.panel.getbuffer(portrait), expected)

    def test_full_panel_writes_old_banks_only_after_refresh(self):
        panel = self.panel
        record = Mock()
        for key in ('send_command_M','send_command_S','send_data2_M','send_data2_S','TurnOnDisplay'):
            setattr(panel,key,getattr(record,key))
        left = b'A'*85+b'C'*85*479
        right = b'B'*85+b'D'*85*479
        buf = b'A'*85+b'B'*85+(b'C'*85+b'D'*85)*479
        blank = b'\xff'*40800
        panel.display(buf)
        self.assertEqual(record.mock_calls, [
            call.send_command_M(0x10), call.send_data2_M(blank),
            call.send_command_M(0x13), call.send_data2_M(left),
            call.send_command_S(0x10), call.send_data2_S(blank),
            call.send_command_S(0x13), call.send_data2_S(right),
            call.TurnOnDisplay(),
            call.send_command_M(0x10), call.send_data2_M(left),
            call.send_command_S(0x10), call.send_data2_S(right)])
        record.reset_mock()
        record.TurnOnDisplay.side_effect=TimeoutError()
        with self.assertRaises(TimeoutError):
            panel.display(buf)
        self.assertEqual(record.mock_calls[-1],call.TurnOnDisplay())

    def test_drive_standby_preserves_spi_and_waits_for_ready(self):
        panel = self.panel
        record = Mock()
        panel.send_command_ALL = record.command
        panel.ReadBusy = record.ready
        with patch.object(hardware, 'module_exit') as close:
            panel.power_off()
            panel.power_on()
            close.assert_not_called()
        self.assertEqual(record.mock_calls, [
            call.command(0x02), call.ready(timeout_s=5),
            call.command(0x04), call.ready(timeout_s=5)])

    def test_small_frame_padded_white(self):
        frame = self.panel.getbuffer(Image.new("1", (3, 1), 0))
        self.assertEqual(frame, b"\x1f" + b"\xff" * (170 * 480 - 1))

    def test_partial_windows_from_full_and_packed_buffers(self):
        # Two rows straddling the seam at x=680 (byte 85 of a 170-byte row).
        frame = bytearray(170 * 480)
        frame[170 + 84:170 + 86] = b"AB"
        frame[340 + 84:340 + 86] = b"CD"
        for source, x0, x1, left, right in (
            (frame, 673, 680, b"AC", None),
            (frame, 680, 687, None, b"BD"),
            (frame, 673, 687, b"AC", b"BD"),
            (b"ABCD", 672, 688, b"AC", b"BD"),
        ):
            with self.subTest(x0=x0, x1=x1):
                panel = self.panel
                panel.partFlag0 = panel.partFlag1 = 1
                panel.send_data2_M, panel.send_data2_S = Mock(), Mock()
                panel.send_command_ALL = Mock()
                with patch.object(hardware, 'digital_read', side_effect=[1, 0, 0, 1]):
                    panel.display_Partial(source, x0, 1, x1, 3)
                panel.send_command_ALL.assert_called_once_with(0x12)
                # New data first, then a copy for the next refresh.
                for write, data in ((panel.send_data2_M, left), (panel.send_data2_S, right)):
                    self.assertEqual(write.call_args_list, [call(data)] * 2 if data else [])

    def test_invalid_partial_length_rejected_before_refresh(self):
        self.panel.TurnOnDisplay = Mock()
        with self.assertRaises(ValueError):
            self.panel.display_Partial(b"A", 672, 0, 688, 1)
        self.panel.TurnOnDisplay.assert_not_called()

    def test_moved_regions_seed_old_ram_and_share_one_busy_cycle(self):
        panel = self.panel
        old, new = bytearray(81600), bytearray(81600)
        for row in (301,302):
            for base, letter in ((2,1),(85+71,4)):
                pos = row*170+base
                old[pos] = letter+row-301
                new[pos] = old[pos]+10
        record=Mock()
        for key in ('send_command_M','send_command_S','send_data_M','send_data_S',
                    'send_data2_M','send_data2_S','TurnOnDisplay'):
            setattr(panel,key,getattr(record,key))
        from dashboard.panel_regions import windows
        boxes = windows(old,new)
        panel.display_regions(old,new,boxes)
        expected=[]
        for side, x, a, b in (('M',16,1,2),('S',568,4,5)):
            cmd=getattr(call,'send_command_'+side)
            data=getattr(call,'send_data_'+side)
            block=getattr(call,'send_data2_'+side)
            expected.extend([cmd(0x61),data(0),data(8),data(0),data(2),
                             cmd(0x62),data(x>>8),data(x&255),data(1),data(45),
                             cmd(0x10),block(bytes((a,b))),cmd(0x13),block(bytes((a+10,b+10)))])
        expected.append(call.TurnOnDisplay(timeout_s=12))
        self.assertEqual(record.mock_calls,expected+[
            call.send_command_M(0x10),call.send_data2_M(bytes((11,12))),
            call.send_command_S(0x10),call.send_data2_S(bytes((14,15)))])
        record.reset_mock()
        panel.TurnOnDisplay.side_effect=TimeoutError()
        with self.assertRaises(TimeoutError):
            panel.display_regions(old,new,boxes)
        self.assertEqual(record.mock_calls,expected)
        record.reset_mock()
        with self.assertRaises(ValueError):
            panel.display_regions(old,new,(boxes[0],(678,301,688,303)))
        self.assertEqual(record.mock_calls,[])

    def test_busy_stuck_high_is_not_a_completed_refresh(self):
        self.panel.send_command_ALL=Mock()
        with patch.object(hardware, 'digital_read', return_value=1):
            with self.assertRaisesRegex(TimeoutError,'did not assert BUSY'):
                self.panel.TurnOnDisplay()

    def test_deep_sleep_command_order(self):
        record=Mock()
        self.panel.send_command_ALL=record.command
        self.panel.send_data_ALL=record.data
        self.panel.ReadBusy=record.ready
        with patch.object(hardware,'module_exit',record.cut):
            self.panel.sleep()
        self.assertEqual(record.mock_calls, [call.command(2),call.ready(timeout_s=5),
                                             call.command(7),call.data(0xA5),call.cut()])

    def test_busy_timeout_does_not_commit_failed_frame(self):
        elapsed_ms = 0

        def advance(ms):
            nonlocal elapsed_ms
            elapsed_ms += ms
            self.assertLess(elapsed_ms, 42_000, "BUSY wait did not terminate")

        panel = self.panel
        panel.partFlag0 = panel.partFlag1 = 1
        panel.send_data2_M, panel.send_data2_S = Mock(), Mock()
        with patch.object(hardware, "delay_ms", advance), \
                patch.object(hardware, "digital_read", return_value=0), \
                patch.object(driver, "time") as clock:
            clock.monotonic.side_effect = lambda: elapsed_ms / 1000
            with self.assertRaises(TimeoutError):
                panel.display_Partial(b"AB", 672, 0, 688, 1)
            self.assertAlmostEqual(elapsed_ms, 12_002, delta=100)
            panel.send_data2_M.assert_called_once_with(b"A")
            panel.send_data2_S.assert_called_once_with(b"B")
            elapsed_ms = 0
            with self.assertRaises(TimeoutError):
                panel.ReadBusy()
            self.assertAlmostEqual(elapsed_ms, 40_000, delta=100)

    def test_busy_pin_is_polled_and_spi_reused_until_close(self):
        gpio.InputDevice.assert_called_once_with(24, pull_up=False)
        self.assertIs(hardware.GPIO_BUSY_PIN, gpio.InputDevice.return_value)
        self.panel.init_Part()
        self.panel.init_Part()
        hardware.SPI_M.open.assert_called_once_with(0, 0)
        hardware.SPI_S.open.assert_called_once_with(0, 1)
        hardware.module_exit()
        self.panel.init_Part()
        for spi in (hardware.SPI_M, hardware.SPI_S):
            spi.close.assert_called_once_with()
            self.assertEqual(spi.open.call_count, 2)
