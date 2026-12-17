"""Plan one synchronized, byte-aligned update for the two 680 × 480 drivers."""
from PIL import Image, ImageChops

STRIDE, HEIGHT = 170, 480
HALF = STRIDE // 2


def windows(previous, current):
    """Return absolute, half-open rectangles, or () for an unchanged screen."""
    if len(previous) != STRIDE * HEIGHT or len(current) != STRIDE * HEIGHT:
        raise ValueError("Expected two packed 1360 × 480 frames")
    if previous == current:
        return ()
    # Treat each packed byte as one sample. No expansion to 650k pixels or
    # Python per-pixel loop on the Zero. A nonzero difference means a change.
    a, b = (Image.frombytes("L", (STRIDE, HEIGHT), bytes(data))
            for data in (previous, current))
    delta = ImageChops.difference(a, b)
    _, top, _, bottom = delta.getbbox()
    result = []
    for start in (0, HALF):
        box = delta.crop((start, top, start + HALF, bottom)).getbbox()
        # Both chips receive the same refresh command. Constrain an unchanged
        # chip to one byte of identical old/new data at its first column so it
        # never replays a previous window (or a whole half after a reset).
        if box:
            x0, x1 = start + box[0], start + box[2]
        else:
            x0 = start
            x1 = x0 + 1
        result.append((8 * x0, top, 8 * x1, bottom))
    return tuple(result)
