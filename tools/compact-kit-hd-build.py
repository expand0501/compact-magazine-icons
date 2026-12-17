from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import runpy

from PIL import Image, ImageDraw, ImageFilter

audit = runpy.run_path('reports/compact-kit-audit.py')
gamedata = Path('mods/compact-magazine-icons/src/gamedata')
standard_config, = (gamedata / 'configs').glob('mod_system_*_expand_compact_weapon_kits.ltx')
standard_sections = audit['sections'](standard_config)
with redirect_stdout(StringIO()):
    active_art = audit['load_profile']('v33 - going even crazier', standard_config.name)
    base_art = audit['load_profile']('G.A.M.M.A', standard_config.name)
assert active_art == base_art
assert set(active_art) == {section for section, _, _ in standard_sections}

atlas = Image.new('RGBA', (1024, 1024))
texture = 'ui_expand_compact_weapon_kits_hd'
standard_path = gamedata / 'textures/ui/ui_expand_compact_weapon_kits.dds'
with Image.open(standard_path) as original:
    standard_atlas = original.convert('RGBA')
configs = ['; Compact Weapon Upgrade Kits HD Icon Override.', '; Fixed 4x4 atlas units / scale 2 = 2x2 inventory cells.', '']
source_sheets = {}
preview = Image.new('RGBA', (530, 510), '#191a1d')
draw = ImageDraw.Draw(preview)
draw.text((130, 13), '1.0.0 - standard atlas', fill='white', anchor='mt')
draw.text((397, 13), '1.0.1 - HD atlas', fill='white', anchor='mt')

for index, (section, _, standard) in enumerate(standard_sections):
    (width, height, src_x, src_y, scale), path = active_art[section]
    assert (width, height, scale) == ('3', '2', None)
    if path not in source_sheets:
        with Image.open(path) as sheet:
            source_sheets[path] = sheet.convert('RGBA')
    sheet = source_sheets[path]
    left, top = int(src_x) * 50, int(src_y) * 50
    assert left + 150 <= sheet.width and top + 100 <= sheet.height
    tile = sheet.crop((left, top, left + 150, top + 100))
    assert tile.getchannel('A').getbbox()
    resized = tile.resize((198, 132), Image.Resampling.LANCZOS)
    # Sharpen premultiplied color to avoid pulling black pixels across transparent edges.
    premult = resized.convert('RGBa')
    rgb = Image.merge('RGB', premult.split()[:3]).filter(
        ImageFilter.UnsharpMask(radius=1.25, percent=75, threshold=3)
    )
    sharpened = Image.merge('RGBa', (*rgb.split(), premult.getchannel('a'))).convert('RGBA')
    cell = Image.new('RGBA', (200, 200))
    cell.paste(sharpened, (1, 34))
    column, row = index % 4, index // 4
    atlas.paste(cell, (column * 200, row * 200))
    configs.extend([
        f'@[{section}]', f'icons_texture = ui\\{texture}',
        'inv_grid_width = 4', 'inv_grid_height = 4',
        f'inv_grid_x = {column * 4}', f'inv_grid_y = {row * 4}', 'inv_grid_scale = 2', '',
    ])
    if section in ('gurza_up', 'pl15_scolaz', 'sr1upgr1', 'sr2_upkit'):
        sx, sy = int(standard['inv_grid_x']) * 50, int(standard['inv_grid_y']) * 50
        earlier = standard_atlas.crop((sx, sy, sx + 100, sy + 100))
        sample = ('gurza_up', 'pl15_scolaz', 'sr1upgr1', 'sr2_upkit').index(section)
        for side, icon in enumerate((earlier, cell)):
            x, y = 8 + side * 267 + (sample % 2) * 128, 36 + (sample // 2) * 142
            draw.rectangle((x, y, x + 120, y + 120), fill='#22252a', outline='#51555a')
            draw.line((x + 60, y + 1, x + 60, y + 119), fill='#3b3e43')
            draw.line((x + 1, y + 60, x + 119, y + 60), fill='#3b3e43')
            preview.alpha_composite(icon.resize((120, 120), Image.Resampling.BILINEAR), (x, y))
        if section == 'gurza_up':
            for side, icon in enumerate((earlier, cell)):
                # Show an enlarged crop for viewing differences in the artwork.
                name = 'SR-1MP [RDS] detail'
                detail = icon.resize((240, 240), Image.Resampling.BILINEAR).crop((0, 37, 240, 206))
                x = 13 + side * 267
                draw.text((x + 120, 332), name, fill='white', anchor='mt')
                preview.alpha_composite(detail, (x, 342))

path = gamedata / f'textures/ui/{texture}.dds'
atlas.save(path)
with Image.open(path) as decoded:
    assert decoded.convert('RGBA').tobytes() == atlas.tobytes()
override = gamedata / 'configs/icon_override'
override.mkdir(exist_ok=True)
(override / 'ico_zzzz_expand_compact_weapon_kits_hd.ltx').write_text(
    '\r\n'.join(configs) + '\r\n', encoding='ascii', newline=''
)
preview.convert('RGB').save('reports/compact-weapon-upgrade-kits-hd-comparison.png')
print(f'Wrote {len(standard_sections)} HD 200x200 cells from original sources and verified the RGBA DDS.')
