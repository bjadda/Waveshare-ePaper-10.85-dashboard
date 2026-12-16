"""Profile timing, typefaces and final one-bit panel transformations."""

import os
from functools import lru_cache

from PIL import Image, ImageFont


def profile_at(config, now):
    """Choose a layout from elapsed wall time, independent of frame count."""
    active = config.get('active_profile', 'home')
    display = config.get('display') or {}
    if not display.get('rotation'):
        return active

    profiles = config.get('profiles', {})
    order = [name for name in display.get('order', ()) if name in profiles]
    if not order:
        return active
    minutes = max(1, min(1440, int(display.get('interval', 1))))
    start = display.get('start', 0)
    elapsed = max(0, int(now) - int(start))
    return order[(elapsed // (60 * minutes)) % len(order)]


@lru_cache(maxsize=2)
def fonts_for(directory, family='original'):
    """Load a reusable stock widget font set sized for the 1360 x 480 panel."""
    def load(name, size):
        return ImageFont.truetype(os.path.join(directory, name), size)

    fonts = {}
    for size in (20, 24, 28, 32, 35, 40, 60, 80):
        if family == 'barlow':
            weight = 'Medium' if size < 28 else 'SemiBold' if size < 40 else 'Bold'
            font = load(f'Barlow-{weight}.ttf', round(size * 0.92))
        elif family == 'classic':
            font = load('Font.ttc', round(size * 0.90))
        else:
            font = load('Aldrich-Regular.ttc', size)
        fonts[str(size)] = font

    # Allow for the widest clock digits in each font, including 00:00.
    clock = {
        'barlow': ('Barlow-Bold.ttf', 146),
        'aldrich': ('Aldrich-Regular.ttc', 124),
        'classic': ('Font.ttc', 160),
    }.get(family, ('advanced_led_board-7.ttc', 180))
    fonts['clock'] = load(*clock)
    return fonts


_INVERT = bytes(reversed(range(256)))


def finish(frame, display):
    """Apply physical orientation and contrast once, after layout rendering."""
    if frame.mode != '1':
        frame = frame.convert('1')
    if display.get('mode') == 'ink':
        # Pillow mode 1 can represent white internally as 1 or 255. Invert
        # the packed bits so both representations produce an identical frame.
        frame = Image.frombytes('1', frame.size, frame.tobytes().translate(_INVERT))
    if display.get('orientation') == 180:
        frame = frame.transpose(Image.Transpose.ROTATE_180)
    return frame
