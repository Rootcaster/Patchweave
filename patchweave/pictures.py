"""Where the materials and textures of a garment are found: in the mod, otherwise in the game."""
import re
from .textures import compose, decode, normal_map       # with the known shaders, the blue channel of the normal map is the opacity


def _files(pack, place, i):
    """{game path: file of the pack}: the chosen variant first, then what Penumbra enables by default, then everything else."""
    from .pack import carriers, norm
    first = [pack.options[place][i]['option']]; rest = []
    for g in sorted(pack.groups, key=lambda g: -int(g.get('Priority') or 0)):
        d = int(g.get('DefaultSettings') or 0)
        for k, o in enumerate(carriers(g)): (first if (k == d if g.get('Type') == 'Single' else d >> k & 1) else rest).append(o)
    r = {}
    for o in first + [pack.problem] + rest:       # an enabled option wins over what is always there
        for k, v in (o.get('Files') or {}).items():
            if norm(v) in pack.part_names: r.setdefault(norm(k), pack.part_names[norm(v)])
    return r


def _from_game(path):
    from . import config, sqpack
    try:
        if not sqpack.ROOT: sqpack.ROOT = str(config.read_data().get('game_dir') or config.guess_folders()[1]).rstrip('/\\') + '/game/sqpack/ffxiv/'
        folder, _, name = path.rpartition('/'); return sqpack.read(path) or sqpack.read(f'{folder}/--{name}')       # the game stores many textures under a name that starts with --
    except (OSError, KeyError, ValueError): return None


def _materials(pack, choice, part):
    """(function that reads a file, places where the material of a part may be, best first)"""
    eq = pack.options[part.place][choice[part.place]]['eq']; files = _files(pack, part.place, choice[part.place]); name = part.mat.lower().split('/')[-1]; get = lambda p: pack.read(files[p]) if p in files else _from_game(p)
    pattern = re.compile(rf'/material/v(\d+)/{re.escape(name)}$'); candidates = sorted((k for k in files if pattern.search(k)), key=lambda k: (f'/{eq}/' not in k, int(pattern.search(k)[1]))); owner = re.match(r'mt_c\d{4}([ea])(\d{4})_', name)
    if owner: candidates.append(f"chara/{'accessory' if owner[1] == 'a' else 'equipment'}/{owner[1]}{owner[2]}/material/v0001/{name}")
    return get, candidates


def dress(pack, choice, part):
    """Texture of a garment, or None when its material or its pictures cannot be found or read."""
    get, candidates = _materials(pack, choice, part)
    for k in candidates:       # some versions of a material point to pictures that do not exist
        try: t = compose(get(k), get)
        except Exception: t = None
        if t: return t


def normal(pack, choice, part):
    """Normal map of a garment as an RGBA array, or None."""
    get, candidates = _materials(pack, choice, part)
    for k in candidates:
        m = get(k); p = m and normal_map(m); d = p and get(p)
        if d: return decode(d, 4096)
