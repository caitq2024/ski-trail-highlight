"""Polyline helpers shared by trace_route.py and render.py."""
import json, os
import numpy as np


def resample(P, step=2.0):
    """Uniform arc-length resampling (keeps both endpoints)."""
    P = np.asarray(P, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.arange(0, d[-1], step)
    if d[-1] - s[-1] > 1e-6:
        s = np.r_[s, d[-1]]
    return np.c_[np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])]


def _tangent(P, at_end, k=6):
    P = np.asarray(P, float)
    v = (P[-1] - P[-1 - min(k, len(P) - 1)]) if at_end else (P[min(k, len(P) - 1)] - P[0])
    return v / (np.linalg.norm(v) + 1e-9)


def bridge(A, B, handle=0.38, n=None):
    """Tangent-matched cubic Bezier from the end of polyline A to the start of polyline B."""
    P0, P3 = np.asarray(A[-1], float), np.asarray(B[0], float)
    L = np.linalg.norm(P3 - P0)
    P1 = P0 + _tangent(A, True) * L * handle
    P2 = P3 - _tangent(B, False) * L * handle
    n = n or max(4, int(L))
    t = np.linspace(0, 1, n)[1:-1, None]
    return (1 - t) ** 3 * P0 + 3 * (1 - t) ** 2 * t * P1 + 3 * (1 - t) * t ** 2 * P2 + t ** 3 * P3


def join_polylines(polys, gap=1.5):
    """Concatenate polylines; gaps larger than `gap` px get a smooth bridge.
    Returns points and list of (kind, start_idx, end_idx) spans."""
    out = [np.asarray(polys[0], float)]
    for p in polys[1:]:
        p = np.asarray(p, float)
        if np.linalg.norm(p[0] - out[-1][-1]) > gap:
            out.append(bridge(out[-1], p))
        out.append(p)
    return np.vstack(out)


def load_routes(path):
    return json.load(open(path))


def build_route(db, names, step=2.0):
    """Concatenate named routes from a routes.json db (skiing order).
    Returns (points Nx2, spans) where spans = [(name, s0, s1)] in arc-length px,
    bridges are named '<a>-><b>'."""
    pieces, labels = [], []
    for i, nm in enumerate(names):
        if nm not in db['routes']:
            raise KeyError('route %r not in routes.json (have: %s)' % (nm, ', '.join(db['routes'])))
        p = np.asarray(db['routes'][nm]['points'], float)
        if pieces and np.linalg.norm(p[0] - pieces[-1][-1]) > 1.5:
            pieces.append(bridge(pieces[-1], p)); labels.append(names[i - 1] + '->' + nm)
        pieces.append(p); labels.append(nm)
    spans, allp, acc = [], [], 0.0
    for lab, p in zip(labels, pieces):
        if allp:
            p = np.vstack([allp[-1][-1:], p])
        L = float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) if len(p) > 1 else 0.0
        spans.append((lab, acc, acc + L)); acc += L
        allp.append(p if not allp else p[1:])
    pts = resample(np.vstack(allp), step)
    return pts, spans
