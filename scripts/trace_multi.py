#!/usr/bin/env python3
"""trace_multi.py (v0.5): the extended tracer. It merges the 2026-12-02 scratch wrappers
(several one-off per-resort tracing wrappers) into the skill.
It imports trace_route.py read-only; trace_route.py itself is unchanged.

Extra spec features over trace_route.py:
  * per-stroke "color": one route key can change colour (腾龙 blue -> black, A6 blue -> black) -> "color_segments"
  * colour "lightblue": gate r<140, 125<g<195, b>185, b-r>80 (Nanshan light sky-blue intermediate lines;
    trace_route's "blue" also catches navy lift lines and tree texture there)
  * per-stroke "mode": "track": dense normal-profile centroid tracking at every 1 px, rejecting wide/weak/far samples
    (markers, merges, crossings), with linear fill + Gaussian smoothing (keys: half, sigma). Good for long curved strokes.
  * per-stroke "fit": false: fixed natural-spline through the guide (line hidden under a name label, lift line or
    sign); first/last guide point snapped to the neighbouring fitted strokes' ends
  * spec-level "fit_red_fill": true: red lift-line pixels touching the trail colour count as that colour (Wanlong)
  * spec-level "fit_inpaint_red": true: inpaint red lifts on a scratch copy used for fitting
  * route sections: "routes" plus any "routes_*" section (e.g. aranya "routes_track", "routes_percolor");
    keys starting with "_" are notes. Use --section to pick.

Safety: it NEVER overwrites existing routes.json entries. By default it writes the traced routes to --out
(default /tmp/trace_multi/<resort>_traced.json) and prints a comparison against routes.json
(max / mean point deviation). --merge-new adds only route keys that are not yet in routes.json.

  python3 trace_multi.py resorts/<id>/trace_spec.json [--only A3,A4] [--section routes_track] [--merge-new]
"""
import argparse, json, os, sys
import numpy as np, cv2
from scipy.interpolate import CubicSpline
from scipy.ndimage import map_coordinates, gaussian_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from trace_route import weight_map, fit_stroke  # noqa: E402
from routelib import resample, join_polylines  # noqa: E402


def spline_through(P, step=1.0):
    P = np.asarray(P, float)
    if len(P) == 2:
        return resample(P, step)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    cs = CubicSpline(d, P, bc_type='natural')
    s = np.arange(0, d[-1], 0.25)
    return resample(np.vstack([cs(s), P[-1:]]), step)


def fit_image(img, inpaint):
    if not inpaint:
        return img
    b, g, r = [img[:, :, i].astype(np.int16) for i in range(3)]
    m = (((r - b) > 30) & ((r - g) > 25)).astype(np.uint8) * 255
    m = cv2.dilate(m, np.ones((3, 3), np.uint8))
    return cv2.inpaint(img, m, 3, cv2.INPAINT_TELEA)


def weight_lightblue(img):
    b, g, r = [img[:, :, i].astype(np.float32) for i in range(3)]
    gate = (r < 140) & (g > 125) & (g < 195) & (b > 185) & ((b - r) > 80)
    return cv2.GaussianBlur(gate.astype(np.float32) * 100.0, (0, 0), 0.7)


def weight_redfill(img, color, grow=3):
    """weight_map, but red lift-line pixels touching this colour's pixels count as this colour."""
    b, g, r = [img[:, :, i].astype(np.float32) for i in range(3)]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    W = weight_map(img, color)
    gate = (W > 0).astype(np.uint8)
    red = ((r - b) > 30) & ((r - g) > 25)
    near = cv2.dilate(gate, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8)) > 0
    fill = red & near & (W <= 0)
    ref = 140 if color == 'black' else 215
    W = W.copy()
    W[fill] = np.clip(ref - lum[fill], 0, None)
    return W


def weight(img, fimg, color, spec):
    if color == 'lightblue':
        return weight_lightblue(img)
    if spec.get('fit_red_fill'):
        return weight_redfill(img, color)
    return weight_map(fimg, color)


def track_stroke(W, guide, half=5.0, iters=4, sigma=3.0, verbose=True):
    G = spline_through(guide, 1.0)
    offs = np.arange(-half, half + 1e-6, 0.25)
    for k in range(iters):
        t = np.gradient(gaussian_filter1d(G, 3, axis=0, mode='nearest'), axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        n = np.c_[t[:, 1], -t[:, 0]]
        X = G[:, 0:1] + n[:, 0:1] * offs
        Y = G[:, 1:2] + n[:, 1:2] * offs
        w = map_coordinates(W, [Y, X], order=1, mode='constant')
        tot = w.sum(1)
        mu = (w * offs).sum(1) / np.maximum(tot, 1e-6)
        sd = np.sqrt((w * (offs - mu[:, None]) ** 2).sum(1) / np.maximum(tot, 1e-6))
        ok = tot > np.median(tot) * 0.4
        ok &= sd < np.median(sd[ok]) * 1.3
        ok &= np.abs(mu) < half * 0.7
        if ok.sum() < 3:
            raise RuntimeError('track: line not found near %s' % guide[:2])
        idx = np.arange(len(G))
        off = gaussian_filter1d(np.interp(idx, idx[ok], mu[ok]), sigma, mode='nearest')
        if verbose:
            print('    track iter %d: ok %d/%d, mean|corr| %.2fpx' % (k, ok.sum(), len(G), np.abs(off).mean()))
        G = resample(G + n * off[:, None], 1.0)
    return G


def trace_route_spec(img, fimg, spec, r, wcache, verbose=True):
    rcol = r.get('color', 'blue')
    polys, cols = [], []
    for i, st in enumerate(r['strokes']):
        col = st.get('color', rcol)
        cols.append(col)
        if st.get('fit', True) is False:
            polys.append(None)
            continue
        W = wcache.get(col)
        if W is None:
            W = wcache[col] = weight(img, fimg, col, spec)
        if st.get('mode') == 'track':
            p = track_stroke(W, st['guide'], st.get('half', 5.0), sigma=st.get('sigma', 3.0), verbose=verbose)
        else:
            p = fit_stroke(W, st['guide'], st.get('deg', 1), st.get('half', 6.0))
        if st.get('pin_start'):
            p[0] = st['guide'][0]
        if st.get('pin_end'):
            p[-1] = st['guide'][-1]
        polys.append(p)
    for i, st in enumerate(r['strokes']):          # fixed strokes, snapped to fitted neighbours
        if polys[i] is not None:
            continue
        G = np.array(st['guide'], float)
        if i > 0 and polys[i - 1] is not None:
            G[0] = polys[i - 1][-1]
        if i + 1 < len(polys) and polys[i + 1] is not None:
            G[-1] = polys[i + 1][0]
        polys[i] = spline_through(G)
    pts = resample(join_polylines(polys), 2.0)
    L = float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
    cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    segs = []
    for i, p in enumerate(polys):
        s0 = 0.0 if i == 0 else float(cum[np.argmin(np.linalg.norm(pts - p[0], axis=1))])
        if segs and segs[-1]['color'] == cols[i]:
            continue
        if segs:
            segs[-1]['to_px'] = round(s0, 1)
        segs.append({'color': cols[i], 'from_px': round(s0, 1), 'to_px': round(L, 1)})
    rec = {'label': r.get('label', ''), 'color': 'blue' if rcol == 'lightblue' else rcol,
           'difficulty': r.get('difficulty', ''), 'length_px': round(L, 1),
           'points': [[round(float(x), 2), round(float(y), 2)] for x, y in pts]}
    if rcol == 'lightblue':
        rec['trace_color'] = 'lightblue'
    if len(segs) > 1:
        rec['color_segments'] = segs
    return rec


def compare(a, b):
    """deviation of polyline a from b (each point of a to nearest point of b), and both ways max"""
    A, B = np.asarray(a, float), np.asarray(b, float)
    def d1(P, Q):
        out = []
        for i in range(0, len(P), 256):
            out.append(np.sqrt(((P[i:i + 256, None] - Q[None]) ** 2).sum(-1)).min(1))
        return np.concatenate(out)
    da, db = d1(A, B), d1(B, A)
    return max(da.max(), db.max()), da.mean(), len(A) == len(B) and float(np.abs(A - B).max())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('spec')
    ap.add_argument('--only', help='comma list of route keys')
    ap.add_argument('--section', help="spec section(s), comma list (default: 'routes' + every 'routes_*')")
    ap.add_argument('--out', help='traced output json (default /tmp/trace_multi/<resort>_traced.json)')
    ap.add_argument('--merge-new', action='store_true', help='add route keys missing from routes.json (never overwrites)')
    ap.add_argument('--quiet', action='store_true')
    a = ap.parse_args()
    root = os.path.dirname(os.path.abspath(a.spec))
    spec = json.load(open(a.spec))
    img = cv2.imread(os.path.join(root, spec['image']))
    fimg = fit_image(img, spec.get('fit_inpaint_red', False))
    secs = a.section.split(',') if a.section else [k for k in spec if k == 'routes' or k.startswith('routes_')]
    only = set(a.only.split(',')) if a.only else None
    dbp = os.path.join(root, 'routes.json')
    db = json.load(open(dbp)) if os.path.exists(dbp) else {'image': spec['image'], 'routes': {}}
    out = a.out or '/tmp/trace_multi/%s_traced.json' % os.path.basename(root)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    traced, wcache = {}, {}
    for sec in secs:
        for name, r in spec.get(sec, {}).items():
            if name.startswith('_') or not isinstance(r, dict) or 'strokes' not in r:
                continue
            if only and name not in only:
                continue
            print('[%s/%s] %d stroke(s)' % (sec, name, len(r['strokes'])))
            rec = trace_route_spec(img, fimg, spec, r, wcache, verbose=not a.quiet)
            traced[name] = rec
            if name in db['routes']:
                mx, mean, ex = compare(rec['points'], db['routes'][name]['points'])
                print('  vs routes.json: max %.3f px, mean %.3f px%s' % (mx, mean, ', identical' if ex == 0 else ''))
            else:
                print('  (new key, length %.1f px)' % rec['length_px'])
    json.dump({'image': spec['image'], 'routes': traced}, open(out, 'w'), ensure_ascii=False, indent=1)
    print('wrote', out)
    if a.merge_new:
        new = [k for k in traced if k not in db['routes']]
        for k in new:
            db['routes'][k] = traced[k]
        if new:
            json.dump(db, open(dbp, 'w'), ensure_ascii=False, indent=1)
        print('merged new keys into routes.json:', new or 'none')


if __name__ == '__main__':
    main()
