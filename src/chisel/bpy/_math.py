"""Pure-numpy maths shared with the Blender scripts (prepended after _lib.py; also unit-tested directly)."""

import numpy as np


def fit_rigid(src, dst, allow_mirror=False):
    """Best rotation r and translation t with r @ src + t ≈ dst (Kabsch). Returns r, t, per-point error.

    With allow_mirror the fit may also reflect; comparing the two errors shows whether a layout is mirrored.
    """
    src, dst = np.asarray(src, float), np.asarray(dst, float)
    cs, cd = src.mean(0), dst.mean(0)
    u, _, vt = np.linalg.svd((src - cs).T @ (dst - cd))
    d = 1.0 if allow_mirror else np.sign(np.linalg.det(vt.T @ u.T)) or 1.0
    r = vt.T @ np.diag([1.0, 1.0, d]) @ u.T
    t = cd - r @ cs
    return r, t, np.linalg.norm(src @ r.T + t - dst, axis=1)
