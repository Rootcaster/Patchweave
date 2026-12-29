"""Patchweave window: what is particular to this program. The library comes from from_mod.py, the rest from window.py."""
import uuid
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QImage, QPainter, QPen, QPolygonF
import struct
from .window import *
from .from_mod import *
from . import motion, patch, tools
from .pack import Folder
KINDS = '.png', '.jpg', '.jpeg', '.webp', '.bmp', '.gif'
HANDLE = 6       # pixels: half a corner of the frame


class PictureViewer(Viewer):
    """3D view in which the pictures can be dragged, resized by a corner and turned by the round handle."""
    held = Signal(str, str, object, object, bool)       # what is held (move, size, angle), picture, start, now, released
    def __init__(self, *a): super().__init__(*a); self.frame = None; self.handles = {}; self.holding = None; self.setMouseTracking(True)
    def _screen(self, P): return self.camera().project_point(np.asarray(P, float), self.width(), self.height())
    def paintGL(self):
        super().paintGL(); self.handles = {}
        if not self.frame: return
        id, centre, corners, top, out = self.frame
        if self.cam.rot()[2] @ out < .1: return       # seen from behind
        s = [QPointF(x, y) for x, y, _ in self._screen(corners)]; c = QPointF(*self._screen([centre])[0][:2]); m = QPointF(*self._screen([top])[0][:2]); d = m - (s[0] + s[1]) / 2; n = max((d.x() ** 2 + d.y() ** 2) ** .5, 1e-3); m = (s[0] + s[1]) / 2 + d * (26 / n); q = QPainter(self); q.setRenderHint(QPainter.Antialiasing)
        for pen in (QPen(QColor(10, 18, 48, 150), 4), QPen(QColor('#8ec5ff'), 1.8)): q.setPen(pen); q.setBrush(Qt.NoBrush); q.drawPolygon(QPolygonF(s)); q.drawLine((s[0] + s[1]) / 2, m)
        q.setPen(QPen(QColor('#14255c'), 1.5)); q.setBrush(QColor('#e6f3ff'))
        for p in s: q.drawRect(QRectF(p.x() - HANDLE, p.y() - HANDLE, 2 * HANDLE, 2 * HANDLE))
        q.drawEllipse(m, HANDLE + 1, HANDLE + 1); q.end(); self.handles = dict(corners=s, turn=m, centre=c, id=id)
    def handle_at(self, p):
        h = self.handles; near = lambda a: (a - p).manhattanLength() < 2.6 * HANDLE
        return None if not h else 'angle' if near(h['turn']) else 'size' if any(map(near, h['corners'])) else None
    def aim(self, pos):
        """As usual, but the transparent parts of a picture do not stop the mouse."""
        o, d = self.camera().reach(pos.x(), pos.y(), self.width(), self.height()); b = None
        for ob, id in zip(self.render_items, self.used_texts):
            if ob.alpha < .5 or not len(ob.T): continue
            r = renderer.hit_test(ob.P, ob.T, o, d)
            if not r or b and r[0] >= b[0]: continue
            t = ob.T[r[1]]
            if id.startswith('picture:') and ob.texture is not None:
                w = np.linalg.lstsq(np.vstack([ob.P[t].T, np.ones(3)]), np.append(r[2], 1), rcond=None)[0]; u, v = w @ ob.UV[t]; a = ob.texture.colour; H, W = a.shape[:2]
                if not (0 <= u < 1 and 0 <= v < 1) or a[int(v * H), int(u * W), 3] < 25: continue
            b = r[0], id, int(t[np.linalg.norm(ob.P[t] - r[2], axis=1).argmin()]), r[2]
        return b[1:] if b else None
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            p = e.position(); what = self.handle_at(p)
            if what: self.holding = what, self.handles['id'], p; self.initial = self.grip = p; return
            v = self.frame is not False and self.aim(p)
            if v and v[0].startswith('picture:'): self.holding = 'move', v[0][8:], p; self.initial = self.grip = p; self.held.emit(*self.holding, p, False); return
        super().mousePressEvent(e)
    def mouseMoveEvent(self, e):
        p = e.position()
        if self.holding: self.held.emit(*self.holding, p, False) if self.grip != p else None; self.grip = p; return
        if self.grip is None: self.setCursor({'angle': Qt.PointingHandCursor, 'size': Qt.SizeFDiagCursor}.get(self.handle_at(p), Qt.OpenHandCursor)); return
        super().mouseMoveEvent(e)
    def mouseReleaseEvent(self, e):
        if self.holding: h, self.holding = self.holding, None; self.initial = self.grip = None; self.held.emit(*h, e.position(), True); return
        super().mouseReleaseEvent(e)


class MainWindow(FromMod, Window):
    viewer = PictureViewer
    current = None       # picture whose settings are shown
    draft = None       # the same picture while a setting is being changed
    layers = {}       # what is drawn on the garment shown
    first = False

    # ----- library
    def _home_buttons(self): return [make_button('Mods installed in Penumbra', self.show_installed)]
    def _build_home(self, w): super()._build_home(w); self.open_item.setText(txt('Open  →'))
    def show_installed(self):
        m = config.read_data().get('mods') or config.guess_folders()[0]
        if not m or not Path(m).is_dir(): return self.show_error(txt('Your Penumbra mod folder was not found. Choose it in the settings.'))
        self.library.setCurrentIndex(0); self.sections.button(0).setChecked(True)
        if self.keep_settings(last_folder=m): self.list_files()
    def list_files(self):
        """The packs of the folder, and the mods installed in it."""
        super().list_files(); root = Path(self.folder.text())
        try: found = [f for f in root.iterdir() if f.is_dir() and (f / 'meta.json').is_file()]
        except OSError: found = []
        if not found: return
        self.order.setItemText(2, txt('File size')); key = (lambda f: -(f / 'meta.json').stat().st_mtime, lambda f: f.name.casefold(), lambda f: f.name.casefold())[self.order.currentIndex()]
        for f in sorted(found, key=key): i = QListWidgetItem(f.name); i.setData(Qt.UserRole, str(f)); i.setToolTip(txt('Installed in Penumbra')); self.files.addItem(i)
        self.filter_files(self.filter.text())
    def run_setup(self):
        m, j = self.e_mods.text().strip(), self.e_game.text().strip()
        try: bodies.run_setup(m, j)
        except ValueError as e: return self.show_error(str(e))
        if self.keep_settings(mods=m, game_dir=j): self.show_home()

    # ----- body and garments
    def _build_choices(self, w):
        self.t_choices = label('', 't'); self.l_notice = label('', 's'); self.g_choices = QVBoxLayout(); self.g_choices.setSpacing(14); g = QScrollArea(); g.setWidgetResizable(True); g.setWidget(page(self.g_choices))
        card = page(column(label(txt('BODY AND GARMENTS'), 'eyebrow'), label('Choose the body you play with. Your pictures will be put on every size of this body.', 's'), label('Only the bodies this mod is made for are listed.', 's'), g, row(None, make_button('Continue  →', self.open_garments, True)), margin=22, gap=14)); card.setObjectName('card')
        w.setLayout(column(row(make_button(own.SAY['home'], self.show_home), None), self.t_choices, card, self.l_notice, margin=26, gap=18)); w.layout().setStretch(2, 1)
    def show_choices(self, p):
        self.pack = p; self.t_choices.setText(p.title); empty(self.g_choices); self.l_notice.setText('\n'.join(p.notice)); line = lambda t, c: self.g_choices.addLayout(row(self._title(t), c, None))
        if len(p.inside) > 1:       # a .zip with one pack per body
            z = QComboBox(); short = [Path(n).stem for n in p.inside]; [z.addItem(s if short.count(s) == 1 else n, n) for s, n in zip(short, p.inside)]; z.setCurrentIndex(p.inside.index(p.internal)); z.setMinimumWidth(360); line('Version of the mod', z)
            z.activated.connect(lambda i: p.inside[i] != self.pack.internal and self.run_job(lambda d: read_pack(p.pack_path, p.inside[i]), self.show_choices, 'Reading the mod', lambda m, d: (z.setCurrentIndex(p.inside.index(p.internal)), self.show_error(m, d))))
        self.c_body = QComboBox(); self.c_body.setMinimumWidth(360); self.c_body.setAccessibleName(txt('Body')); races = {k for k, _ in p.variants}; line('Body', self.c_body); last = config.read_data().get('body')
        for b in p.bodies(): self.c_body.addItem(bodies.label_of(b, races), list(b))
        self.c_body.setCurrentIndex(next((i for i in range(self.c_body.count()) if self.c_body.itemData(i) == last), 0)); self.g_places = QVBoxLayout(); self.g_places.setSpacing(6); self.g_choices.addLayout(self.g_places); self.g_choices.addStretch(1); self.c_body.currentIndexChanged.connect(lambda _: self.show_places()); self.show_places(); self.go_to(self.p_choices)
    def _title(self, t): l = label(f'<b>{txt(t)}</b>', folded=False); l.setMinimumWidth(150); return l
    def show_places(self):
        empty(self.g_places); self.places = {}
        for pl, l in self.pack.of(tuple(self.c_body.currentData())).items():
            c = QCheckBox(txt(NAMES[pl])); c.setChecked(True); c.setMinimumWidth(150); names = [o['title'] for o in l]; t = label((txt('{n} versions: ', n=len(l)) if len(l) > 1 else '') + ', '.join(names[:12]) + ('…' if len(names) > 12 else ''), 's'); t.setToolTip('\n'.join(names)); self.places[pl] = c; r = row(c, t); r.setStretch(1, 1); self.g_places.addLayout(r)
    def open_garments(self):
        body, places = self.c_body.currentData(), [pl for pl, c in self.places.items() if c.isChecked()]
        if not places: return self.show_error(txt('Keep at least one garment.'))
        config.remember(body=body); p = self.pack; self.run_job(lambda d: project.Project(p.pack_path, body, places, pack=p), self.show_outfit, 'Reading the garments')

    # ----- garment page
    def _build_sizes(self): return []       # chosen on the left, with the options of the mod
    def size_names(self, p): return []
    def shape_name(self): return self.p.shape()
    def skeletons(self): r = 'c' + self.p.body[0]; return r, r
    def body_name(self): return self.p.body_name()
    def usual_folder(self): f = Path(self.p.pack_path); return Path.home() if f.is_dir() else f.parent
    def _build_outfit(self, w):
        super()._build_outfit(w); self.compare_box.setChecked(False); self.v2.held.connect(self.hold); self.settle_timer = QTimer(self); self.settle_timer.setSingleShot(True); self.settle_timer.timeout.connect(self.keep)
    def _build_side(self):
        super()._build_side(); self.versions = QVBoxLayout(); self.versions.setSpacing(6); self.options.layout().insertWidget(0, page(self.versions)); self.side_toggle.setText(txt('Versions and options'))
    def fill_side(self):
        super().fill_side(); empty(self.versions); several = [(pl, l) for pl, l in self.p.pack.options.items() if len(l) > 1]
        if several: self.versions.addWidget(label('Version shown', 'q')); self.versions.addWidget(label('The pictures are put on all of them.', 's'))
        for pl, l in several:
            c = QComboBox(); c.addItems([o['title'] for o in l]); c.setCurrentIndex(self.p.choice[pl]); c.setAccessibleName(txt(NAMES[pl])); c.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed); c.setMaxVisibleItems(24); c.activated.connect(lambda i, pl=pl: self.show_version(pl, i)); self.versions.addWidget(label(txt(NAMES[pl]), 'eyebrow')); self.versions.addWidget(c)
        self.mod_toggle.setChecked(bool(several or self.switches))
    def build_visibility(self): on = self.mod_toggle.isChecked(); super().build_visibility(); self.mod_toggle.setChecked(on); [x.setVisible(bool(self.switches)) for x in (self.mod_count, self.mod_reset)]
    def show_version(self, pl, i):
        if i == self.p.choice[pl]: return
        self.keep(); on = {(t.group, t.title): t.on for t in self.switches}; self.p.choice[pl] = i; self.resume = self.moving is not None; self.switches, self.start_masks = toggles.read(self.p.pack, self.p.choice)
        for t in self.switches: t.on = on.get((t.group, t.title), t.on)
        self.refresh(lambda: self.build_visibility())
    def show_outfit(self, p, message=None): self.current = self.draft = None; self.layers = {}; self.first = True; super().show_outfit(p, message); self.l_info.setText(txt(own.SAY['start']) if not p.images else '')
    def turn(self, a):
        """The garments fill the view."""
        P = np.concatenate([q.Y for q in self.p.T.part_list]) if self.p and self.p.T.part_list else None
        if P is None: return super().turn(a)
        lo, hi = P.min(0), P.max(0); self.cam.yaw, self.cam.pitch, self.cam.cam_height, self.cam.whole = a, 0., max(1.12 * (hi[1] - lo[1]), .12), 1.08 * (hi[0] - lo[0]); self.cam.centre = (lo + hi) / 2 * [0, 1, 0]; self.v1.update(); self.v2.update()
    def refresh(self, then=None):
        """Read the versions to show, then put the pictures on them."""
        if self.moving is not None:
            self.resume = True
            self.resume_paused = self.seen_at is None
        self.to_rest(); p = self.p; self.token += 1; j = self.token; first, self.first = self.first, False; textured = self.textured or first
        races, shape = self.skeletons(), self.shape_name()
        def work(d):
            T = p.outfit(shape)
            if textured:
                for q in T.part_list:
                    if not hasattr(q, 'texture'): q.texture = self.dressed(q)
            layers = {q['id']: p.layer(q, T) for q in p.images}
            p.T = T
            for layer in layers.values():
                if layer: p.dress(layer)
            points = {part.id: part.Y for part in T.part_list}
            try:
                self.locate_game()
                left, right, exact = super(MainWindow, self)._followers(p, shape, points, races, True)
                bindings = left, self.picture_ties(right, layers, races[1]), exact
            except (OSError, ValueError, KeyError, IndexError, StopIteration, struct.error):
                bindings = None
            return T, layers, points, bindings
        def completed(r):
            if j != self.token or p is not self.p: return
            T, self.layers, self.X, bindings = r; self.textured = textured; self.b_references.setChecked(not textured); self.b_textures.setChecked(textured); self.hidden_items &= set(self.X)
            if first: self.turn(0)
            if self.current and not p.picture(self.current): self.current = None
            then and then()
            self.after_replay()
            self.binding_base = self.ready = None; self.rough = False; self.computed = p, shape
            if bindings is not None:
                self.exact = bindings[2]
                self.ready = p, shape, self.X, bindings, p.edits[:p.pos]
            if not self.resume or not self.reuse_move():
                self.draw()
            self.mode(keep=True)
            self.save_project()
            if self.resume:
                self.resume = False
                if self.moving is None: self.start_moving()
        self.run_job(work, completed)
    def sync_pictures(self):
        """Only the picture layers change. Keep the fabric and body bindings."""
        if self.ready is not None and self.ready[0] is self.p and self.ready[2] is self.X:
            left, right, exact = self.ready[3]
            ties = {key: value for key, value in right.items()
                    if not str(key).startswith('picture:')}
            self.ready = self.p, self.shape_name(), self.X, (left, self.picture_ties(ties, self.layers, self.skeletons()[1]), exact), self.p.edits[:self.p.pos]
        self.draw()

    def show_history_state(self):
        self.show_pictures()

    def restore_step(self, item):
        target = self.timeline.row(item)
        if self.busy: return
        self.keep()
        self.seek_history(target)

    def undo(self):
        self.keep()
        if self.p and not self.busy and self.p.undo(): self.l_info.setText(txt('Undone: {change}', change=tools.describe(self.p.edits[self.p.pos]))); self.show_pictures()
    def redo(self):
        self.keep()
        if self.p and not self.busy and self.p.redo(): self.l_info.setText(txt('Restored: {change}', change=tools.describe(self.p.edits[self.p.pos - 1]))); self.show_pictures()
    def show_pictures(self, only=None):
        """Put the pictures back on the garment shown. only: the one that changed; those it covers may change height, so its neighbours follow."""
        p = self.p; before = self.layers; self.layers = {}
        for q in p.images:
            old = before.get(q['id'])
            if old and old.q == q and only != q['id'] and getattr(old, 'level', 0) == p.level(q): self.layers[q['id']] = old; continue
            l = self.layers[q['id']] = p.layer(q)
            if l: l.level = p.level(q); p.dress(l)
        if self.current and not p.picture(self.current): self.current = None
        self.sync_pictures()
        self.mode(keep=True)
        self.save_project()

    # ----- drawing
    def _skin(self): k = self.p.T.src_view; return k['P'], k['T']
    def render_items(self, X, source=False, selected=None):
        T = self.p.T; r = []; ids = []
        for i, p in enumerate(T.part_list):
            t = getattr(p, 'texture', None) if self.textured else None; r.append(renderer.RenderItem(p.Y, self.seen_faces(p), p.N, (.62, .62, .62) if self.textured else COLOURS[i % len(COLOURS)], None, 0. if p.id in self.hidden_items else 1., False, p.double, p.UV if t else None, t)); ids.append(p.id)
        if not source:
            for id, l in self.layers.items():
                if l: r.append(renderer.RenderItem(l.P, l.T[toggles.visible(self._as_part(l), self.switches, self.start_masks)], l.N, (.6, .75, .95), None, 1., False, False, l.UV if l.texture else None, l.texture)); ids.append('picture:' + id)
        P, F = self._skin(); r.append(renderer.RenderItem(P, F, self._skin_normals(), SKIN)); return r, ids + ['skin']
    def _as_part(self, l): from types import SimpleNamespace; return SimpleNamespace(place=l.q['place'], T=l.T, ms=[n for n, _, _ in l.pieces])
    def _skin_normals(self):
        k = self.p.T.src_view
        if 'N' not in k: k['N'] = geo.normals_of(k['P'], k['T'], geo.weld_vertices(k['P'])) if len(k['P']) else np.zeros((0, 3))
        return k['N']
    def draw(self):
        if not self.p or not hasattr(self, 'X'): return
        self.v2.frame = self._frame(); super().draw()
    def _frame(self):
        """Outline of the current picture, with its handles."""
        q = self.draft or self.current and self.p.picture(self.current); l = q and self.layers.get(q['id'])
        if not l or self.moving is not None: return None
        s = patch.settle(self.p.T.meshes[q['place']], project.place_of(q)); s = s or project.place_of(q); r, u = s.axes(); c = s.centre + .002 * s.out; a, b = s.width / 2, s.height / 2; return q['id'], c, [c - a * r + b * u, c + a * r + b * u, c + a * r - b * u, c - a * r - b * u], c + (b + .02) * u, s.out
    def start_moving(self): self.keep(); super().start_moving()
    def draw_moving(self): self.v2.frame = None; super().draw_moving()
    def _followers(self, p, f, X, races, quick):
        left, right, exact = super()._followers(p, f, X, races, quick)
        return left, self.picture_ties(right, self.layers, races[1]), exact

    def picture_ties(self, right, layers, race):
        b = motion.Skeleton.of(race)
        return right | {'picture:' + i: motion.Moving(l.P, l.N, l.names, l.W, b) for i, l in layers.items() if l}

    # ----- pictures
    def _new(self, f):
        n = project.keep_picture(f); return dict(id=uuid.uuid4().hex[:8], name=Path(f).stem[:40], file=n, ratio=round(project.shape_of(n), 4))
    def add_pictures(self, files=None):
        if self.busy: return
        self.keep()
        if files is None: files, _ = QFileDialog.getOpenFileNames(self, txt('Choose your pictures'), config.read_data().get('pictures_folder', str(Path.home())), txt('Pictures ({kinds})', kinds=' '.join(f'*{k} *{k.upper()}' for k in KINDS)))
        for f in files:
            if len(self.p.images) >= project.MOST: self.show_error(txt('This project already has {n} pictures.', n=project.MOST)); return
            try: q = self._new(f)
            except (ValueError, OSError) as e: self.show_error(reason(e)); continue
            config.remember(pictures_folder=str(Path(f).parent)); spot = self._free_spot()
            if spot is None: return self.show_error(txt('Turn the view so that the garment is in front of you, then add the picture again.'))
            q.update(spot, angle=0., opacity=1., folds=1., soft=False, flip=False); l = self.p.layer(q); l and self.p.dress(l); q['holes'] = not l or l.open < .15;       # on lace, a picture that follows the holes could not be read
            self.change('add', q); self.l_info.setText(txt('Drag the picture on the garment. Its corners change its size, the round handle turns it.'))
    def _free_spot(self):
        """Where a new picture goes: the clicked point, otherwise the garment in front of you, a little above the middle."""
        v = self.v2.point is not None and self.sel_spot
        if not v:
            w, h = self.v2.width(), self.v2.height(); parts = [q for q in self.p.T.part_list if q.id not in self.hidden_items] or self.p.T.part_list; first = parts[0].place if parts[0].place != 'met' else parts[-1].place; first = 'top' if any(q.place == 'top' for q in parts) else first; Y = np.concatenate([q.Y for q in parts if q.place == first]); lo, hi = Y.min(0), Y.max(0); m = (lo + hi) / 2; right = self.cam.rot()[0]; wide = np.ptp(Y @ right)
            spots = [m + [0, (f - .5) * (hi[1] - lo[1]), 0] + x * wide * right for f in (.66, .5, .8, .35) for x in (0, .12, -.12, .3, -.3)]; spots = [QPointF(x, y) for x, y, _ in self.v2._screen(spots) if .04 * w < x < .96 * w and .04 * h < y < .96 * h] + [QPointF(x * w, y * h) for y in (.5, .4, .6, .3, .7) for x in (.5, .4, .6, .3, .7)]; v = next((s for q in spots if (s := self._fabric_at(q))), None)
        if not v: return None
        place, P, n = v; part = [q for q in self.p.T.part_list if q.place == place]; wide = np.ptp(np.concatenate([q.Y for q in part])[:, 0]); size = float(np.clip(.28 * wide, .03, .2)); return dict(place=place, centre=[round(float(x), 5) for x in P], out=self._direction(place, P, n, size), size=round(size, 3))
    def _direction(self, place, P, n, size):
        ps = [q for q in self.p.T.part_list if q.place == place]; at = np.cumsum([0] + [len(q.Y) for q in ps]); Y = np.concatenate([q.Y for q in ps]); T = np.concatenate([q.T + i for q, i in zip(ps, at)]); r = patch.facing(Y, T, np.asarray(P), np.asarray(n), max(.4 * size, .012)); return [round(float(x), 5) for x in r]
    def _fabric_at(self, pos):
        """(garment, point, normal) under the mouse, below the pictures. Skin in front of the fabric stops it, and so does the inside of a garment."""
        v = self.v2; o, d = v.camera().reach(pos.x(), pos.y(), v.width(), v.height()); b = None
        for ob, id in zip(v.render_items, v.used_texts):
            if id.startswith('picture:') or ob.alpha < .5 or not len(ob.T): continue
            r = renderer.hit_test(ob.P, ob.T, o, d)
            if r and (b is None or r[0] < b[0]): t = ob.P[ob.T[r[1]]]; n = np.cross(t[1] - t[0], t[2] - t[0]); b = r[0], id, r[2], n, n @ d < 0
        return None if b is None or b[1] == 'skin' or not b[4] else (b[1].split(':')[0], b[2], b[3] / max(np.linalg.norm(b[3]), 1e-12))
    def change(self, what, q):
        """A finished change of one picture: kept in the history and saved."""
        images = [q if o['id'] == q['id'] else o for o in self.p.images] if self.p.picture(q['id']) else self.p.images + [q]; self.p.record(what, q, images); self.draft = None; self.l_info.setText(tools.describe(self.p.edits[-1]) + '.'); self.settle_timer.stop(); self.current = q['id']; self.v2.point = None; self.show_pictures(q['id'])
    def try_change(self, what, wait=350, **k):
        """A change under way: shown at once, kept as soon as the hand stops."""
        q = self.draft or self.p.picture(self.current)
        if not q or self.busy: return
        q = {**q, **k}; self.draft = q; self.draft_what = what; old = self.layers.get(q['id']); l = self.p.layer(q); self.layers[q['id']] = l
        if l: same = old and old.texture and all(old.q[n] == q[n] for n in ('file', 'flip', 'opacity', 'soft', 'folds')); l.texture = old.texture if same else project.look(q)
        self.sync_pictures(); self.settle_timer.start(wait) if wait else self.settle_timer.stop()
    def keep(self):
        """Keep the change under way."""
        self.settle_timer.stop(); q, self.draft = self.draft, None
        if q and self.p and self.p.picture(q['id']) and q != self.p.picture(q['id']):
            quiet = self.draft_what in ('size', 'angle', 'opacity', 'folds'); images = [q if o['id'] == q['id'] else o for o in self.p.images]; self.p.record(self.draft_what, q, images); l = self.layers.get(q['id'])
            if quiet and l: self.p.dress(l); l.level = self.p.level(q); self.sync_pictures(); self._count_steps(); self.save_project()       # the settings stay where they are, under the mouse
            else: self.show_pictures(q['id'])
    def _count_steps(self):
        self.displayed_steps = None
        self.update_history()
        b = getattr(self, 'b_steps', None); b and (b.setText(txt('Changes made') + f' ({self.p.pos})'), b.setEnabled(bool(self.p.pos)))
    def change_title(self, op): return tools.describe(op)
    def history_button(self): self.b_steps = make_button(txt('Changes made') + f' ({self.p.pos})', self.history); self.b_steps.setEnabled(bool(self.p.pos)); return self.b_steps
    def hold(self, what, id, start, now, done):
        """The mouse holds a picture, a corner or the round handle."""
        if self.busy or not self.p.picture(id): return
        if self.current != id: self.keep(); self.current = id; self.draw(); self.mode(keep=True)
        q = self.draft or self.p.picture(id); h = getattr(self, 'hand', None)
        if h is None or h['start'] != start:
            s = patch.settle(self.p.T.meshes[q['place']], project.place_of(q)); c = QPointF(*self.v2._screen([s.centre if s else q['centre']])[0][:2]); h = self.hand = dict(start=start, q=q, centre=c, moved=False)
        if not done and (now - start).manhattanLength() < 4 and not h['moved']: return
        if done and not h['moved']: self.hand = None; return
        h['moved'] = True; a, b, c = start - h['centre'], now - h['centre'], h['q']; long = lambda v: max((v.x() ** 2 + v.y() ** 2) ** .5, 1.)
        if what == 'size': self.try_change('size', 0, size=round(float(np.clip(c['size'] * long(b) / long(a), project.SMALLEST, project.LARGEST)), 4))
        elif what == 'angle':
            t = c['angle'] + np.degrees(np.arctan2(-b.y(), b.x()) - np.arctan2(-a.y(), a.x())); t = (t + 180) % 360 - 180; near = round(t / 45) * 45; self.try_change('angle', 0, angle=float(round(near if abs(t - near) < 2.5 else t, 1)))
        elif (v := self._fabric_at(now + h['centre'] - start)): place, P, n = v; self.try_change('move', 0, place=place, centre=[round(float(x), 5) for x in P], out=self._direction(place, P, n, c['size']), only=c.get('only') if place == c['place'] else None)
        if done: self.hand = None; self.keep(); self.mode(keep=True)
    def on_click(self, id, v, P):
        """On the fabric: the current picture goes there. Without one, the spot waits for the next picture."""
        if self.busy or self.moving is not None: return
        if id == 'skin' or id.startswith('picture:'): return
        P = np.asarray(P, float); place = id.split(':')[0]; q = self.p.component(id) if hasattr(self.p, 'component') else self.p.T.component(id); t = q.T[np.linalg.norm(q.Y[q.T].mean(1) - P, axis=1).argmin()]; n = np.cross(q.Y[t[1]] - q.Y[t[0]], q.Y[t[2]] - q.Y[t[0]]); n = n / max(np.linalg.norm(n), 1e-12); o, d = self.cam.reach(.5, .5, 1, 1); n = n if n @ d < 0 else -n
        if self.current and self.p.picture(self.current): self.keep(); c = self.p.picture(self.current); self.change('move', {**c, 'place': place, 'centre': [round(float(x), 5) for x in P], 'out': self._direction(place, P, n, c['size']), 'only': c.get('only') if place == c['place'] else None}); return
        self.sel_spot = place, P, n; self.v2.point = P; self.l_info.setText(txt('The next picture will go there.')); self.v2.update()
    def choose_picture(self, id): self.keep(); self.current = id; self.v2.point = None; self.draw(); self.mode(keep=True)
    def look_at(self):
        """Turn the view towards the current picture."""
        q = self.p.picture(self.current); o = np.array(q['out']); self.cam.yaw = float(np.degrees(np.arctan2(-o[0], o[2]))); self.cam.pitch = 0.; self.v1.update(); self.v2.update()

    # ----- side panel
    def _build_advanced(self):
        q = self.current and self.p.picture(self.current)
        if q: return self._settings_of(q)
        l = self.p.images; self.head.addWidget(label('Pictures', 'q')); self.head.addWidget(label('Click a picture to change it, or drag it on the garment.' if l else 'PNG, JPEG… A PNG keeps its transparent background. You can also drop a file into this window.', 's')); b = make_button('＋  Add a picture', self.add_pictures, True); b.setMinimumHeight(42); self.head.addWidget(b)
        for o in reversed(l):       # the one on top first
            x = make_button(o['name'].replace('&', '&&'), lambda id=o['id']: self.choose_picture(id)); x.setIcon(QIcon(self._icon(o))); x.setIconSize(QSize(44, 44)); x.setStyleSheet('text-align:left'); x.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed); x.setToolTip(o['name'] + ('' if self.layers.get(o['id']) else '\n' + txt('No fabric at this place in the version shown.'))); self.pan.addWidget(x)
        parts = self.p.T.part_list
        if len(parts) > 1:
            t = label('Fabrics shown', 'eyebrow'); t.setContentsMargins(2, 12, 0, 0); self.pan.addWidget(t); names = self.p.part_names
            for p in parts: v = QCheckBox(names[p.id].replace('&', '&&')); v.setChecked(p.id not in self.hidden_items); v.setIcon(QIcon(self.thumbnail(p, parts.index(p)))); v.setIconSize(QSize(34, 34)); v.setToolTip(txt('Only in this window, to see what is below. The pack is not changed.')); v.toggled.connect(lambda on, id=p.id: ((self.hidden_items.discard if on else self.hidden_items.add)(id), self.draw())); self.pan.addWidget(v)
        self.tool_actions.addWidget(self.history_button())
    def thumbnail(self, p, i): k = id(p); self._thumbs = getattr(self, '_thumbs', {}); self._thumbs[k] = self._thumbs.get(k) or QPixmap.fromImage(renderer.Studio.shared().image([renderer.RenderItem(p.Y, p.T, p.N, COLOURS[i % len(COLOURS)], double=p.double)], renderer.Camera((p.Y.min(0) + p.Y.max(0)) / 2, max(np.ptp(p.Y[:, 1]), np.ptp(p.Y[:, 0])) * 1.1, 25), 76, 76, (1, 1, 1))); p.keeps = self._thumbs[k]; return self._thumbs[k]
    def _icon(self, q):
        a = project.pixels(q['file'], q['flip'], 128); h, w = a.shape[:2]; i = QImage(a.tobytes(), w, h, 4 * w, QImage.Format_RGBA8888).scaled(*((88, max(round(88 / q['ratio']), 1)) if q['ratio'] >= 1 else (max(round(88 * q['ratio']), 1), 88)), Qt.IgnoreAspectRatio, Qt.SmoothTransformation); r = QPixmap(88, 88); r.fill(QColor(40, 58, 92)); p = QPainter(r); p.drawImage((88 - i.width()) // 2, (88 - i.height()) // 2, i); p.end(); return r
    def _settings_of(self, q):
        self.head.addWidget(make_button('‹ All pictures', lambda: self.choose_picture(None))); im = QLabel(); im.setPixmap(self._icon(q).scaled(56, 56, Qt.KeepAspectRatio, Qt.SmoothTransformation)); n = label(q['name'], 'q', False); n.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred); n.setToolTip(q['name']); r = row(im, n, make_button('See it', self.look_at, help_text='Turn the view towards this picture')); r.setStretch(1, 1); self.head.addLayout(r)
        if not self.layers.get(q['id']): self.head.addWidget(label('No fabric at this place in the version shown.', 'warn'))
        c = QFrame(); c.setObjectName('c'); l = column(margin=12); c.setLayout(l); self.pan.addWidget(c); self.inputs = {}; get = lambda k, d=None: (self.draft or self.p.picture(q['id']) or q).get(k, d)
        def slider(title, key, smallest, largest, unit, step, scale):
            s = QSlider(Qt.Horizontal); s.setRange(0, round((largest - smallest) / step)); s.setAccessibleName(txt(title)); b = QDoubleSpinBox(); b.setDecimals(0 if step >= 1 else 1); b.setRange(smallest, largest); b.setSingleStep(step); b.setSuffix(' ' + unit); b.setKeyboardTracking(False); v = q[key] * scale; b.setValue(v); s.setValue(round((v - smallest) / step))
            def changed(v): s.blockSignals(True); s.setValue(round((v - smallest) / step)); s.blockSignals(False); self.try_change(key, **{key: round(v / scale, 5)})
            s.valueChanged.connect(lambda i: b.setValue(smallest + i * step)); b.valueChanged.connect(changed); self.inputs[key] = b; l.addWidget(label(title)); l.addLayout(row(s, b))
        slider('Size', 'size', 100 * project.SMALLEST, 100 * project.LARGEST, 'cm', .5, 100); slider('Rotation', 'angle', -180, 180, '°', 1, 1); slider('Opacity', 'opacity', 5, 100, '%', 1, 100); slider('Folds of the fabric', 'folds', 0, 150, '%', 5, 100)
        l.addWidget(label('Position')); g = QGridLayout(); g.setSpacing(5); step = .002
        for t, x, y, a, b, hint in (('◀', -1, 0, 0, 0, 'Left'), ('▲', 0, 1, 0, 1, 'Up'), ('▼', 0, -1, 0, 2, 'Down'), ('▶', 1, 0, 0, 3, 'Right')): k = make_button(t, lambda x=x, y=y: self.nudge(x * step, y * step), help_text=hint); k.setAccessibleName(txt(hint)); k.setAutoRepeat(True); g.addWidget(k, a, b)
        l.addLayout(g); l.addWidget(make_button('Centre on the body', self.centre_it, help_text='The middle of the picture goes to the middle of the body'))
        e = QComboBox(); e.addItem(txt('Sharp edges'), False); e.addItem(txt('Soft edges'), True); e.setCurrentIndex(int(q['soft'])); e.setToolTip(txt('Soft edges keep glows and blurred outlines. They may look wrong in front of water or some effects.')); e.activated.connect(lambda i: self.set_now('soft', soft=bool(i))); l.addWidget(label('Edges')); l.addWidget(e)
        if q['opacity'] < 1 and not q['soft']: e.setEnabled(False); e.setCurrentIndex(1)       # a see-through picture is always drawn that way
        m = QCheckBox(txt('Mirror')); m.setChecked(q['flip']); m.toggled.connect(lambda on: self.set_now('flip', flip=on)); l.addWidget(m)
        if sum(p.place == q['place'] for p in self.p.T.part_list) > 1: o = QCheckBox(txt('Only on the fabric under its centre')); o.setChecked(bool(q.get('only'))); o.setToolTip(txt('The picture no longer covers the other fabrics: buttons, straps, collar…')); o.toggled.connect(lambda on: self.set_now('only', only=self.fabric_below() if on else None)); l.addWidget(o)
        if getattr(self.layers.get(q['id']), 'open', 0) > .01: o = QCheckBox(txt('Follow the holes of the fabric')); o.setChecked(q.get('holes', True)); o.setToolTip(txt('Checked: nothing is drawn over the holes and the see-through parts. Unchecked: the picture covers them.')); o.toggled.connect(lambda on: self.set_now('holes', holes=on)); l.addWidget(o)
        g = QGridLayout(); g.setSpacing(5)
        for i, (t, f, h) in enumerate((('Replace…', self.replace_picture, 'Another picture, at the same place'), ('Rename', self.rename_picture, ''), ('Duplicate', self.duplicate, ''), ('Copy to the other side', self.copy_across, 'The same picture on the other half of the body, for example on both sleeves'), ('Bring to front', self.to_front, 'Above the other pictures'), ('Remove', self.remove_picture, ''))): b = make_button(t, f, help_text=h); b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed); g.addWidget(b, i // 2, i % 2)
        self.pan.addLayout(g); self.tool_actions.addWidget(self.history_button())
    def set_now(self, what, **k): self.keep(); self.change(what, {**self.p.picture(self.current), **k})
    def nudge(self, x, y):
        q = self.draft or self.p.picture(self.current); s = patch.settle(self.p.T.meshes[q['place']], project.place_of(q)) or project.place_of(q); a = {**q, 'angle': 0.}; r, u = project.place_of(a).axes(); self.try_change('move', 900, centre=[round(float(v), 5) for v in s.centre + x * r + y * u])
    def centre_it(self): self.keep(); q = self.p.picture(self.current); o = np.array(q['out']) * [0, 1, 1]; o = o / np.linalg.norm(o) if np.linalg.norm(o) > .2 else np.array([0, 0, 1.]); self.change('move', {**q, 'centre': [0., *q['centre'][1:]], 'out': [round(float(x), 5) for x in o]})
    def fabric_below(self):
        q = self.p.picture(self.current); l = self.layers.get(q['id'])
        return None if not l else min(l.pieces, key=lambda x: np.linalg.norm(x[0].P[x[0].tris].mean(1) - q['centre'], axis=1).min())[1].mat
    def _copy(self, **k):
        if len(self.p.images) >= project.MOST: self.show_error(txt('This project already has {n} pictures.', n=project.MOST)); return
        self.keep(); q = self.p.picture(self.current); self.change('copy', {**q, 'id': uuid.uuid4().hex[:8], **{n: f(q) for n, f in k.items()}})
    def duplicate(self): self._copy(centre=lambda q: [q['centre'][0], round(q['centre'][1] - .35 * q['size'], 5), q['centre'][2]])
    def copy_across(self): self._copy(centre=lambda q: [-q['centre'][0], *q['centre'][1:]], out=lambda q: [-q['out'][0], *q['out'][1:]], angle=lambda q: -q['angle'])
    def to_front(self): self.keep(); q = self.p.picture(self.current); self.p.record('order', q, [o for o in self.p.images if o['id'] != q['id']] + [q]); self.show_pictures(q['id'])
    def remove_picture(self): self.keep(); q = self.p.picture(self.current); self.p.record('delete', q, [o for o in self.p.images if o['id'] != q['id']]); self.current = None; self.l_info.setText(txt('Picture removed. Undo brings it back.')); self.show_pictures()
    def rename_picture(self):
        self.keep(); q = self.p.picture(self.current); t, ok = QInputDialog.getText(self, txt('Rename'), txt('Name of the picture, also shown in Penumbra:'), text=q['name'])
        if ok and t.strip(): self.change('rename', {**q, 'name': t.strip()[:40]})
    def replace_picture(self):
        self.keep(); f, _ = QFileDialog.getOpenFileName(self, txt('Choose your pictures'), config.read_data().get('pictures_folder', str(Path.home())), txt('Pictures ({kinds})', kinds=' '.join(f'*{k} *{k.upper()}' for k in KINDS)))
        if not f: return
        try: n = self._new(f)
        except (ValueError, OSError) as e: return self.show_error(reason(e))
        self.change('replace', {**self.p.picture(self.current), 'file': n['file'], 'ratio': n['ratio'], 'name': n['name']})
    def dragEnterEvent(self, e):
        if self.pages.currentWidget() is self.p_outfit and e.mimeData().hasUrls(): e.acceptProposedAction()
        else: super().dragEnterEvent(e)
    def dropEvent(self, e):
        l = [u.toLocalFile() for u in e.mimeData().urls()]
        if self.pages.currentWidget() is self.p_outfit: p = [f for f in l if f.lower().endswith(KINDS)]; QTimer.singleShot(0, lambda: self.add_pictures(p) if p else self.show_error(txt('Drop a PNG or JPEG picture saved on your computer.'))); return
        f = next((f for f in l if Path(f).is_dir() and (Path(f) / 'meta.json').is_file()), None)
        QTimer.singleShot(0, lambda: self.load_mod(f)) if f else super().dropEvent(e)
    def leave(self): self.keep(); super().leave()
    def closeEvent(self, e): self.p and self.keep(); super().closeEvent(e)

    # ----- pack
    def export_pack(self):
        self.keep()
        if not self.p.images: return self.show_error(txt('Add a picture first.'))
        super().export_pack()
    def write_data(self, f):
        config.remember(outputs=str(Path(f).parent)); p = self.p
        def completed(r):
            self.save_project(quiet=True); self.go_to(self.p_outfit); b = QMessageBox(QMessageBox.Information, txt('Pack created'), txt(own.SAY['created'], pack=escape(Path(r).name)), parent=self); more = [txt('“{picture}” is missing from these versions, which have no fabric there: {items_list}', picture=n, items_list=', '.join(l[:8]) + ('…' if len(l) > 8 else '')) for n, l in p.missing]
            if self.unsaved: more.append(txt('The pack is complete, but your project could not be saved.') + ' ' + self.unsaved)
            b.setInformativeText('\n\n'.join(more)); d = b.addButton(txt('Open the folder'), QMessageBox.ActionRole); b.addButton(txt('Close'), QMessageBox.AcceptRole); self.dialog = b; b.exec(); b.clickedButton() is d and QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(r).parent)))
        self.run_job(lambda d: p.export_pack(f, d), completed, 'Creating the pack')


def main(file_path=None, lang=None): return run(MainWindow, file_path, lang)
