"""Normals and coincident points of a mesh."""
import numpy as np


def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def normals_of(P, T, entry_path=None):
    """Area-weighted vertex normals, welded across seams if a key is given."""
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); w = np.arange(len(P)) if entry_path is None else entry_path
    if entry_path is not None and len(P):       # fabric with two coincident faces: one normal per face, not their zero sum
        v = np.zeros((len(P), 3)); [np.add.at(v, T[:, k], n) for k in range(3)]; r = np.zeros(w.max() + 1, int); r[w[::-1]] = np.arange(len(P))[::-1]; w = 2 * w + ((v * v[r[w]]).sum(1) < 0)
    m = w.max() + 1 if len(w) else 0
    a = np.stack([sum(np.bincount(w[T[:, k]], n[:, c], m) for k in range(3)) for c in range(3)], 1)
    return unit(a)[w]


def weld_vertices(P, eps=1e-5):
    return np.unique(np.round(np.asarray(P) / eps).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
