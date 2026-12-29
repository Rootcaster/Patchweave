"""A garment and its pictures: what is shown, what was done, what is saved, and the pack made from it."""
import hashlib, io, json, os, re, time
from pathlib import Path
from types import SimpleNamespace
from zipfile import BadZipFile, ZipFile
import numpy as np
from . import bodies, config, geo, material, mdl, patch, pictures, textures, tools
from .language import txt
from .pack import FOLDER, NAMES, Pack
KEPT = config.BASE / 'pictures'       # copies of the pictures: the projects still open if the originals are moved
SMALLEST, LARGEST = .01, .80; MOST = 24       # m: side of a picture; pictures in a project
MATERIALS = 10       # the game draws no more materials in one model


# ---------- pictures
def keep_picture(f):
    """Copy a picture of the user among the data of the program. Returns the name of the copy."""
    from PIL import Image, ImageOps, UnidentifiedImageError
    try:
        with Image.open(f) as im: im = ImageOps.exif_transpose(im).convert('RGBA')       # photos of a phone: turned as they were taken
    except (UnidentifiedImageError, SyntaxError, Image.DecompressionBombError) as e: raise ValueError(txt('This picture cannot be read. Use a PNG, JPEG, WebP, BMP or GIF file.')) from e
    if max(im.size) > 2048: im.thumbnail((2048, 2048), Image.LANCZOS)
    if not im.getchannel('A').getbbox(): raise ValueError(txt('This picture is entirely transparent.'))
    im = im.crop(im.getchannel('A').getbbox())       # an empty margin would only make the picture smaller than its settings
    o = io.BytesIO(); im.save(o, 'PNG'); b = o.getvalue(); n = hashlib.md5(b).hexdigest()[:16] + '.png'; KEPT.mkdir(parents=True, exist_ok=True)
    if not (KEPT / n).exists(): config.write_whole(KEPT / n, lambda w: w.write(b))
    return n


_ready = {}
def pixels(name, flip=False, longest=1024):
    """The picture inside its transparent border, ready for the game: see material.picture. Read once."""
    k = name, flip, longest
    if k not in _ready:
        from PIL import Image, ImageOps
        try:
            with Image.open(KEPT / name) as im: im = im.convert('RGBA')
        except OSError as e: raise ValueError(txt('A picture of this project is missing from the data of the program. Replace it to go on.')) from e
        _ready[k] = material.picture(ImageOps.mirror(im) if flip else im, longest)
        while len(_ready) > 60: _ready.pop(next(iter(_ready)))
    return _ready[k]
def shape_of(name):
    """Width divided by height."""
    from PIL import Image
    with Image.open(KEPT / name) as im: return im.width / im.height


def place_of(q):
    """Where a picture lies: see patch.Place. size: its longest side, in metres."""
    w, h = (q['size'], q['size'] / q['ratio']) if q['ratio'] >= 1 else (q['size'] * q['ratio'], q['size']); return patch.Place(q['centre'], q['out'], w, h, q['angle'], max(.05, .8 * q['size']), q.get('only'))
def is_soft(q): return bool(q['soft'] or q['opacity'] < 1)       # see-through fabric: drawn by the game after the rest


# ---------- the garment shown
class Outfit:
    """One variant of each garment. part_list: its fabrics, one per material."""
    def __init__(self, pack, shape):
        self.shape = shape; self.meshes = {}; self.part_list = []; skin = []
        for place, i in shape:
            ms = self.meshes[place] = [m for m in mdl.read(pack.raw_model(pack.options[place][i]))[0] if m.vc and len(m.tris)]; skin += [m for m in ms if patch.is_skin(m.mat)]
            for mat in dict.fromkeys(m.mat for m in ms if not patch.is_skin(m.mat)): self.part_list.append(_part(place, mat, [m for m in ms if m.mat == mat]))
        self.src_view = _joined(skin)
    def component(self, id): return next(p for p in self.part_list if p.id == id)
    def target(self, shape): return self.src_view, None


def _joined(ms):
    """Several meshes as one: points, triangles, bones and weights."""
    names = list(dict.fromkeys(b for m in ms for b in m.bones)); at = np.cumsum([0] + [m.vc for m in ms]); none = np.zeros((0, 3))
    return dict(P=np.concatenate([m.P for m in ms]) if ms else none, T=np.concatenate([m.tris + i for m, i in zip(ms, at)]) if ms else none.astype(int), bone_names=names, W=np.concatenate([m.weights(names) for m in ms]) if ms else np.zeros((0, len(names))))
def _part(place, mat, ms):
    j = _joined(ms); P, T = j['P'], j['T']; w = geo.weld_vertices(P); t = np.sort(w[T], 1); UV = np.concatenate([m.UV if m.el(4) else np.zeros((m.vc, 2)) for m in ms])
    return SimpleNamespace(id=f'{place}:{mat}', place=place, mat=mat, ms=ms, Y=P, T=T, N=geo.normals_of(P, T, w), UV=UV, fabric=SimpleNamespace(w=w), double=len(np.unique(t, axis=0)) < .8 * len(t), bone_weights={n: j['W'][:, i] for i, n in enumerate(j['bone_names'])} or {'j_kosi': np.ones(len(P))}, title=txt(NAMES[place]))


class Layer:
    """A picture on the garment shown: its mesh and what it looks like."""
    def __init__(self, q, pieces): j = _joined([n for n, _, _ in pieces]); self.q, self.pieces, self.P, self.T, self.names, self.W = q, pieces, j['P'], j['T'], j['bone_names'], j['W']; self.open = 0.; self.UV = np.concatenate([n.get(4)[:, :2] for n, _, _ in pieces]) if pieces else np.zeros((0, 2)); self.N = np.concatenate([geo.unit(n.N) for n, _, _ in pieces]) if pieces else np.zeros((0, 3)); self.texture = None


def coat(q, folds):
    """Normal map of a picture on these folds. Its opacity follows the holes of the fabric, unless the user wants them covered."""
    if not q.get('holes', True): folds = np.dstack([folds[..., :2], np.ones(folds.shape[:2], 'f4')])
    return material.normal(folds, pixels(q['file'], q['flip'])[..., 3] * q['opacity'], q['folds'])


def look(q, folds=None):
    """What a picture looks like in the 3D view."""
    a = pixels(q['file'], q['flip'])
    if folds is None: folds = np.zeros((*a.shape[:2], 3), 'f4'); folds[..., 2] = 1
    n = coat(q, folds); c = a.copy(); c[..., 3] = n[..., 2]; e = np.full(a.shape, 128, 'u1'); e[..., :2] = n[..., :2]; e[..., 2] = material.finish_of(q.get('finish'))[3]
    t = textures.Texture(c, e, is_soft(q), True); t.edge = True; return t


# ---------- project
class Project:
    name = ''       # given by the user to a copy of a project
    def __init__(self, pack_path, body, places, member=None, pack=None):
        self.pack = pack or Pack(pack_path, member); self.pack_path = str(pack_path); self.pack.choose(tuple(body), places); self.body = tuple(body); self.edits = []; self.pos = 0; self.exports = []; self.file_path = None; self.T = None
        if not self.pack.options: raise ValueError(txt('Keep at least one garment.'))
        self.choice = {p: self.pack.default(p) for p in self.pack.options}; self.T = self.outfit(self.shape())
    def shape(self): return tuple(self.choice.items())
    def outfit(self, shape):
        if self.T is None or self.T.shape != shape: return Outfit(self.pack, shape)
        return self.T
    @property
    def part_names(self):
        r = {}
        for p in self.T.part_list: l = [q for q in self.T.part_list if q.place == p.place]; r[p.id] = p.title if len(l) == 1 else f'{p.title} · {l.index(p) + 1}'
        return r

    # pictures: from the lowest to the highest
    @property
    def images(self): return self.edits[self.pos - 1]['images'] if self.pos else []
    def picture(self, id): return next((q for q in self.images if q['id'] == id), None)
    def record(self, what, q, images):
        """One more step. Several settings of the same kind in a row are a single step."""
        last = self.pos and self.edits[self.pos - 1]; same = last and what in ('size', 'angle', 'opacity', 'folds', 'move') and (last['what'], last['id']) == (what, q['id']) and time.time() - last.get('time', 0) < 2.5
        self.edits = self.edits[:self.pos - bool(same)] + [dict(what=what, id=q['id'], name=q['name'], images=images, time=round(time.time(), 1))]; self.pos = len(self.edits)
    def undo(self):
        if self.pos: self.pos -= 1; return True
    def redo(self):
        if self.pos < len(self.edits): self.pos += 1; return True

    def level(self, q):
        """1 on the fabric, 2 above another picture, and so on: two pictures at the same height would flicker."""
        n = {}
        for o in self.images:
            o = q if o['id'] == q['id'] else o; n[o['id']] = 1 + max((n[x['id']] for x in self.images[:len(n)] if x['id'] in n and x['place'] == o['place'] and np.linalg.norm(np.subtract(q['centre'] if x['id'] == q['id'] else x['centre'], o['centre'])) < .75 * (x['size'] + o['size'])), default=0)
        return n.get(q['id'], 1)
    def layer(self, q, T=None):
        """The picture on the variant shown, or None where there is no fabric."""
        T = T or self.T; ms = T.meshes.get(q['place'])
        if ms is None: return None
        p = patch.settle(ms, place_of(q)); l = p and patch.cut(ms, p, 'x', patch.LIFT * (.5 + .5 * self.level(q))); return Layer(q, l) if l else None
    def dress(self, layer):
        """Its look, with the folds of the fabric below."""
        q = layer.q; T = self.T; h, w = pixels(q['file'], q['flip']).shape[:2]; r = patch.relief(layer.pieces, (w // 2, h // 2), lambda mat: self.normal(q['place'], mat, T)); layer.open = float((r[..., 2] < .5).mean()); layer.texture = look(q, r.repeat(2, 0).repeat(2, 1))       # half the detail of the pack: four times faster
    def normal(self, place, mat, T=None, i=None):
        """Normal map of a fabric, or None."""
        self.maps = getattr(self, 'maps', {}); i = dict((T or self.T).shape)[place] if i is None else i; k = place, self.pack.options[place][i]['option'].get('Name') if len(self.pack.options[place]) > 1 else '', mat
        if k not in self.maps:
            part = SimpleNamespace(place=place, mat=mat)
            try: self.maps[k] = pictures.normal(self.pack, {place: i}, part)
            except Exception: self.maps[k] = None       # unreadable: a flat picture is better than none
        return self.maps[k]

    # ----- saved
    def save_project(self):
        config.PROJECTS.mkdir(parents=True, exist_ok=True)
        if not self.file_path:
            b = re.sub(r'[^\w +-]+', ' ', self.pack.title).strip()[:60] or 'outfit'; f = config.PROJECTS / f'{b}.json'; n = 2
            while f.exists(): f = config.PROJECTS / f'{b} {n}.json'; n += 1
            self.file_path = f
        o = self.pack.options; d = dict(version=config.VERSION, title=self.pack.title, name=self.name, source=self.pack_path, member=self.pack.internal, body=self.body, places=list(o), shown={p: o[p][i]['title'] for p, i in self.choice.items()}, edits=self.edits[:self.pos], redo=self.edits[self.pos:], exports=self.exports, date=time.strftime('%Y-%m-%d %H:%M'))
        config.write_whole(self.file_path, lambda w: w.write(json.dumps(d, ensure_ascii=False).encode())); return self.file_path
    @classmethod
    def open_project(c, file_path, say=lambda x: None):
        d = json.loads(Path(file_path).read_text(encoding='utf-8'))
        if not Path(d['source']).exists(): raise FileNotFoundError(2, txt('The original pack was moved or deleted'), d['source'])
        s = c(d['source'], tuple(d['body']), d['places'], d.get('member')); s.edits = d['edits'] + d.get('redo', []); s.pos = len(d['edits']); s.exports = d.get('exports', []); s.file_path = Path(file_path); s.name = d.get('name', '')
        for p, t in d.get('shown', {}).items(): s.choice.update({p: i for i, o in enumerate(s.pack.options.get(p, [])) if o['title'] == t})
        s.T = s.outfit(s.shape()); return s
    def body_name(self): return self.body[1] or txt('pictures')

    # ----- pack
    def export_pack(self, dest, say=lambda x: None):
        """Put every picture on every variant of the body, then write the pack. self.missing: [(picture, variants without fabric at that place)]."""
        if not self.images: raise ValueError(txt('Add a picture first.'))
        models = {}; files = {}; shown = {q['id']: {} for q in self.images}; missing = {q['id']: [] for q in self.images}; carried = set(); known = {}; race = 'c0201' if bodies.kind(self.body[0]) == 'woman' else 'c0101'; total = sum(map(len, self.pack.options.values())); n = 0
        for place, l in self.pack.options.items():
            here = [q for q in self.images if q['place'] == place]
            for i, o in enumerate(l):
                n += 1; say(txt('Garment {n} of {total}', n=n, total=total)); setattr(say, 'fraction', n / (total + 1)) if hasattr(say, 'fraction') else None
                if not here or o['file_path'] in models: continue
                ms, info = mdl.read(self.pack.raw_model(o)); more = []; laid = []
                for q in here:
                    p = patch.settle(ms, place_of(q)); pieces = p and patch.cut(ms, p, 'x', patch.LIFT * (.5 + .5 * self.level(q)))
                    laid.append((q, pieces)) if pieces else missing[q['id']].append(o['title'])
                if len({m.mat for m in ms}) + len(laid) > MATERIALS: raise ValueError(txt('“{variant}” would have more than {n} materials: the game could not draw it. Remove some pictures from this garment.', variant=o['title'], n=MATERIALS))
                for q, pieces in laid:
                    carried.add(q['id'])
                    maps = tuple(self.normal(place, m.mat, None, i) for _, m, _ in pieces)
                    relief_key = tuple((m.mat, sub.vc, hashlib.md5(np.round(sub.get(4)[:, :2], 3).tobytes()).hexdigest()[:8], id(nm)) for (sub, m, _), nm in zip(pieces, maps)) if any(nm is not None for nm in maps) else tuple((m.mat, m.vc) for _, m, _ in pieces)
                    k = q['id'], tuple(sorted(o['eqs'])), relief_key
                    if k not in known: known[k] = self._files(q, pieces, place, i, o, race, files)
                    name, visible, hidden = known[k]; files.update(hidden); shown[q['id']].update(visible)
                    for m, _, _ in pieces: m.mat = '/' + name; more.append(m)
                if not more: continue
                models[o['file_path']] = mdl.write(ms + more, info['bonebb'])
        lost = [q['name'] for q in self.images if q['id'] not in carried]
        if lost: raise ValueError(txt('There is no fabric under: {pictures}. Move or remove them, then try again.', pictures=', '.join(lost)))
        names = []; [names.append(q['name'] if q['name'] not in names else f"{q['name']} {k}") for k, q in enumerate(self.images, 1)]
        r = self.pack.write_data(dest, models, files, [(t, shown[q['id']]) for t, q in zip(names, self.images)], config.VERSION, txt('Body: {body}', body=bodies.label_of(self.body, {k for k, _ in self.pack.variants})))
        self.missing = [(q['name'], missing[q['id']]) for q in self.images if missing[q['id']]]; self.exports.append(str(Path(r).absolute())); return r
    def _files(self, q, pieces, place, i, o, race, files):
        """(name of the material, material that shows the picture, material that hides it). The textures go to files; those that are the same are written once."""
        a = pixels(q['file'], q['flip']); folds = patch.relief(pieces, a.shape[1::-1], lambda mat: self.normal(place, mat, None, i)); base = a.copy(); base[..., 3] = 255; N = coat(q, folds); mark = lambda *x: hashlib.md5(b''.join(x)).hexdigest()[:8]; eq = o['eq']; at = lambda e: f"chara/{'accessory' if e[0] == 'a' else 'equipment'}/{e}/"; root = at(eq)
        fin = q.get('finish') or 'fabric'; rough, spec, mask_rgba, _ = material.finish_of(fin); mask_tag = 'flat' if fin == 'fabric' else fin
        def put(kind, name, make): k = f'{root}texture/pw_{name}_{kind}.tex'; k in files or files.update({k: make()}); return k
        t = [put('base', mark(base.tobytes(), str(a.shape).encode()), lambda: material.tex(base, False)), put('norm', mark(N.tobytes(), str(a.shape).encode()), lambda: material.tex(N)), put('mask', mask_tag, lambda: material.flat(*mask_rgba)), put('id', 'flat', lambda: material.flat(0, 255, 0, 255))]; none = put('norm', 'none', lambda: material.flat(128, 128, 0, 255))
        name = f"mt_{race}{eq}_{place}_pw{mark(q['id'].encode(), fin.encode(), *(x.encode() for x in t), bytes([is_soft(q)]))}.mtrl"       # one material per picture, even for two copies: each has its own box in Penumbra
        on, off = material.mtrl(t, is_soft(q), roughness=rough, specular=spec), material.mtrl([t[0], none, *t[2:]], roughness=rough, specular=spec); where = [f'{at(e)}material/v{v:04}/{name}' for e in sorted(o['eqs']) for v in self.pack._folders(e, place)]       # one file may dress several items
        return name, {w: on for w in where}, {w: off for w in where}


# ---------- list of the projects
def created_packs(d):
    """Packs created from a saved project that still exist. Only files written by Patchweave, never the original mod."""
    r = []
    for f in dict.fromkeys(d.get('exports') or []):
        try:
            if Path(f).resolve() == Path(d['source']).resolve(): continue
            with ZipFile(f) as z:
                if any(n.startswith(FOLDER) for n in z.namelist()): r.append(Path(f))
        except (OSError, BadZipFile): pass
    return r


def forget(file_path):
    """Take a project off the list. Its pictures and settings are kept aside, in a folder that is not listed."""
    f = Path(file_path); d = f.parent / 'removed'; d.mkdir(exist_ok=True); t = d / f.name; n = 2
    while t.exists(): t = d / f'{f.stem} {n}.json'; n += 1
    f.rename(t); return t


def forget_packs(file_path, gone):
    f = Path(file_path); d = json.loads(f.read_text(encoding='utf-8')); gone = {str(g) for g in gone}; d['exports'] = [e for e in d.get('exports') or [] if e not in gone]; m = f.stat(); t = f.with_suffix('.tmp'); t.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8'); os.utime(t, (m.st_atime, m.st_mtime)); t.replace(f)       # same date: the list keeps its order
