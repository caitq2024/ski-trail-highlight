#!/usr/bin/env python3
"""Join several page mp4s (e.g. one per resort) into one mobile mp4 with a short transition between pages.

  concat_pages.py page1.mp4 page2.mp4 page3.mp4 --out all_mobile.mp4 [--transition fadeblack|wipeleft|fade|slideleft]
                  [--tdur 0.4] [--max-mb 19]

All pages are scaled/padded to the first page's size and fps. The transition uses ffmpeg xfade (dip-to-black by
default; each page loses --tdur of overlap). The video bitrate is chosen from the total duration so that the file
stays under --max-mb (default 19 MB, i.e. <= 20 MB for 小红书/微信). There is no audio track (the pages have none).
"""
import argparse, json, os, subprocess, sys


def probe(p):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                          'stream=width,height,r_frame_rate:format=duration', '-of', 'json', p],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    s = j['streams'][0]
    n, d = s['r_frame_rate'].split('/')
    return int(s['width']), int(s['height']), float(n) / float(d), float(j['format']['duration'])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('pages', nargs='+', help='page mp4s in order')
    ap.add_argument('--out', required=True)
    ap.add_argument('--transition', default='fadeblack',
                    help="ffmpeg xfade transition (fadeblack, wipeleft, fade, ...) or v1.6 'scanwipe' (tech style)")
    ap.add_argument('--tdur', type=float, default=0.4, help='transition length in seconds')
    ap.add_argument('--max-mb', type=float, default=19.0, help='size budget of the output')
    ap.add_argument('--crf', type=float, default=None, help='v1.3: quality mode (e.g. 18) for HD masters: no size budget')
    a = ap.parse_args()
    if len(a.pages) < 1:
        sys.exit('need at least one page')
    info = [probe(p) for p in a.pages]
    W, H, fps, _ = info[0]
    total = sum(i[3] for i in info) - a.tdur * (len(info) - 1)
    # bitrate budget: 96% of max-mb for video (container overhead), capped like render.py --mobile
    br = int(a.max_mb * 0.96 * 8 * 1024 / total)
    br = min(br, 9000)
    fl = []
    for k, p in enumerate(a.pages):
        fl.append('[%d:v]scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2,'
                  'fps=%g,format=yuv420p,setsar=1,settb=AVTB[v%d]' % (k, W, H, W, H, fps, k))
    last, acc = 'v0', info[0][3]
    for k in range(1, len(a.pages)):
        off = acc - a.tdur
        lab = 'x%d' % k
        tr = a.transition
        if tr == 'scanwipe':
            # v1.6 (--style tech): a thin bright scan line wipes top -> bottom (new page above it), soft trail behind
            # (no st()/ld(): xfade evaluates the expression from several slice threads that share those registers)
            d, ab = '(Y-H*(1-P))', 'if(lt(Y,H*(1-P)),B,A)'
            tr = ("custom:expr='if(eq(PLANE,0),min(255,%s+150*exp(-pow(%s/2.5,2))+40*exp(-pow(%s/26,2))*lt(Y,H*(1-P))),%s)'"
                  % (ab, d, d, ab))
        fl.append('[%s][v%d]xfade=transition=%s:duration=%g:offset=%.4f[%s]' % (last, k, tr, a.tdur, off, lab))
        last, acc = lab, off + info[k][3]
    cmd = ['ffmpeg', '-y', '-loglevel', 'error']
    for p in a.pages:
        cmd += ['-i', p]
    rate = (['-crf', '%g' % a.crf] if a.crf is not None else
            ['-b:v', '%dk' % br, '-maxrate', '%dk' % int(br * 1.3), '-bufsize', '%dk' % (br * 2)])
    cmd += ['-filter_complex', ';'.join(fl), '-map', '[%s]' % last, '-an',
            '-c:v', 'libx264', '-preset', 'slow'] + rate + ['-pix_fmt', 'yuv420p', '-profile:v', 'high', '-movflags', '+faststart', a.out]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    subprocess.run(cmd, check=True)
    mb = os.path.getsize(a.out) / 1024 / 1024
    print('wrote %s  %.1f s  %.1f MB  (%d kbit/s, %s %.2fs x %d)' % (a.out, total, mb, br, a.transition, a.tdur, len(a.pages) - 1))
    if a.crf is None and mb > a.max_mb + 1:
        print('WARNING: over budget; rerun with a lower --max-mb', file=sys.stderr)


if __name__ == '__main__':
    main()
