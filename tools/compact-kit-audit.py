from collections import defaultdict
from pathlib import Path
import re

MODS = Path('F:/GAMMA/mods')
PROFILES = Path('F:/GAMMA/profiles')
HEADER = re.compile(r'^[!@]?\[([^\]]+)\]\s*(?::\s*([^;]*))?')


def sections(path):
    sections = []
    values = {}
    for line in path.read_text(encoding='cp1251', errors='replace').splitlines():
        line = line.split(';', 1)[0].strip().lstrip('\ufeff')
        match = HEADER.match(line)
        if match:
            name, parents = match.groups()
            values = {}
            sections.append((name.lower(), (parents or '').strip().lower(), values))
        elif '=' in line:
            key, value = line.split('=', 1)
            values[key.strip().lower()] = value.strip().strip('"')
    return sections


def load_profile(profile, exclude_dltx=None):
    order = (PROFILES / profile / 'modlist.txt').read_text(encoding='utf-8-sig').splitlines()
    folders = [MODS / line[1:] / 'gamedata' for line in order if line.startswith('+')]
    path = 'configs/items/weapons/weapon_addons.ltx'
    base = next(folder / path for folder in folders if (folder / path).is_file())
    by_name = {}
    for folder in folders:
        for patch in (folder / 'configs').glob('mod_system_*.ltx'):
            if patch.name.lower() != exclude_dltx:
                by_name.setdefault(patch.name.lower(), patch)
    paths = [base, *[by_name[key] for key in sorted(by_name)]]
    config = defaultdict(dict)
    parents = {}
    kit = set()
    for path in paths:
        for name, parent, values in sections(path):
            if parent:
                parents[name] = parent
            if (values.get('weapon_kit') == 'true' or 'wpn_tac_kit_cases' in values.get('visual', '')
                    or 'mod_system_weapon_addons_upg_kits.ltx' == path.name):
                kit.add(name)
            config[name].update(values)
    print('PROFILE', profile, '|', base.relative_to(MODS))
    result = {}
    for name in sorted(kit | {name for name, parent in parents.items() if parent == 'addon'}):
        row = config[name]
        geometry = [row.get(f'inv_grid_{key}') for key in ('width', 'height', 'x', 'y', 'scale')]
        texture = row.get('icons_texture') or r'ui\ui_icon_equipment'
        texture_path = 'textures/' + texture.replace('\\', '/') + '.dds'
        source = next((folder / texture_path for folder in folders if (folder / texture_path).is_file()), None)
        if name not in kit and geometry[:2] != ['3', '2']:
            continue
        print(name, geometry, texture, source.relative_to(MODS).parts[0] if source else '?', '' if name in kit else 'CHECK ADDON')
        if geometry[:2] == ['3', '2']:
            result[name] = (geometry, source)
    return result


if __name__ == '__main__':
    load_profile('v33 - going even crazier')
    load_profile('G.A.M.M.A')
