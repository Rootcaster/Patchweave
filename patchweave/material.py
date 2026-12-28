"""Files of the game written for a picture: textures (.tex) and material (.mtrl). Nothing here comes from the game or from a mod."""
import struct
import numpy as np
from .patch import BORDER

DIFFUSE, NORMAL, MASK, INDEX = 0x115306be, 0xc5ec1f1, 0x8a4e82b6, 0x565f8fd8
KEYS = (0xb616dc5a, 0x600ef9df), (0xf52ccf05, 0xa7d2ff60), (0xd2777173, 0x4242b842), (0x40d1481e, 0x337c6bc4)       # colours taken from a picture
CONSTANTS = (0x29ac0223, .5), (0x575abfb2, .5), (0x15b70e35, 0.), (0xb7fa33e2, 1.), (0xb5545fbb, 1.), (0x641e0f22, 0.), (0xd26ff0ae, 0.), (0xd62bf368, 2.), (0xd07a6a65, 0.), (0xb61d7498, 0.), (0x39551220, 0.)       # first: opacity below which nothing is drawn
CLAMP = 0xf8000 | 0x350 | 0xa       # outside the picture, its transparent border


W4 = np.array([0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64])
def _bc7(a):
    """RGBA array whose sides are multiples of 4 -> BC7 blocks (mode 6: two colours per block and 14 between them)."""
    h, w = a.shape[:2]; every = a.reshape(h // 4, 4, w // 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 4).astype('f4'); out = []
    def ends(e):       # 7 bits per channel and a last bit shared by the four
        q = np.stack([np.clip(np.floor((e - p) / 2 + .5), 0, 127) * 2 + p for p in (0, 1)]); k = ((q - e) ** 2).sum(-1).argmin(0); return np.take_along_axis(q, k[None, :, :, None], 0)[0]
    def fit(b, q):
        c = np.floor((q[:, None, 0] * (64 - W4)[:, None] + q[:, None, 1] * W4[:, None] + 32) / 64); d = ((b[:, :, None] - c[:, None]) ** 2).sum(-1); i = d.argmin(-1); return i, np.take_along_axis(d, i[..., None], -1)[..., 0].sum(1)
    for b in np.array_split(every, max(len(every) // 4096, 1)):
        m = b.mean(1, keepdims=True); x = b - m; v = np.linalg.eigh(np.einsum('nka,nkb->nab', x, x))[1][..., -1]; t = np.einsum('nka,na->nk', x, v); q = ends(np.clip(np.stack([m[:, 0] + t.min(1)[:, None] * v, m[:, 0] + t.max(1)[:, None] * v], 1), 0, 255)); i, err = fit(b, q)
        for _ in range(2):       # best two colours for these places, then best places for these colours
            s = W4[i] / 64; r = 1 - s; aa, bb, ab = (r * r).sum(1), (s * s).sum(1), (r * s).sum(1); det = aa * bb - ab * ab; ok = det > 1e-3; det = np.where(ok, det, 1)[:, None]; ra, sb = np.einsum('nk,nkc->nc', r, b), np.einsum('nk,nkc->nc', s, b)
            n = ends(np.clip(np.stack([(ra * bb[:, None] - sb * ab[:, None]) / det, (sb * aa[:, None] - ra * ab[:, None]) / det], 1), 0, 255)); j, new = fit(b, n); better = ok & (new < err); q[better], i[better], err[better] = n[better], j[better], new[better]
        turn = i[:, 0] > 7; q[turn] = q[turn][:, ::-1]; i[turn] = 15 - i[turn]; q = q.astype(np.uint64); i = i.astype(np.uint64); lo = np.full(len(b), 64, np.uint64); at = 7       # the first place is written on 3 bits
        for c in range(4):
            for e in (0, 1): lo |= (q[:, e, c] >> np.uint64(1)) << np.uint64(at); at += 7
        lo |= (q[:, 0, 0] & np.uint64(1)) << np.uint64(63); hi = (q[:, 1, 0] & np.uint64(1)) | i[:, 0] << np.uint64(1)
        for k in range(1, 16): hi |= i[:, k] << np.uint64(4 * k)
        out.append(np.stack([lo, hi], 1).astype('<u8').tobytes())
    return b''.join(out)


def tex(a, border=True, light=True):
    """RGBA array -> .tex with its smaller versions. border: the edge stays transparent in every version. light: compressed, four times smaller."""
    a = np.asarray(a, 'u1'); h, w = a.shape[:2]; levels = []; b = a.astype('f4')
    while True:
        c = np.clip(b + .5, 0, 255).astype('u1')
        if border and len(levels): c[[0, -1]] = 0; c[:, [0, -1]] = 0
        levels.append(_bc7(c) if light else c[..., [2, 1, 0, 3]].tobytes()); y, x = b.shape[:2]
        if min(x, y) <= 4 or len(levels) == 13: break
        b = b.reshape(y // 2, 2, x // 2, 2, 4).mean((1, 3))
    d = bytearray(80); struct.pack_into('<IIHHHH', d, 0, 0x00800000, 0x6432 if light else 0x1450, w, h, 1, len(levels)); struct.pack_into('<3I', d, 16, 0, 1, 2); o = 80
    for i, l in enumerate(levels): struct.pack_into('<I', d, 28 + 4 * i, o); o += len(l)
    return bytes(d) + b''.join(levels)


def flat(*rgba): return tex(np.tile(np.array(rgba, 'u1'), (4, 4, 1)), False, False)


def picture(image, longest=1024):
    """PIL image -> RGBA array whose sides are powers of two, inside its transparent border. The colours continue under the transparent parts, otherwise the edges would be dark."""
    from PIL import Image
    im = image.convert('RGBA'); k = longest / max(im.size); near = lambda v: int(2 ** np.clip(np.round(np.log2(max(v * k, 1))), 6, np.log2(longest))); w, h = near(im.width), near(im.height); bx, by = round(w * BORDER), round(h * BORDER)
    a = np.asarray(im).astype('f4'); a = np.dstack([a[..., :3] * a[..., 3:] / 255, a[..., 3]]); s = [np.asarray(Image.fromarray(a[..., c]).resize((w - 2 * bx, h - 2 * by), Image.LANCZOS)) for c in range(4)]; q = np.clip(np.dstack(s), 0, 255); r = np.zeros((h, w, 4), 'f4'); r[by:h - by, bx:w - bx] = q; full = r.copy(); fill, weight = r[..., :3].copy(), r[..., 3] / 255
    y, x, low, lw = h, w, r[..., :3], weight; steps = []
    while min(y, x) > 1: low = low.reshape(y // 2, 2, x // 2, 2, 3).mean((1, 3)); lw = lw.reshape(y // 2, 2, x // 2, 2).mean((1, 3)); y //= 2; x //= 2; steps.append((low, lw))
    colour = np.where(weight[..., None] > .004, fill / np.maximum(weight, 1e-4)[..., None], 0); done = weight > .004
    for i, (l, k) in enumerate(steps):
        n = 2 ** (i + 1); L, K = l.repeat(n, 0).repeat(n, 1), k.repeat(n, 0).repeat(n, 1); m = ~done & (K > 1e-4); colour[m] = (L / np.maximum(K, 1e-6)[..., None])[m]; done |= m
    return np.clip(np.dstack([colour, full[..., 3]]) + .5, 0, 255).astype('u1')


def normal(relief, alpha, strength=1.):
    """RGBA array of the normal map: its blue channel is the opacity of the picture."""
    e = np.clip(relief[..., :2] * strength, -1, 1); return np.clip(np.dstack([e * 127.5 + 127.5, alpha * relief[..., 2], np.full(alpha.shape, 255.)]) + .5, 0, 255).astype('u1')


def colour_table(roughness=.7, glow=0.):
    r = np.zeros((32, 32), '<f2'); r[:, :4] = 1; r[:, 4:7] = .04; r[:, 8:11] = glow; r[:, 11:15] = 1, .1, .2, 5; r[:, 16] = roughness; r[:, 25:27] = .01, 1; r[:, 28] = r[:, 31] = 16; r[:, 25] = .01; return r.tobytes() + bytes(128)


def mtrl(textures, soft=False, roughness=.7, glow=0.):
    """textures: paths of the picture, normal, mask and index. soft: half-transparent edges, drawn by the game after the rest."""
    names = [*textures, 'map1', 'colorSet1', 'character.shpk']; at = []; s = b''
    for n in names: at.append(len(s)); s += n.encode() + b'\0'
    s += bytes(-len(s) % 4); data = colour_table(roughness, glow); values = b''.join(struct.pack('<f', v) for _, v in CONSTANTS); flags = 0xd | (0x10 if soft else 0)
    b = struct.pack('<IHHHHBBBB', 0x1030000, 0, len(data), len(s), at[-1], len(textures), 1, 1, 4) + b''.join(struct.pack('<HH', o, 0) for o in at[:-1]) + s + bytes((0x3c, 5, 0, 0)) + data
    b += struct.pack('<4HI', len(values), len(KEYS), len(CONSTANTS), 4, flags) + b''.join(struct.pack('<II', *k) for k in KEYS) + b''.join(struct.pack('<IHH', c, 4 * i, 4) for i, (c, _) in enumerate(CONSTANTS))
    b += b''.join(struct.pack('<IIBBBB', k, CLAMP if i < 2 else 0xf8340, i, 0, 0, 0) for i, k in enumerate((DIFFUSE, NORMAL, MASK, INDEX))) + values; return b[:4] + struct.pack('<H', len(b)) + b[6:]
