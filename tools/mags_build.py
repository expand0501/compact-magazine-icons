from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from mags_audit import CELL, ICONS, RELOADED, catalog, load_icons, profile, reference, sections

ROOT = Path(__file__).resolve().parents[1] / 'mods/compact-magazine-icons/src/gamedata'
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

PREVIEW = {
    'AK-74 / RPK-74': ('mag_ak_5.45x39_default', 'mag_rpk_5.45x39_default', 'mag_95_545x39_drum'),
    'AUG': ('mag_aug_5.56x45_default', 'mag_aug_5.56x45_extended'),
    'MP5': ('mag_mp5_9x19_default', 'mag_mp5_9x19_extended', 'mag_mp5_9x19_extended50'),
    'PP-2000': ('mag_pp2000_9x19_default', 'mag_pp2000_9x19_ext'),
    'MAC-10': ('mag_mac10_9x19_standard', 'mag_mac10_9x19_ext'),
    'Saiga-12': ('mag_saiga12s_12x70_default', 'mag_saiga12s_12x70_extended', 'mag_saiga12_drum'),
    'STANAG': ('mag_nato_5.56x45_short', 'mag_nato_5.56x45_default', 'mag_nato_5.56x45_extended'),
    'Colt 1911': ('mag_colt1911_default', 'mag_colt1911_extended'),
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


def make_preview(original, patched, data):
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 15)
    title = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 19)
    panel_w, panel_h = 224, 282
    sheet = Image.new('RGBA', (panel_w*4, panel_h*2+48), '#252823')
    draw = ImageDraw.Draw(sheet)
    draw.text((15, 11), 'Compact Magazine Icons  •  Before and after', font=title, fill='#f0f1ea')
    for i, (family, names) in enumerate(PREVIEW.items()):
        x, y = (i % 4)*panel_w, (i // 4)*panel_h + 48
        draw.rectangle((x,y,x+panel_w-1,y+panel_h-1), outline='#52564d')
        draw.text((x+12,y+6), family, font=title, fill='#f0f1ea')
        for row, sprites in enumerate((original, patched)):
            row_y = y+31+123*row
            draw.text((x+12,row_y), ('Before','After')[row], font=font, fill='#b9c6b2')
            for col, name in enumerate(names):
                art = sprites[name]
                art_w, art_h = art.size
                # Draw each cell at the same scale, including the 3-cell originals.
                art = art.resize((round(art_w*0.55), round(art_h*0.55)), Image.Resampling.LANCZOS)
                center = x+48+col*63
                slot_x, slot_y = center-art.width//2, row_y+23
                for gy in range(art_h//CELL):
                    for gx in range(art_w//CELL):
                        left, top = slot_x+round(gx*27.5), slot_y+round(gy*27.5)
                        draw.rectangle((left,top,left+27,top+27), fill='#33382f', outline='#6c7161')
                sheet.alpha_composite(art, (slot_x,slot_y))
                draw.text((center, row_y+110 if row == 0 else row_y+89), data[name]['max_mag_size'],
                          font=font, fill='#e1e1d8', anchor='ma')
    sheet.convert('RGB').save(Path(__file__).with_name('compact-magazine-icons-preview.png'))


def main():
    active = profile('v33 - going even crazier')
    base = profile('G.A.M.M.A')
    if RELOADED not in base:
        base.insert(0, RELOADED)
    data = catalog(active)
    base_data = catalog(base)
    assert {n: reference(r) for n, r in data.items()} == {n: reference(r) for n, r in base_data.items()}
    art = load_icons(active, data)
    base_art = load_icons(base, base_data)
    assert all(art[k].tobytes() == base_art[k].tobytes() for k in art)

    del data['tch_mag_base']  # Template only. Its stock fallback art is out of bounds.
    assert MIN_LENGTH.keys() <= data.keys(), MIN_LENGTH.keys() - data.keys()
    assert all(set(names) <= data.keys() for names in PREVIEW.values()), {
        name for names in PREVIEW.values() for name in names if name not in data
    }
    # Use the same adjustment when several calibers share the exact same sprite.
    sprite_minimums = defaultdict(int)
    for name, length in MIN_LENGTH.items():
        key = reference(data[name])
        sprite_minimums[key] = max(sprite_minimums[key], length)

    originals = {}
    results = {}
    resized_sprites = {}
    stats = Counter()
    for name, row in data.items():
        key = reference(row)
        footprint = tuple(min(2, dim)*CELL for dim in key[-2:])
        icon, scale = resize(art[key], footprint, sprite_minimums[key])
        originals[name] = art[key]
        results[name] = icon
        if icon is art[key]:
            stats['unchanged'] += 1
            continue
        resized_sprites[key] = icon
        stats['reduced'] += 1
        stats['three-cell'] += max(key[-2:]) > 2
        stats['about 20%'] += 0.79 <= scale <= 0.81

    atlas, positions = pack(resized_sprites)
    configs = ROOT / 'configs'
    textures = ROOT / 'textures/ui'
    configs.mkdir(parents=True, exist_ok=True)
    textures.mkdir(parents=True, exist_ok=True)
    atlas_path = textures / f'{ATLAS}.dds'
    atlas.save(atlas_path)
    lines = ['; Compact Magazine Icons for GAMMA.Mags.Reloaded-1.05',
             '; Magazine inventory artwork and grid overrides only.', '']
    for name, row in sorted(data.items()):
        key = reference(row)
        if key not in positions:
            continue
        x, y, w, h = positions[key]
        lines.extend((f'![{name}]', f'icons_texture = ui\\{ATLAS}', f'inv_grid_x = {x}', f'inv_grid_y = {y}'))
        for field, old, new in zip(ICONS[-2:], key[-2:], (w, h)):
            if old != new:
                lines.append(f'{field} = {new}')
        lines.append('')
    config_path = configs / CONFIG
    config_path.write_text('\n'.join(lines), encoding='ascii', newline='\r\n')

    # Validate the actual serialized configuration and DDS, including unchanged sections.
    saved = Image.open(atlas_path).convert('RGBA')
    overrides = {name: values for _, name, _, values in sections(config_path)}
    assert overrides.keys() <= data.keys()
    assert len(overrides) == stats['reduced']
    for name, row in data.items():
        old = reference(row)
        new = reference(row | overrides.get(name, {}))
        assert new[-2:] == tuple(min(2, size) for size in old[-2:]), name
        if name in overrides:
            assert overrides[name].keys() <= set(ICONS)
            texture, x, y, w, h = new
            assert texture == f'ui/{ATLAS}'
            actual = saved.crop((x*CELL, y*CELL, (x+w)*CELL, (y+h)*CELL))
            assert actual.tobytes() == results[name].tobytes(), name
    make_preview(originals, results, data)
    print(f'{len(data)} magazine entries, {len(positions)} resized sprites, {dict(stats)}')


if __name__ == '__main__':
    main()
