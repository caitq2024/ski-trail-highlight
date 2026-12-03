#!/usr/bin/env python3
"""Draw traced routes on the trail map so a person (or a vision model) can check them before rendering.

  route_check.py --resort aranya --routes "A5;A6_upper,A6_lower" [--out check/] [--zoom 4] [--crops 4]
  route_check.py --resort aranya --list            # list traced route keys with labels

Writes <out>/<resort>_overview.png (whole map, routes in red with START/END dots and numbered ticks every
~10 % of the length) and <out>/<resort>_<route>_<k>.png (zoomed crops along each route: start, middle part, end).
Open them and check that the red line sits on the map's own coloured line all the way, and that it starts and
ends where the user said. When in doubt, ask the user with the overview image instead of guessing.
"""
import argparse, json, os, sys
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from routelib import build_route  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--resort', required=True)
    ap.add_argument('--routes', help="';' separates trails, ',' chains segments (same syntax as render.py)")
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--out', default='route_check')
    ap.add_argument('--zoom', type=float, default=4.0)
    ap.add_argument('--crops', type=int, default=4, help='zoomed crops per trail')
    ap.add_argument('--max-side', type=int, default=2400, help='overview image longest side')
    a = ap.parse_args()
    rdir = os.path.join(os.environ.get('SKI_RESORTS_DIR') or os.path.join(SKILL, 'resorts'), a.resort)
    if not os.path.isdir(rdir):
        rdir = a.resort
    db = json.load(open(os.path.join(rdir, 'routes.json'), encoding='utf-8'))
    routes = db.get('routes', db)
    if a.list or not a.routes:
        for k, v in routes.items():
            print('%-28s %-10s %-6s %s' % (k, v.get('difficulty', ''), v.get('color', ''), v.get('label', '')))
        return
    rj = json.load(open(os.path.join(rdir, 'resort.json'), encoding='utf-8'))
    img = cv2.imread(os.path.join(rdir, rj.get('base', 'base.jpg')))
    if img is None:
        sys.exit('base map missing: run scripts/fetch_maps.py --resort %s' % a.resort)
    os.makedirs(a.out, exist_ok=True)
    over = img.copy()
    lw = max(2, int(round(rj.get('line_px', 6) * 0.35)))
    colors = [(0, 0, 255), (255, 0, 255), (0, 200, 255), (255, 120, 0), (0, 255, 0), (255, 255, 0)]
    trails = []
    for gi, grp in enumerate(a.routes.split(';')):
        keys = [k.strip() for k in grp.split(',') if k.strip()]
        miss = [k for k in keys if k not in routes]
        if miss:
            sys.exit('unknown route key(s) %s; use --list' % miss)
        pts, _ = build_route({"routes": routes}, keys, step=1.0)
        trails.append((grp, pts, colors[gi % len(colors)]))
        P = np.round(pts).astype(np.int32)
        cv2.polylines(over, [P.reshape(-1, 1, 2)], False, colors[gi % len(colors)], lw, cv2.LINE_AA)
        cv2.circle(over, tuple(P[0]), lw * 4, (0, 255, 0), 2, cv2.LINE_AA)
        cv2.circle(over, tuple(P[-1]), lw * 4, (0, 0, 0), 2, cv2.LINE_AA)
        for t in range(1, 10):
            q = P[int(len(P) * t / 10)]
            cv2.putText(over, str(t), (int(q[0]) + 6, int(q[1]) - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5 + lw * 0.1,
                        colors[gi % len(colors)], 2, cv2.LINE_AA)
        cv2.putText(over, 'S %s' % grp, (int(P[0][0]) + 10, int(P[0][1]) + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 160, 0), 2)
    s = min(1.0, a.max_side / max(over.shape[:2]))
    ov = cv2.resize(over, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else over
    p = os.path.join(a.out, '%s_overview.png' % a.resort)
    cv2.imwrite(p, ov)
    print('wrote', p)
    half = 60
    for grp, pts, col in trails:
        n = len(pts)
        idx = [0] + [int(n * (k + 1) / (a.crops - 1)) - 1 for k in range(a.crops - 2)] + [n - 1] if a.crops > 1 else [0]
        for k, i in enumerate(idx):
            cx, cy = pts[i]
            x0, y0 = int(max(0, cx - half)), int(max(0, cy - half))
            x1, y1 = int(min(img.shape[1], cx + half)), int(min(img.shape[0], cy + half))
            crop = cv2.resize(img[y0:y1, x0:x1], None, fx=a.zoom, fy=a.zoom, interpolation=cv2.INTER_NEAREST)
            sel = pts[(pts[:, 0] >= x0 - 2) & (pts[:, 0] <= x1 + 2) & (pts[:, 1] >= y0 - 2) & (pts[:, 1] <= y1 + 2)]
            Q = np.round((sel - [x0, y0]) * a.zoom).astype(np.int32)
            if len(Q) > 1:
                cv2.polylines(crop, [Q.reshape(-1, 1, 2)], False, col, 1, cv2.LINE_AA)
            name = grp.replace(',', '+').replace('/', '_')
            p = os.path.join(a.out, '%s_%s_%d.png' % (a.resort, name, k))
            cv2.imwrite(p, crop)
            print('wrote', p, '(at %d%% of the trail, x%.0f)' % (round(100 * i / max(1, n - 1)), a.zoom))


if __name__ == '__main__':
    main()
