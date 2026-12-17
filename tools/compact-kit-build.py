from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import runpy

from PIL import Image, ImageDraw

load_profile = runpy.run_path('reports/compact-kit-audit.py')['load_profile']
project = Path('mods/compact-weapon-upgrade-kits')
names = {
    'gurza_up': 'SR-1MP [RDS]', 'pl15_scolaz': 'PL-15', 'sr1upgr1': 'SR-1MP',
    'sr2_upkit': 'SR-2M', 'sup': 'S.U.P.', 'vitup': 'Vityaz', 'ots2_upgr_kit': 'Kiparis',
    'pb_upgr_kit': 'PB', 'pm_upgr_kit': 'PM', 'm9_upgr_kit': 'M9A3', 'tt_upgr_kit': 'TT-33',
}

with redirect_stdout(StringIO()):
    source = load_profile('v33 - going even crazier')
    base = load_profile('G.A.M.M.A')
assert source == base and set(source) == set(names)

atlas_name = 'ui_expand_compact_weapon_kits'
atlas = Image.new('RGBA', (512, 512))
preview = Image.new('RGBA', (468, 3 * 145 + 12), '#18191b')
draw = ImageDraw.Draw(preview)
config = ['; Compact Weapon Upgrade Kits 0.1.0', '; Fixed 2x2 grid for the listed weapon kits.', '']

for index, (section, label) in enumerate(names.items()):
    (width, height, x, y, scale), path = source[section]
    assert (width, height, scale) == ('3', '2', None)
    left, top = int(x) * 50, int(y) * 50
    with Image.open(path) as sheet:
        assert left + 150 <= sheet.width and top + 100 <= sheet.height
        artwork = sheet.convert('RGBA').crop((left, top, left + 150, top + 100))
    assert artwork.getchannel('A').getbbox()
    scaled = artwork.resize((99, 66), Image.Resampling.LANCZOS)
    cell = Image.new('RGBA', (100, 100))
    cell.paste(scaled, (0, 17))
    column, row = index % 4, index // 4
    atlas.paste(cell, (column * 100, row * 100))
    config.extend([
        f'![{section}]', f'icons_texture = ui\\{atlas_name}',
        'inv_grid_width = 2', 'inv_grid_height = 2',
        f'inv_grid_x = {column * 2}', f'inv_grid_y = {row * 2}', '',
    ])
    cx, cy = 12 + column * 116, 12 + row * 145
    draw.rectangle((cx, cy, cx + 100, cy + 100), fill='#202226', outline='#565a60')
    draw.line((cx + 50, cy + 1, cx + 50, cy + 99), fill='#383b40')
    draw.line((cx + 1, cy + 50, cx + 99, cy + 50), fill='#383b40')
    preview.alpha_composite(cell, (cx, cy))
    draw.text((cx + 50, cy + 112), label, fill='#ffffff', anchor='mt')

textures = project / 'src/gamedata/textures/ui'
textures.mkdir(parents=True, exist_ok=True)
texture_path = textures / f'{atlas_name}.dds'
atlas.save(texture_path)
with Image.open(texture_path) as decoded:
    assert decoded.convert('RGBA').tobytes() == atlas.tobytes()
configs = project / 'src/gamedata/configs'
configs.mkdir(exist_ok=True)
(configs / 'mod_system_zzzzzzzzzzzzzzzzzzzz_expand_compact_weapon_kits.ltx').write_text(
    '\r\n'.join(config) + '\r\n', encoding='ascii', newline=''
)
preview.convert('RGB').save('reports/compact-weapon-upgrade-kits-preview.png')
print(f'Wrote {len(names)} cells. Verified RGBA DDS round trip.')
