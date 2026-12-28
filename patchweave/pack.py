"""Read a mod (.pmp v3 or v4, a .zip containing one, or a mod already installed in Penumbra) and write it again with its pictures. Everything else in the mod is kept as it is."""
import copy, hashlib, io, json, os, re, shutil, struct, tempfile, uuid
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import numpy as np
from . import bodies, config, mdl, sqpack
from .bodies import JEWELS, PLACES
from .language import txt
NAMES = dict(met='Hat', top='Top', dwn='Legs', glv='Gloves', sho='Shoes', ear='Earrings', nek='Necklace', wrs='Bracelets', ril='Left ring', rir='Right ring'); SLOTS = dict(met='Head', top='Body', glv='Hands', dwn='Legs', sho='Feet', ear='Ears', nek='Neck', wrs='Wrists', ril='LFinger', rir='RFinger')
KEY = re.compile(r'^chara/(equipment|accessory)/([ea]\d{4})/model/c(\d{4})\2_(met|top|glv|dwn|sho|ear|nek|wrs|ril|rir)\.mdl$'); norm = lambda n: n.replace('\\', '/').lower()
FOLDER = 'patchweave/'       # what the program adds to a pack


def carriers(g):
    """Objects of the group that carry files: options, or containers of a combining group."""
    return g.get('Containers') if g.get('Type') == 'Combining' and g.get('Containers') else g.get('Options') or []


def _packs(z): return [n for n in z.namelist() if norm(n).endswith('.pmp') and not norm(n).split('/')[-1].startswith('._')]       # macOS adds “._” files that are not packs
def packs_inside(f):
    """Packs in a .zip, without unpacking anything. [None]: the .zip is itself a pack."""
    with ZipFile(f) as z: return [None] if 'meta.json' in {norm(n) for n in z.namelist()} else _packs(z)


class Folder:
    """A mod installed in Penumbra, read like an archive."""
    def __init__(self, f): self.f = Path(f); self.names = [str(p.relative_to(self.f)).replace(os.sep, '/') for p in self.f.rglob('*') if p.is_file()]
    def namelist(self): return self.names
    def open(self, n): return open(self.f / n, 'rb')
    def read(self, n): return (self.f / n).read_bytes()


class Pack:
    def __init__(self, pack_path, member=None):
        """member: exact name of the pack to read inside a .zip that contains several."""
        f = self.pack_path = Path(pack_path); self.inside = []; self.internal = None; self.notice = []; z = Folder(f) if f.is_dir() else ZipFile(f)
        if 'meta.json' not in {norm(n) for n in z.namelist()}:
            pm = _packs(z)
            if not pm and any(n.lower().endswith(('.ttmp2', '.ttmp', '.mpl')) for n in z.namelist()): raise ValueError(txt('This mod is in the old TexTools format (.ttmp2). Import it into Penumbra, export it from there as a .pmp, then open that file.'))
            if not pm: raise ValueError(txt('This file is not a Penumbra pack (.pmp).'))
            if member is not None and member not in pm: raise ValueError(txt('This file no longer contains “{name}”.', name=member))
            self.inside = pm; self.internal = member or pm[0]
            with z: z = ZipFile(io.BytesIO(z.read(self.internal)))
        self.z = z; self.part_names = {norm(n): n for n in z.namelist()}; js = lambda n: json.loads(z.read(self.part_names[n]).decode('utf-8-sig')); self.meta = js('meta.json'); self.version = 4 if self.meta.get('FileVersion') == 4 else 3
        if self.version == 4: self.problem = self.meta.get('DefaultData') or {}; self.groups = self.meta.get('Groups') or []
        else: self.group_files = [n for n in sorted(self.part_names) if re.fullmatch(r'group_[^/]+\.json', n)]; self.problem = js('default_mod.json') if 'default_mod.json' in self.part_names else {}; self.groups = [js(n) for n in self.group_files]
        self.title = self.meta.get('Name') or f.stem; self.variants = {}; self.options = {}; self._find()
        if not self.variants: raise ValueError(txt('This mod contains no garment: there is nothing to put a picture on.'))
        self.bodies()       # now, in the background
        if self.pictured(): self.notice.append(txt('This pack already carries pictures. They stay, but only the original mod lets you change them.'))

    def _find(self):
        """variants: {(race, place): [variant]}. One file used by several options counts once, unless they give it other colours."""
        seen = {}; items = {}
        for g in [dict(Name='', Options=[self.problem])] + self.groups:
            for i, o in enumerate(carriers(g)):
                colours = frozenset((norm(k), norm(v)) for k, v in (o.get('Files') or {}).items() if norm(k).endswith(('.mtrl', '.tex')))
                for k, v in (o.get('Files') or {}).items():
                    m = KEY.match(norm(k)); n = self.part_names.get(norm(v))
                    if not m or not n or m[3] not in bodies.RACES: continue
                    worn_as = items.setdefault((m[3], m[4], n), set()); worn_as.add(m[2]); same = m[3], m[4], n, colours       # one file may dress several items
                    if same in seen: continue
                    title = o.get('Name') or (g.get('Name') and f"{g['Name']} {i + 1}") or txt('Single model'); d = dict(title=title.strip(), group=g, option=o, entry_path=norm(k), file_path=n, eq=m[2], eqs=worn_as, race=m[3], families=bodies.families_in(title, m[3]) or bodies.families_in(g.get('Name') or '', m[3])); seen[same] = d; self.variants.setdefault((m[3], m[4]), []).append(d)
        for (race, place), l in list(self.variants.items()):       # the same files as the common race of the same build: nothing more to choose
            common = dict(woman='0201', man='0101', lala='1201')[bodies.kind(race)]
            if race != common and any(q[0] == common for q in self.variants) and {o['file_path'] for o in l} <= {o['file_path'] for o in self.variants.get((common, place), [])}: del self.variants[race, place]
        for l in self.variants.values():       # “Small” in two groups: the name of the group tells them apart
            names = [o['title'] for o in l]
            for o in l:
                if names.count(o['title']) > 1 and o['group'].get('Name'): o['title'] = f"{o['title']} ({o['group']['Name']})"
            names = [o['title'] for o in l]
            for i, o in enumerate(l):
                if names[:i].count(o['title']): o['title'] += f' {names[:i].count(o["title"]) + 1}'
    def bodies(self):
        if not hasattr(self, '_bodies'): self._bodies = self._find_bodies()
        return self._bodies
    def _find_bodies(self):
        """[(race, body or None)]: the bodies for which this mod has garments, the most complete first."""
        r = {}; order = list(bodies.RACES)
        for race in {q[0] for q in self.variants}:
            l = [o for (q, _), v in self.variants.items() if q == race for o in v]; found = {f for o in l for f in o['families']}
            if not found: k = bodies.families_in(self.title, race) or bodies.families_in(self.pack_path.name, race); found = k if len(k) == 1 else {None}
            for f in found: r[race, f] = sum(len(v) for v in self.of((race, f)).values()), len(self.of((race, f)))
        files = lambda b: {o['file_path'] for l in self.of(b).values() for o in l}; named = [(b[0], files(b)) for b in r if b[1]]
        for b in [b for b in r if not b[1]]:       # the model of a named body, also given to other races that it does not fit: not a body of this mod
            own = files(b); others = set().union(*[f for race, f in named if bodies.kind(race) != bodies.kind(b[0])])
            if own <= others: del r[b]
        touched = [b for b in r if not all(self._untouched(o) for l in self.of(b).values() for o in l)]       # many packs also carry the garments of the game for the other races, as they are
        if touched: r = {b: r[b] for b in touched}
        return sorted(r, key=lambda b: (order.index(b[0]), -r[b][1], -r[b][0], b[1] or ''))
    def _untouched(self, o):
        """Is this the model of the game, unchanged? Compared by the position of its points."""
        if 'untouched' not in o:
            o['untouched'] = False
            try: a, b = (np.concatenate([m.P for m in mdl.read(x)[0] if m.vc]) for x in (self.raw_model(o), _from_game(o['entry_path'])))
            except Exception: return False       # not in the game, or unreadable: kept
            if len(a) < 1.3 * len(b): k = a[np.linspace(0, len(a) - 1, min(len(a), 200)).astype(int)]; o['untouched'] = bool(np.mean([(np.abs(b - p).max(1) < .001).any() for p in k]) > .9)
        return o['untouched']
    def of(self, body):
        """{place: its variants for this body}. A garment that names no body is worn by all of them."""
        race, family = body; r = {}
        for pl in PLACES + JEWELS:
            l = [o for o in self.variants.get((race, pl), []) if family is None or not o['families'] or family in o['families']]
            if l: r[pl] = l
        return r
    def choose(self, body, places): self.body = body; self.options = {p: l for p, l in self.of(body).items() if p in places}
    def default(self, place):
        """The variant that Penumbra shows when the mod has just been installed, otherwise the first."""
        for i, o in enumerate(self.options[place]):
            g = o['group']
            if g.get('Type') == 'Single' and g['Options'][min(int(g.get('DefaultSettings') or 0), len(g['Options']) - 1)] is o['option']: return i
        return 0
    def pictured(self): return any(n.startswith(FOLDER) for n in self.part_names)
    def read(self, n): return self.z.read(n)
    def raw_model(self, o): return self.read(o['file_path'])
    def provided(self, wanted):
        """Files of this mod, in any option, that replace the game paths accepted by wanted."""
        r = {norm(v) for o in [self.problem] + [o for g in self.groups for o in carriers(g)] for k, v in (o.get('Files') or {}).items() if wanted(norm(k))}; return [self.part_names[n] for n in r if n in self.part_names]

    # ----- materials
    def _folders(self, eq, place):
        """Numbers of the material folders in which the game may look for the materials of this garment: one per version of the item."""
        every = [self.problem] + [o for g in self.groups for o in carriers(g)]; r = {int(m[1]) for o in every for k in (o.get('Files') or {}) if (m := re.search(rf'/{eq}/material/v(\d+)/', norm(k)))}; same = lambda d: int(d.get('PrimaryId') or 0) == int(eq[1:]) and d.get('EquipSlot') == SLOTS[place]
        for o in every:
            for m in o.get('Manipulations') or []:
                d = m.get('Manipulation') or {}
                if m.get('Type') == 'Imc' and same(d) and isinstance(d.get('Entry'), dict): r.add(int(d['Entry'].get('MaterialId') or 0))
        for g in self.groups:
            if g.get('Type') == 'Imc' and same(g.get('Identifier') or {}): r.add(int((g.get('DefaultEntry') or {}).get('MaterialId') or 0))
        return sorted((r | _game_folders(eq, place)) - {0}) or [1]

    # ----- writing
    def write_data(self, dest, models, files, switches, version, details=''):
        """models: {file of the mod: new content}. files: {path in the game: content}, always there. switches: [(name, {path in the game: content})], one box each in Penumbra, checked. Never replaces an existing file."""
        dest = Path(dest)
        if dest.exists(): raise FileExistsError(txt('This file already exists. Choose another name: Patchweave never overwrites a pack.'))
        meta = copy.deepcopy({k: v for k, v in self.meta.items() if k not in ('DefaultData', 'Groups', 'Identifier', 'LastWrite', 'Image')}); base, groups = copy.deepcopy(self.problem), copy.deepcopy(self.groups); new = {}; moved = {}
        def put(b, name): n = f'{FOLDER}{hashlib.md5(b).hexdigest()[:10]}_{name}'; new[n] = b; return n.replace('/', '\\')
        for n, b in models.items(): moved[norm(n)] = put(b, n.split('/')[-1])
        kept = set()
        for o in [base] + [o for g in groups for o in carriers(g)]:
            for k, v in list((o.get('Files') or {}).items()):
                if norm(v) in moved: o['Files'][k] = moved[norm(v)]
                elif norm(v) in self.part_names and '..' not in norm(v).split('/'): kept.add(self.part_names[norm(v)])
        base['Files'] = {**(base.get('Files') or {}), **{k: put(b, k.split('/')[-1]) for k, b in files.items()}}
        if switches:
            four = self.version == 4; opt = lambda name, f: {**(dict(Id=str(uuid.uuid4())) if four else {}), 'Name': name, 'Description': '', 'Priority': 0, 'Files': {k: put(b, k.split('/')[-1]) for k, b in f.items()}, 'FileSwaps': {}, 'Manipulations': []}
            taken = {g.get('Name') for g in groups}; name = txt('Pictures'); i = 2
            while name in taken: name = f"{txt('Pictures')} {i}"; i += 1
            groups.append({**(dict(Id=str(uuid.uuid4())) if four else dict(Version=0)), 'Name': name, 'Description': txt('Pictures added with Patchweave: uncheck one to hide it.'), 'Type': 'Multi', 'Priority': 100, 'DefaultSettings': (1 << len(switches)) - 1, 'Options': [opt(*s) for s in switches]})
        meta.update(Name=f'{self.title} (Patchweave)', Description='\n'.join(x for x in (self.meta.get('Description') or '', txt('Pictures added with Patchweave {version}. For private use.', version=version), details) if x))
        dest.parent.mkdir(parents=True, exist_ok=True); fd, tmp = tempfile.mkstemp(dir=dest.parent, suffix='.partial'); os.close(fd)
        try:
            with ZipFile(tmp, 'w', ZIP_DEFLATED, compresslevel=2) as z:
                for n, b in new.items(): z.writestr(n, b)
                for n in sorted(kept):
                    with self.z.open(n) as a, z.open(n, 'w') as b: shutil.copyfileobj(a, b, 1 << 20)
                js = lambda n, x: z.writestr(n, json.dumps(x, ensure_ascii=False, indent=2))
                if self.version == 4: js('meta.json', {**meta, 'Identifier': str(uuid.uuid4()), 'DefaultData': base, 'Groups': groups})
                else:
                    js('meta.json', meta); js('default_mod.json', base); names = [*self.group_files]
                    for i, g in enumerate(groups): js(names[i] if i < len(names) else f'group_{i + 1:03}_pictures.json', g)
            if os.name != 'nt': os.chmod(tmp, 0o644)
            try: os.link(tmp, dest)       # fails if the file appeared in the meantime: nothing is ever overwritten
            except FileExistsError: raise
            except OSError:               # drive without links (USB stick, network share)
                with open(dest, 'xb') as b, open(tmp, 'rb') as a: shutil.copyfileobj(a, b)
        finally: os.unlink(tmp)
        return dest


def _from_game(path):
    if not sqpack.ROOT: sqpack.ROOT = str(config.read_data().get('game_dir') or config.guess_folders()[1]).rstrip('/\\') + '/game/sqpack/ffxiv/'
    return sqpack.read(path)


def _game_folders(eq, place):
    """The same numbers, for the versions of the item that the game knows."""
    try:
        b = _from_game(f"chara/{'accessory' if eq[0] == 'a' else 'equipment'}/{eq}/{eq}.imc"); count = struct.unpack_from('<H', b)[0]; i = (('ear', 'nek', 'wrs', 'rir', 'ril') if eq[0] == 'a' else ('met', 'top', 'glv', 'dwn', 'sho')).index(place); return {b[4 + 30 * k + 6 * i] for k in range(count + 1) if 4 + 30 * k + 6 * i < len(b)}
    except (OSError, KeyError, ValueError, TypeError, struct.error): return set()
