#!/usr/bin/env python3
"""Semi-automatic trail tracing on a resort trail map.

Workflow (human/VLM in the loop):
  1. Look at the map (Read tool / zoomed crops) and write rough guide points for each
     *stroke* of a trail into a spec JSON (order = skiing direction, top -> bottom).
     A trail may consist of several strokes when the map draws it in pieces
     (e.g. a direction arrow breaks the line, or the line jogs sideways).
  2. This script snaps every stroke onto the real line centre: colour-gated darkness
     profile sampled along the normal (sub-pixel), outlier rejection (arrowheads,
     labels, circles, crossing lift lines), robust polynomial fit of the normal offset.
  3. Strokes of one trail are joined with tangent-matched cubic bridges, resampled to
     uniform arc length and stored in routes.json under the trail name.
  4. A check image (map + red trace) and 8x zoom crops are written; LOOK at them and
     adjust guide points / degrees until the red line sits on the colour line everywhere.

Spec JSON:
{
  "image": "base.jpg",                      # relative to spec file
  "routes": {
    "A6_upper": {"color": "blue", "label": "A6 风谷 Whisper Valley (upper)",
       "strokes": [ {"guide": [[845.5,130.5],[789,242]], "deg": 1, "pin_start": true},
                    {"guide": [[779,258],[707,379]], "deg": 1} ]},
    ...
  }
}
Colour presets: blue (intermediate), green (beginner), black (advanced), red, orange.

Usage:
  trace_route.py resorts/aranya/trace_spec.json            # -> routes.json + check imgs
  trace_route.py spec.json --only A5 --check-dir /tmp/chk
"""
import argparse, json, os, sys
import numpy as np, cv2
from scipy.ndimage import map_coordinates

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from routelib import bridge, resample, join_polylines  # noqa: E402

PRESETS = {
    # gate(b,g,r) -> bool mask of "this colour", weight = darkness inside gate
    'blue':   lambda b, g, r: (b - r) > 25,
    'green':  lambda b, g, r: (g - r) > 25,
    'black':  lambda b, g, r: (np.abs(b - r) < 25) & (np.abs(g - r) < 25) & ((b + g + r) / 3 < 110),
    'red':    lambda b, g, r: (r - b) > 60,
    'orange': lambda b, g, r: ((r - b) > 60) & (g > 80),
}


def weight_map(img, color):
    b, g, r = [img[:, :, i].astype(np.float32) for i in range(3)]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    gate = PRESETS[color](b, g, r)
    if color == 'black':
        return np.clip(140 - lum, 0, None) * gate
    return np.clip(215 - lum, 0, None) * gate


def fit_stroke(W, guide, deg=1, half=6.0, iters=4, verbose=True):
    """Fit the line centre near a guide polyline. Returns Nx2 points (1px spacing)."""
    G = resample(np.array(guide, float), 1.0)
    # parametrise by arc length along the guide; fit normal offset(u)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=1))]
    u = d / d[-1]
    t = np.gradient(G, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    n = np.c_[t[:, 1], -t[:, 0]]
    offs = np.arange(-half, half + 1e-6, 0.25)
    coef = np.zeros(deg + 1)
    for k in range(iters):
        base = np.polyval(coef, u)
        X = G[:, 0:1] + n[:, 0:1] * (base[:, None] + offs)
        Y = G[:, 1:2] + n[:, 1:2] * (base[:, None] + offs)
        w = map_coordinates(W, [Y, X], order=1, mode='constant')
        tot = w.sum(1)
        mu = (w * offs).sum(1) / np.maximum(tot, 1e-6)
        sd = np.sqrt((w * (offs - mu[:, None]) ** 2).sum(1) / np.maximum(tot, 1e-6))
        ok = tot > np.percentile(tot, 20) * 0.5
        if ok.sum() < 5:
            raise RuntimeError('stroke not found near guide %s' % guide)
        ok &= sd < np.median(sd[ok]) * 1.25          # wide = arrowhead/circle/label
        ok &= np.abs(mu) < half * 0.6
        obs = base + mu
        for _ in range(3):                             # robust refit
            coef = np.polyfit(u[ok], obs[ok], deg)
            res = obs - np.polyval(coef, u)
            s = max(0.35, 2.5 * res[ok].std())
            ok &= np.abs(res) < s
        if verbose:
            print('    iter %d: used %d/%d samples, resid sd %.2fpx, mean|corr| %.2fpx'
                  % (k, ok.sum(), len(u), res[ok].std(), np.abs(mu[ok]).mean()))
    off = np.polyval(coef, u)
    return G + n * off[:, None]


def check_images(img, routes, out_png, crop_dir=None, crops=8):
    S = 4
    big = cv2.resize(img, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC)
    for pts in routes.values():
        p = ((((np.array(pts) + 0.5) * S) - 0.5) * 16).astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(big, [p], False, (0, 0, 255), 8, cv2.LINE_AA, shift=4)
    small = cv2.resize(big, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_AREA)
    cv2.imwrite(out_png, small)
    if crop_dir:
        os.makedirs(crop_dir, exist_ok=True)
        Z = 8
        for name, pts in routes.items():
            pts = np.array(pts)
            for i, c in enumerate(np.linspace(0, len(pts) - 1, crops).astype(int)):
                cx, cy = pts[c]
                x0, y0 = int(max(0, cx - 40)), int(max(0, cy - 40))
                x1, y1 = min(img.shape[1], x0 + 80), min(img.shape[0], y0 + 80)
                cr = cv2.resize(img[y0:y1, x0:x1], None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST)
                p = (((pts - [x0, y0] + 0.5) * Z - 0.5) * 16).astype(np.int32).reshape(-1, 1, 2)
                cv2.polylines(cr, [p], False, (0, 0, 255), 2, cv2.LINE_AA, shift=4)
                cv2.imwrite(os.path.join(crop_dir, '%s_%02d.png' % (name, i)), cr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('spec')
    ap.add_argument('--out', help='routes.json (default: next to spec)')
    ap.add_argument('--only', help='comma list of route names to (re)trace')
    ap.add_argument('--check', help='check png (default: <spec dir>/route_check.png)')
    ap.add_argument('--check-dir', default='/tmp/ski_trace_check', help='8x zoom crops dir')
    a = ap.parse_args()
    root = os.path.dirname(os.path.abspath(a.spec))
    spec = json.load(open(a.spec))
    img = cv2.imread(os.path.join(root, spec['image']))
    out = a.out or os.path.join(root, 'routes.json')
    db = json.load(open(out)) if os.path.exists(out) else {'image': spec['image'], 'routes': {}}
    only = set(a.only.split(',')) if a.only else None
    wcache = {}
    for name, r in spec['routes'].items():
        if only and name not in only:
            continue
        col = r.get('color', 'blue')
        W = wcache.setdefault(col, weight_map(img, col))
        print('[%s] %d stroke(s), colour=%s' % (name, len(r['strokes']), col))
        polys = []
        for st in r['strokes']:
            p = fit_stroke(W, st['guide'], st.get('deg', 1), st.get('half', 6.0))
            if st.get('pin_start'):
                p[0] = st['guide'][0]
            if st.get('pin_end'):
                p[-1] = st['guide'][-1]
            polys.append(p)
        pts = resample(join_polylines(polys), 2.0)
        db['routes'][name] = {'label': r.get('label', name), 'color': col,
                              'difficulty': r.get('difficulty', ''),
                              'length_px': round(float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()), 1),
                              'points': [[round(float(x), 2), round(float(y), 2)] for x, y in pts]}
    json.dump(db, open(out, 'w'), ensure_ascii=False, indent=1)
    print('wrote', out)
    chk = a.check or os.path.join(root, 'route_check.png')
    sel = {k: v['points'] for k, v in db['routes'].items() if not only or k in only}
    check_images(img, sel, chk, a.check_dir)
    print('wrote', chk, 'and zoom crops in', a.check_dir, '-> inspect them!')


if __name__ == '__main__':
    main()
