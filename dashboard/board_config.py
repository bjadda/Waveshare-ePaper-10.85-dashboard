"""Validate modular layouts identically for saved profiles and transient previews."""
import re

from .board_icons import ICONS
from .boards import WIDGETS

LIMITS = dict(lab=6, services=6, air=6, prices=1, events=4, codex=2)
ENTITY = re.compile(r'(?:sensor|binary_sensor|calendar)\.[a-z0-9_]{1,220}')


def clean_entity(value):
    if value is None or value == '':
        return ''
    if not isinstance(value, str) or not ENTITY.fullmatch(value.strip()):
        raise ValueError('Choose a Home Assistant sensor, binary sensor or calendar.')
    return value.strip()


def sources(raw):
    if not isinstance(raw, dict):
        raise ValueError('Check the profile connections.')
    result = {}
    for key, limit in LIMITS.items():
        ids = raw.get(key, [])
        if not isinstance(ids, list) or len(ids) > limit:
            raise ValueError('Too many sensors for this connection.')
        ids = [clean_entity(v) for v in ids]
        if key == 'events' and any(v and not v.startswith('calendar.') for v in ids):
            raise ValueError('Choose calendar entities for Events.')
        result[key] = ids if key == 'codex' else list(dict.fromkeys(filter(None, ids)))
    return result


def tiles(raw):
    if not isinstance(raw, list) or not 1 <= len(raw) <= 32:
        raise ValueError('Use between 1 and 32 tiles per layout.')
    result, occupied = [], set()
    for tile in raw:
        if not isinstance(tile, dict) or not isinstance(tile.get('kind'), str) or tile['kind'] not in WIDGETS:
            raise ValueError('Choose a tile from the library.')
        if not all(type(tile.get(k)) is int for k in ('x','y','w','h')):
            raise ValueError('Place tiles on the grid.')
        x, y, w, h = (tile[k] for k in ('x','y','w','h'))
        if min(x, y) < 0 or w < 3 or h < 2 or x+w > 24 or y+h > 8:
            raise ValueError('Keep every tile on screen and at least 3 by 2 cells.')
        cells = {(i, j) for i in range(x, x+w) for j in range(y, y+h)}
        if occupied.intersection(cells):
            raise ValueError('Move overlapping tiles apart.')
        occupied.update(cells)
        out = dict(kind=tile['kind'], x=x, y=y, w=w, h=h)
        icon = tile.get('icon')
        if icon and icon != 'auto':
            if not isinstance(icon, str):
                raise ValueError('Choose an icon from the library.')
            if icon not in ICONS and icon != 'none':
                raise ValueError('Choose an icon from the library.')
            out['icon'] = icon
        title = ' '.join(str(tile.get('title') or '').split())
        if len(title) > 40:
            raise ValueError('Use a tile title of 40 characters or fewer.')
        if title:
            out['title'] = title
        if tile['kind'] == 'sensor' and tile.get('sensor'):
            out['sensor'] = clean_entity(tile['sensor'])
        result.append(out)
    return result


def validate(config):
    refs = set()
    for ids in sources(config.get('sources', {})).values():
        refs.update(ids)
    for profile in config['profiles'].values():
        if not isinstance(profile, dict):
            raise ValueError('Choose a valid profile.')
        if 'tiles' in profile:
            refs.update(t.get('sensor') for t in tiles(profile['tiles']))
    if len(set(filter(None, refs))) > 96:
        raise ValueError('Choose up to 96 distinct additional sensors.')
