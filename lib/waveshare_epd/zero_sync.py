"""One 0x12 refresh transaction for the two halves of a 10.85-inch HAT+.

Only for the original Zero W with *dedicated* SPI0, GPIO chip selects and
standard HAT wiring. Linux still clocks the byte through spidev0.0. Never
change the mux or access the SPI engine, GPIO direction or voltage controls.
"""
from ctypes import c_uint32
import logging
import mmap
import os
from pathlib import Path

log = logging.getLogger(__name__)
MODEL = Path('/proc/device-tree/model')
DEVICES = Path('/sys/bus/spi/devices')
PENDING = Path('/run/epaper-house/refresh-selected')
CE0, CE1 = 1 << 8, 1 << 7
SELECTS = CE0 | CE1
DC, CLOCK = 1 << 25, 1 << 11
# BCM2835 GPIO register byte offsets. GPSET/GPCLR take a write-one bit mask.
GPFSEL0, GPFSEL1, GPSET0, GPCLR0, GPLEV0 = 0x00, 0x04, 0x1c, 0x28, 0x34


def _supported():
    if MODEL.read_bytes().rstrip(b'\0') != b'Raspberry Pi Zero W Rev 1.1':
        return False
    devices = sorted(DEVICES.glob('spi0.*'))
    return ([d.name for d in devices] == ['spi0.0', 'spi0.1'] and
            all((d / 'driver').resolve(strict=True).name == 'spidev' for d in devices))


class SelectPair:
    def __init__(self, registers, pending=None):
        self.registers = registers
        self.pending = pending

    def _read(self, offset):
        return c_uint32.from_buffer(self.registers, offset).value

    def _write(self, offset):
        c_uint32.from_buffer(self.registers, offset).value = SELECTS

    def compatible(self):
        # GPIO 7/8 must already be outputs (001), MOSI 10 and SCLK 11 ALT0 (100).
        return ((self._read(GPFSEL0) >> 21) & 0o77 == 0o11 and
                self._read(GPFSEL1) & 0o77 == 0o44)

    def release(self):
        self._write(GPSET0)
        if self._read(GPLEV0) & SELECTS != SELECTS:
            raise OSError('Could not release both panel selects')
        if self.pending is not None:
            self.pending.unlink(missing_ok=True)

    def prepare(self):
        """Check the bus while power is off, including after in-process retries."""
        if not self.compatible():
            raise OSError('SPI0 pin functions changed before power-up')
        if self.pending is not None and self.pending.exists():
            self.release()
        if self._read(GPLEV0) & SELECTS != SELECTS:
            raise OSError('Panel selects are not idle before power-up')

    def refresh(self, spi):
        if spi.mode != 0 or not self.compatible():
            raise OSError('SPI0 mode or pin functions changed')
        if self._read(GPLEV0) & (SELECTS | CLOCK | DC) != SELECTS:
            raise OSError('SPI0 not idle or panel DC is high')
        # The independent systemd stop hook can recover from SIGKILL between
        # assertion and release. This marker lives in the service's RAM directory.
        if self.pending is not None:
            self.pending.touch(mode=0o600, exist_ok=False)
        try:
            self._write(GPCLR0)
            if self._read(GPLEV0) & SELECTS:
                raise OSError('Panel selects did not both assert')
            spi.writebytes([0x12])
            # The kernel may release CE0 after the byte. CE1 must still be low.
            if self._read(GPLEV0) & CE1:
                raise OSError('Second panel select released unexpectedly')
        finally:
            self.release()


def open_pair(*, recovery=False):
    """Probe before any transfer. Ineligible boards keep the vendor SPI path."""
    # Only the managed display service provides a private RAM directory and
    # an independent power-off hook. Keep standalone vendor scripts unchanged.
    if not recovery and (os.environ.get('PAPERBOARD_SYNC_REFRESH') == '0'
                         or os.environ.get('PAPERBOARD_SERVICE') != '1'
                         or not PENDING.parent.is_dir()):
        return None
    try:
        if not _supported():
            return None
        fd = os.open('/dev/gpiomem', os.O_RDWR | os.O_SYNC)
        try:
            regs = mmap.mmap(fd, 4096, flags=mmap.MAP_SHARED,
                             prot=mmap.PROT_READ | mmap.PROT_WRITE)
        finally:
            os.close(fd)
    except FileNotFoundError:
        return None
    except OSError as error:
        log.warning('Shared panel trigger unavailable: %s', error)
        return None
    pair = SelectPair(regs, PENDING)
    if pair.compatible():
        return pair
    regs.close()
    return None


def recover_selects():
    """Called only after the service exits and the HAT power line is low."""
    if not PENDING.exists():
        return
    pair = open_pair(recovery=True)
    if pair is None:
        raise OSError('Cannot safely release interrupted refresh selects')
    try:
        pair.release()
    finally:
        pair.registers.close()
