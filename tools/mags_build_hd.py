from collections import Counter
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from mags_build import ATLAS, CONFIG, MIN_LENGTH, ROOT, pack, resize
from mags_audit import CELL, ICONS, RELOADED, SCRIPTED_MAGS, catalog, load_icons, profile, reference, sections

PATCH = 'Compact Magazine Icons (Claude live)'
HD_ATLAS = f'{ATLAS}_hd'
HD_CONFIG = 'expand_compact_magazine_icons_hd.ltx'
HD_CONFIG_SM = 'expand_compact_magazine_icons_hd_sm.ltx'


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


def data_in(mods, scripted):
    stock = [mod for mod in mods if mod not in (PATCH, SCRIPTED_MAGS)]
    if RELOADED not in stock:
        stock.insert(0, RELOADED)
    if scripted:
        stock.insert(0, SCRIPTED_MAGS)
    data = catalog(stock)
    del data['tch_mag_base']
    return data, load_icons(stock, data)


def minimum_lengths(data):
    # Use the same adjustment when several calibers share the exact same sprite.
    minimums = {}
    for name, length in MIN_LENGTH.items():
        key = reference(data[name])
        minimums[key] = max(minimums.get(key, 0), length)
    return minimums


def main():
    mods = profile('G.A.M.M.A')
    base, base_art = data_in(mods, False)
    scripted, scripted_art = data_in(mods, True)
    assert base.keys() <= scripted.keys()
    # Magazines whose artwork Scripted Mags replaces need their own HD records.
    replaced = {name for name in base if reference(base[name]) != reference(scripted[name])}
    assert all(base[n]['max_mag_size'] == scripted[n]['max_mag_size'] for n in base)
    art = scripted_art | base_art

    src_zip = ROOT.parents[3] / 'dist/old/compact-magazine-icons/Compact_Magazine_Icons_by_Expand_0.1.0.zip'
    with ZipFile(src_zip) as baseline:
        old_atlas = Image.open(BytesIO(baseline.read(f'gamedata/textures/ui/{ATLAS}.dds'))).convert('RGBA')
        base_ltx = Path(__file__).with_name('compact-mags-baseline.ltx')
        base_ltx.write_bytes(baseline.read(f'gamedata/configs/{CONFIG}'))
    old_overrides = {name: row for _, name, _, row in sections(base_ltx)}

    minimums = minimum_lengths(base)
    counts = Counter()
    sprites, sd_sprites, hd_sprites, logical = {}, {}, {}, {}

    def add(name, row):
        key = reference(row)
        original = art[key]
        footprint = tuple(min(2, dimension)*CELL for dimension in key[-2:])
        sd, scale = resize(original, footprint, minimums.get(key, 0))
        capacity = int(row['max_mag_size'])
        small = capacity in (5, 10)
        slot = (key, small)
        if small:
            scale *= 0.90
            sd = art_at_scale(original, footprint, scale, 1)
            counts[capacity] += 1
        logical[slot] = sd
        hd_sprites[slot] = art_at_scale(original, footprint, scale, 2)
        sprites[name, slot] = sd
        return slot, sd, original

    # Reloaded magazines: the standard artwork must stay identical to 0.1.0.
    slots, sd_slots = {}, {}
    for name, row in sorted(base.items()):
        slot, sd, original = add(name, row)
        slots[name] = slot
        if not slot[1]:
            old_row = row | old_overrides.get(name, {})
            old_sd = extract(old_atlas, old_row) if name in old_overrides else original
            assert sd.tobytes() == old_sd.tobytes(), name
        if slot[1] or name in old_overrides:
            sd_slots[name] = slot
            sd_sprites[slot] = sd

    scripted_slots = dict(slots)
    for name, row in sorted(scripted.items()):
        if name in base and name not in replaced:
            continue
        slot, sd, original = add(name, row)
        scripted_slots[name] = slot
        # The standard config is static, so replaced magazines keep the Reloaded art there.
        if name not in base and sd.tobytes() != original.tobytes():
            sd_slots[name] = slot
            sd_sprites[slot] = sd

    sd_atlas, sd_pos = pack(sd_sprites)
    _, hd_pos = pack(logical)
    hd_atlas = Image.new('RGBA', (2048, 2048))
    for slot, (x, y, _, _) in hd_pos.items():
        hd_atlas.paste(hd_sprites[slot], (x*CELL*2, y*CELL*2))

    configs, textures = ROOT / 'configs', ROOT / 'textures/ui'
    sd_atlas.save(textures / f'{ATLAS}.dds')
    hd_atlas.save(textures / f'{HD_ATLAS}.dds', pixel_format='DXT5')

    sd_records = []
    for name, slot in sorted(sd_slots.items()):
        x, y, w, h = sd_pos[slot]
        # Always write the size: another mod may have changed the section's footprint.
        sd_records.append(('!', name, dict(icons_texture=f'ui\\{ATLAS}', inv_grid_x=x, inv_grid_y=y,
                                           inv_grid_width=w, inv_grid_height=h)))
    write_config(configs / CONFIG,
                 ['; Compact Magazine Icons for GAMMA.Mags.Reloaded-1.05',
                  '; Standard icon artwork and inventory footprint.',
                  '; Records for Scripted Mags magazines are skipped by the engine without that mod.'], sd_records)

    def write_hd(file, mapping):
        records = []
        for name, slot in sorted(mapping.items()):
            x, y, w, h = hd_pos[slot]
            records.append(('@', name, dict(icons_texture=f'ui\\{HD_ATLAS}', inv_grid_x=x*2, inv_grid_y=y*2,
                                            inv_grid_width=w*2, inv_grid_height=h*2, inv_grid_scale=2)))
        write_config(configs / file,
                     ['; Loaded read-only by the HD Framework integration only.',
                      '#include "icon_override\\icon_override.ltx"',
                      '#include "icon_override\\mod_icon_override_*.ltx"'], records)

    write_hd(HD_CONFIG, slots)
    write_hd(HD_CONFIG_SM, scripted_slots)

    saved_hd = Image.open(textures / f'{HD_ATLAS}.dds').convert('RGBA')
    saved_sd = Image.open(textures / f'{ATLAS}.dds').convert('RGBA')
    sd_overrides = {name: fields for _, name, _, fields in sections(configs / CONFIG)}
    assert sd_overrides.keys() == sd_slots.keys()
    for name, slot in sd_slots.items():
        assert extract(saved_sd, sd_overrides[name]).tobytes() == sprites[name, slot].tobytes(), name
    for data in (base, scripted):
        for name, row in data.items():
            dimensions = tuple(min(2, dim) for dim in reference(row)[-2:])
            assert reference(row | sd_overrides.get(name, {}))[-2:] == dimensions, name

    threshold = lambda value: 255 if value >= 32 else 0
    for file, data, mapping in ((HD_CONFIG, base, slots), (HD_CONFIG_SM, scripted, scripted_slots)):
        hd_overrides = {name: fields for _, name, _, fields in sections(configs / file)}
        assert hd_overrides.keys() == data.keys()
        for name, row in data.items():
            dimensions = tuple(min(2, dim) for dim in reference(row)[-2:])
            hd_row = hd_overrides[name]
            assert tuple(dim//int(hd_row['inv_grid_scale']) for dim in reference(hd_row)[-2:]) == dimensions, name
            cropped, expected = extract(saved_hd, hd_row), hd_sprites[mapping[name]]
            assert cropped.getbbox() and cropped.size == expected.size, name
            expected_box = expected.getchannel('A').point(threshold).getbbox()
            actual_box = cropped.getchannel('A').point(threshold).getbbox()
            assert all(abs(a-b) <= 3 for a, b in zip(expected_box, actual_box)), name
    print(f'{len(base)} Reloaded and {len(scripted)} Scripted Mags HD entries, {len(replaced)} replaced: '
          f'{sorted(replaced)}. {len(sd_records)} standard records. '
          f'Extra reduction for {counts[5]} five-round and {counts[10]} ten-round entries.')


if __name__ == '__main__':
    main()
