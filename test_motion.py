import os
import struct
import unittest
from unittest.mock import Mock, patch
import numpy as np
from patchweave import language, motion


def skeleton(bones, T, S=None):
    """A made-up skeleton: nothing of the game is needed here."""
    s = motion.Skeleton.__new__(motion.Skeleton); s.race = 'c0201'; s.names = [n for n, _ in bones]; s.index = {n: i for i, n in enumerate(s.names)}; s.parents = [p for _, p in bones]
    s.T = np.array(T, float); s.R = np.tile([0., 0, 0, 1], (len(bones), 1)); s.S = np.ones((len(bones), 3)) if S is None else np.array(S, float); s.rest = s.world(s.T[None], s.R[None], s.S[None])[0]; s.back = np.linalg.inv(s.rest); s.clips = {}; return s


BONES = skeleton([('j_kosi', -1), ('j_asi_a_l', 0), ('j_asi_e_l', 1), ('j_hito_b_l', 0), ('j_ude_a_l', 0)], [[0, 1, 0], [.1, 0, 0], [0, -.9, 0], [.5, 0, 0], [.2, .4, 0]])
QUARTER = [0, 0, np.sqrt(.5), np.sqrt(.5)]       # a quarter turn around z


class Motion(unittest.TestCase):
    def setUp(self): self.addCleanup(language.choose, language.code()); language.choose('en')

    def test_packed_rotations(self):
        q = np.random.default_rng(1).normal(size=(200, 4)); q /= np.linalg.norm(q, axis=1, keepdims=True); same = lambda r, e: self.assertLess((1 - np.abs((r * q).sum(1))).max(), e)
        def on_40(q): i = int(np.abs(q).argmax()); c = [round(x * 2895 + 2047) for k, x in enumerate(q) if k != i]; return (c[0] | c[1] << 12 | c[2] << 24 | i << 36 | int(q[i] < 0) << 38).to_bytes(5, 'little')
        def on_48(q): i = int(np.abs(q).argmax()); c = [round(x * 23169 + 16383) for k, x in enumerate(q) if k != i]; return struct.pack('<3H', c[0] | (i & 1) << 15, c[1] | (i >> 1) << 15, c[2] | int(q[i] < 0) << 15)
        same(motion._packed(1, b''.join(map(on_40, q))), 1e-6); same(motion._packed(2, b''.join(map(on_48, q))), 1e-8); same(motion._packed(5, q.astype('<f4').tobytes()), 1e-7)
        with self.assertRaises(ValueError): motion._packed(3, b'123')

    def test_curves(self):
        U = [0, 0, 0, 0, 4, 9, 9, 9, 9]; M = motion._curve(4, 3, U, range(10)); np.testing.assert_allclose(M.sum(1), 1); self.assertTrue((M >= 0).all()); np.testing.assert_allclose(M[[0, -1]][:, [0, -1]], np.eye(2))
        np.testing.assert_allclose(motion._curve(2, 1, [0, 0, 5, 10, 10], [0, 5, 7.5, 10]) @ [0., 10., 20.], [0, 10, 15, 20])

    def test_bones_carry_their_children(self):
        s = BONES; R = np.array(s.R); R[1] = QUARTER; W = s.world(s.T[None], R[None], s.S[None])[0]; np.testing.assert_allclose(W[2, :3, 3], [1., 1, 0], atol=1e-12)       # the leg is raised: the foot goes with it
        S = np.array(s.S); S[1] = 2; W = s.world(s.T[None], s.R[None], S[None])[0]; np.testing.assert_allclose(W[2, :3, 3], [.1, .1, 0], atol=1e-12); np.testing.assert_allclose(np.diag(W[2])[:3], 2)       # a larger bone does not push its children away

    def test_points_follow_the_weights(self):
        s = BONES; R = np.array(s.R); R[1] = QUARTER; M = (s.world(s.T[None], R[None], s.S[None]) @ s.back)[0, :, :3].astype('f4')
        m = motion.Moving([[.1, .1, 0], [0, 1, 0], [.1, .1, 0]], [[1, 0, 0]] * 3, ['j_asi_a_l', 'j_kosi'], [[2, 0], [0, 1], [1, 1]], s); P, N = m.at(M)
        np.testing.assert_allclose(P, [[1, 1, 0], [0, 1, 0], [.55, .55, 0]], atol=1e-6); np.testing.assert_allclose(N, [[0, 1, 0], [1, 0, 0], [np.sqrt(.5), np.sqrt(.5), 0]], atol=1e-6)
        P, _ = m.at(np.tile(np.eye(4)[:3], (5, 1, 1)).astype('f4')); np.testing.assert_allclose(P, m.P[:, :3])

    def test_bones_that_the_game_does_not_know(self):
        names = ['j_asi_a_l', 'j_ude_a_l', 'ex_top_a', 'ex_alone']; W = np.array([[.5, 0, .5, 0], [0, .1, .9, 0], [.4, 0, .6, 0], [0, 0, 0, 1]])
        for b, o in (('iv_asi_hito_a_l', 'j_asi_e_l'), ('iv_hito_c_l', 'j_hito_b_l'), ('iv_daitai_phys_l', 'j_asi_a_l'), ('iv_nitoukin_l', 'j_ude_a_l'), ('ya_shiri_phys_l', 'j_kosi'), ('ex_top_a', 'j_asi_a_l'), ('ex_alone', 'j_kosi')): self.assertEqual(motion.carrier(b, W, names, BONES), o, b)

    def test_names_are_translated(self):
        from patchweave.texts import TEXTS
        for t, _, _ in motion.MOVES: self.assertIn(t, TEXTS)

    @unittest.skipUnless(os.getenv('QT_QPA_PLATFORM') == 'offscreen', 'offscreen Qt')
    def test_window_without_the_game(self):
        from patchweave import interface as ui
        app = ui.QApplication.instance() or ui.application('en'); w = ui.MainWindow(); self.assertEqual(w.c_move.count(), len(motion.MOVES) + 1); self.assertFalse(w.b_move.isEnabled()); self.assertFalse(w.s_move.isEnabled())
        w.c_move.setCurrentIndex(2); w.choose_move(); self.assertIsNone(w.moving); w.s_move.setValue(300); w.forget_moves(); self.assertEqual(w.c_move.currentIndex(), 0)       # no outfit: nothing happens
        said = []; w.p = Mock(edits=[], pos=0); w.X = {}; w.draw = lambda: None; w.show_error = lambda m, d='': said.append(m); jobs = []; w.run_job = lambda f, completed, failed=None, **k: jobs.append((f, failed)); w.shape_name = lambda: 'x'; w.skeletons = lambda: ('c0201', 'c0201'); w.c_move.setCurrentIndex(2); w.choose_move()
        with patch.object(motion.Skeleton, 'known', {}), patch.object(motion.sqpack, 'read', lambda p: None), patch.object(motion.sqpack, 'ROOT', '/nowhere/'), self.assertRaisesRegex(ValueError, 'game folder') as e: jobs[0][0](None)
        jobs[0][1](str(e.exception), ''); self.assertEqual(len(said), 1); self.assertEqual(w.c_move.currentIndex(), 0); self.assertIsNone(w.moving); w.p = None; w.close()

    @unittest.skipUnless(os.getenv('QT_QPA_PLATFORM') == 'offscreen', 'offscreen Qt')
    def test_prepared_behind_the_window(self):
        """The bones follow a correction at once, then with the weights of the pack; a failure is not tried again and again."""
        from patchweave import interface as ui
        app = ui.QApplication.instance() or ui.application('en'); w = ui.MainWindow(); w.p = p = Mock(spec=['edits', 'pos', 'T'], edits=[dict(tool='push')], pos=1); w.X = {}; w.shape_name = lambda: 'x'; w.skeletons = lambda: ('a', 'b'); w.locate_game = w.draw = w.follow_skin = lambda *_: None; w.computed = p, 'x'; w.go_to(w.p_outfit); seen = []
        def wait():
            for _ in range(500):
                app.processEvents()
                if w.move_job is None: return
                ui.QThread.msleep(5)
            self.fail('too long')
        w._followers = lambda s, f, X, races, quick: seen.append((s is p, f, races)) or ({}, {}, True); w.follow_moves(); wait(); self.assertEqual(seen, [(False, 'x', ('a', 'b'))]); self.assertTrue(w._is_ready() and w.exact and not w.rough)
        w.follow_moves(); self.assertIsNone(w.move_job); w.rough = True; w.follow_moves(); self.assertIsNone(w.move_job)       # nothing to do; at rest, a quick update is enough
        w.moving = [None]; w.follow_moves(); self.assertIsNotNone(w.move_job); wait(); self.assertFalse(w.rough); w.moving = None
        w.X = {}; w.ready = None; w.follow_moves(); t = w.stop_moves(); p.pos = 0; t.wait(); wait(); self.assertEqual((w._is_ready(), w.ready[4]), (True, [])); p.pos = 1       # another correction meanwhile: computed again for it
        w.move_wait.stop(); w.X = {}; w.show_error = Mock(); w._followers = Mock(side_effect=ValueError('no')); w.follow_moves(); wait(); w.follow_moves(); self.assertIsNone(w.move_job); w.show_error.assert_not_called(); self.assertEqual(w._followers.call_count, 1)
        w.awaiting = True; w.follow_moves(); wait(); w.show_error.assert_called_once(); self.assertFalse(w.awaiting); w.p = None; w.close()

    def posed(self):
        """A window that shows a square piece of fabric and a square of skin, half a turn away from where they are at rest."""
        from patchweave import interface as ui, renderer
        app = ui.QApplication.instance() or ui.application('en'); w = ui.MainWindow(); self.addCleanup(w.close); self.addCleanup(setattr, w, 'p', None); w.go_to(w.p_outfit)
        P = np.array([[x, y, 0.] for x in (0., .1, .2) for y in (0., .1, .2)]); T = np.array([[0, 3, 1], [1, 3, 4]]); N = np.tile([0., .6, .8], (9, 1)); w.p = Mock(edits=[], pos=0); w.p.T.part_list = []; w.X = {'top': P}; w.shape_name = lambda: 'x'; w.skeletons = lambda: ('a', 'b'); w.update_history = lambda: None
        M = np.zeros((2, 1, 3, 4), 'f4'); M[:, 0, :3, :3] = np.diag([1, -1, -1]); M[:, 0, 1, 3] = 2; tie = lambda: motion.Moving(P, N, ['j_kosi'], np.ones((9, 1)), skeleton([('j_kosi', -1)], [[0, 1, 0]]))
        right = {'top': tie(), 'skin': tie(), 'faces': T}; w.ready = w.p, 'x', w.X, ({}, right, True), []; w.exact = True; w.moving = [(M, 30., np.zeros(3, 'f4'))] * 2; w.seen_at = 0.
        w.render_items = lambda X, source=False, selected=None: ([renderer.RenderItem(X['top'], T, N, (1, 1, 1)), renderer.RenderItem(P, T, N, (1, 1, 1))], ['top', 'skin']) if not source else ([], []); w.compare_box.setChecked(False); w.draw(); np.testing.assert_allclose(w.v2.render_items[0].P[4], [.1, 1.9, 0], atol=1e-6); return w, P, N

    @unittest.skipUnless(os.getenv('QT_QPA_PLATFORM') == 'offscreen', 'offscreen Qt')
    def test_nothing_stays_in_the_pose(self):
        """An animation interrupted by another page, or by a failure, leaves the outfit at rest on the screen, skin included."""
        w, P, _ = self.posed(); w.go_to(w.p_wait); w._next_picture(); w.go_to(w.p_outfit); self.assertIsNone(w.moving)
        for o in w.v2.render_items: np.testing.assert_allclose(o.P, P)
        w, P, _ = self.posed(); w.c_move.setCurrentIndex(2); w.show_error = Mock(); jobs = []; w.run_job = lambda f, completed, failed=None, **k: jobs.append(failed); w.loaded_clips = lambda: None; w.start_moving(); jobs[0]('no', ''); w.show_error.assert_called_once()
        for o in w.v2.render_items: np.testing.assert_allclose(o.P, P)

    @unittest.skipUnless(os.getenv('QT_QPA_PLATFORM') == 'offscreen', 'offscreen Qt')
    def test_light_of_a_moving_preview(self):
        """The same moment, drawn again, has the same normals."""
        w, _, N = self.posed(); w.tmp = dict(w.X); w.draw()
        for _ in range(3): w._show_moment(); np.testing.assert_allclose(w.v2.render_items[0].N, N * [1, -1, -1], atol=1e-6)


if __name__ == '__main__': unittest.main()
