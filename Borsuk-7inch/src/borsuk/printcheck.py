"""Printability checks on triangle meshes laid on the build plate: bridges, overhangs, thin walls."""

import copy

import numpy as np


def mesh(part, tol: float = 0.08, angular: float = 0.3):
    v, t = copy.deepcopy(part).tessellate(tol, angular)
    return np.array([(p.X, p.Y, p.Z) for p in v]), np.array(t, dtype=int)


def _normals(v, t):
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    a = np.linalg.norm(n, axis=1)
    ok = a > 1e-12
    n[ok] /= a[ok][:, None]
    return n, a / 2


def down_faces(part, limit_deg: float = 50.0) -> tuple[float, float]:
    """(bridge area, overhang area) in mm2."""
    v, t = mesh(part)
    n, area = _normals(v, t)
    lifted = v[t][:, :, 2].min(axis=1) > 0.3
    flat = (n[:, 2] < -0.985) & lifted
    steep = (n[:, 2] < -np.sin(np.radians(limit_deg))) & ~flat & lifted
    return float(area[flat].sum()), float(area[steep].sum())


def thinnest(part, wall: float, samples: int = 800, seed: int = 3) -> float:
    """Share of surface with less than `wall` of material behind it (AABB-pruned Möller-Trumbore)."""
    v, t = mesh(part, 0.06, 0.12)
    n, area = _normals(v, t)
    keep = area > 1e-6
    t, n, area = t[keep], n[keep], area[keep]
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(t), size=min(samples, 4 * len(t)), p=area / area.sum())
    w = rng.dirichlet((2, 2, 2), size=len(pick))
    o = (v[t[pick, 0]] * w[:, :1] + v[t[pick, 1]] * w[:, 1:2] + v[t[pick, 2]] * w[:, 2:]) - n[pick] * 1e-4
    d = -n[pick]
    a, e1, e2 = v[t[:, 0]], v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]
    # triangle AABBs for fast ray filtering
    tris = v[t]
    tmin_box = tris.min(axis=1)
    tmax_box = tris.max(axis=1)
    best = np.full(len(pick), np.inf)
    for i in range(0, len(pick), 32):
        oo = o[i : i + 32]
        dd = d[i : i + 32]
        # prune triangles outside a generous slab along ray batch bounding box
        rmin = np.minimum(oo, oo + dd * (wall * 2.5)).min(axis=0) - 0.5
        rmax = np.maximum(oo, oo + dd * (wall * 2.5)).max(axis=0) + 0.5
        cand = np.all((tmax_box >= rmin) & (tmin_box <= rmax), axis=1)
        if not np.any(cand):
            continue
        aa, ee1, ee2 = a[cand][None], e1[cand][None], e2[cand][None]
        p = np.cross(dd[:, None], ee2)
        det = (ee1 * p).sum(-1)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        s = oo[:, None] - aa
        uu = (s * p).sum(-1) * inv
        q = np.cross(s, ee1)
        vv = (dd[:, None] * q).sum(-1) * inv
        tt = (ee2 * q).sum(-1) * inv
        hit = ok & (uu >= -1e-9) & (vv >= -1e-9) & (uu + vv <= 1 + 1e-9) & (tt > 0.02)
        best[i : i + 32] = np.where(hit, tt, np.inf).min(axis=1)
    seen = np.isfinite(best)
    return float((best[seen] < wall).mean()) if seen.any() else 0.0
