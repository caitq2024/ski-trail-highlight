#!/usr/bin/env python3
"""Ski-trail highlight renderer: dim/desaturate map -> glowing stroke drawn top->bottom with a
traveling light -> breathing glow + kinetic text card. Pure function of t (renderAt), numpy/OpenCV,
frames piped to ffmpeg.

Example:
  render.py --resort aranya --routes A6_upper,A5 \
     --title "风谷 → 流光" --subtitle "A6 Whisper Valley · A5 Lost Hours｜阿那亚·崇礼" \
     --tag "今日路线 · 中级" --out /tmp/out.mp4 [--aspect 9:16] [--duration 8] [--stills 1.9,3.5,7]
"""
import argparse, json, os, re, sys, subprocess, math, multiprocessing as mp
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from routelib import build_route  # noqa: E402

import fontutil  # noqa: E402
FONT_BOLD, FONT_REG, FONT_MONO = fontutil.FONT_BOLD, fontutil.FONT_REG, fontutil.FONT_MONO

DIFF_COLORS = {'初级': (60, 175, 80), '中级': (20, 80, 165), '高级': (20, 20, 20), '': (20, 80, 165)}
# Difficulty symbol = the map's own legend symbol. Maps differ (阿那亚: 黑=高级; 延庆: 红■=高级, 黑☆=专家),
# so a resort can override per difficulty in resort.json "difficulty_symbols":
#   {"专家": {"color": "#141414", "star": true, "lift": false}}
# color = RGB hex; star = white star inside the square; lift = mix towards light blue so dark colours read on glass
# (v0.1 behaviour, default true).
DIFF_DEFAULT = {'专家': {'color': '#141414', 'star': True, 'lift': False}}
TAG_PLACEHOLDERS = '◆■★☆◇□●○'   # a trailing symbol in --tag is replaced by the drawn difficulty symbol

# Colour themes (RGB hex). core = line core, glow = inner glow (also card accents, HUD rings),
# bloom = wide outer bloom, accent = kicker text. Priority: CLI flag > resort.json "style" > --theme preset.
THEMES = {
    'cyan': {'core': '#F2FFFF', 'glow': '#5FE6FF', 'bloom': '#2F8CFF', 'accent': '#78EBFF'},   # v0.1 aranya look
    # red: 红白芯 + 红色内辉光 + 洋红/深红 bloom; gains pushed so it reads above a map's own red (高级) lines
    'red':  {'core': '#FFE0D8', 'glow': '#FF2020', 'bloom': '#C8004A', 'accent': '#FF9C9C',
             'glow_gain': 1.3, 'bloom_gain': 1.9},
    'gold': {'core': '#FFFBEA', 'glow': '#FFC23A', 'bloom': '#FF7A1A', 'accent': '#FFD98A'},
    # green_v01: the v0.2 green preset (neon, white-dominated core), kept reachable unchanged
    'green_v01': {'core': '#F2FFF4', 'glow': '#4CFF7A', 'bloom': '#00B86B', 'accent': '#9CFFB4'},
    # green (v1.0.2, 作者的 入门道合集; tuned like lightblue/purple): pale mint core + soft fresh-green inner glow +
    # deeper leaf-green bloom; wider core + gains so it reads above the maps' own green (初级) lines; tinted text/glass
    'green': {'core': '#F1FFF3', 'glow': '#86EE9C', 'bloom': '#3DBA6E', 'accent': '#AEF2BF',
              'sub': '#E2F4E6', 'tagc': '#C5EBCE', 'glass': '#0D2216', 'lift': '#C9F3D3',
              'glow_gain': 1.5, 'bloom_gain': 1.45, 'width': 1.4},
    # purple (v0.3, 双板中级以上练活合集): 亮紫白芯 + 紫色内辉光 + 紫罗兰/品红 bloom. Also tints subtitle, tag,
    # glass card and HUD pills (sub/tag/glass keys; themes without them keep the v0.1 cold-white text and blue glass).
    'purple': {'core': '#FBF0FF', 'glow': '#B061FF', 'bloom': '#C42BD9', 'accent': '#D8B4FF',
               'sub': '#E6DCF5', 'tagc': '#D9C4F5', 'glass': '#1C0A2C', 'lift': '#D2B4FF',
               'glow_gain': 1.35, 'bloom_gain': 1.9},
    # lightblue (v0.4, 作者的 浅蓝合集): pale ice core + light sky-blue inner glow + soft cyan-blue bloom. Paler/softer and
    # less green than cyan (v0.1); a slightly wider core so it reads above the map's own dark-blue (中级) lines.
    'lightblue': {'core': '#EEF6FF', 'glow': '#8EC2FF', 'bloom': '#6FA8F5', 'accent': '#B8D9FF',
                  'sub': '#E4EEFA', 'tagc': '#C9DEF7', 'glass': '#101C30', 'lift': '#CFE3FF',
                  'glow_gain': 1.55, 'bloom_gain': 1.45, 'width': 1.35},
    # hard (v1.2, 「当前感觉有难度的」合集): hot white-red core + deep red glow + near-black crimson bloom; ember accent,
    # charcoal-red glass. Distinct from purple (magenta) and brighter than a map's own red (高级) / black lines.
    'hard': {'core': '#FFF1EC', 'glow': '#FF3B30', 'bloom': '#8A0A16', 'accent': '#FF8A7A',
             'sub': '#F2DEDA', 'tagc': '#E9C4BE', 'glass': '#1E0A0B', 'lift': '#FFB4A8',
             'glow_gain': 1.4, 'bloom_gain': 1.7, 'width': 1.35},
    # meh (v1.2, 「不喜欢的」合集, reads as 不推荐): cold steel-grey core and glow, slate bloom, muted text, grey glass;
    # still clearly brighter than the dimmed map so the trail stays legible.
    'meh': {'core': '#DCE2E8', 'glow': '#8C98A4', 'bloom': '#4A5561', 'accent': '#B7C2CC',
            'sub': '#D9DEE3', 'tagc': '#B9C1C9', 'glass': '#14181D', 'lift': '#C9D1D9',
            'glow_gain': 1.2, 'bloom_gain': 1.1, 'width': 1.3},
}
THEMES['light-blue'] = THEMES['lightblue']


# ---------------------------------------------------------------- easing
def clamp01(x): return max(0.0, min(1.0, x))
def ease_io_cubic(x): x = clamp01(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def ease_out_cubic(x): x = clamp01(x); return 1 - (1 - x) ** 3
def ease_io_sine(x): x = clamp01(x); return -(math.cos(math.pi * x) - 1) / 2
def ease_out_expo(x): x = clamp01(x); return 1 if x >= 1 else 1 - 2 ** (-10 * x)
def seg(t, a, b): return clamp01((t - a) / (b - a))
def lerp(a, b, k): return a + (b - a) * k


def hex2bgr(h):
    h = h.lstrip('#'); r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return np.array([b, g, r], np.float32) / 255.0


class Trail:
    """One highlighted trail of a multi-route page (v0.3): a polyline in base-image px + its own timing."""
    def __init__(self, pts, keys, name, diff):
        self.route, self.keys, self.name, self.diff = pts, keys, name, diff
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        self.cum, self.L = d, d[-1]
        self.t0 = self.t1 = 0.0
        self.instant = False

    def progress(self, t):
        if self.instant:              # --reveal all: whole trail at once
            return 1.0 if t >= self.t0 else 0.0
        return ease_io_sine(seg(t, self.t0, self.t1))

    def at_s(self, s):
        s = np.clip(s, 0, self.L)
        return np.array([np.interp(s, self.cum, self.route[:, 0]), np.interp(s, self.cum, self.route[:, 1])])

    def partial_route(self, s1, s0=0.0):
        i0 = np.searchsorted(self.cum, s0); i1 = np.searchsorted(self.cum, s1)
        P = self.route[i0:i1]
        if s1 > 0:
            P = np.vstack([self.at_s(s0)[None], P, self.at_s(s1)[None]]) if len(P) else np.vstack([self.at_s(s0), self.at_s(s1)])
        return P


# ---------------------------------------------------------------- setup (per process)
class Film:
    def __init__(self, a):
        self.a = a
        self.tech = getattr(a, 'style', 'default') == 'tech'     # v1.6 --style tech (HUD / FUI skin)
        self._tov = None
        self.W, self.H = (1920, 1080) if a.aspect == '16:9' else (1080, 1920)
        self.vertical = a.aspect == '9:16'
        # resort id under the skill wins; a path is used only if no such id exists (cwd may contain same-named dirs)
        rdir = os.path.join(SKILL, 'resorts', a.resort)
        if not os.path.isfile(os.path.join(rdir, 'resort.json')) and os.path.isdir(a.resort):
            rdir = a.resort
        self.res = json.load(open(os.path.join(rdir, 'resort.json')))
        self.rdir = rdir
        self._resolve_style(a)
        db = json.load(open(os.path.join(rdir, 'routes.json')))
        img = cv2.imread(os.path.join(rdir, self.res['base']))
        if img is None:
            sys.exit('base map not found: %s\n  The trail maps are not shipped with this repo (copyright). Download it first:\n'
                     '  python3 %s/scripts/fetch_maps.py --resort %s' % (os.path.join(rdir, self.res['base']), SKILL,
                                                                     os.path.basename(os.path.normpath(rdir))))
        x0, y0, x1, y1 = self.res.get('crop') or [0, 0, img.shape[1], img.shape[0]]
        img = img[y0:y1, x0:x1].copy()
        for (cx0, cy0, cx1, cy1) in self.res.get('cover', []):     # frosted cover (watermarks)
            reg = img[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
            img[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0] = cv2.GaussianBlur(reg, (0, 0), 25)
        self.img = img.astype(np.float32) / 255.0
        self.iw, self.ih = img.shape[1], img.shape[0]
        self.u = float(self.res.get('line_px', 6.0)) / 6.0    # map-px unit (1.0 = map whose trail lines are 6px wide)
        self.D = a.duration
        self._pace_setup(a)
        groups = [g.strip() for g in a.routes.split(';') if g.strip()]
        self.multi = bool(a.multi) or len(groups) > 1 or a.reveal == 'all'   # reveal all uses the multi-route HUD
        if not self.multi:
            names = groups[0].split(',')
            pts, self.spans = build_route(db, names, step=1.0 * self.u)
            self.route = pts - [x0, y0]
            self.diff = a.difficulty or db['routes'][names[0]].get('difficulty', '中级')
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.route, axis=0), axis=1))]
            self.cum, self.L = d, d[-1]
            self.trails = []
        else:
            tags = [n.strip() for n in a.names.replace('，', ',').split(',')] if a.names else []
            self.trails = []
            for i, g in enumerate(groups):
                keys = [k.strip() for k in g.split(',') if k.strip()]
                pts, _ = build_route(db, keys, step=1.0 * self.u)
                nm = tags[i] if i < len(tags) and tags[i] else '+'.join(keys)
                if a.names and i < len(tags) and tags[i] == '' and a.empty_name_hides:
                    nm = None      # v1.2.1: explicitly empty name in --names -> this trail gets no name tag
                df = db['routes'][keys[0]].get('difficulty', '中级')
                self.trails.append(Trail(pts - [x0, y0], keys, nm, df))
            self.diff = a.difficulty or self.trails[0].diff
            self.route = np.vstack([tr.route for tr in self.trails])     # union, for framing only
            self.cum, self.L = self.trails[0].cum, self.trails[0].L
            self._timing_multi()
            # text/edge density of the base map (to keep name tags off the map's own labels); integral image
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            ed = cv2.Canny(gray, 60, 160).astype(np.float32) / 255.0
            self.edge_ii = cv2.integral(ed)
        # anti bleed-through (v0.3): locally darken the map under the drawn line before glowing
        if a.underdim is None:
            a.underdim = 1.0 if self.multi else 0.0
        # blurred, darkened backdrop for frame padding
        small = cv2.resize(img, (self.iw // 4, self.ih // 4), interpolation=cv2.INTER_AREA)
        self.bg = cv2.GaussianBlur(small, (0, 0), 10).astype(np.float32) / 255.0 * 0.8
        # feathered alpha so image edges melt into the backdrop
        al = np.ones((self.ih, self.iw), np.float32)
        f = int(90 * self.u)
        ramp = np.linspace(0, 1, f, dtype=np.float32) ** 1.5
        al[:, :f] *= ramp[None]; al[:, -f:] *= ramp[::-1][None]
        al[:f, :] *= ramp[:, None]; al[-f:, :] *= ramp[::-1][:, None]
        self.alpha = al
        self.c_core = hex2bgr(a.core_color); self.c_glow = hex2bgr(a.glow_color); self.c_bloom = hex2bgr(a.bloom_color)
        self._route_themes(a)
        self.D = a.duration
        if not a.kicker:
            a.kicker = '%s · TRAIL HIGHLIGHT' % self.res.get('name_en', '')
        self._layout()
        self._text_layers()
        if self.multi:
            self._layout_hold_multi()
            self._place_tags()

    def _resolve_style(self, a):
        """Fill None CLI style args from resort.json "style" and the theme preset (CLI wins)."""
        st = self.res.get('style', {})
        theme = a.theme or st.get('theme', 'cyan')
        if theme not in THEMES:
            sys.exit('unknown theme %r (have: %s)' % (theme, ', '.join(THEMES)))
        th = THEMES[theme]
        for k in ('core', 'glow', 'bloom', 'accent'):
            att = k + '_color'
            if getattr(a, att) is None:
                setattr(a, att, st.get(att, th[k]))
        for k, dflt in (('width', 1.0), ('fill', None), ('dim', 1.0), ('spot', 1.0), ('glow_gain', 1.0), ('bloom_gain', 1.0)):
            if getattr(a, k) is None:
                setattr(a, k, st.get(k, th.get(k, dflt)))
        for k, att in (('sub', 'sub_color'), ('tagc', 'tag_color'), ('glass', 'glass_color')):
            if getattr(a, att) is None:
                setattr(a, att, st.get(att, th.get(k)))
        # None = v0.1 values (kept bit-identical for cyan/red/gold/green_v01)
        self.rgb_sub = tuple(int(round(v * 255)) for v in hex2bgr(a.sub_color)[::-1]) if a.sub_color else (214, 228, 240)
        self.rgb_tag = tuple(int(round(v * 255)) for v in hex2bgr(a.tag_color)[::-1]) if a.tag_color else (190, 222, 245)
        self.glass_tint = hex2bgr(a.glass_color) if a.glass_color else np.float32([0.16, 0.09, 0.04])
        self.pill_tint = hex2bgr(a.glass_color) * 0.875 if a.glass_color else np.float32([0.14, 0.08, 0.04])
        if a.start_label is None: a.start_label = st.get('start_label', 'START  山顶')
        if a.end_label is None: a.end_label = st.get('end_label', 'FINISH  雪具大厅')
        if not a.kicker and st.get('kicker'): a.kicker = st['kicker']
        # difficulty square lift colour: theme's own (purple: lavender) or the v0.1 light blue
        self.sym_lift = hex2bgr(th['lift']) if 'lift' in th else np.float32([1.0, 0.75, 0.35])
        syms = dict(DIFF_DEFAULT); syms.update(self.res.get('difficulty_symbols', {}))
        self.diff_syms = syms

    # -------------------------------------------------- timing (brief: 0-1 push, 1-2 dim, 2-5 draw, 5-8 hold)
    def _pace_setup(self, a):
        """v0.4 pacing. The timeline is authored on an 8 s axis (push 0-1.2, dim 1-2, draw 2-5, card 5.3-7.05, end 8).
        speed 1 = legacy: authored time * D/8 (v0.1-v0.3, bit-identical). speed S > 1 (default 3, author's pick 2026-12-02):
        piecewise-linear map, draw window 3/S s, intro 1 s, card build 0.8 s, then >= 1.8 s fully visible hold."""
        S = a.speed
        if a.reveal == 'all':
            # v0.4.1 all-at-once page (~3 s): push+dim 0-0.7, every trail lights up at ~0.6 (0.4 s fade + one bloom
            # pulse), card 1.1-1.7, fully visible hold 1.7-3.0
            self.legacy = False
            keys = [(0.0, 0.0), (1.0, 0.3), (2.0, 0.7), (5.0, 1.0), (5.3, 1.1), (7.05, 1.7), (8.0, 3.0)]
            k = self.D / keys[-1][1]
            self._ka = np.array([p[0] for p in keys]); self._kr = np.array([p[1] for p in keys]) * k
            self.sec = 0.6 * k
            self.qs = 0.45
            return
        self.legacy = (S == 1)
        if self.legacy:
            self.sec = self.D / 8.0          # real seconds per authored second (draw-window scale)
            self.qs = 1.0                    # scale of the few absolute-second micro timings (glyph stagger, flashes)
            return
        dw = 3.0 / S
        ex = getattr(a, 'note_extra', 0.0)   # v1.5: longer final hold on pages with 优点/缺点 (note flash)
        keys = [(0.0, 0.0), (1.0, 0.55), (2.0, 1.0), (5.0, 1.0 + dw), (5.3, 1.2 + dw), (7.05, 2.0 + dw), (8.0, 4.0 + dw + ex)]
        k = self.D / keys[-1][1]            # --duration stretches the whole fast timeline
        self._ka = np.array([p[0] for p in keys]); self._kr = np.array([p[1] for p in keys]) * k
        self.sec = dw * k / 3.0
        self.qs = 0.6

    def T(self, x):  # times authored for an 8 s film, mapped to real time
        if self.legacy:
            return x * self.D / 8.0
        return float(np.interp(x, self._ka, self._kr))

    def _timing_multi(self):
        """Staggered strokes inside the 2-5 s draw window: trail i starts i*stagger later, all have the same
        draw time, the last one ends at T(5). If the window is too short the stagger is compressed."""
        n = len(self.trails)
        if self.a.reveal == 'all':
            self.t_on = self.T(1.85)
            for tr in self.trails:
                tr.instant = True
                tr.t0 = self.t_on                 # lit (fading in over 0.4 s)
                tr.t1 = self.t_on + 0.25 * self.sec / 0.6   # 'arrival': bloom pulse, end ring, name tag
            self.stagger_eff = 0.0
            return
        win = self.T(5.0) - self.T(2.0)
        st = (self.a.stagger if self.legacy else self.a.stagger * self.sec) if n > 1 else 0.0
        dmin = 0.45 * win
        if win - (n - 1) * st < dmin:
            st = (win - dmin) / (n - 1)
        dur = win - (n - 1) * st
        Lmax = max(tr.L for tr in self.trails)
        for i, tr in enumerate(self.trails):
            tr.t0 = self.T(2.0) + i * st
            if self.a.pace_by == 'length':
                # v0.5: same px/s for every trail (longest uses the full slot) -> trails sharing a section with
                # --stagger 0 move as one dot until they split
                tr.t1 = tr.t0 + max(0.3 * win, dur * tr.L / Lmax)
            else:
                tr.t1 = tr.t0 + dur
        self.stagger_eff = st

    def progress(self, t):
        return ease_io_sine(seg(t, self.T(2.0), self.T(5.0)))

    def at_s(self, s):
        s = np.clip(s, 0, self.L)
        return np.array([np.interp(s, self.cum, self.route[:, 0]), np.interp(s, self.cum, self.route[:, 1])])

    # -------------------------------------------------- camera
    def _layout(self):
        W, H = self.W, self.H
        rb0, rb1 = self.route.min(0), self.route.max(0)
        self.rc = (rb0 + rb1) / 2
        rw, rh = rb1 - rb0 + 60 * self.u
        self.z_full = min(W / self.iw, H / self.ih) if not self.vertical else W / self.iw
        self.c_full = np.array([self.iw / 2, self.ih / 2])
        rw0, rh0 = np.maximum(rb1 - rb0, 1.0)
        if not self.vertical:
            self.z_route = min(H * 0.86 / rh, W * 0.5 / rw)
            self.scr_draw = np.array([W * 0.47, H * 0.5])     # where route centre sits while drawing
            self.scr_hold = np.array([W * 0.33, H * 0.5])     # shifted left for the text card
            self.card_box = (int(W * 0.585), int(H * 0.29), int(W * 0.945), None)
        else:
            self.z_route = min(W * 0.9 / rw, H * 0.6 / rh)
            self.scr_draw = np.array([W * 0.5, H * 0.44])
            self.scr_hold = np.array([W * 0.5, H * 0.36])
            self.card_box = (int(W * 0.07), int(H * 0.70), int(W * 0.93), None)
        if self.a.fill:   # short segment: route bbox fills ~fill of the frame (limiting dimension)
            self.z_route = self.a.fill * min(W / rw0, H / rh0)
        if self.multi:
            # v0.3 auto framing: union bbox of all trails + margin on each side, centred while drawing
            m = self.a.margin if self.a.margin is not None else 0.18
            ext = np.maximum(rb1 - rb0, 40 * self.u) * (1 + 2 * m)
            self.z_route = min(W / ext[0], H / ext[1])
            if self.a.fill:
                self.z_route = self.a.fill * min(W / rw0, H / rh0)
            self.scr_draw = np.array([W * 0.5, H * 0.5])
            self.margin_eff = m
        elif self.a.margin is not None:   # single route, explicit margin: same bbox+margin fit (v0.1 layout otherwise)
            ext = np.maximum(rb1 - rb0, 40 * self.u) * (1 + 2 * self.a.margin)
            zm = min(H / ext[1], W * 0.5 / ext[0]) if not self.vertical else min(W / ext[0], H * 0.6 / ext[1])
            self.z_route = zm
        # big zoom ratios (short segments) zoom in log-space around a fixed point instead of linear z
        self.log_zoom = self.z_route / self.z_full > 2.5
        self.z_hold = self.z_route

    def _card_candidates(self):
        """Possible text-card rects (x0,y0,x1,y1), in order of preference."""
        W, H = self.W, self.H
        x0, y0, x1, y1 = self.card
        cw, ch = x1 - x0, y1 - y0
        if not self.vertical:
            ys = [y0, int(H * 0.07), int(H * 0.93) - ch]
            out = []
            for yy in ys:
                out.append(((x0, yy, x1, yy + ch), 1))            # right
                out.append(((W - x1, yy, W - x0, yy + ch), -1))   # mirrored left
            return out
        return [((x0, y0, x1, y1), 1), ((x0, int(H * 0.06), x1, int(H * 0.06) + ch), 1)]

    def _layout_hold_multi(self):
        """Pick card position + hold camera (zoom, screen point of the bbox centre) so that no trail (plus glow pad)
        lies under the card and the margin box stays in frame. Highest zoom wins; ties -> card preference,
        then the smallest camera move from the drawing framing."""
        W, H = self.W, self.H
        P = self.route[:: max(1, len(self.route) // 600)] - self.rc
        b0, b1 = self.route.min(0) - self.rc, self.route.max(0) - self.rc
        m = self.margin_eff * 0.6           # hold framing may use a bit less margin than the draw framing
        size = np.maximum(b1 - b0, 40 * self.u)
        mb0, mb1 = b0 - size * m, b1 + size * m
        pad = 34.0
        cands = self._card_candidates()
        gx, gy = np.meshgrid(np.linspace(0.12 * W, 0.88 * W, 39), np.linspace(0.12 * H, 0.88 * H, 39))
        pos = np.c_[gx.ravel(), gy.ravel()]
        best = None
        for zk in np.arange(1.0, 0.39, -0.025):
            z = self.z_route * zk
            zz = z * 1.02                     # hold creep
            # margin box inside frame
            okf = ((pos[:, 0] + mb0[0] * zz >= 0) & (pos[:, 0] + mb1[0] * zz <= W) &
                   (pos[:, 1] + mb0[1] * zz >= 0) & (pos[:, 1] + mb1[1] * zz <= H))
            if not okf.any():
                continue
            S = pos[okf][:, None, :] + P[None] * zz          # (npos, npts, 2)
            for ci, ((cx0, cy0, cx1, cy1), side) in enumerate(cands):
                inside = ((S[..., 0] > cx0 - pad) & (S[..., 0] < cx1 + pad) &
                          (S[..., 1] > cy0 - pad) & (S[..., 1] < cy1 + pad)).any(1)
                ok = ~inside
                if ok.any():
                    pp = pos[okf][ok]
                    dist = np.linalg.norm(pp - self.scr_draw, axis=1)
                    j = int(np.argmin(dist))
                    cand = (ci, float(dist[j]), z, pp[j], cands[ci])
                    if best is None or cand[:2] < best[:2]:
                        best = cand
            if best is not None:
                break
        if best is None:      # give up: default card, fit everything
            best = (0, 0.0, self.z_route * 0.4, np.array([W * 0.33, H * 0.5]), cands[0])
        _, _, z, sp, (rect, side) = best
        self.z_hold, self.scr_hold = z, np.asarray(sp, float)
        self.card, self.card_side = rect, side

    # -------------------------------------------------- name tags (multi mode)
    # -------------------------------------------------- v1.4 per-route themes
    def _route_themes(self, a):
        """--route-themes 'purple,lightblue' (aligned with the ';' groups; '' or '-' = page theme): each trail's line,
        glow, bloom, light dot, rings, name-tag accents and gains follow its own theme preset. The text card, kicker
        and HUD glass keep the page theme. Without the flag nothing changes (theme_groups = None)."""
        self.theme_groups = None
        if not a.route_themes or not self.multi:
            return
        names = [x.strip() for x in a.route_themes.split(',')]
        page = {'core': self.c_core, 'glow': self.c_glow, 'bloom': self.c_bloom, 'accent': a.accent_color,
                'glow_gain': a.glow_gain, 'bloom_gain': a.bloom_gain, 'key': None}
        groups = {}
        for i, tr in enumerate(self.trails):
            nm = names[i] if i < len(names) else ''
            if nm in ('', '-'):
                cols = page
            else:
                if nm not in THEMES:
                    sys.exit('unknown route theme %r' % nm)
                th = THEMES[nm]
                cols = {'core': hex2bgr(th['core']), 'glow': hex2bgr(th['glow']), 'bloom': hex2bgr(th['bloom']),
                        'accent': th['accent'], 'glow_gain': th.get('glow_gain', 1.0), 'bloom_gain': th.get('bloom_gain', 1.0),
                        'key': nm}
            tr.cols = cols
            groups.setdefault(cols['key'], (cols, []))[1].append(i)
        self.theme_groups = list(groups.values())

    def _swap_cols(self, cols):
        old = (self.c_core, self.c_glow, self.c_bloom, self.a.glow_gain, self.a.bloom_gain)
        self.c_core, self.c_glow, self.c_bloom = cols['core'], cols['glow'], cols['bloom']
        self.a.glow_gain, self.a.bloom_gain = cols['glow_gain'], cols['bloom_gain']
        return old

    def _restore_cols(self, old):
        self.c_core, self.c_glow, self.c_bloom, self.a.glow_gain, self.a.bloom_gain = old

    # -------------------------------------------------- v1.2 official slope labels
    def _slope_cfg(self):
        """resort.json "slopes" (or --slope-map JSON): {"trails_file": "trails.json", "match": "name_cn",
        "format": "{avg_max_slope}", "routes": {route_key: trail | [trail, ...] | null}}. format placeholders are
        (dotted) fields of the trails.json entry; a missing / null / '/' field -> no label (never invented)."""
        if getattr(self, '_slopes', None) is not None:
            return self._slopes
        self._slopes = {}
        if self.a.slope == 'off':
            return self._slopes
        cfg = json.load(open(self.a.slope_map)) if self.a.slope_map else self.res.get('slopes')
        if not cfg:
            return self._slopes
        tj = json.load(open(os.path.join(self.rdir, cfg.get('trails_file', 'trails.json'))))
        trails = tj.get('trails', tj) if isinstance(tj, dict) else tj
        match = cfg.get('match', 'name_cn')
        fmt = cfg['format']

        def field(t, path):
            v = t
            for k in path.split('.'):
                v = v.get(k) if isinstance(v, dict) else None
            if v is None or (isinstance(v, str) and v.strip() in ('', '/', '-', '—')):
                return None
            if isinstance(v, float) and v.is_integer():
                v = int(v)
            return str(v)

        def text(name, fmt=fmt):
            hits = [t for t in trails if isinstance(t, dict) and t.get(match) == name]
            if len(hits) != 1:
                return None
            out = fmt
            for ph in re.findall(r'\{([^{}]+)\}', fmt):
                v = field(hits[0], ph)
                if v is None:
                    return None
                out = out.replace('{%s}' % ph, v)
            return out
        for key, val in cfg.get('routes', {}).items():
            if key.startswith('_'):
                continue
            if val is None:
                self._slopes[key] = None            # connector: contributes nothing
                continue
            if isinstance(val, dict):    # {"trail": name | [names], "format": "岩石全段 {...}"}: per-route format
                names = val['trail'] if isinstance(val['trail'], list) else [val['trail']]
                parts = [text(n, val.get('format', fmt)) for n in names]
            else:
                names = val if isinstance(val, list) else [val]
                parts = [text(n) for n in names]
            self._slopes[key] = ' → '.join(parts) if all(parts) else False   # False = unknown -> no label
        return self._slopes

    def _slope_for(self, keys):
        sl = self._slope_cfg()
        if not sl:
            return None
        parts = []
        for k in keys:
            if k not in sl or sl[k] is False:
                return None                        # a part without official data: show nothing for the group
            if sl[k] is not None and (not parts or parts[-1] != sl[k]):
                parts.append(sl[k])
        return ' → '.join(parts) if parts else None

    def _render_tag(self, name, slope, tc, accent=None):
        lay, pad = self._render_text(name, self.f_name, fill=tc + (255,), tracking=2)
        if not slope:
            return lay
        ac = tuple(int(round(v * 255)) for v in hex2bgr(accent or self.a.accent_color)[::-1])
        f_sl = self._font(self.a.font_regular, int(self.f_name.size * 0.84))
        sep, _ = self._render_text(' · ', f_sl, fill=ac[:3] + (150,))
        if self.tech:   # v1.6: numbers in a monospace face (CJK runs stay in the CJK font)
            sl = self._render_mixed(slope, self._font(self.a.font_mono, int(self.f_name.size * 0.80)), f_sl, ac + (255,))
        else:
            sl, _ = self._render_text(slope, f_sl, fill=ac + (255,), tracking=1)
        H = lay.shape[0]
        def fit(L):   # same height, baseline-ish centred
            out = np.zeros((H, L.shape[1], 4), np.float32); dy = (H - L.shape[0]) // 2 + 2
            out[max(dy, 0):max(dy, 0) + L.shape[0]] = L[:H - max(dy, 0)]
            return out
        return np.concatenate([lay[:, :-pad], fit(sep)[:, pad:-pad], fit(sl)[:, pad:]], axis=1)

    def _place_tags(self):
        """Greedy placement of one small name tag per trail in the hold framing (t = 7 s). Candidates: anchors at
        the trail's end / midpoint / quarter points x 16 directions x 2 distances. Hard: in frame, off the card,
        off other tags. Soft: route points under the tag (all trails), map text/edge density under it, anchor rank."""
        W, H = self.W, self.H
        s = 1.0 if not self.vertical else 1.05
        self.f_name = self._font(self.a.font_bold, int(25 * s))
        z, c = self.camera(self.T(7.0))
        allP = np.vstack([tr.route[:: max(1, len(tr.route) // 300)] for tr in self.trails])
        allS = self.to_scr(allP, z, c)
        cx0, cy0, cx1, cy1 = self.card
        placed = []
        tc = tuple(int(round(v * 255)) for v in hex2bgr(self.a.core_color)[::-1])
        for tr in self.trails:
            if tr.name is None:       # v1.2.1: no tag for this trail
                continue
            tr.slope = self._slope_for(tr.keys)
            if getattr(tr, 'cols', None) and tr.cols['key']:       # v1.4: tag text in the route's own theme
                tc_r = tuple(int(round(v * 255)) for v in tr.cols['core'][::-1])
                lay = self._render_tag(tr.name, tr.slope, tc_r, accent=tr.cols['accent'])
                tr.tag_args = (tr.name, tc_r, tr.cols['accent'])
            else:
                lay = self._render_tag(tr.name, tr.slope, tc)
                tr.tag_args = (tr.name, tc, None)
            w, h = lay.shape[1] - 60 + 28, lay.shape[0] - 60 + 10      # box = text + padding
            tr.tag_layer, tr.tag_wh = lay, (w, h)
            best = None
            for rank, f in enumerate((1.0, 0.5, 0.75, 0.25, 0.9, 0.62, 0.38)):
                A = tr.at_s(f * tr.L)
                As = self.to_scr(A, z, c)
                for r in (26.0, 48.0):
                    for k in range(16):
                        ang = 2 * math.pi * k / 16
                        dx, dy = math.cos(ang), math.sin(ang)
                        bx = As[0] + dx * (r + w / 2) - w / 2
                        by = As[1] + dy * (r + h / 2) - h / 2
                        x0, y0, x1, y1 = bx, by, bx + w, by + h
                        if x0 < 16 or y0 < 16 or x1 > W - 16 or y1 > H - 16:
                            continue
                        if x1 > cx0 - 14 and x0 < cx1 + 14 and y1 > cy0 - 14 and y0 < cy1 + 14:
                            continue
                        if any(x1 > p0 - 10 and x0 < p1 + 10 and y1 > q0 - 8 and y0 < q1 + 8 for (p0, q0, p1, q1) in placed):
                            continue
                        pd = 14
                        n_route = int(((allS[:, 0] > x0 - pd) & (allS[:, 0] < x1 + pd) &
                                       (allS[:, 1] > y0 - pd) & (allS[:, 1] < y1 + pd)).sum())
                        # map text: edge density of the base map under the box
                        wx0, wy0 = (np.array([x0, y0]) - [W / 2, H / 2]) / z + c
                        wx1, wy1 = (np.array([x1, y1]) - [W / 2, H / 2]) / z + c
                        ix0, iy0 = int(np.clip(wx0, 0, self.iw - 1)), int(np.clip(wy0, 0, self.ih - 1))
                        ix1, iy1 = int(np.clip(wx1, ix0 + 1, self.iw)), int(np.clip(wy1, iy0 + 1, self.ih))
                        ii = self.edge_ii
                        dens = (ii[iy1, ix1] - ii[iy0, ix1] - ii[iy1, ix0] + ii[iy0, ix0]) / max(1, (ix1 - ix0) * (iy1 - iy0))
                        cost = 6.0 * n_route + self.a.tag_text_weight * dens + 1.5 * rank + 0.04 * r + 0.3 * (dy < -0.3)
                        if best is None or cost < best[0]:
                            best = (cost, A, (bx - As[0], by - As[1]), (x0, y0, x1, y1))
            if best is None:   # nowhere legal: put it at the end, right side
                A = tr.at_s(tr.L); As = self.to_scr(A, z, c)
                best = (0, A, (26.0, -h / 2), (As[0] + 26, As[1] - h / 2, As[0] + 26 + w, As[1] + h / 2))
            tr.tag_anchor, tr.tag_off = best[1], np.array(best[2], float)
            placed.append(best[3])

    def camera(self, t):
        """returns zoom z and world point that maps to screen centre"""
        W, H = self.W, self.H
        scr_c = np.array([W / 2, H / 2])
        # world centre that puts route centre at a given screen point for zoom z
        def cen(z, scr): return self.rc - (scr - scr_c) / z
        k_push = ease_io_cubic(seg(t, 0, self.T(1.2)))
        z0 = self.z_full * lerp(1.0, 1.06, k_push)
        c0 = lerp(self.c_full, lerp(self.c_full, self.rc, 0.3), k_push)
        k_in = ease_io_cubic(seg(t, self.T(1.0), self.T(2.6)))
        z1 = self.z_route * 0.97
        c1 = cen(z1, self.scr_draw)
        k_hold = ease_io_cubic(seg(t, self.T(4.7), self.T(5.9)))
        z2 = self.z_hold * lerp(0.98, 1.015, seg(t, self.T(5), self.D))   # slow creep
        c2 = cen(z2, self.scr_hold)
        if self.log_zoom:
            za = z0 * (z1 / z0) ** k_in
            # centre weight so that the zoom feels anchored (w = progress in 1/z space)
            w = (1 / z0 - 1 / za) / (1 / z0 - 1 / z1) if abs(1 / z0 - 1 / z1) > 1e-9 else k_in
            ca = lerp(c0, c1, w)
        else:
            za, ca = lerp(z0, z1, k_in), lerp(c0, c1, k_in)
        z = lerp(za, z2, k_hold)
        c = lerp(ca, c2, k_hold)
        if self.multi:      # several dots at once: no follow, the framing already holds every trail
            return z, c
        # light follow of the traveling dot while drawing
        fw = 0.22 * ease_io_sine(seg(t, self.T(2.0), self.T(2.8))) * (1 - ease_io_sine(seg(t, self.T(4.6), self.T(5.8))))
        dot = self.at_s(self.progress(t) * self.L)
        c = c + fw * (dot - self.rc)
        return z, c

    def M(self, z, c):
        return np.array([[z, 0, self.W / 2 - z * c[0]], [0, z, self.H / 2 - z * c[1]]], np.float32)

    # -------------------------------------------------- text
    def _font(self, path, size): return fontutil.load(path, size)

    def _render_text(self, txt, font, fill=(255, 255, 255, 255), tracking=0):
        # returns RGBA float array (premult-ready) with padding for glow
        pad = 30
        w = int(sum(font.getlength(ch) for ch in txt) + tracking * max(0, len(txt) - 1)) + 2 * pad
        asc, desc = font.getmetrics()
        h = asc + desc + 2 * pad
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
        x = pad
        for ch in txt:
            dr.text((x, pad), ch, font=font, fill=fill); x += font.getlength(ch) + tracking
        arr = np.asarray(im).astype(np.float32) / 255.0
        return arr[:, :, [2, 1, 0, 3]], pad

    def _text_layers(self):
        a = self.a
        s = 1.0 if not self.vertical else 1.05
        self.f_title = self._font(a.font_bold, int(104 * s))
        self.f_sub = self._font(a.font_regular, int(31 * s))
        self.f_kick = self._font(a.font_bold, int(21 * s))
        self.f_tag = self._font(a.font_regular, int(27 * s))
        self.f_pin = self._font(a.font_bold, int(20 * s))
        # long titles (v0.3): shrink to >= 80 px, then wrap onto 2 lines at ' · ' / ' + ' / space.
        # Titles that fit (all v0.1/v0.2 ones) are laid out exactly as before.
        maxw = (self.W * 0.46 - 108) if not self.vertical else (self.card_box[2] - self.card_box[0] - 108)
        tw = lambda txt, f: sum(f.getlength(ch) + 2 for ch in txt)
        lines = [a.title]
        if tw(a.title, self.f_title) > maxw:
            fs = self.f_title.size
            while fs > int(80 * s) and tw(a.title, self._font(a.font_bold, fs)) > maxw:
                fs -= 4
            if tw(a.title, self._font(a.font_bold, fs)) > maxw:
                cuts = [i for i in range(1, len(a.title)) if a.title[i] == ' ' and a.title[i - 1] != ' ']
                pref = [i for i in cuts if a.title[i:i + 3] in (' · ', ' + ', ' → ', ' ｜')]
                pool = pref or cuts
                if pool:
                    fb = self._font(a.font_bold, int(104 * s))
                    i = min(pool, key=lambda i: max(tw(a.title[:i].strip(), fb), tw(a.title[i:].strip(), fb)))
                    # the separator at the break is dropped (「国家高山 · 彩虹」 -> 「国家高山」 / 「彩虹」)
                    lines = [a.title[:i].strip(), a.title[i:].strip().lstrip('·｜').strip()]
                    fs = int(104 * s)
                    while fs > int(64 * s) and max(tw(l, self._font(a.font_bold, fs)) for l in lines) > maxw:
                        fs -= 4
            self.f_title = self._font(a.font_bold, fs)
        self.title_lines = len(lines)
        self.title_lh = int(self.f_title.size * 1.18)
        self.glyphs = []
        self.title_w = 0
        for li, txt in enumerate(lines):
            x = 0
            for ch in txt:
                g, pad = self._render_text(ch, self.f_title)
                self.glyphs.append((g, pad, x) if li == 0 else (g, pad, x, li)); x += self.f_title.getlength(ch) + 2
            self.title_w = max(self.title_w, x)
        kc = tuple(int(round(v * 255)) for v in hex2bgr(a.accent_color)[::-1])
        self.kick, _ = self._render_text(a.kicker.upper(), self.f_kick, fill=kc + (255,), tracking=5)
        self.sub, _ = self._render_text(a.subtitle, self.f_sub, fill=self.rgb_sub + (255,))
        tag = a.tag.rstrip()
        if tag and tag[-1] in TAG_PLACEHOLDERS:
            tag = tag[:-1].rstrip()
        self.tag, _ = self._render_text(tag, self.f_tag, fill=self.rgb_tag + (255,), tracking=2)
        self.pin_start, _ = self._render_text(a.start_label, self.f_pin, fill=(235, 250, 255, 255), tracking=2)
        self.pin_end, _ = self._render_text(a.end_label, self.f_pin, fill=(235, 250, 255, 255), tracking=2)
        p2 = 60  # 2*pad of rendered text layers
        self._note_layers()
        cw = int(52 + max(self.title_w, self.sub.shape[1] - p2, self.kick.shape[1] - p2, self.tag.shape[1] - p2 + 40,
                          max([nw for _, _, nw in self.notes], default=0)) + 56)
        x0, y0, x1, _ = self.card_box
        if not self.vertical:
            x1 = max(x1, x0 + cw)
            if x1 > self.W - 48:
                x0 -= x1 - (self.W - 48); x1 = self.W - 48
        else:
            if x1 - x0 < cw:
                self.sub, _ = self._render_text(self.a.subtitle, self._font(self.a.font_regular, int(self.f_sub.size * (x1 - x0 - 108) / (self.sub.shape[1] - p2))), fill=self.rgb_sub + (255,))
        ch = int(self.f_title.size * 3.3) + (self.title_lines - 1) * self.title_lh
        # v1.0.3 fix: the card height scaled only with the title font, so a shrunk 2-line title (云顶 8E→22G→22A下段)
        # left the fixed-size subtitle/tag hanging below the card. Never shorter than its content; max() keeps every
        # layout whose content already fitted (all earlier pages) pixel-identical.
        need = int(56 + self.f_title.size * 1.42 + (self.title_lines - 1) * self.title_lh + 14
                   + self.f_sub.size * 1.75 + self.f_tag.size * 1.25 + 30)
        if self.notes:   # v1.1 pros/cons lines below the tag (no notes -> card exactly as before)
            need += self.note_gap + len(self.notes) * self.note_lh
        self.card = (x0, y0, x1, y0 + max(ch, need))

    def _note_layers(self):
        """v1.1: short labelled lines (优点 / 缺点) for the text card. Each = (chip layer, text layer, width px).
        The chip is a small rounded pill in the theme glow colour with the label in the kicker accent colour."""
        a = self.a
        self.notes = []
        items = []
        for key in (a.note_order or 'pros,cons').split(','):
            key = key.strip()
            txt = {'pros': a.pros, 'cons': a.cons}.get(key)
            for tx in ([txt] if isinstance(txt, str) else (txt or [])):   # v1.2: --pros/--cons may repeat
                if tx:
                    items.append(({'pros': a.pros_label, 'cons': a.cons_label}[key], tx))
        if not items:
            return
        s = 1.0 if not self.vertical else 1.05
        f_lab = self._font(a.font_bold, int(21 * s))
        f_txt = self._font(a.font_regular, int(27 * s))
        self.note_lh = int(f_txt.size * 1.62)
        self.note_gap = int(14 * s)
        self.note_fs = f_txt.size
        gl = tuple(int(round(v * 255)) for v in hex2bgr(a.glow_color)[::-1])
        ac = tuple(int(round(v * 255)) for v in hex2bgr(a.accent_color)[::-1])
        for lab, txt in items:
            lw = int(sum(f_lab.getlength(ch) for ch in lab) + 3 * (len(lab) - 1))
            asc, desc = f_lab.getmetrics()
            cw_, chh = lw + 24, int(f_txt.size * 1.18)
            im = Image.new('RGBA', (cw_ + 2, chh + 2), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
            dr.rounded_rectangle((1, 1, cw_, chh), radius=chh // 2, fill=gl + (54,), outline=gl + (190,), width=1)
            x = 12
            ty = 1 + (chh - (asc + desc)) // 2
            for ch in lab:
                dr.text((x, ty), ch, font=f_lab, fill=ac + (255,)); x += f_lab.getlength(ch) + 3
            chip = np.asarray(im).astype(np.float32)[:, :, [2, 1, 0, 3]] / 255.0
            body, _ = self._render_text(txt, f_txt, fill=self.rgb_sub + (255,))
            self.notes.append((chip, body, cw_ + 14 + body.shape[1] - 60))

    # -------------------------------------------------- drawing helpers
    # ---------------------------------------------------------------- v1.6 --style tech helpers
    def _tech_map(self, frame, t, kd, spot):
        """screen-space HUD grid + crosses + scanlines + a slow scan band over the dimmed map (not near the route)."""
        W, H = self.W, self.H
        if self._tov is None:
            g = np.zeros((H, W), np.float32)
            gs = 64
            g[gs // 2::gs, :] = 0.055; g[:, gs // 2::gs] = 0.055
            for yy in range(gs // 2, H, gs * 4):
                for xx in range(gs // 2, W, gs * 4):
                    g[max(yy - 6, 0):yy + 7, xx] = 0.2; g[yy, max(xx - 6, 0):xx + 7] = 0.2
            sc = np.ones((H, 1, 1), np.float32); sc[::3] = 0.94
            self._tov = (g[:, :, None], sc)
        g, sc = self._tov
        w = kd * (1 - 0.85 * spot)
        ys = np.arange(H, dtype=np.float32)[:, None, None]
        yb = ((t / 3.6) % 1.0) * H * 1.3 - 0.15 * H
        band = np.exp(-((ys - yb) / 70.0) ** 2) * 0.045
        frame = frame * (1 - (1 - sc) * kd)
        return frame + (g + band) * w * self.c_glow

    def _corners(self, frame, x0, y0, x1, y1, L, col, width=2, alpha=1.0):
        """four L-shaped corner brackets, alpha-blended (col is the full-strength colour)."""
        if alpha <= 0.01: return
        X0, Y0 = max(int(min(x0, x1)) - 4, 0), max(int(min(y0, y1)) - 4, 0)
        X1, Y1 = min(int(max(x0, x1)) + 5, self.W), min(int(max(y0, y1)) + 5, self.H)
        if X1 <= X0 or Y1 <= Y0: return
        m = np.zeros((Y1 - Y0, X1 - X0), np.float32)
        for (X, Y, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            X, Y = X - X0, Y - Y0
            cv2.line(m, (int(X), int(Y)), (int(X + sx * L), int(Y)), 1.0, width, cv2.LINE_AA)
            cv2.line(m, (int(X), int(Y)), (int(X), int(Y + sy * L)), 1.0, width, cv2.LINE_AA)
        m = m[:, :, None] * alpha
        reg = frame[Y0:Y1, X0:X1]
        reg[:] = reg * (1 - m) + np.float32(col) * m

    def brackets(self, frame, P, half, alpha):
        """lock-on frame: four glowing corner brackets around P (square of half-size `half`)."""
        if alpha <= 0.01: return
        W, H = self.W, self.H
        r = int(half + 16)
        x0, y0 = int(P[0]) - r, int(P[1]) - r
        lay = np.zeros((2 * r, 2 * r), np.float32)
        cx, cy, L = P[0] - x0, P[1] - y0, half * 0.5
        for sx in (-1, 1):
            for sy in (-1, 1):
                X, Y = cx + sx * half, cy + sy * half
                q = lambda u, v: (int(u * 16), int(v * 16))
                cv2.line(lay, q(X, Y), q(X - sx * L, Y), 1.0, 2, cv2.LINE_AA, shift=4)
                cv2.line(lay, q(X, Y), q(X, Y - sy * L), 1.0, 2, cv2.LINE_AA, shift=4)
        gl = cv2.GaussianBlur(lay, (0, 0), 2.5) * 0.9 + lay
        X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + 2 * r, W), min(y0 + 2 * r, H)
        if X1 <= X0 or Y1 <= Y0: return
        g = gl[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0][:, :, None] * alpha
        frame[Y0:Y1, X0:X1] = 1 - (1 - frame[Y0:Y1, X0:X1]) * (1 - np.clip(g * (self.c_core * 0.5 + self.c_glow * 0.7), 0, 1))

    def _tech_card(self, frame, x0, y0, x1, y1, k, t):
        """HUD panel: corner brackets that snap in, one scan line sweeping down the card, a tick ruler."""
        T = self.T
        ks = ease_out_expo(seg(t, T(5.30), T(5.30) + 0.4))
        o = (1 - ks) * 26
        col = tuple(float(v) for v in np.clip(self.c_glow * 1.1 + 0.1, 0, 1))
        self._corners(frame, x0 - 6 - o, y0 - 6 - o, x1 + 5 + o, y1 + 5 + o, 30, col, 2, k)
        kc = seg(t, T(5.45), T(5.45) + 0.55)
        if 0 < kc < 1:
            yl = int(y0 + (y1 - y0) * ease_io_cubic(kc))
            a_ = math.sin(math.pi * kc)
            for i in range(24):
                yy = yl - i
                if y0 < yy < y1:
                    frame[yy, x0 + 2:x1 - 2] = 1 - (1 - frame[yy, x0 + 2:x1 - 2]) * (1 - self.c_glow * (0.5 if i < 2 else 0.12 * (1 - i / 24)) * a_)
        n = 14
        for i in range(n):
            xx = int(x1 - 30 - i * 9)
            hh = 7 if i % 5 == 0 else 4
            frame[y1 - 14 - hh:y1 - 14, xx:xx + 1] = frame[y1 - 14 - hh:y1 - 14, xx:xx + 1] * (1 - 0.6 * k) + self.c_glow * 0.6 * k

    def _render_mixed(self, txt, f_mono, f_cjk, fill):
        """ASCII digits/units in the mono face, everything else in the CJK face; one layer (pad 30 like _render_text)."""
        import string
        mono = set(string.digits + '.%°/ -+')
        runs = []
        for ch in txt:
            m = ch in mono
            if runs and runs[-1][0] == m: runs[-1][1] += ch
            else: runs.append([m, ch])
        lays = [self._render_text(r, f_mono if m else f_cjk, fill=fill, tracking=0)[0] for m, r in runs]
        Hh = max(L.shape[0] for L in lays)
        parts = []
        for i, L in enumerate(lays):
            out = np.zeros((Hh, L.shape[1], 4), np.float32); dy = (Hh - L.shape[0]) // 2
            out[dy:dy + L.shape[0]] = L
            parts.append(out[:, (0 if i == 0 else 30):(L.shape[1] if i == len(lays) - 1 else L.shape[1] - 30)])
        return np.concatenate(parts, axis=1)

    def _tag_roll(self, tr, k):
        """v1.6: the slope numbers count up from 0 to the official value (same decimals, right-aligned in mono)."""
        import re
        def rp(m):
            s_ = m.group(0); dec = len(s_.split('.')[1]) if '.' in s_ else 0
            v = float(s_) * k
            return ('%.*f' % (dec, v)).rjust(len(s_))
        txt = re.sub(r'\d+(?:\.\d+)?', rp, tr.slope)
        cache = self.__dict__.setdefault('_roll_cache', {})
        key = (id(tr), txt)
        if key not in cache:
            name, tc, acc = tr.tag_args
            L = self._render_tag(name, txt, tc, accent=acc)
            full = tr.tag_layer
            out = np.zeros_like(full)
            w = min(full.shape[1], L.shape[1]); hh = min(full.shape[0], L.shape[0])
            out[:hh, :w] = L[:hh, :w]
            cache[key] = out
        return cache[key]

    def _note_flash(self, frame, layer, x, y, f, core=False):
        """v1.5 note flash: theme-coloured halo (or, core=True, a short over-bright tint of the glyphs) at strength f."""
        P = 0 if core else 48                 # halo spills past the text layer: blur on a padded canvas
        ix, iy = int(round(x)) - P, int(round(y)) - P
        A = layer[:, :, 3]
        if P:
            A = cv2.copyMakeBorder(np.ascontiguousarray(A), P, P, P, P, cv2.BORDER_CONSTANT, value=0)
        h, w = A.shape[:2]
        X0, Y0, X1, Y1 = max(ix, 0), max(iy, 0), min(ix + w, self.W), min(iy + h, self.H)
        if X1 <= X0 or Y1 <= Y0: return
        dst = frame[Y0:Y1, X0:X1]
        if core:
            g = (A[Y0 - iy:Y1 - iy, X0 - ix:X1 - ix] * f * 0.55)[:, :, None]
            dst[:] = 1 - (1 - dst) * (1 - g * (self.c_glow * 0.5 + 0.5))
            return
        g = cv2.GaussianBlur(A, (0, 0), 6) * 1.8 + cv2.GaussianBlur(A, (0, 0), 16) * 1.4
        g = np.clip(g[Y0 - iy:Y1 - iy, X0 - ix:X1 - ix] * f, 0, 1)[:, :, None]
        dst[:] = 1 - (1 - dst) * (1 - g * self.c_glow)

    def blit(self, frame, layer, x, y, op=1.0, add_glow=None):
        """alpha-composite BGRA float layer at subpixel (x,y) top-left"""
        if op <= 0.003: return
        h, w = layer.shape[:2]
        ix, iy = int(math.floor(x)), int(math.floor(y))
        fx, fy = x - ix, y - iy
        if fx or fy:
            layer = cv2.warpAffine(layer, np.float32([[1, 0, fx], [0, 1, fy]]), (w + 1, h + 1),
                                   flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            h, w = layer.shape[:2]
        X0, Y0, X1, Y1 = max(ix, 0), max(iy, 0), min(ix + w, self.W), min(iy + h, self.H)
        if X1 <= X0 or Y1 <= Y0: return
        L = layer[Y0 - iy:Y1 - iy, X0 - ix:X1 - ix]
        A = L[:, :, 3:4] * op
        dst = frame[Y0:Y1, X0:X1]
        if add_glow is not None:
            gl = cv2.GaussianBlur(A, (0, 0), add_glow[0])
            gl = gl[:, :, None] if gl.ndim == 2 else gl
            dst[:] = 1 - (1 - dst) * (1 - gl * add_glow[1] * add_glow[2])
        dst[:] = dst * (1 - A) + L[:, :, :3] * A

    def partial_route(self, s1, s0=0.0):
        i0 = np.searchsorted(self.cum, s0); i1 = np.searchsorted(self.cum, s1)
        P = self.route[i0:i1]
        if s1 > 0:
            P = np.vstack([self.at_s(s0)[None], P, self.at_s(s1)[None]]) if len(P) else np.vstack([self.at_s(s0), self.at_s(s1)])
        return P

    def to_scr(self, P, z, c):
        return (np.asarray(P) - c) * z + [self.W / 2, self.H / 2]

    def poly(self, canvas, P, val, width):
        if len(P) < 2: return
        p = (np.asarray(P) * 16).astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(canvas, [p], False, val, int(max(1, round(width))), cv2.LINE_AA, shift=4)

    # -------------------------------------------------- the frame
    def render(self, t):
        W, H = self.W, self.H
        z, c = self.camera(t)
        M = self.M(z, c)
        # backdrop (blurred cover) + map
        bz = max(W / self.iw, H / self.ih) * 1.08
        bg = cv2.warpAffine(self.bg, np.float32([[bz * self.iw / self.bg.shape[1], 0, W / 2 - bz * self.iw / 2 + (c[0] - self.iw / 2) * -0.15],
                                                 [0, bz * self.ih / self.bg.shape[0], H / 2 - bz * self.ih / 2 + (c[1] - self.ih / 2) * -0.15]]),
                            (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        mp_ = cv2.warpAffine(self.img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
        al = cv2.warpAffine(self.alpha, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)[:, :, None]
        orig = np.clip(bg * (1 - al) + mp_ * al, 0, 1)

        # ---- grade: dim + desaturate except near the route
        kd = ease_io_cubic(seg(t, self.T(1.0), self.T(2.0))) * self.a.dim
        lum = (orig @ np.float32([0.114, 0.587, 0.299]))[:, :, None]
        tint = np.float32([0.10, 0.06, 0.03])            # cold night tint (BGR)
        dim = (lum * 0.86 + orig * 0.14) * 0.36 + tint * 0.5 * 0.36
        yy, xx = np.mgrid[0:H:8, 0:W:8].astype(np.float32)
        vig = 1 - 0.55 * (((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
        vig = cv2.resize(np.clip(vig, 0.3, 1), (W, H))[:, :, None]
        dim = dim * vig
        line = np.full((H, W), 255, np.uint8)
        if not self.multi:
            p = self.progress(t); s_head = p * self.L
            full_scr = self.to_scr(self.route, z, c)
            drawn_scr = self.to_scr(self.partial_route(s_head), z, c) if s_head > 0.5 else None
            drawn_all = [drawn_scr] if drawn_scr is not None else []
            self.poly(line, full_scr, 0, 2)
            ends = [(self.to_scr(self.route[-1], z, c), self.T(4.95))]
        else:
            heads = [tr.progress(t) * tr.L for tr in self.trails]
            drawn_all = [self.to_scr(tr.partial_route(sh), z, c) for tr, sh in zip(self.trails, heads) if sh > 0.5]
            drawn_scr = drawn_all[0] if drawn_all else None
            for tr in self.trails:
                self.poly(line, self.to_scr(tr.route, z, c), 0, 2)
            ends = [(self.to_scr(tr.route[-1], z, c), tr.t1 - 0.05 * self.sec) for tr in self.trails]
        dfull = cv2.distanceTransform(line, cv2.DIST_L2, 5)
        spot = 0.85 * np.exp(-(dfull / (4.0 * self.u * z)) ** 2)     # original trail stays faintly lit
        if self.a.end_reveal == 'arrive':
            # v0.3: the map's own end circle / crossing dot under the finish stays dark until the light arrives
            Re = max(8.0, 5.0 * self.u * z)
            for en, ta in ends:
                ka = ease_out_cubic(seg(t, ta, ta + 0.4 * self.sec))
                if ka >= 1: continue
                r = int(Re * 1.8) + 2
                X0, Y0, X1, Y1 = max(int(en[0]) - r, 0), max(int(en[1]) - r, 0), min(int(en[0]) + r, W), min(int(en[1]) + r, H)
                if X1 <= X0 or Y1 <= Y0: continue
                yy_, xx_ = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
                dE = np.sqrt((xx_ - en[0]) ** 2 + (yy_ - en[1]) ** 2)
                hide = np.clip((1.7 * Re - dE) / (0.7 * Re), 0, 1) * (1 - ka)
                spot[Y0:Y1, X0:X1] *= 1 - hide
        dd = None
        if drawn_all:
            line2 = np.full((H, W), 255, np.uint8)
            for P_ in drawn_all: self.poly(line2, P_, 0, 2)
            dd = cv2.distanceTransform(line2, cv2.DIST_L2, 5)
            kon = self.k_on(t)
            spot = np.maximum(spot, 0.62 * kon * np.exp(-(dd / (34.0 * self.u * z * self.a.spot)) ** 2))
        spot = spot[:, :, None]
        graded = dim * (1 - spot) + orig * spot
        frame = orig * (1 - kd) + graded * kd
        if dd is not None and self.a.underdim > 0:
            # v0.3 anti bleed-through: darken + blur the map right under the drawn line so its own labels
            # (e.g. 「岩石雪道 Rock」) don't read through the glow as tinted text
            ws = max(0.8, z * self.u / 1.3) * self.a.width
            Ru = 7.5 * ws * self.a.underdim_radius
            m_ = np.clip(1.5 * np.exp(-(dd / Ru) ** 2), 0, 1) * min(1.0, self.a.underdim) * kd * kon
            m_ = m_[:, :, None]
            under = cv2.GaussianBlur(frame, (0, 0), 1.2 * ws) * 0.22
            frame = frame * (1 - m_) + under * m_
        if self.tech:
            frame = self._tech_map(frame, t, kd, spot)

        # ---- glow stroke
        if not self.multi:
            if drawn_scr is not None:
                breathe = 1.0 + 0.16 * math.sin(2 * math.pi * (t - self.T(5.0)) / 1.7) * seg(t, self.T(5.0), self.T(5.6))
                arrive = math.exp(-((t - self.T(5.0)) / (0.25 * self.qs)) ** 2) * (t > self.T(4.6))
                g = self.glow_layer(drawn_scr, s_head, z, t, breathe, arrive)
                frame = 1 - (1 - frame) * (1 - np.clip(g, 0, 1))
            self.markers(frame, z, c, t, s_head)
        else:
            if drawn_all:
                g = self.glow_layer_multi(heads, z, c, t)
                frame = 1 - (1 - frame) * (1 - np.clip(g * kon, 0, 1))
            self.markers_multi(frame, z, c, t, heads)
        self.text_card(frame, t)
        # grain (2px, seeded per 2 frames)
        rng = np.random.default_rng(int(t * self.a.fps) // 2 + 7)
        n = rng.normal(0, 0.011, (H // 2, W // 2)).astype(np.float32)
        frame = frame + cv2.resize(n, (W, H), interpolation=cv2.INTER_NEAREST)[:, :, None]
        return (np.clip(frame, 0, 1) * 255 + 0.5).astype(np.uint8)

    def glow_layer(self, P, s_head, z, t, breathe, arrive):
        W, H = self.W, self.H
        ws = max(0.8, z * self.u / 1.3) * self.a.width   # widths scale with on-screen trail width
        core = np.zeros((H, W), np.float32)
        self.poly(core, P, 1.0, 3.2 * ws)
        wide = np.zeros((H // 2, W // 2), np.float32)
        self.poly(wide, P / 2, 1.0, 5 * ws)
        # comet head: hotter last 160 px (in map px)
        hot = np.zeros((H, W), np.float32)
        tail = 160.0 * self.u if s_head < self.L - 1 else 0.0
        if tail:
            for i in range(12):
                a0 = s_head - tail * (1 - i / 12); a1 = s_head - tail * (1 - (i + 1) / 12)
                if a1 <= 0: continue
                self.poly(hot, self.to_scr(self.partial_route(a1, max(0, a0)), z, self._c), ((i + 1) / 12) ** 2, 6 * ws)
        # 流光 pulses travelling down the finished route during the hold
        if t > self.T(5.3):
            period = 1.9
            for k in range(2):
                ph = ((t - self.T(5.3)) / period - k * 0.5) % 1.0
                if (t - self.T(5.3)) / period - k * 0.5 < 0: continue
                sc = ease_io_sine(ph) * (self.L + 200 * self.u) - 100 * self.u
                a0, a1 = max(0, sc - 90 * self.u), min(self.L, sc + 90 * self.u)
                if a1 > a0:
                    amp = math.sin(math.pi * ph) * 0.55
                    for i in range(8):
                        b0 = a0 + (a1 - a0) * i / 8; b1 = a0 + (a1 - a0) * (i + 1) / 8
                        w_ = math.sin(math.pi * (i + 0.5) / 8)
                        self.poly(hot, self.to_scr(self.partial_route(b1, b0), z, self._c), amp * w_, 5 * ws)
        g_in = cv2.GaussianBlur(core, (0, 0), 4.0 * ws)
        g_out = cv2.resize(cv2.GaussianBlur(wide, (0, 0), 11 * ws), (W, H), interpolation=cv2.INTER_LINEAR)
        g_hot = cv2.GaussianBlur(hot, (0, 0), 2.2 * ws)
        out = (core[:, :, None] * self.c_core * 0.95
               + g_in[:, :, None] * self.c_glow * (1.6 * breathe * self.a.glow_gain)
               + g_out[:, :, None] * self.c_bloom * ((1.25 * breathe + 1.2 * arrive) * self.a.bloom_gain)
               + g_hot[:, :, None] * (self.c_core * 0.9 + self.c_glow * 0.5))
        # traveling light dot
        hp = self.to_scr(self.at_s(s_head), z, self._c)
        on = 1.0 if s_head < self.L - 0.5 else math.exp(-max(0, t - self.T(5.0)) / (0.35 * self.qs))
        if on > 0.01:
            r = int(110 * ws)
            x0, y0 = int(hp[0]) - r, int(hp[1]) - r
            yy, xx = np.mgrid[y0:y0 + 2 * r, x0:x0 + 2 * r].astype(np.float32)
            d2 = (xx - hp[0]) ** 2 + (yy - hp[1]) ** 2
            flick = 1 + 0.08 * math.sin(t * 37.0)
            blob = (np.exp(-d2 / (2 * (3.2 * ws) ** 2)) * 1.4 + np.exp(-d2 / (2 * (13 * ws) ** 2)) * 0.75
                    + np.exp(-d2 / (2 * (38 * ws) ** 2)) * 0.32) * on * flick
            streak = np.exp(-((yy - hp[1]) ** 2) / (2 * (1.3 * ws) ** 2)) * np.exp(-np.abs(xx - hp[0]) / (40 * ws)) * 0.5 * on
            X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + 2 * r, W), min(y0 + 2 * r, H)
            if X1 > X0 and Y1 > Y0:
                sl = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
                out[Y0:Y1, X0:X1] += blob[sl][:, :, None] * (self.c_core * 0.7 + self.c_glow * 0.5) + streak[sl][:, :, None] * self.c_glow
        return out

    def glow_layer_multi(self, heads, z, c, t):
        if not getattr(self, 'theme_groups', None):
            return self._glow_layer_multi_impl(heads, z, c, t)
        out, all_tr = 0.0, self.trails
        for cols, idx in self.theme_groups:          # v1.4: one glow pass per route theme, summed
            old = self._swap_cols(cols)
            self.trails = [all_tr[i] for i in idx]
            try:
                out = out + self._glow_layer_multi_impl([heads[i] for i in idx], z, c, t)
            finally:
                self.trails = all_tr
                self._restore_cols(old)
        return out

    def _glow_layer_multi_impl(self, heads, z, c, t):
        """Same look as glow_layer, one stroke + comet + light dot per trail; strokes breathe together after T(5)."""
        W, H = self.W, self.H
        ws = max(0.8, z * self.u / 1.3) * self.a.width
        breathe = 1.0 + 0.16 * math.sin(2 * math.pi * (t - self.T(5.0)) / 1.7) * seg(t, self.T(5.0), self.T(5.6))
        core = np.zeros((H, W), np.float32)
        wide = np.zeros((H // 2, W // 2), np.float32)
        hot = np.zeros((H, W), np.float32)
        dots = []
        self._parts = None
        for tr, sh in zip(self.trails, heads):
            if sh <= 0.5: continue
            P = self.to_scr(tr.partial_route(sh), z, c)
            arrive = math.exp(-((t - tr.t1) / (0.25 * self.qs)) ** 2) * (t > tr.t1 - 0.4 * self.sec)
            self.poly(core, P, 1.0, 3.2 * ws)
            self.poly(wide, P / 2, (1.25 * breathe + 1.2 * arrive) / 1.25, 5 * ws)
            tail = 160.0 * self.u if sh < tr.L - 1 else 0.0
            if tail:
                for i in range(12):
                    a0 = sh - tail * (1 - i / 12); a1 = sh - tail * (1 - (i + 1) / 12)
                    if a1 <= 0: continue
                    self.poly(hot, self.to_scr(tr.partial_route(a1, max(0, a0)), z, c), ((i + 1) / 12) ** 2, 6 * ws)
            if t > self.T(5.3):
                period = 1.9
                for k in range(2):
                    ph = ((t - self.T(5.3)) / period - k * 0.5) % 1.0
                    if (t - self.T(5.3)) / period - k * 0.5 < 0: continue
                    sc = ease_io_sine(ph) * (tr.L + 200 * self.u) - 100 * self.u
                    a0, a1 = max(0, sc - 90 * self.u), min(tr.L, sc + 90 * self.u)
                    if a1 > a0:
                        amp = math.sin(math.pi * ph) * 0.55
                        for i in range(8):
                            b0 = a0 + (a1 - a0) * i / 8; b1 = a0 + (a1 - a0) * (i + 1) / 8
                            w_ = math.sin(math.pi * (i + 0.5) / 8)
                            self.poly(hot, self.to_scr(tr.partial_route(b1, b0), z, c), amp * w_, 5 * ws)
            if self.tech:   # v1.6 data particles: short bright dashes streaming down the lit part of the trail
                sp_, dl_ = 64 * self.u, 9 * self.u
                s_ = (t * 300 * self.u) % sp_
                if self._parts is None: self._parts = np.zeros((H, W), np.float32)
                while s_ < sh - 1:
                    self.poly(self._parts, self.to_scr(tr.partial_route(min(sh, s_ + dl_), s_), z, c), 1.0, 2.6 * ws)
                    s_ += sp_
            on = 1.0 if sh < tr.L - 0.5 else math.exp(-max(0, t - tr.t1) / (0.35 * self.qs))
            if on > 0.01 and not tr.instant:
                hp_ = self.to_scr(tr.at_s(sh), z, c)
                if not any(np.linalg.norm(hp_ - q) < 4 for q, _ in dots):     # coincident dots (shared section) once
                    dots.append((hp_, on))
        g_in = cv2.GaussianBlur(core, (0, 0), 4.0 * ws)
        g_out = cv2.resize(cv2.GaussianBlur(wide, (0, 0), 11 * ws), (W, H), interpolation=cv2.INTER_LINEAR)
        g_hot = cv2.GaussianBlur(hot, (0, 0), 2.2 * ws)
        tk = 0.55 if self.tech else 1.0     # v1.6: dimmer tube so the data particles read on it
        out = (core[:, :, None] * self.c_core * 0.95 * tk
               + g_in[:, :, None] * self.c_glow * (1.6 * breathe * self.a.glow_gain) * tk
               + g_out[:, :, None] * self.c_bloom * (1.25 * self.a.bloom_gain)
               + g_hot[:, :, None] * (self.c_core * 0.9 + self.c_glow * 0.5))
        if self._parts is not None:
            gp = cv2.GaussianBlur(self._parts, (0, 0), 1.0 * ws)
            gp2 = cv2.GaussianBlur(self._parts, (0, 0), 4.0 * ws)
            out += gp[:, :, None] * (self.c_core * 1.1) + gp2[:, :, None] * self.c_glow * 1.2
        for hp, on in dots:
            r = int(110 * ws)
            x0, y0 = int(hp[0]) - r, int(hp[1]) - r
            yy, xx = np.mgrid[y0:y0 + 2 * r, x0:x0 + 2 * r].astype(np.float32)
            d2 = (xx - hp[0]) ** 2 + (yy - hp[1]) ** 2
            flick = 1 + 0.08 * math.sin(t * 37.0)
            blob = (np.exp(-d2 / (2 * (3.2 * ws) ** 2)) * 1.4 + np.exp(-d2 / (2 * (13 * ws) ** 2)) * 0.75
                    + np.exp(-d2 / (2 * (38 * ws) ** 2)) * 0.32) * on * flick
            streak = np.exp(-((yy - hp[1]) ** 2) / (2 * (1.3 * ws) ** 2)) * np.exp(-np.abs(xx - hp[0]) / (40 * ws)) * 0.5 * on
            X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + 2 * r, W), min(y0 + 2 * r, H)
            if X1 > X0 and Y1 > Y0:
                sl = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
                out[Y0:Y1, X0:X1] += blob[sl][:, :, None] * (self.c_core * 0.7 + self.c_glow * 0.5) + streak[sl][:, :, None] * self.c_glow
        return out

    def markers_multi(self, frame, z, c, t, heads):
        """Multi mode HUD: no START/FINISH pills (too busy) - a small lock-on ring at each start just before its
        stroke begins, the finish burst + ring on arrival, then the trail's name tag."""
        sec = self.sec
        starts_done = []
        for tr in self.trails:
            old = self._swap_cols(tr.cols) if getattr(tr, 'cols', None) else None    # v1.4 per-route theme
            self._markers_one(frame, z, c, t, tr, sec, starts_done)
            if old is not None:
                self._restore_cols(old)

    def _markers_one(self, frame, z, c, t, tr, sec, starts_done):
        if True:
            st = self.to_scr(tr.route[0], z, c); en = self.to_scr(tr.route[-1], z, c)
            ts = tr.t0 - 0.15 * sec
            dup = any(np.linalg.norm(st - q) < 4 for q in starts_done)    # shared start: one ring
            starts_done.append(st)
            if t > ts and not dup:
                k = ease_out_expo(seg(t, ts, ts + 0.5 * sec))
                self.ring(frame, st, 11 * lerp(2.2, 1.0, k), k * (0.7 + 0.12 * math.sin(t * 3)), z, ticks=t * 1.2)
                if self.tech:   # v1.6 lock-on brackets, scale 1.4 -> 1.0 (fast out, slow in)
                    kq = ease_out_expo(seg(t, ts, ts + 0.35))
                    self.brackets(frame, st, 21 * lerp(1.4, 1.0, kq), kq * 0.9)
            if t > tr.t1 - 0.05 * sec:
                tb = tr.t1 - 0.05 * sec
                kb = seg(t, tb, tb + 0.8 * sec)
                self.ring(frame, en, 12 + 60 * ease_out_cubic(kb), (1 - kb) ** 1.5, z, width=3)
                k2 = ease_out_expo(seg(t, tb, tb + 0.45 * sec))
                self.ring(frame, en, 11 * lerp(2.2, 1.0, k2), k2 * (0.8 + 0.15 * math.sin(t * 3 + 1)), z, ticks=-t * 1.2)
                if self.tech:
                    kq = ease_out_expo(seg(t, tb, tb + 0.35))
                    self.brackets(frame, en, 21 * lerp(1.4, 1.0, kq), kq * (0.85 + 0.1 * math.sin(t * 3 + 1)))
            kt = ease_out_cubic(seg(t, tr.t1 + 0.1 * sec, tr.t1 + 0.6 * sec))
            tr.roll = ease_out_cubic(seg(t, tr.t1 + 0.1 * sec, tr.t1 + 0.1 * sec + 0.33))   # v1.6 number roll-up
            if kt > 0 and tr.name is not None:
                self.name_tag(frame, tr, z, c, kt)

    def name_tag(self, frame, tr, z, c, k):
        A = self.to_scr(tr.tag_anchor, z, c)
        w, h = tr.tag_wh
        x, y = A + tr.tag_off + [0, (1 - k) * 10]
        x0, y0, x1, y1 = int(x), int(y), int(x + w), int(y + h)
        X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x1, self.W), min(y1, self.H)
        if X1 <= X0 or Y1 <= Y0: return
        # leader: anchor dot -> nearest point of the box
        q = np.array([np.clip(A[0], x0, x1), np.clip(A[1], y0, y1)])
        col = tuple(float(v) * k for v in self.c_glow * 0.9)
        if np.linalg.norm(q - A) > 6:
            cv2.line(frame, (int(A[0] * 16), int(A[1] * 16)), (int(q[0] * 16), int(q[1] * 16)),
                     tuple(float(v) * k for v in self.c_core * 0.5 + self.c_glow * 0.5), 2, cv2.LINE_AA, shift=4)
        cv2.circle(frame, (int(A[0] * 16), int(A[1] * 16)), 2 * 16, tuple(float(v) * k for v in self.c_core), -1, cv2.LINE_AA, shift=4)
        sub = frame[Y0:Y1, X0:X1]
        sub[:] = sub * (1 - 0.72 * k) + self.pill_tint * 0.72 * k
        if self.tech:   # v1.6: faint frame + bright corner brackets
            rm = np.zeros((y1 - y0, x1 - x0), np.float32)
            cv2.rectangle(rm, (0, 0), (x1 - x0 - 1, y1 - y0 - 1), 1.0, 1, cv2.LINE_AA)
            rm = rm[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0][:, :, None] * (0.45 * k)
            frame[Y0:Y1, X0:X1] = frame[Y0:Y1, X0:X1] * (1 - rm) + self.c_glow * 0.9 * rm
            self._corners(frame, x0, y0, x1 - 1, y1 - 1, 9, tuple(float(v) for v in np.clip(self.c_glow * 1.05, 0, 1)), 2, k)
        else:
            cv2.rectangle(frame, (x0, y0), (x1 - 1, y1 - 1), col, 1, cv2.LINE_AA)
        frame[y0 + 4:y1 - 4, max(x0 + 1, 0):max(x0 + 4, 0)] = frame[y0 + 4:y1 - 4, max(x0 + 1, 0):max(x0 + 4, 0)] * (1 - k) + self.c_glow * k
        lay = tr.tag_layer
        if self.tech and self.a.tech_roll == 'on' and tr.slope and getattr(tr, 'roll', 1.0) < 1.0:
            lay = self._tag_roll(tr, tr.roll)
        self.blit(frame, lay, x + 14 + 2 - 30, y + 5 - 30, k, add_glow=(6, 0.25, k))

    def k_on(self, t):
        """global intensity of the highlighted trails: 1 in draw mode; 0.4 s ease-in for --reveal all"""
        if self.a.reveal != 'all':
            return 1.0
        return ease_out_cubic(seg(t, self.t_on, self.t_on + 0.4 * self.sec / 0.6))

    def ring(self, frame, P, R, alpha, z, ticks=0.0, width=2.0):
        if alpha <= 0.01: return
        W, H = self.W, self.H
        r = int(R + 16)
        x0, y0 = int(P[0]) - r, int(P[1]) - r
        lay = np.zeros((2 * r, 2 * r), np.float32)
        cc = (int((P[0] - x0) * 16), int((P[1] - y0) * 16))
        cv2.circle(lay, cc, int(R * 16), 1.0, int(width), cv2.LINE_AA, shift=4)
        if ticks:
            for k in range(4):
                a = ticks + k * math.pi / 2
                for da in (-0.22, 0.22):
                    pass
                p1 = (int((P[0] - x0 + math.cos(a) * (R + 5)) * 16), int((P[1] - y0 + math.sin(a) * (R + 5)) * 16))
                p2 = (int((P[0] - x0 + math.cos(a) * (R + 13)) * 16), int((P[1] - y0 + math.sin(a) * (R + 13)) * 16))
                cv2.line(lay, p1, p2, 1.0, 2, cv2.LINE_AA, shift=4)
        gl = cv2.GaussianBlur(lay, (0, 0), 3) * 1.2 + lay
        X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + 2 * r, W), min(y0 + 2 * r, H)
        if X1 <= X0 or Y1 <= Y0: return
        g = gl[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0][:, :, None] * alpha
        frame[Y0:Y1, X0:X1] = 1 - (1 - frame[Y0:Y1, X0:X1]) * (1 - np.clip(g * (self.c_core * 0.6 + self.c_glow * 0.6), 0, 1))

    def pill(self, frame, P, layer, alpha, side=1, dy=0.0):
        """small HUD label with leader line; side=+1 right of point, -1 left"""
        if alpha <= 0.01: return
        h, w = layer.shape[:2]
        gap = 26
        if side > 0 and P[0] + gap + w - 20 > self.W - 12: side = -1     # keep on screen
        if side < 0 and P[0] - gap - w + 20 < 12: side = 1
        x = P[0] + gap if side > 0 else P[0] - gap - w + 20
        y = P[1] - h / 2 + dy
        x0, y0 = int(x + 14), int(y + 22); x1, y1 = int(x + w - 14), int(y + h - 22)
        sub = frame[max(y0, 0):y1, max(x0, 0):x1]
        if sub.size:
            sub[:] = sub * (1 - 0.62 * alpha) + self.pill_tint * 0.62 * alpha
            cv2.rectangle(frame, (x0, y0), (x1 - 1, y1 - 1), tuple(float(v) * alpha + float(frame[y0, x0, i]) * (1 - alpha) for i, v in enumerate(self.c_glow * 0.9)), 1, cv2.LINE_AA)
        lx0 = P[0] + (10 if side > 0 else -10)
        lx1 = x0 if side > 0 else x1
        cv2.line(frame, (int(lx0 * 16), int(P[1] * 16)), (int(lx1 * 16), int((y + h / 2 + dy) * 16)),
                 tuple(float(v * alpha + 0.0) for v in self.c_glow), 1, cv2.LINE_AA, shift=4)
        self.blit(frame, layer, x, y, alpha)

    def markers(self, frame, z, c, t, s_head):
        st = self.to_scr(self.route[0], z, c); en = self.to_scr(self.route[-1], z, c)
        T = self.T
        # start lock-on ring (HUD 1.4 -> 1.0 snap)
        k = ease_out_expo(seg(t, T(1.85), T(2.35)))
        if t > T(1.85):
            self.ring(frame, st, 13 * lerp(2.2, 1.0, k), k * (0.85 + 0.15 * math.sin(t * 3)), z, ticks=t * 1.2)
            self.pill(frame, st, self.pin_start, ease_out_cubic(seg(t, T(2.1), T(2.6))), side=1 if not self.vertical else 1)
        # finish burst
        if t > T(4.95):
            kb = seg(t, T(4.95), T(5.75))
            self.ring(frame, en, 13 + 70 * ease_out_cubic(kb), (1 - kb) ** 1.5, z, width=3)
            k2 = ease_out_expo(seg(t, T(4.95), T(5.4)))
            self.ring(frame, en, 13 * lerp(2.2, 1.0, k2), k2 * (0.85 + 0.15 * math.sin(t * 3 + 1)), z, ticks=-t * 1.2)
            self.pill(frame, en, self.pin_end, ease_out_cubic(seg(t, T(5.1), T(5.6))), side=-1 if not self.vertical else 1)

    def text_card(self, frame, t):
        T = self.T
        k = ease_out_cubic(seg(t, T(5.30), T(6.00)))
        if k <= 0: return
        x0, y0, x1, y1 = self.card
        slide = (1 - k) * 40 * getattr(self, 'card_side', 1)
        x0s, x1s = int(x0 + slide), int(x1 + slide)
        # frosted glass: blur what's behind, darken, cold tint
        reg = frame[y0:y1, x0s:x1s]
        blur = cv2.GaussianBlur(reg, (0, 0), 16)
        glass = blur * 0.42 + self.glass_tint * 0.58 if not self.tech else blur * 0.5 + self.glass_tint * 0.5
        msk = np.zeros(reg.shape[:2], np.float32)
        rr = 18 if not self.tech else 3
        cv2.rectangle(msk, (rr, 0), (msk.shape[1] - rr, msk.shape[0]), 1, -1)
        cv2.rectangle(msk, (0, rr), (msk.shape[1], msk.shape[0] - rr), 1, -1)
        for cx in (rr, msk.shape[1] - rr - 1):
            for cy in (rr, msk.shape[0] - rr - 1):
                cv2.circle(msk, (cx, cy), rr, 1, -1, cv2.LINE_AA)
        msk = cv2.GaussianBlur(msk, (0, 0), 0.8)[:, :, None] * k
        reg[:] = reg * (1 - msk) + glass * msk
        # gradient hairline border: bright top-left -> faint bottom-right
        bd = np.zeros(reg.shape[:2], np.float32)
        cv2.rectangle(bd, (1, 1), (bd.shape[1] - 2, bd.shape[0] - 2), 1, 1, cv2.LINE_AA)
        gy, gx = np.mgrid[0:bd.shape[0], 0:bd.shape[1]].astype(np.float32)
        grad = 1 - 0.8 * (gx / bd.shape[1] * 0.5 + gy / bd.shape[0] * 0.5)
        reg[:] = reg + (bd * grad)[:, :, None] * self.c_glow * 0.55 * k
        if self.tech:
            self._tech_card(frame, x0s, y0, x1s, y1, k, t)
        # accent bar (left) wipes down
        kb = ease_io_cubic(seg(t, T(5.50), T(6.10)))
        bh = int((y1 - y0 - 56) * kb)
        if bh > 0:
            frame[y0 + 28:y0 + 28 + bh, x0s + 26:x0s + 30] = self.c_glow * 0.9 + 0.1
        tx = x0s + 52
        pad = 30
        # kicker (typewriter-ish reveal by clipping)
        kk = seg(t, T(5.55), T(6.05))
        kw = int(self.kick.shape[1] * ease_out_cubic(kk))
        if kw > 0:
            self.blit(frame, self.kick[:, :kw], tx - pad, y0 + 26 - pad, 1.0)
        # title glyphs: rise + fade, stagger
        ty = y0 + 56
        for i, gl in enumerate(self.glyphs):
            g, gp, gx0 = gl[:3]
            gy0 = gl[3] * self.title_lh if len(gl) > 3 else 0
            kg = ease_out_cubic(seg(t, T(5.60) + i * 0.06 * self.qs, T(5.60) + i * 0.06 * self.qs + 0.55 * self.qs))
            if kg <= 0: continue
            self.blit(frame, g, tx + gx0 - gp, ty + gy0 + (1 - kg) * 34 - gp, kg, add_glow=(10, 0.35, kg))
        # hairline divider
        kl = ease_io_cubic(seg(t, T(6.00), T(6.60)))
        ly = int(ty + self.f_title.size * 1.42) + (self.title_lines - 1) * self.title_lh
        lw = int((x1s - tx - 40) * kl)
        if lw > 0:
            ramp = np.linspace(1, 0.1, lw, dtype=np.float32)[:, None]
            frame[ly:ly + 2, tx:tx + lw] = frame[ly:ly + 2, tx:tx + lw] * (1 - ramp * 0.8) + (self.c_glow * ramp) * 0.8
        ks = ease_out_cubic(seg(t, T(6.05), T(6.65)))
        self.blit(frame, self.sub, tx - pad + (1 - ks) * 18, ly + 14 - pad, ks)
        kt = ease_out_cubic(seg(t, T(6.30), T(6.90)))
        tyy = ly + 14 + int(self.f_sub.size * 1.75)
        self.blit(frame, self.tag, tx - pad + (1 - kt) * 18, tyy - pad, kt * 0.95)
        if self.notes:   # v1.1 优点 / 缺点 lines, staggered after the tag
            ny0 = tyy + int(self.f_tag.size * 1.25) + self.note_gap
            flash = self.a.note_flash == 'on'
            qf = self.qs / 0.6                  # 1.0 at the default fast pace
            for i, (chip, body, _) in enumerate(self.notes):
                if flash:   # v1.5「一秒高光」: lines enter after the card is built, with a ~0.25 s theme-colour pulse
                    n0 = T(7.05) + i * 0.12 * qf
                    kn = ease_out_cubic(seg(t, n0, n0 + 0.22 * qf))
                else:
                    kn = ease_out_cubic(seg(t, T(6.50) + i * 0.10 * self.qs, T(6.50) + i * 0.10 * self.qs + 0.5 * self.qs))
                if kn <= 0: continue
                ny = ny0 + i * self.note_lh
                dx = (1 - kn) * 18
                cy = ny + int(self.note_fs * 0.08)
                bx = tx + chip.shape[1] + 12 - pad + dx
                fl = math.exp(-((t - (n0 + 0.09 * qf)) / (0.085 * qf)) ** 2) if flash else 0.0
                if fl > 0.01:
                    self._note_flash(frame, chip, tx + dx, cy, fl)
                    self._note_flash(frame, body, bx, ny - pad, fl)
                self.blit(frame, chip, tx + dx, cy, kn)
                self.blit(frame, body, bx, ny - pad, kn * 0.95)
                if fl > 0.01:   # brief over-bright core in the theme colour
                    self._note_flash(frame, body, bx, ny - pad, fl, core=True)
        # difficulty square (map's own symbol), pops after tag
        kq = ease_out_cubic(seg(t, T(6.65), T(7.05)))
        if kq > 0:
            sz = int(self.f_tag.size * 0.62 * (0.6 + 0.4 * kq))
            qx = int(tx + (self.tag.shape[1] - 2 * pad) + 14 + (1 - kt) * 18)
            qy = int(tyy + self.f_tag.size * 0.62 - sz / 2 + 4)
            sym = self.diff_syms.get(self.diff)
            if sym:
                col = hex2bgr(sym['color'])
            else:
                col = np.array(DIFF_COLORS.get(self.diff, (20, 80, 165))[::-1], np.float32) / 255
            if not sym or sym.get('lift', True):
                col = col * 0.6 + self.sym_lift * 0.4      # lift so it reads on dark glass
            if sym and not sym.get('lift', True):
                # dark symbol on dark glass: soft light halo behind it so the black square reads
                hp = 6
                hl = np.zeros((sz + 2 * hp, sz + 2 * hp), np.float32); hl[hp:-hp, hp:-hp] = 1
                hl = cv2.GaussianBlur(hl, (0, 0), 3)[:, :, None] * 0.55 * kq
                hy0, hx0 = qy - hp, qx - hp
                hreg = frame[hy0:hy0 + hl.shape[0], hx0:hx0 + hl.shape[1]]
                hreg[:] = 1 - (1 - hreg) * (1 - hl[:hreg.shape[0], :hreg.shape[1]] * (self.c_glow * 0.5 + 0.35))
            reg = frame[qy:qy + sz, qx:qx + sz]
            if sym and sym.get('shape') == 'circle':
                # v1.0.2: round symbol (e.g. the green ● 初级 marker on Wanlong / Yanqing maps)
                cm = np.zeros((sz * 4, sz * 4), np.uint8)
                cv2.circle(cm, (sz * 2, sz * 2), int(sz * 2 * 1.04), 255, -1, cv2.LINE_AA)
                ca = (cv2.resize(cm, (sz, sz), interpolation=cv2.INTER_AREA).astype(np.float32) / 255)[:, :, None] * kq
                reg[:] = reg * (1 - ca) + col * ca
                cv2.circle(frame, (qx + sz // 2, qy + sz // 2), sz // 2 + 1, tuple(float(v) * kq for v in self.c_glow), 1, cv2.LINE_AA)
                return
            reg[:] = reg * (1 - kq) + col * kq
            if sym and sym.get('star'):
                cx, cy, R = qx + sz / 2, qy + sz / 2 + sz * 0.03, sz * 0.36
                pts = [(cx + (R if i % 2 == 0 else R * 0.42) * math.sin(i * math.pi / 5),
                        cy - (R if i % 2 == 0 else R * 0.42) * math.cos(i * math.pi / 5)) for i in range(10)]
                pp = (np.array(pts) * 16).astype(np.int32).reshape(-1, 1, 2)
                star = np.zeros(reg.shape[:2], np.uint8)
                cv2.fillPoly(star, [pp - [qx * 16, qy * 16]], 255, cv2.LINE_AA, shift=4)
                sa = (star.astype(np.float32) / 255)[:, :, None] * kq
                reg[:] = reg * (1 - sa) + np.float32([1, 1, 1]) * sa
            cv2.rectangle(frame, (qx, qy), (qx + sz - 1, qy + sz - 1), tuple(float(v) * kq for v in self.c_glow), 1, cv2.LINE_AA)

    # glow_layer needs camera centre for partial_route conversions
    def frame_at(self, t):
        self._z, self._c = self.camera(t)
        return self.render(t)


_F = None
def _init(args):
    global _F; _F = Film(args)
def _job(t): return _F.frame_at(t)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--resort', required=True, help='resort id under resorts/ or a path')
    ap.add_argument('--routes', required=True,
                    help="comma list of routes.json names, skiing order (auto-bridged). v0.3: ';' separates trails "
                         "drawn together on one page, e.g. 'yinlong;tenglong_upper,tenglong_lower;hailong'")
    ap.add_argument('--multi', action='store_true', help='multi-route page look even for a single group')
    ap.add_argument('--names', default=None, help="multi: name tag per trail, comma list ('银龙,腾龙,海龙'); default route keys")
    ap.add_argument('--stagger', type=float, default=0.5, help='multi: seconds between stroke starts (auto-compressed '
                    'so the last stroke still ends at 5 s of the 8 s timeline)')
    ap.add_argument('--pace-by', choices=['equal', 'length'], default='equal',
                    help='multi: equal = every trail draws in the same time (default); length = same speed (px/s) for all, '
                         'use with --stagger 0 when trails share a section (it then draws once)')
    ap.add_argument('--tag-text-weight', type=float, default=120.0,
                    help='multi: how hard name tags avoid busy map areas (map labels); raise to ~300 on text-dense maps')
    ap.add_argument('--margin', type=float, default=None, help='camera margin around the bbox of all trails, fraction '
                    'per side (multi default 0.18; single: off = v0.1 framing)')
    ap.add_argument('--underdim', type=float, default=None, help='anti bleed-through: 0..1 darken+blur the map right '
                    'under the drawn line before glowing (default 1 in multi mode, 0 = off in single mode)')
    ap.add_argument('--underdim-radius', type=float, default=1.0, help='radius multiplier of --underdim (default 1)')
    ap.add_argument('--end-reveal', default='arrive', choices=['arrive', 'always'],
                    help="arrive (v0.3 default): the map's own end circle under the finish stays dark until the light "
                         "dot arrives; always = v0.1/v0.2 behaviour (lit from the start)")
    ap.add_argument('--title', required=True)
    ap.add_argument('--subtitle', default='')
    ap.add_argument('--tag', default='今日路线')
    ap.add_argument('--empty-name-hides', type=int, default=1,
                    help="v1.2.1: an empty entry in --names (e.g. 'A5,A6,,C5') means no name tag for that trail (0 = old behaviour: route key as name)")
    ap.add_argument('--route-themes', default=None,
                    help="v1.4: per-trail theme, comma list aligned with the ';' groups, e.g. 'purple,lightblue' ('' or '-' = page theme)")
    ap.add_argument('--slope', default='on', choices=['on', 'off'],
                    help="v1.2: official slope next to each name tag (multi pages), from resort.json 'slopes' + trails.json")
    ap.add_argument('--slope-map', default=None, help="v1.2: JSON file overriding resort.json 'slopes'")
    ap.add_argument('--pros', default=None, action='append', help='v1.1: 优点 line on the text card (verbatim copy); repeat for more lines')
    ap.add_argument('--cons', default=None, action='append', help='v1.1: 缺点 line on the text card (verbatim copy); repeat for more lines')
    ap.add_argument('--pros-label', default='优点')
    ap.add_argument('--cons-label', default='缺点')
    ap.add_argument('--note-order', default='pros,cons', help="order of the note lines, e.g. 'cons,pros'")
    ap.add_argument('--style', default='default', choices=['default', 'tech'],
                    help="v1.6: visual skin. tech = HUD/FUI (grid + scanlines on the dimmed map, data particles on the "
                         "trail, lock-on brackets, mono roll-up slope numbers, HUD text card). default = unchanged")
    ap.add_argument('--tech-roll', default='on', choices=['on', 'off'],
                    help='v1.6 (--style tech): slope numbers count up from 0 to the official value (~0.33 s); off = static')
    ap.add_argument('--font-mono', default=FONT_MONO,
                    help='v1.6: monospace face for numbers in --style tech')
    ap.add_argument('--note-flash', default='on', choices=['on', 'off'],
                    help="v1.5「一秒高光」(author preference, default on): 优点/缺点 lines enter after the card with a ~0.25 s "
                         "theme-colour pulse, then hold; pages with notes get --note-hold-extra more hold. off = v1.4 behaviour")
    ap.add_argument('--note-hold-extra', type=float, default=0.6,
                    help='v1.5: seconds added to the final hold of pages with notes when --note-flash on (default 0.6; '
                         'only when --duration is not given, fast pace)')
    ap.add_argument('--kicker', default=None, help='small top line (default: <resort name_en> · TRAIL HIGHLIGHT)')
    ap.add_argument('--start-label', default=None, help="default: resort.json style.start_label or 'START  山顶'")
    ap.add_argument('--end-label', default=None, help="default: resort.json style.end_label or 'FINISH  雪具大厅'")
    ap.add_argument('--difficulty', default='', help='初级/中级/高级/专家 (default: from routes.json)')
    ap.add_argument('--aspect', default='16:9', choices=['16:9', '9:16'])
    ap.add_argument('--speed', type=float, default=3.0, help='v0.4 pacing: draw/light-dot travel is S x faster than v0.1-v0.3 '
                    '(default 3 = author preference: ~1 s draw, 5 s page). 1 = legacy 8 s timeline (bit-identical to v0.3)')
    ap.add_argument('--reveal', choices=['draw', 'all', 'glow'], default='draw',
                    help="draw (default) = stroke travels along each trail; all/glow (v0.4.1) = every trail lights up "
                         "whole at once (0.4 s fade + one bloom pulse), tags/end rings together, ~3 s page")
    ap.add_argument('--pace', choices=['fast', 'legacy'], default=None, help='shortcut: legacy = --speed 1')
    ap.add_argument('--duration', type=float, default=None, help='total seconds (default: 8 legacy, 4+3/speed fast = 5 s)')
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--dim', type=float, default=None, help='0..1 strength of the dim/desaturate (default 1)')
    ap.add_argument('--theme', '--preset', dest='theme', default=None, choices=sorted(THEMES),
                    help='colour preset (default: resort.json style.theme or cyan). Single colours below override it')
    ap.add_argument('--core-color', default=None, help='line core, hex (cyan theme: #F2FFFF)')
    ap.add_argument('--glow-color', default=None, help='inner glow + card accents (cyan: #5FE6FF)')
    ap.add_argument('--bloom-color', default=None, help='outer bloom (cyan: #2F8CFF)')
    ap.add_argument('--accent-color', default=None, help='kicker text (cyan: #78EBFF)')
    ap.add_argument('--sub-color', default=None, help='subtitle text (default: theme, else v0.1 #D6E4F0)')
    ap.add_argument('--tag-color', default=None, help='small tag text (default: theme, else v0.1 #BEDEF5)')
    ap.add_argument('--glass-color', default=None, help='text card / HUD pill glass tint (default: theme, else v0.1 dark blue)')
    ap.add_argument('--width', type=float, default=None, help='glow line width multiplier (default 1; resort.json style.width)')
    ap.add_argument('--glow-gain', type=float, default=None, help='inner glow intensity multiplier (default 1)')
    ap.add_argument('--bloom-gain', type=float, default=None, help='outer bloom intensity multiplier (default 1)')
    ap.add_argument('--spot', type=float, default=None,
                    help='radius multiplier of the lit halo around the drawn route (default 1; <1 for close-up shots)')
    ap.add_argument('--fill', type=float, default=None,
                    help='camera: route bbox fills this fraction of the frame (e.g. 0.33 for a short segment); default: fit route')
    ap.add_argument('--font-bold', default=FONT_BOLD)
    ap.add_argument('--font-regular', default=FONT_REG)
    ap.add_argument('--out', required=True, help='output mp4')
    ap.add_argument('--crf', type=int, default=15)
    ap.add_argument('--mobile', help='also write a <=20MB H.264 copy here')
    ap.add_argument('--stills', help='comma list of times; writes PNGs next to --out (no video if --stills-only)')
    ap.add_argument('--stills-only', action='store_true')
    ap.add_argument('--workers', type=int, default=max(1, min(12, os.cpu_count() - 2)))
    a = ap.parse_args()
    if a.reveal == 'glow': a.reveal = 'all'
    if a.pace == 'legacy': a.speed = 1.0
    if a.speed <= 0: sys.exit('--speed must be > 0')
    a.note_extra = 0.0
    if a.duration is None:
        a.duration = 3.0 if a.reveal == 'all' else (8.0 if a.speed == 1 else 4.0 + 3.0 / a.speed)
        if (a.pros or a.cons) and a.note_flash == 'on' and a.speed != 1 and a.reveal != 'all':
            a.note_extra = max(0.0, a.note_hold_extra)
            a.duration += a.note_extra
    for fp in (a.font_bold, a.font_regular):
        if not fontutil.exists(fp):
            sys.exit('font not found: %r. %s' % (fp, fontutil.hint()))
    if a.style == 'tech' and not fontutil.exists(a.font_mono):
        a.font_mono = a.font_regular   # no monospace font installed: fall back to the CJK face
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    stem = os.path.splitext(a.out)[0]
    if a.stills:
        _init(a)
        for s in a.stills.split(','):
            p = '%s_t%s.png' % (stem, s.replace('.', 'p'))
            cv2.imwrite(p, _F.frame_at(float(s))); print('still', p)
        if a.stills_only: return
    F = Film(a)
    n = int(round(a.duration * a.fps))
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (F.W, F.H),
           '-r', str(a.fps), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(a.crf),
           '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709',
           '-color_trc', 'bt709', '-movflags', '+faststart', '-t', '%.3f' % a.duration, a.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    ts = [i / a.fps for i in range(n)]
    with mp.get_context('fork').Pool(a.workers, initializer=_init, initargs=(a,)) as pool:
        for i, fr in enumerate(pool.imap(_job, ts, chunksize=2)):
            ff.stdin.write(fr.tobytes())
            if i % 30 == 0: print('frame %d/%d' % (i, n), flush=True)
    ff.stdin.close(); ff.wait()
    print('wrote', a.out, os.path.getsize(a.out) // 1024, 'KB')
    if a.mobile:
        # 2-pass-free: target ~16 MB
        br = int(16 * 8 * 1024 / a.duration)   # kbit/s
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a.out, '-c:v', 'libx264', '-preset', 'slow',
                        '-b:v', '%dk' % min(br, 9000), '-maxrate', '%dk' % min(int(br * 1.3), 12000), '-bufsize', '%dk' % (br * 2),
                        '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-movflags', '+faststart', a.mobile], check=True)
        print('wrote', a.mobile, os.path.getsize(a.mobile) // 1024, 'KB')


if __name__ == '__main__':
    main()
