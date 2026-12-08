from pathlib import Path

from PIL import Image

from mags_audit import CELL

# Shared sizing and packing helpers. mags_build_hd.py builds the shipped files.
ROOT = Path(__file__).resolve().parents[1] / 'src/gamedata'
ATLAS = 'ui_expand_compact_magazines'
CONFIG = 'mod_system_zzzz_expand_compact_magazine_icons.ltx'

# Minimum visible length for close-looking extended magazines in a family.
# They use their original shape and never exceed their original artwork size.
MIN_LENGTH = {
    'mag_colt1911_extended': 75,
    'mag_hinge_7.62x51_extended': 83,
    'mag_kiparis_9x18_default': 73,
    'mag_kiparis_9x19_alt': 73,
    'mag_baskiparis_9x18_40': 83,
    'mag_baskiparis_9x19_40': 83,
    'mag_mp9iwp_ext': 80,
    'mag_mp9iwp_9x18_ext': 80,
    'mag_nato_5.56x45_extended': 87,
    'mag_p90_5.7x28_ext': 89,
    'mag_basvz61_9x18_30': 83,
    'mag_basvz61_9x19_30': 83,
    'mag_vepr_12x70_default': 83,
}

def resize(icon, footprint, minimum):
    if not icon.getbbox():
        raise ValueError('Source icon is empty')
    bounds = icon.getchannel('A').point(lambda v: 255 if v >= 32 else 0).getbbox()
    visible_length = max(bounds[2]-bounds[0], bounds[3]-bounds[1])
    if visible_length <= 65 and footprint == icon.size:
        return icon, 1.0

    art = icon.crop(icon.getbbox())
    target_length = min(visible_length, max(65, minimum, round(visible_length * 0.8)))
    scale = min(target_length / visible_length,
                (footprint[0] - 4) / art.width, (footprint[1] - 4) / art.height)
    if scale == 1.0 and footprint == icon.size:
        return icon, scale

    art = art.resize(tuple(round(length * scale) for length in art.size), Image.Resampling.LANCZOS)
    result = Image.new('RGBA', footprint)
    result.paste(art, ((result.width - art.width) // 2, (result.height - art.height) // 2))
    return result, scale


def pack(icons):
    atlas_side = 1024
    cells_per_side = atlas_side // CELL
    occupied = set()
    positions = {}
    atlas = Image.new('RGBA', (atlas_side, atlas_side))
    for key, icon in sorted(icons.items(), key=lambda entry: (-entry[1].height, -entry[1].width, entry[0])):
        w, h = icon.width // CELL, icon.height // CELL
        for i in range(cells_per_side**2):
            y, x = divmod(i, cells_per_side)
            cells = {(x+dx, y+dy) for dx in range(w) for dy in range(h)}
            if x+w <= cells_per_side and y+h <= cells_per_side and occupied.isdisjoint(cells):
                occupied.update(cells)
                positions[key] = x, y, w, h
                atlas.paste(icon, (x*CELL, y*CELL))
                break
        else:
            raise ValueError('The magazine icons exceed the atlas size')
    return atlas, positions
