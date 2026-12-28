"""The piece of fabric that carries a picture: a copy of the triangles of the garment below the picture, just above them.

The triangles are copied whole, with their weights, their attributes and their shape keys, so the piece moves exactly like the garment. The picture stops at its own transparent border."""
import numpy as np
from . import mdl

LIFT = .0008       # metres above the fabric
FACING = .12       # a triangle turned further away from the picture does not carry it
UNDER = .0015       # a triangle covered by another one, higher by at least this, is an inner layer
BORDER = 1 / 64       # part of the texture kept transparent on each side


class Place:
    """Where a picture lies. centre: a point of the fabric; out: direction the picture faces; angle in degrees; width and height in metres; depth: how far from the centre the fabric may be; only: material of the only fabric that carries it, or None."""
    def __init__(self, centre, out, width, height, angle=0., depth=.09, only=None):
        self.centre, self.width, self.height, self.angle, self.depth, self.only = np.asarray(centre, float), float(width), float(height), float(angle), float(depth), only; self.out = np.asarray(out, float) / np.linalg.norm(out)
    def axes(self):
        """(right, up) of the picture, as read by someone who looks at it."""
        up = np.array([0, 1., 0]) if abs(self.out[1]) < .95 else np.array([0, 0, -1.]); r = np.cross(up, self.out); r /= np.linalg.norm(r); u = np.cross(self.out, r); a = np.radians(self.angle); return np.cos(a) * r + np.sin(a) * u, np.cos(a) * u - np.sin(a) * r
    def flat(self, P):
        """(position in the picture, 0 to 1 from its top left corner; height above the centre)"""
        r, u = self.axes(); q = np.asarray(P, float) - self.centre; return np.c_[q @ r / self.width + .5, .5 - q @ u / self.height], q @ self.out
    def at(self, centre): return Place(centre, self.out, self.width, self.height, self.angle, self.depth, self.only)
    def carries(self, m): return bool(m.vc and len(m.tris) and not is_skin(m.mat) and m.el(4) and self.only in (None, m.mat))


def is_skin(material): return 'b0001_' in material.lower()


def _normals(P, T): n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def _raster(p, w, h, slack, most=1 << 21):
    """Pixels covered by flat triangles (n x 3 x 2, in pixels): (triangle, x, y, share of each corner), a few million at a time."""
    lo = np.clip(np.floor(p.min(1)), 0, None).astype(np.int64); hi = np.minimum(np.ceil(p.max(1)).astype(np.int64) + 1, (w, h)); n = np.maximum(hi - lo, 0); e, f = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]; den = e[:, 0] * f[:, 1] - f[:, 0] * e[:, 1]; k = np.flatnonzero((n.prod(1) > 0) & (np.abs(den) > 1e-9)); size = n[k].prod(1); start = 0
    while start < len(k):
        end = max(int(np.searchsorted(np.cumsum(size[start:]), most, 'right')) + start, start + 1); t, c = k[start:end], size[start:end]; start = end
        i = np.repeat(t, c); o = np.arange(c.sum()) - np.repeat(np.cumsum(c) - c, c); x, y = lo[i, 0] + o % n[i, 0], lo[i, 1] + o // n[i, 0]; gx, gy = x - p[i, 0, 0], y - p[i, 0, 1]
        u, v = (gx * f[i, 1] - f[i, 0] * gy) / den[i], (e[i, 0] * gy - gx * e[i, 1]) / den[i]; m = (u > -slack) & (v > -slack) & (u + v < 1 + slack); u, v = u[m], v[m]; yield i[m], x[m], y[m], np.c_[1 - u - v, u, v]


def _top_layer(uv, z, T, ask, others, n=256):
    """Among the triangles ask, those that nothing covers. A triangle stays when one of its four sampled points is in sight."""
    top = np.full((n + 2, n + 2), -np.inf)
    for i, x, y, b in _raster(uv[T[others]] * n - .5, n, n, .001): np.maximum.at(top, (y + 1, x + 1), (b * z[T[others[i]]]).sum(1))
    low = np.min([top[1 + i:n + 1 + i, 1 + j:n + 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)], 0); seen = np.zeros(len(ask), bool)       # the lowest neighbour: on a steep fabric, one step aside is much higher
    for w in ((1 / 3, 1 / 3, 1 / 3), (.8, .1, .1), (.1, .8, .1), (.1, .1, .8)):
        c = np.einsum('k,nkd->nd', w, uv[T[ask]]); inside = ((c >= 0) & (c <= 1)).all(1); x, y = np.clip((c * n).astype(int), 0, n - 1).T; seen |= inside & (low[y, x] <= z[T[ask]] @ w + UNDER)
        if w[1] == w[0]: seen |= ~inside       # triangles that only touch the picture: kept, their part below another piece stays hidden by it
    return seen


def facing(P, T, spot, normal, reach):
    """Mean direction of the fabric around a point, on the side of this normal."""
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); k = (np.linalg.norm(P[T].mean(1) - spot, axis=1) < reach) & (n @ normal > .2 * np.linalg.norm(n, axis=1)); r = n[k].sum(0) + 1e-9 * np.asarray(normal); return r / np.linalg.norm(r)


def settle(meshes, place):
    """The same place on another version of the garment: the centre goes back on the fabric, along the direction of the picture."""
    best = None
    for m in meshes:
        if not place.carries(m): continue
        uv, z = place.flat(m.P); t = (uv[m.tris] - .5) * (place.width, place.height); e, f, g = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0], -t[:, 0]; den = e[:, 0] * f[:, 1] - f[:, 0] * e[:, 1]; k = np.abs(den) > 1e-14; den = np.where(k, den, 1.); u, v = (g[:, 0] * f[:, 1] - f[:, 0] * g[:, 1]) / den, (e[:, 0] * g[:, 1] - g[:, 0] * e[:, 1]) / den
        h = (z[m.tris] * np.c_[1 - u - v, u, v]).sum(1); k &= (u >= 0) & (v >= 0) & (u + v <= 1) & (np.abs(h) < place.depth) & (_normals(m.P, m.tris) @ place.out > FACING)
        if k.any() and (best is None or h[k].max() > best): best = h[k].max()
    return None if best is None else place.at(place.centre + best * place.out)


def cut(meshes, place, material, lift=LIFT):
    """Pieces to add to a model: [(new mesh, mesh of the garment it comes from, its vertices in that mesh)]."""
    cloth = [m for m in meshes if place.carries(m)]
    if not cloth: return []
    P = np.concatenate([m.P for m in cloth]); at = np.cumsum([0] + [m.vc for m in cloth]); T = np.concatenate([m.tris + k for m, k in zip(cloth, at)]); first = np.cumsum([0] + [len(m.tris) for m in cloth]); uv, z = place.flat(P); t = uv[T]; front = _normals(P, T) @ place.out
    near = (t.max(1) > 0).all(1) & (t.min(1) < 1).all(1) & (np.abs(z[T]) < place.depth).all(1); ask = np.nonzero(near & (front > FACING))[0]
    if not len(ask): return []
    chosen = np.zeros(len(T), bool); chosen[ask[_top_layer(uv, z, T, ask, np.nonzero(near & (front > 0))[0])]] = True; r = []
    for m, a, f in zip(cloth, at, first):
        k = chosen[f:f + len(m.tris)]
        if not k.any(): continue
        n = m.copy(); n.keep_tris(k); used = np.zeros(m.vc, bool); used[n.tris.ravel()] = True; used = np.nonzero(used)[0]; n = mdl.compact(n); n.subs = [s for s in n.subs if s[1]]; n.mat = material; N = n.N; N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); q = uv[a + used] * (1 - 2 * BORDER) + BORDER
        n.set(0, n.P + lift * N); n.set(4, np.c_[q, q] if n.el(4)[2] in (3, 14) else q); B, h = mdl.tangents(n.P, N, q, n.tris)
        for u in (5, 6):
            if n.el(u): n.set(u, np.c_[(B if u == 6 else np.cross(B, N) * h[:, None]) * .5 + .5, h >= 0] if n.el(u)[2] == 8 else np.c_[B, h])
        r.append((n, m, used))
    return r


def relief(pieces, size, maps):
    """Normal map of the picture (X and Y of the normal, and what the garment lets see, 0 to 1), taken from the fabric below. maps(material) -> RGBA array of the normal map of the garment, or None."""
    w, h = size; r = np.zeros((h, w, 3), 'f4'); r[..., 2] = 1; unit = lambda V: V / np.maximum(np.linalg.norm(V, axis=-1, keepdims=True), 1e-12)
    for n, m, used in pieces:
        a = maps(m.mat)
        if a is None: continue
        H, W = a.shape[:2]; uv, src, N, P, T = n.get(4)[:, :2], m.get(4)[used][:, :2], unit(n.N), n.P, n.tris; (Ts, Bs), (Td, Bd) = _along(P[T], src[T]), _along(P[T], uv[T])
        for i, x, y, b in _raster(uv[T] * (w, h) - .5, w, h, .02):
            s = np.einsum('nk,nkc->nc', b, src[T[i]]) % 1; c = a[(s[:, 1] * H).astype(int) % H, (s[:, 0] * W).astype(int) % W]; e = c[:, :2] / 127.5 - 1; nn = unit(np.einsum('nk,nkc->nc', b, N[T[i]])); on = lambda V: unit(V[i] - nn * (nn * V[i]).sum(1, keepdims=True))
            world = on(Ts) * e[:, :1] - on(Bs) * e[:, 1:2]; r[y, x] = np.c_[(world * on(Td)).sum(1), -(world * on(Bd)).sum(1), c[:, 2] / 255]
    return r


def _along(Q, U):
    """Directions of increasing U and V on each triangle."""
    a, b = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]; k = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]; k = np.where(np.abs(k) > 1e-14, k, 1e-14)[:, None]; e, f = Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]; return (e * b[:, 1:] - f * a[:, 1:]) / k, (f * a[:, :1] - e * b[:, :1]) / k
