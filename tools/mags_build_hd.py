from collections import Counter
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from mags_build import ATLAS, CONFIG, MIN_LENGTH, ROOT, pack, resize
from mags_audit import CELL, ICONS, RELOADED, catalog, load_icons, profile, reference, sections

PATCH = 'Compact Magazine Icons (Claude live)'
HD_ATLAS = f'{ATLAS}_hd'
HD_CONFIG = 'expand_compact_magazine_icons_hd.ltx'


def art_at_scale(original, footprint, scale, density):
    canvas_size = tuple(length * density for length in footprint)
    if scale == 1.0 and footprint == original.size:
        return original.resize(canvas_size, Image.Resampling.LANCZOS)
    art = original.crop(original.getbbox())
    dimensions = tuple(round(length * scale * density) for length in art.size)
    art = art.resize(dimensions, Image.Resampling.LANCZOS)
    canvas = Image.new('RGBA', canvas_size)
    canvas.paste(art, ((canvas.width-art.width)//2, (canvas.height-art.height)//2))
    return canvas


def extract(atlas, row):
    _, x, y, w, h = reference(row)
    return atlas.crop((x*CELL, y*CELL, (x+w)*CELL, (y+h)*CELL))


def write_config(path, header, records):
    lines = [*header, '']
    for marker, name, row in records:
        lines.append(f'{marker}[{name}]')
        lines.extend(f'{field} = {value}' for field, value in row.items())
        lines.append('')
    path.write_text('\n'.join(lines), encoding='ascii', newline='\r\n')


def data_in(mods):
    stock = [mod for mod in mods if mod != PATCH]
    if RELOADED not in stock:
        stock.insert(0, RELOADED)
    data = catalog(stock)
    del data['tch_mag_base']
    return data, load_icons(stock, data)


def main():
    data, art = data_in(profile('v33 - going even crazier'))
    base, base_art = data_in(profile('G.A.M.M.A'))
    assert all(reference(data[n]) == reference(base[n]) and
               data[n]['max_mag_size'] == base[n]['max_mag_size'] for n in data.keys() | base.keys())
    assert all(art[k].tobytes() == base_art[k].tobytes() for k in art)

    src_zip = ROOT.parents[3] / 'dist/current/Compact_Magazine_Icons_by_Expand_0.1.0.zip'
    if not src_zip.exists():
        src_zip = ROOT.parents[3] / 'dist/old/compact-magazine-icons/Compact_Magazine_Icons_by_Expand_0.1.0.zip'
    with ZipFile(src_zip) as baseline:
        old_atlas = Image.open(BytesIO(baseline.read(f'gamedata/textures/ui/{ATLAS}.dds'))).convert('RGBA')
        base_ltx = Path(__file__).with_name('compact-mags-baseline.ltx')
        base_ltx.write_bytes(baseline.read(f'gamedata/configs/{CONFIG}'))
    old_overrides = {name: row for _, name, _, row in sections(base_ltx)}

    minimums = {}
    for name, length in MIN_LENGTH.items():
        key = reference(data[name])
        minimums[key] = max(minimums.get(key, 0), length)

    before, after, slots = {}, {}, {}
    sd_sprites, hd_sprites, logical = {}, {}, {}
    counts = Counter()
    for name, row in sorted(data.items()):
        key = reference(row)
        original = art[key]
        footprint = tuple(min(2, dimension)*CELL for dimension in key[-2:])
        sd, scale = resize(original, footprint, minimums.get(key, 0))
        old_row = row | old_overrides.get(name, {})
        old_sd = extract(old_atlas, old_row) if name in old_overrides else original
        assert sd.tobytes() == old_sd.tobytes(), name
        before[name] = old_sd
        capacity = int(row['max_mag_size'])
        small = capacity in (5, 10)
        slot = slots[name] = (key, small)
        if small:
            scale *= 0.90
            sd = art_at_scale(original, footprint, scale, 1)
            counts[capacity] += 1
        after[name] = sd
        logical[slot] = sd
        hd_sprites[slot] = art_at_scale(original, footprint, scale, 2)
        if small or name in old_overrides:
            sd_sprites[slot] = sd

    sd_atlas, sd_pos = pack(sd_sprites)
    _, hd_pos = pack(logical)
    hd_atlas = Image.new('RGBA', (2048, 2048))
    for slot, (x, y, _, _) in hd_pos.items():
        hd_atlas.paste(hd_sprites[slot], (x*CELL*2, y*CELL*2))

    configs, textures = ROOT / 'configs', ROOT / 'textures/ui'
    sd_atlas.save(textures / f'{ATLAS}.dds')
    hd_atlas.save(textures / f'{HD_ATLAS}.dds', pixel_format='DXT5')
    sd_records, hd_records = [], []
    for name, slot in slots.items():
        if slot in sd_pos:
            x, y, w, h = sd_pos[slot]
            fields = dict(icons_texture=f'ui\\{ATLAS}', inv_grid_x=x, inv_grid_y=y)
            for field, original, patched in zip(ICONS[-2:], slot[0][-2:], (w, h)):
                if original != patched:
                    fields[field] = patched
            sd_records.append(('!', name, fields))

        x, y, w, h = hd_pos[slot]
        fields = dict(icons_texture=f'ui\\{HD_ATLAS}', inv_grid_x=x*2, inv_grid_y=y*2,
                      inv_grid_width=w*2, inv_grid_height=h*2, inv_grid_scale=2)
        hd_records.append(('@', name, fields))

    write_config(configs / CONFIG,
                 ['; Compact Magazine Icons for GAMMA.Mags.Reloaded-1.05',
                  '; Standard icon artwork and inventory footprint.'], sd_records)
    write_config(configs / HD_CONFIG,
                 ['; Loaded read-only by the HD Framework integration only.',
                  '#include "icon_override\\icon_override.ltx"',
                  '#include "icon_override\\mod_icon_override_*.ltx"'], hd_records)

    saved_hd = Image.open(textures / f'{HD_ATLAS}.dds').convert('RGBA')
    saved_sd = Image.open(textures / f'{ATLAS}.dds').convert('RGBA')
    sd_overrides = {name: fields for _, name, _, fields in sections(configs / CONFIG)}
    hd_overrides = {name: fields for _, name, _, fields in sections(configs / HD_CONFIG)}
    assert hd_overrides.keys() == data.keys()
    assert len(sd_overrides) == len(sd_records)
    for name, row in data.items():
        dimensions = tuple(min(2, dim) for dim in reference(row)[-2:])
        sd_row = row | sd_overrides.get(name, {})
        assert reference(sd_row)[-2:] == dimensions, name
        if name in sd_overrides:
            assert extract(saved_sd, sd_row).tobytes() == after[name].tobytes(), name
        hd_row = hd_overrides[name]
        assert tuple(dim//int(hd_row['inv_grid_scale']) for dim in reference(hd_row)[-2:]) == dimensions, name
        for cropped_atlas, expected in [(extract(saved_hd, hd_row), hd_sprites[slots[name]])]:
            assert cropped_atlas.getbbox() and cropped_atlas.size == expected.size, name
            threshold = lambda value: 255 if value >= 32 else 0
            expected_box = expected.getchannel('A').point(threshold).getbbox()
            actual_box = cropped_atlas.getchannel('A').point(threshold).getbbox()
            assert all(abs(a-b) <= 3 for a, b in zip(expected_box, actual_box)), name
    print(f'{len(data)} HD entries. Extra reduction for {counts[5]} five-round and {counts[10]} ten-round entries.')


if __name__ == '__main__':
    main()
