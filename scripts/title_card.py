#!/usr/bin/env python3
"""title_card.py (v1.1): a short opening card for a collection (合集开头卡), in the same theme as the pages.

  title_card.py --bg page1.mp4 --theme green --kicker "双板 · 入门道" \
      --line "这时候我学会了犁式转弯，滑行速度只能控制在30以下。" --out /tmp/intro.mp4 [--duration 1.4]

Background = first frame of --bg (a page mp4 or an image), blurred, darkened and tinted with the theme's glass
colour, with a soft theme-coloured glow. Text: kicker (accent colour, tracked) -> hairline divider (glow colour) ->
the collection sentence (white bold, soft glow). The sentence is used verbatim; if it is wider than ~62 % of the
frame it is broken after a full-width comma/semicolon (the punctuation stays on the first line).
Default 3.0 s (v1.8, author's final preference 2026-12-02; v1.7 used 3.5 s -> --duration 3.5, v1.2-v1.6 used 2.5 s -> --duration 2.5).
(v1.2: 1.5 s read too short.) Timeline: 0-0.35 s background fades up from black; kicker types in; divider wipes; sentence rises in; hold.
Concatenate it in front of the pages with concat_pages.py (its transition dips to black between clips).
"""
import argparse, math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from render import THEMES, hex2bgr, FONT_BOLD, FONT_REG  # noqa: E402
import fontutil  # noqa: E402


def ease(x):
    x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3


def seg(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a)))


def text_layer(txt, font, fill, tracking=0, pad=40):
    w = int(sum(font.getlength(c) for c in txt) + tracking * max(0, len(txt) - 1)) + 2 * pad
    asc, desc = font.getmetrics()
    im = Image.new('RGBA', (w, asc + desc + 2 * pad), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    x = pad
    for c in txt:
        dr.text((x, pad), c, font=font, fill=fill); x += font.getlength(c) + tracking
    return np.asarray(im).astype(np.float32)[:, :, [2, 1, 0, 3]] / 255.0, pad


def blit(frame, L, x, y, op, glow=None):
    h, w = L.shape[:2]; x, y = int(round(x)), int(round(y))
    X0, Y0, X1, Y1 = max(x, 0), max(y, 0), min(x + w, frame.shape[1]), min(y + h, frame.shape[0])
    if X1 <= X0 or Y1 <= Y0 or op <= 0: return
    S = L[Y0 - y:Y1 - y, X0 - x:X1 - x]; A = S[:, :, 3:4] * op
    dst = frame[Y0:Y1, X0:X1]
    if glow is not None:
        g = cv2.GaussianBlur(A[:, :, 0], (0, 0), glow[0])[:, :, None] * glow[1]
        dst[:] = 1 - (1 - dst) * (1 - g * glow[2])
    dst[:] = dst * (1 - A) + S[:, :, :3] * A


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--bg', required=True, help='page mp4 (first frame used) or an image')
    ap.add_argument('--theme', default='cyan', choices=sorted(THEMES))
    ap.add_argument('--kicker', default='')
    ap.add_argument('--line', required=True, help='collection sentence (verbatim)')
    ap.add_argument('--duration', type=float, default=3.0, help='v1.8 default 3.0 s (author final pick); --duration 3.5 = v1.7 cards, --duration 2.5 = v1.2-v1.6 cards')
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--size', default=None, help='WxH (default: size of --bg)')
    ap.add_argument('--font-bold', default=FONT_BOLD)
    ap.add_argument('--font-regular', default=FONT_REG)
    ap.add_argument('--style', default='default', choices=['default', 'tech'],
                    help='v1.6: tech = HUD card (grid + scanlines, snapping corner brackets, typewriter text + cursor)')
    ap.add_argument('--still', default=None, help='also write the fully built frame as PNG')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    th = THEMES[a.theme]
    if a.bg.lower().endswith(('.mp4', '.mov', '.mkv')):
        cap = cv2.VideoCapture(a.bg); ok, bg = cap.read(); cap.release()
        if not ok: sys.exit('cannot read ' + a.bg)
    else:
        bg = cv2.imread(a.bg)
    if a.size:
        W, H = map(int, a.size.lower().split('x')); bg = cv2.resize(bg, (W, H), interpolation=cv2.INTER_AREA)
    H, W = bg.shape[:2]
    glow = hex2bgr(th['glow']); glass = hex2bgr(th.get('glass', '#0A1420'))
    b = cv2.GaussianBlur(bg.astype(np.float32) / 255, (0, 0), W / 90)
    gray = b.mean(2, keepdims=True)
    b = (b * 0.35 + gray * 0.65) * 0.30 + glass * 0.58 * 0.9
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.55)) ** 2 + ((yy - H / 2) / (H * 0.55)) ** 2)
    halo = np.exp(-r ** 2 * 2.2)[:, :, None]
    vign = np.clip(1.15 - 0.55 * r, 0.45, 1.0)[:, :, None]
    base = np.clip((b + glow * halo * 0.08) * vign, 0, 1)

    sc = H / 1080
    f_line = fontutil.load(a.font_bold, int(66 * sc))
    f_kick = fontutil.load(a.font_bold, int(26 * sc))
    width = lambda s: sum(f_line.getlength(c) for c in s)
    lines = [a.line]
    if width(a.line) > W * 0.62:
        cuts = [i + 1 for i, c in enumerate(a.line[:-1]) if c in '，；、：,;']
        if cuts:
            mw = lambda i: max(width(a.line[:i]), width(a.line[i:]))
            best = min(mw(i) for i in cuts)
            # near-ties (<= 5 %): take the later cut, so the first line carries more (reads better than a stub)
            i = max(i for i in cuts if mw(i) <= best * 1.05)
            lines = [a.line[:i], a.line[i:]]
    ac = tuple(int(round(v * 255)) for v in hex2bgr(th['accent'])[::-1])
    kick, kp = text_layer(a.kicker.upper(), f_kick, ac + (255,), tracking=int(8 * sc))
    L = [text_layer(s, f_line, (255, 255, 255, 255), tracking=int(2 * sc)) for s in lines]
    lh = int(f_line.size * 1.45)
    block = kick.shape[0] - 2 * kp + int(34 * sc) + len(L) * lh
    y0 = int(H / 2 - block / 2)
    ky = y0; dy = ky + kick.shape[0] - 2 * kp + int(14 * sc); ly0 = dy + int(22 * sc)

    tech = a.style == 'tech'
    if tech:
        # static HUD texture: 64 px grid, + marks, scanlines (multiplied in), all in the theme glow colour
        g = np.zeros((H, W), np.float32); gs = int(64 * sc)
        g[gs // 2::gs, :] = 0.05; g[:, gs // 2::gs] = 0.05
        for yy_ in range(gs // 2, H, gs * 4):
            for xx_ in range(gs // 2, W, gs * 4):
                g[max(yy_ - 6, 0):yy_ + 7, xx_] = 0.18; g[yy_, max(xx_ - 6, 0):xx_ + 7] = 0.18
        scl = np.ones((H, 1, 1), np.float32); scl[::3] = 0.94
        base = np.clip(base * scl + g[:, :, None] * glow, 0, 1)
        # per-character reveal positions for the typewriter
        def cum(lay_p, s_):
            lay, p = lay_p
            xs = [p]; x = p
            for ch in s_:
                x += f_line.getlength(ch) + int(2 * sc); xs.append(x)
            return xs
        cums = [cum(L[i], lines[i]) for i in range(len(lines))]
        nch = sum(len(x) for x in lines)
        accent = hex2bgr(th['accent'])

    def corners(fr, x0, y0, x1, y1, Lc, col, wdt=2, alpha=1.0):
        if alpha <= 0.01: return
        m = np.zeros(fr.shape[:2], np.float32)
        for (X, Y, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            cv2.line(m, (int(X), int(Y)), (int(X + sx * Lc), int(Y)), 1.0, wdt, cv2.LINE_AA)
            cv2.line(m, (int(X), int(Y)), (int(X), int(Y + sy * Lc)), 1.0, wdt, cv2.LINE_AA)
        m = m[:, :, None] * alpha
        fr[:] = fr * (1 - m) + np.float32(col) * m

    def frame_tech(t):
        kb = ease(seg(t, 0.0, 0.3))
        fr = base * kb
        # screen frame brackets (5 % safe margin) snap in
        k1 = 1 - 2 ** (-10 * seg(t, 0.05, 0.45))
        m = int(W * 0.05); o = (1 - k1) * 40 * sc
        corners(fr, m - o, m - o, W - m + o, H - m + o, int(46 * sc), tuple(float(v) * 0.8 for v in glow), 2, k1)
        # scan band once across the frame
        kc = seg(t, 0.0, 0.7)
        if 0 < kc < 1:
            yl = kc * (H + 80) - 40
            ys = np.arange(H, dtype=np.float32)[:, None, None]
            band = np.exp(-((ys - yl) / (18 * sc)) ** 2) * 0.10 * math.sin(math.pi * kc)
            fr = 1 - (1 - fr) * (1 - band * glow)
        # kicker: typewriter (clip) + block cursor
        kk = seg(t, 0.15, 0.5)
        kw = int(kick.shape[1] * kk)
        if kw > 0:
            blit(fr, kick[:, :kw], W / 2 - kick.shape[1] / 2, ky - kp, 1.0)
        # divider
        kl = ease(seg(t, 0.3, 0.65))
        dw = int(W * 0.22 * kl)
        if dw > 1:
            ramp = 1 - np.abs(np.linspace(-1, 1, dw, dtype=np.float32))[:, None] * 0.85
            x0 = int(W / 2 - dw / 2)
            fr[dy:dy + 2, x0:x0 + dw] = fr[dy:dy + 2, x0:x0 + dw] * (1 - ramp * 0.85) + glow * ramp * 0.85
        # text block brackets snap 1.3 -> 1.0
        wmax = max(lay.shape[1] - 2 * p for lay, p in L)
        bx0, bx1 = W / 2 - wmax / 2 - 56 * sc, W / 2 + wmax / 2 + 56 * sc
        by0, by1 = ky - 34 * sc, ly0 + len(L) * lh + 24 * sc
        k2 = 1 - 2 ** (-10 * seg(t, 0.25, 0.6))
        cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2; sF = 1.3 - 0.3 * k2
        corners(fr, cx + (bx0 - cx) * sF, cy + (by0 - cy) * sF, cx + (bx1 - cx) * sF, cy + (by1 - cy) * sF,
                int(24 * sc), tuple(float(v) for v in np.clip(glow * 1.1 + 0.1, 0, 1)), 2, k2)
        # sentence: typewriter, ~0.8 s for the whole line(s), then a blinking block cursor
        n_on = nch * seg(t, 0.45, 1.25)
        done = 0; cur = None
        for i, (lay, p) in enumerate(L):
            ni = len(lines[i]); vis = int(min(ni, max(0, n_on - done)))
            x_l = W / 2 - lay.shape[1] / 2; y_l = ly0 + i * lh - p
            if vis > 0:
                cw = int(cums[i][vis]) + (p if vis == ni else 0)
                blit(fr, lay[:, :cw], x_l, y_l, 1.0, glow=(10 * sc, 0.5, np.array(glow)))
            if n_on - done < ni + 1e-6 and cur is None:
                cur = (x_l + cums[i][vis] + 4 * sc, ly0 + i * lh)
            done += ni
        if cur is None:
            lay, p = L[-1]; cur = (W / 2 - lay.shape[1] / 2 + cums[-1][-1] + 4 * sc, ly0 + (len(L) - 1) * lh)
        if t > 0.4 and (t < 1.25 or int((t - 1.25) * 2.5) % 2 == 0):
            x0, y0 = int(cur[0]), int(cur[1] + f_line.size * 0.18)
            fr[y0:y0 + int(f_line.size * 1.0), x0:x0 + int(f_line.size * 0.12)] = accent
        return fr

    def frame_at(t):
        if tech:
            return frame_tech(t)
        kb = ease(seg(t, 0.0, 0.35))
        fr = base * kb
        kk = ease(seg(t, 0.12, 0.5))
        kw = int(kick.shape[1] * kk)
        if kw > 0:
            blit(fr, kick[:, :kw], W / 2 - kick.shape[1] / 2, ky - kp, 1.0)
        kl = ease(seg(t, 0.25, 0.7))
        dw = int(W * 0.22 * kl)
        if dw > 1:
            ramp = 1 - np.abs(np.linspace(-1, 1, dw, dtype=np.float32))[:, None] * 0.85
            x0 = int(W / 2 - dw / 2)
            fr[dy:dy + 2, x0:x0 + dw] = fr[dy:dy + 2, x0:x0 + dw] * (1 - ramp * 0.85) + glow * ramp * 0.85
        for i, (lay, p) in enumerate(L):
            k = ease(seg(t, 0.3 + i * 0.12, 0.85 + i * 0.12))
            blit(fr, lay, W / 2 - lay.shape[1] / 2, ly0 + i * lh - p + (1 - k) * 26 * sc, k,
                 glow=(10 * sc, 0.5, np.array(glow) * k))
        return fr

    n = int(round(a.duration * a.fps))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H),
           '-r', str(a.fps), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15',
           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', a.out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    rng = np.random.default_rng(7)
    for i in range(n):
        fr = frame_at(i / a.fps)
        fr = fr + rng.normal(0, 0.006, fr.shape[:2])[:, :, None].astype(np.float32)   # grain vs banding
        pr.stdin.write((np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    pr.stdin.close(); pr.wait()
    if a.still:
        cv2.imwrite(a.still, (np.clip(frame_at(a.duration), 0, 1) * 255 + 0.5).astype(np.uint8))
    print('wrote %s  %.2f s  (%d lines)' % (a.out, n / a.fps, len(lines)))


if __name__ == '__main__':
    main()
