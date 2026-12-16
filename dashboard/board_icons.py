"""One monochrome icon set for the editor and the display.

Only absolute polylines are needed. The browser receives the same paths we
rasterize with Pillow, keeping small icons legible on a one-bit display.
"""
from functools import lru_cache
import math

from PIL import ImageDraw


def _arc(x, y, r, start=0, end=360):
    points = []
    for i in range(25):
        a = math.radians(start + (end - start) * i / 24)
        points.append(f'{x+r*math.cos(a):.2f} {y+r*math.sin(a):.2f}')
    return 'M' + 'L'.join(points)


def _box(x, y, w, h):
    return f'M{x} {y}L{x+w} {y}L{x+w} {y+h}L{x} {y+h}Z'


_cloud = 'M6 17L3 16L2 13L3 10L6 9L7 6L10 4L14 4L17 6L18 10L21 11L22 14L20 17Z'
_head = 'M4 8L12 3L20 8L12 13Z'
_rays = 'M12 1L12 4M12 20L12 23M1 12L4 12M20 12L23 12M4 4L6 6M18 18L20 20M4 20L6 18M18 6L20 4'
_pins = 'M9 2L9 5M15 2L15 5M9 19L9 22M15 19L15 22M2 9L5 9M2 15L5 15M19 9L22 9M19 15L22 15'
ICONS = {
    'clock': _arc(12,12,10) + 'M12 6L12 12L16 14',
    'sun': _arc(12,12,5) + _rays,
    'cloud': _cloud,
    'rain': _cloud + 'M8 20L7 22M13 20L12 22M18 20L17 22',
    'moon': 'M20 16L17 20L12 22L7 21L3 17L2 12L4 7L8 4L12 3L10 6L10 10L12 14L16 16Z',
    'snow': 'M12 2L12 22M3 7L21 17M3 17L21 7M9 4L12 7L15 4M9 20L12 17L15 20M3 11L7 9L7 5M17 5L17 9L21 11M3 13L7 15L7 19M17 19L17 15L21 13',
    'bolt': 'M14 2L4 14L11 14L9 22L20 9L13 9Z',
    'plug': 'M8 2L8 8M16 2L16 8M4 8L20 8M6 8L6 13L9 16L15 16L18 13L18 8M12 16L12 22',
    'battery': _box(2,7,17,10) + 'M22 10L22 14M6 10L6 14M10 10L10 14',
    'car': 'M3 18L3 12L6 5L18 5L21 12L21 18ZM4 11L20 11M6 14L8 14M16 14L18 14M5 18L5 20M19 18L19 20',
    'printer': _box(3,2,18,20) + 'M3 7L21 7M9 7L9 10L12 13L15 10L15 7M9 16L15 16M6 19L18 19',
    'layers': _head + 'M3 12L12 17L21 12M3 16L12 21L21 16',
    'cube': 'M12 2L21 7L21 17L12 22L3 17L3 7ZM3 7L12 12L21 7M12 12L12 22',
    'bed': 'M2 5L2 20M22 20L22 11L20 9L11 9L11 15M2 15L22 15' + _arc(6,10,2),
    'home': 'M2 11L12 2L22 11M5 9L5 21L10 21L10 14L14 14L14 21L19 21L19 9',
    'thermometer': 'M9 14L9 4L11 2L13 2L15 4L15 14L17 17L16 20L13 22L11 22L8 20L7 17ZM12 10L12 18M18 5L21 5M18 9L20 9',
    'droplet': 'M12 2L6 10L5 14L6 18L9 21L15 21L18 18L19 14L18 10ZM9 15L11 17',
    'wind': 'M2 8L11 8L13 6L13 4L11 2L9 3M2 12L20 12L22 9L20 6L18 6M4 16L15 16L17 18L17 20L15 22L13 21',
    'leaf': 'M3 21L15 9M6 18L4 12L7 7L12 5L21 3L19 13L16 18L11 20Z',
    'fan': _arc(12,12,2) + 'M10 10L6 5L7 3L13 2L15 4L13 10M14 12L20 10L22 12L20 18L17 19L13 14M11 14L10 21L7 22L3 17L3 14L10 12',
    'chart': 'M3 3L3 21L22 21M7 16L7 12M12 16L12 7M17 16L17 10M21 16L21 3',
    'tag': 'M3 3L13 3L22 12L12 22L3 13Z' + _arc(8,8,1.5),
    'calendar': _box(3,5,18,16) + 'M3 10L21 10M8 2L8 7M16 2L16 7M8 14L9 14M13 14L16 14M8 17L11 17',
    'list': 'M3 6L5 6M9 6L21 6M3 12L5 12M9 12L21 12M3 18L5 18M9 18L21 18',
    'bell': 'M4 17L6 14L6 9L8 5L12 4L16 5L18 9L18 14L20 17ZM10 20L12 22L14 20M12 2L12 4',
    'server': _box(3,3,18,7) + _box(3,14,18,7) + 'M6 6L8 6M6 17L8 17',
    'monitor': _box(2,3,20,13) + 'M12 16L12 21M7 21L17 21',
    'wifi': _arc(12,20,16,232,308) + _arc(12,20,11,232,308) + _arc(12,20,6,232,308) + _arc(12,20,1),
    'globe': _arc(12,12,10) + 'M2 12L22 12M12 2L8 8L8 16L12 22L16 16L16 8Z',
    'code': 'M7 6L2 12L7 18M17 6L22 12L17 18M14 3L10 21',
    'branch': _arc(6,5,2.5) + _arc(6,19,2.5) + _arc(18,5,2.5) + 'M6 8L6 16M18 8L18 11L15 14L10 14L7 17',
    'terminal': _box(2,4,20,16) + 'M6 9L9 12L6 15M12 15L17 15',
    'cpu': _box(5,5,14,14) + _box(9,9,6,6) + _pins,
    'gauge': _arc(12,15,10,155,385) + 'M12 15L17 9M11 18L13 18',
    'database': 'M3 6L7 3L17 3L21 6L21 18L17 21L7 21L3 18ZM3 6L7 9L17 9L21 6M3 12L7 15L17 15L21 12',
    'heart': 'M12 21L3 12L2 8L4 5L7 4L10 5L12 7L14 5L17 4L20 5L22 8L21 12Z',
    'coffee': 'M3 8L17 8L17 16L14 20L6 20L3 16ZM17 9L21 9L22 12L20 15L17 15M7 3L7 5M13 3L13 5',
    'mountain': 'M2 20L10 4L15 13L18 9L23 20ZM7 11L10 13L13 11',
    'star': 'M12 2L15 9L22 9L17 14L19 21L12 17L5 21L7 14L2 9L9 9Z',
    'light': 'M9 17L8 14L5 11L5 7L8 3L12 2L16 3L19 7L19 11L16 14L15 17ZM10 21L14 21',
    'wrench': 'M3 18L11 10L11 6L14 3L18 2L15 6L18 9L22 6L21 10L18 13L14 13L6 21Z',
    'check': 'M3 13L9 19L21 5',
    'alert': 'M12 2L22 21L2 21ZM12 9L12 13M12 16L12 17',
    'eye': 'M2 12L6 7L12 5L18 7L22 12L18 17L12 19L6 17Z' + _arc(12,12,3),
    'activity': 'M2 12L7 12L10 3L14 21L17 12L22 12',
    'plane': 'M2 10L10 10L18 3L21 3L16 10L22 12L22 14L15 14L10 21L8 21L10 14L4 14Z',
    'lock': _box(4,10,16,11) + 'M7 10L7 7L9 3L15 3L17 7L17 10M12 14L12 17',
    'camera': _box(2,7,20,14) + _arc(12,14,4) + 'M7 7L9 4L15 4L17 7',
    'music': _arc(6,18,3) + _arc(17,16,3) + 'M9 18L9 5L20 3L20 16M9 9L20 7',
    'timer': _arc(12,14,8) + 'M9 2L15 2M12 2L12 6M12 14L15 10M18 8L20 6',
}


@lru_cache(maxsize=200)
def _lines(name, size):
    lines = []
    for part in ICONS[name].split('M')[1:]:
        points = [tuple(round(float(n) * (size - 1) / 24) for n in p.split())
                  for p in part.rstrip('Z').split('L')]
        if part.endswith('Z'):
            points.append(points[0])
        lines.append(points)
    return lines


def draw_icon(image, name, x, y, size, ink=0):
    if name not in ICONS or size < 1:
        return
    draw = ImageDraw.Draw(image)
    for points in _lines(name, size):
        draw.line([(x + a, y + b) for a, b in points], fill=ink,
                  width=max(1, round(size / 12)), joint='curve')
