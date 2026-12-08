import re
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

GAMMA = Path('F:/GAMMA')
RELOADED = 'GAMMA.Mags.Reloaded-1.05'
SCRIPTED_MAGS = '[Mags] 5- Scripted Mags Verdatim'
MAGAZINES = 'gamedata/configs/items/weapons/magazines2'
ICONS = ('icons_texture', 'inv_grid_x', 'inv_grid_y', 'inv_grid_width', 'inv_grid_height')
CELL = 50


def files(mods, folder, pattern):
    winners = {}
    for mod in reversed(mods):
        for path in (GAMMA / 'mods' / mod / folder).glob(pattern):
            winners[path.name.lower()] = path
    return [winners[name] for name in sorted(winners)]


def sections(path):
    records = []
    values = None
    for line in path.read_bytes().decode('cp1251', errors='replace').splitlines():
        line = line.split(';', 1)[0].strip()
        header = re.fullmatch(r'(!{0,2}|@)\[([^\]]+)\]+\s*(?::\s*(.*))?', line)
        if header:
            marker, name, parents = header.groups()
            values = {}
            records.append((marker, name.lower(), (parents or '').lower().split(','), values))
        elif values is not None and '=' in line:
            key, value = line.split('=', 1)
            values[key.strip()] = value.strip()
    return records


def profile(name):
    lines = (GAMMA / 'profiles' / name / 'modlist.txt').read_text(encoding='utf-8-sig').splitlines()
    return [line[1:] for line in lines if line.startswith('+')]


def catalog(mods):
    definitions = {}
    for path in files(mods, MAGAZINES, '*.ltx'):
        for _, name, parents, values in sections(path):
            assert name not in definitions, (name, path)
            definitions[name] = (parents, values)

    for path in files(mods, 'gamedata/configs', 'mod_system_*.ltx'):
        for marker, name, parents, values in sections(path):
            if name not in definitions:
                continue
            if marker == '!!':
                del definitions[name]
                continue
            assert marker == '!', (name, path)
            dependencies, data = definitions[name]
            for parent in map(str.strip, parents):
                if parent.startswith('!'):
                    if parent[1:] in dependencies:
                        dependencies.remove(parent[1:])
                elif parent and parent not in dependencies:
                    dependencies.append(parent)
            data.update(values)

    @cache
    def resolved(name):
        dependencies, values = definitions[name]
        result = {}
        for parent in map(str.strip, dependencies):
            if parent in definitions:
                result.update(resolved(parent))
        result.update(values)
        return result

    return {name: resolved(name) for name in definitions if resolved(name).get('is_mag') == 'true'}


def reference(row):
    texture, *grid = (row[key] for key in ICONS)
    return (texture.lower().replace('\\', '/'), *map(int, grid))


def load_icons(mods, data):
    paths = {path.name.lower(): path for path in files(mods, 'gamedata/textures/ui', '*.dds')}

    @cache
    def atlas(texture):
        path = paths[Path(texture).name + '.dds']
        with Image.open(path) as image:
            return image.convert('RGBA')

    icons = {}
    for key in set(map(reference, data.values())):
        texture, x, y, w, h = key
        image = atlas(texture)
        if (x + w) * CELL > image.width or (y + h) * CELL > image.height:
            print('OUT OF BOUNDS', key, image.size, [name for name, row in data.items() if reference(row) == key])
        crop = image.crop((x*CELL, y*CELL, (x+w)*CELL, (y+h)*CELL))
        if not crop.getbbox():
            print('EMPTY', key, [name for name, row in data.items() if reference(row) == key])
        icons[key] = crop
    return icons


if __name__ == '__main__':
    active = profile('v38 - ATMOS')
    base = profile('G.A.M.M.A')
    base.insert(0, RELOADED)
    one = catalog(active)
    two = catalog(base)
    print('Counts', len(one), len(two), 'differences')
    for name in sorted(one.keys() | two.keys()):
        if name not in one or name not in two or reference(one[name]) != reference(two[name]):
            print(name, reference(one[name]) if name in one else None, reference(two[name]) if name in two else None)
    icons = load_icons(active, one)
    print('Footprints and textures', Counter(k[-2:] for k in icons), Counter(k[0] for k in icons))
    print('Oversize')
    for name, row in one.items():
        k = reference(row)
        if max(k[-2:]) > 2:
            print(name, row.get('base_type'), row.get('max_mag_size'), k, icons[k].getbbox(), row.get('1icon_layer'))
    print('Assets', Counter(tuple(path.parts[-5:-4]) for path in files(active, MAGAZINES, '*.ltx')))
    family = defaultdict(list)
    for name, row in one.items():
        key = reference(row)
        if icons[key].getbbox():
            family[row.get('base_type', name)].append((int(row.get('max_mag_size', 0)), name, key))
    width, height = 215, 145
    font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 12)
    entries = [entry for _, group in sorted(family.items()) for entry in sorted(group)]
    for page in range(0, len(entries), 64):
        sheet = Image.new('RGBA', (8*width, 8*height), '#242625')
        draw = ImageDraw.Draw(sheet)
        for i, (cap, name, key) in enumerate(entries[page:page+64]):
            x, y = (i % 8)*width, (i // 8)*height
            icon = icons[key]
            box = icon.getchannel('A').point(lambda v: 255 if v >= 32 else 0).getbbox()
            bw, bh = box[2]-box[0], box[3]-box[1]
            art = icon.crop(box)
            if art.height > 105:
                art.thumbnail((100, 105))
            sheet.alpha_composite(art, (x+8, y+28))
            draw.rectangle((x,y,x+width-1,y+height-1), outline='#4c4e4d')
            draw.text((x+5,y+3), name[4:], font=font, fill='white')
            draw.text((x+5,y+15), f'{cap} rounds | {bw}x{bh} px', font=font, fill='#a7b8b1')
        sheet.convert('RGB').save(Path(__file__).with_name(f'mags-source-{page//64+1}.png'))
