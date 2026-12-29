"""Computation and packs, on a made-up mod: nothing of the game is needed. python check_project.py"""
import json, os, re, sys, tempfile, unittest, zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch as put
HOME = tempfile.TemporaryDirectory(); os.environ['PATCHWEAVE_HOME'] = HOME.name; sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from PIL import Image
from patchweave import bodies, language, material, mdl, patch, project, textures
from patchweave.pack import Pack
E = 'chara/equipment/e6000/'; SKIN = '/mt_c0201b0001_bibo.mtrl'; D = Path(HOME.name)


def cloth(big=0., side=1, n=24, mat='/mt_c0201e6000_top_a.mtrl'):
    """A curved panel in front of the chest (side 1) or behind it (side -1)."""
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)); P = np.c_[(.15 * u * side).ravel(), (1.2 + .2 * v).ravel(), (side * (.12 + big - .05 * u * u)).ravel()]; i = np.arange(n * n).reshape(n, n); a, b, c, d = (x.ravel() for x in (i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1])); return mdl.new_mesh(mat, P, np.r_[np.c_[a, b, c], np.c_[a, c, d]], np.c_[u.ravel() * .5 + .5, .5 - v.ravel() * .5], ['j_sebo_b', 'j_kosi'], np.tile([.75, .25], (n * n, 1)))
def model(big=0.): return mdl.write([cloth(big), cloth(big, -1), cloth(-.02, mat=SKIN)])
def mod(name, version=4, body='Bibo+', more={}):
    f = D / name; k = E + 'model/c0201e6000_top.mdl'; opts = [dict(Name=n, Files={k: f'{n}\\top.mdl', **x}) for n, x in (('Small', {}), ('Large', {}))] + [dict(Name='Large red', Files={k: 'Large\\top.mdl', E + 'texture/red.tex': 'red.tex'})]; group = dict(Name='Size', Type='Single', DefaultSettings=1, Priority=1, Options=opts); base = dict(Files=dict(more), Manipulations=[dict(Type='Imc', Manipulation=dict(PrimaryId=6000, EquipSlot='Body', Entry=dict(MaterialId=3)))])
    with zipfile.ZipFile(f, 'w') as z:
        z.writestr('Small/top.mdl', model()); z.writestr('Large/top.mdl', model(.03)); z.writestr('red.tex', b'red'); meta = dict(FileVersion=version, Name=f'Made up ({body})'); [z.writestr(v, model(.01)) for v in more.values()]
        if version == 4: z.writestr('meta.json', json.dumps({**meta, 'DefaultData': base, 'Groups': [group]}))
        else: z.writestr('meta.json', json.dumps(meta)); z.writestr('default_mod.json', json.dumps(base)); z.writestr('group_001_size.json', json.dumps(group))
    return f
def picture(name='star.png', size=(48, 24)): f = D / name; im = Image.new('RGBA', size, (200, 30, 40, 255)); im.putpixel((0, 0), (0, 0, 0, 0)); im.save(f); return f
def a_picture(**k): n = project.keep_picture(picture()); return {**dict(id='a', name='Star', file=n, ratio=2., place='top', centre=[0, 1.2, .12], out=[0, 0, 1.], size=.1, angle=0., opacity=1., folds=1., soft=False, flip=False, holes=True), **k}


class Names(unittest.TestCase):
    def test_bodies(self):
        for name, race, want in (('YAB+ & Rue+ M', '0201', {'YAB+', 'Rue+'}), ('Lavarue Cupcake', '0201', {'LavaBod+'}), ('TBSE-X', '0101', {'TBSE-X'}), ('The Body SE', '0101', {'TBSE+'}), ('Middy FluxHD2', '1201', {'FluxHD2'}), ('Tight&Firm 3', '0201', {'Tight & Firm 3'}), ('Small', '0201', set())): self.assertEqual(bodies.families_in(name, race), want, name)
    def test_only_bodies_of_the_mod(self):
        """The garments of the game that a pack carries along do not count as a body."""
        p = E + 'model/c0101e6000_top.mdl'; f = mod('men.pmp', more={p: 'men.mdl'}); self.assertEqual(Pack(f).bodies(), [('0201', 'Bibo+'), ('0101', None)])
        with put('patchweave.pack._from_game', lambda k: model(.01) if k == p else None): self.assertEqual(Pack(f).bodies(), [('0201', 'Bibo+')])


class Pictures(unittest.TestCase):
    def test_front_only(self):
        ms = [cloth(), cloth(0, -1)]; p = patch.settle(ms, patch.Place([0, 1.2, .1], [0, 0, 1], .1, .1)); self.assertAlmostEqual(p.centre[2], .12, 3); (n, m, used), = patch.cut(ms, p, 'x'); self.assertIs(m, ms[0]); self.assertGreater(len(n.tris), 20); self.assertLess(len(n.tris), len(m.tris) / 2)
        lift = np.linalg.norm(n.P - m.P[used], axis=1); np.testing.assert_allclose(lift, patch.LIFT, atol=1e-4); np.testing.assert_allclose(n.weights(m.bones), m.weights(m.bones)[used], atol=1e-6)
    def test_reads_the_right_way(self):
        """Top left of the picture: up, and on the left of someone who looks at it."""
        for out, left in (([0, 0, 1.], -1), ([0, 0, -1.], 1)): (u, v), = patch.Place([0, 1, 0], out, .2, .2).flat([[left * .05, 1.05, 0]])[0]; self.assertLess(u, .5); self.assertLess(v, .5)
    def test_no_fabric(self): self.assertIsNone(patch.settle([cloth()], patch.Place([2, 1.2, .1], [0, 0, 1], .1, .1)))
    def test_folds_are_those_of_the_fabric(self):
        ms = [cloth()]; p = patch.settle(ms, patch.Place([0, 1.2, .1], [0, 0, 1], .1, .1)); a = np.full((64, 64, 4), 255, 'u1'); a[..., 0], a[..., 1] = 178, 128; r = patch.relief(patch.cut(ms, p, 'x'), (64, 64), lambda m: a)[16:48, 16:48]; self.assertGreater(r[..., 0].mean(), .3); self.assertLess(abs(r[..., 1].mean()), .1)
    def test_textures(self):
        a = np.zeros((64, 128, 4), 'u1'); a[..., 0] = np.arange(128) * 2; a[..., 1] = np.arange(64)[:, None] * 4; a[..., 3] = 255; self.assertLess(np.abs(textures.decode(material.tex(a, False), 4096).astype(int) - a).mean(), 3)


class Projects(unittest.TestCase):
    def setUp(self): self.addCleanup(language.choose, language.code()); language.choose('en'); q = put('patchweave.pack._game_folders', lambda *a: set()); q.start(); self.addCleanup(q.stop)
    def open(self, *a, **k): return project.Project(mod(*a, **k), ('0201', 'Bibo+'), ['top'])
    def test_export(self):
        for version in (3, 4):
            p = self.open(f'v{version}.pmp', version); self.assertEqual([o['title'] for o in p.pack.options['top']], ['Small', 'Large', 'Large red']); self.assertEqual(p.choice, {'top': 1})
            p.record('add', a_picture(), [a_picture(), a_picture(id='b', name='Star', centre=[0, 1.2, -.12], out=[0, 0, -1.], opacity=.5)]); out = D / f'out{version}.pmp'; p.export_pack(out); self.assertEqual(p.missing, []); r = Pack(out); self.assertEqual(r.version, version); g = r.groups[-1]; self.assertEqual((g['Type'], g['DefaultSettings'], len(g['Options']), len(r.groups)), ('Multi', 3, 2, 2)); self.assertEqual(r.read('red.tex'), b'red')
            for o in [r.problem] + [o for g in r.groups for o in g['Options']]: [self.assertIn(v.replace('\\', '/').lower(), r.part_names) for v in o['Files'].values()]
            for o in r.of(('0201', 'Bibo+'))['top']: ms = mdl.read(r.raw_model(o))[0]; self.assertEqual(len(ms), 5); self.assertEqual({k for x in g['Options'] for k in x['Files']}, {f'{E}material/v0003{m.mat}' for m in ms if '_pw' in m.mat})
            shown = {k: r.read(r.part_names[v.replace('\\', '/').lower()]) for o in g['Options'] for k, v in o['Files'].items()}; hidden = {k: r.read(r.part_names[v.replace('\\', '/').lower()]) for k, v in r.problem['Files'].items()}; self.assertTrue(all(hidden[k] != b for k, b in shown.items()))
            self.assertFalse(set(g['Options'][0]['Files']) & set(g['Options'][1]['Files']), 'each box hides its own picture')
            with self.assertRaises(FileExistsError): p.export_pack(out)
    def test_steps_and_file(self):
        p = self.open('steps.pmp'); q = a_picture(); p.record('add', q, [q]); [p.record('size', {**q, 'size': s}, [{**q, 'size': s}]) for s in (.11, .12, .13)]; self.assertEqual((p.pos, p.images[0]['size']), (2, .13)); p.undo(); self.assertEqual(p.images[0]['size'], .1); f = p.save_project(); r = project.Project.open_project(f); self.assertEqual((r.images, r.pos, len(r.edits), r.choice), (p.images, 1, 2, p.choice)); self.assertTrue(r.redo()); self.assertEqual(r.images[0]['size'], .13)
    def test_refusals(self):
        p = self.open('no.pmp'); far = a_picture(centre=[2, 1.2, .1])
        with self.assertRaisesRegex(ValueError, 'Add a picture'): p.export_pack(D / 'no1.pmp')
        p.record('add', far, [far])
        with self.assertRaisesRegex(ValueError, 'no fabric under: Star'): p.export_pack(D / 'no2.pmp')
        many = [a_picture(id=str(i), size=.05 + .001 * i, angle=float(i)) for i in range(9)]; p.record('add', many[0], many)
        with self.assertRaisesRegex(ValueError, 'more than 10 materials'): p.export_pack(D / 'no3.pmp')
        self.assertFalse(list(D.glob('no?.pmp')) + list(D.glob('*.partial'))); (D / 'text.png').write_text('no')
        with self.assertRaises(ValueError): project.keep_picture(D / 'text.png')
    def test_pictures_do_not_share_a_height(self): p = self.open('two.pmp'); a, b, c = a_picture(), a_picture(id='b'), a_picture(id='c', centre=[0, 1.2, -.12]); p.record('add', a, [a, b, c]); self.assertEqual([p.level(x) for x in (a, b, c)], [1, 2, 1])
    def test_finish_and_mirror(self):
        from patchweave import interface as ui
        p = self.open('fin.pmp'); q = a_picture(centre=[.05, 1.2, .12], angle=20., finish='metallic'); p.record('add', q, [q])
        w = type('W', (), dict(p=p, current='a', keep=lambda s: None, show_error=lambda s, e: self.fail(e), change=lambda s, what, nq: p.record(what, nq, [q, nq]), _copy=ui.MainWindow._copy))()
        ui.MainWindow.mirror_across(w); m = p.images[1]
        self.assertEqual((m['centre'][0], m['angle'], m['flip'], m['finish']), (-.05, -20., True, 'metallic'))
        out = D / 'fin_out.pmp'; p.export_pack(out); r = Pack(out)
        self.assertTrue(any('pw_metallic_mask.tex' in k for o in [r.problem] for k in o['Files']))


class Copies(unittest.TestCase):
    @unittest.skipUnless(os.getenv('QT_QPA_PLATFORM') == 'offscreen', 'offscreen Qt')
    def test_duplicate(self):
        """A copy has the same corrections, its own name and none of the packs; the first project is untouched."""
        from patchweave import interface as ui
        app = ui.QApplication.instance() or ui.application()
        with tempfile.TemporaryDirectory() as d, put.object(ui.config, 'PROJECTS', Path(d)):
            w = ui.MainWindow(); w.show_home = lambda: None; f = Path(d) / 'Dress 2.json'; o = dict(title='Dress', edits=[dict(tool='brush')], redo=[], exports=['a.pmp'], date='2026-01-01 10:00', goal=1); f.write_text(json.dumps(o)); before = f.read_bytes()
            with put.object(ui.QInputDialog, 'getText', lambda *a, text='', **k: (text, True)): w.duplicate_outfit(f, 'Dress'); w.duplicate_outfit(f, 'Dress')
            with put.object(ui.QInputDialog, 'getText', lambda *a, **k: ('No', False)): w.duplicate_outfit(f, 'Dress')
            self.assertEqual(sorted(x.name for x in Path(d).iterdir()), ['Dress 2.json', 'Dress 3.json', 'Dress 4.json']); self.assertEqual(f.read_bytes(), before); c = json.loads((Path(d) / 'Dress 3.json').read_text(encoding='utf-8')); self.assertEqual((c['name'], c['exports'], c['edits'], c['title'], c['goal']), (ui.txt('{title} (copy)', title='Dress'), [], o['edits'], 'Dress', 1)); self.assertNotEqual(c['date'], o['date']); w.close()


class Version(unittest.TestCase):
    def test_notes_of_this_version(self):
        """Every version has its patch notes in the three languages, shown by GitHub on its page, and its place in the changelog and in the application sheet."""
        from patchweave import config, updates
        d = Path(__file__).parent; s = (d / 'packaging' / 'release_notes.md').read_text(encoding='utf-8'); self.assertEqual(s.splitlines()[0], f'# Patch notes · {config.VERSION}'); self.assertIsNotNone(updates.version_key(config.VERSION))
        for l in ('English', 'Français', 'Deutsch'): self.assertIn('\n- ', s.split(f'\n## {l}\n')[1].split('\n## ')[0], l)
        self.assertIn(f'version="{config.VERSION.replace("-", "~")}"', (d / 'packaging' / 'io.github.rootcaster.Patchweave.metainfo.xml').read_text(encoding='utf-8'))
        c = (d / 'CHANGELOG.md').read_text(encoding='utf-8'); self.assertEqual(re.findall(r'(?m)^## \[(\d[^]]*)\]', c)[0], config.VERSION); self.assertIn(f'\n[{config.VERSION}]: ', c)


if __name__ == '__main__': unittest.main()
