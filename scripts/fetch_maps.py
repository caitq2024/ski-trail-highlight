#!/usr/bin/env python3
"""Download trail maps and build each resort's base.jpg.  The maps are NOT shipped with this repo (they belong to
the resorts / original publishers); every coordinate in resorts/<id>/routes.json is in base.jpg pixels, so base.jpg
must be rebuilt exactly as recorded in resort.json -> map_source (URL, sha256, crop, scale).

  fetch_maps.py --resort aranya                 # one resort
  fetch_maps.py --all                           # every resort under resorts/
  fetch_maps.py --list                          # show resorts + whether base.jpg is present
  fetch_maps.py --resort wanlong --file ~/Downloads/wanlong.jpg   # use a file you downloaded yourself

  # start a NEW resort from a map you found (writes resorts/<id>/resort.json + SOURCES.md + base.jpg):
  fetch_maps.py --new myresort --url https://.../map.jpg --page https://... --name "某某滑雪场" \
                [--name-en "Some Resort"] [--crop x0,y0,x1,y1] [--scale 0.5] [--line-px 6]

Exit code != 0 when a download fails or the image size does not match what the routes were traced on.
"""
import argparse, datetime, hashlib, json, os, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
RESORTS = os.environ.get('SKI_RESORTS_DIR') or os.path.join(SKILL, 'resorts')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'
UA_MOBILE = ('Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) '
             'Mobile/15E148')


def http_get(url, referer=None, timeout=90, mobile=False):
    h = {'User-Agent': UA_MOBILE if mobile else UA, 'Accept': '*/*'}
    if referer:
        h['Referer'] = referer
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def resolve_url(ms):
    """Direct URL, or (for signed / expiring links) scrape the image URL from the article page with url_regex."""
    if ms.get('url_regex'):
        html = http_get(ms['page'], mobile=True).decode('utf-8', 'replace')
        m = re.search(ms['url_regex'], html)
        if not m:
            raise RuntimeError('image URL not found on page %s (page layout changed?)' % ms['page'])
        return m.group(0).replace('\\u0026', '&').replace('&amp;', '&')
    return ms['url']


def build_base(raw, ms, out_path):
    import numpy as np, cv2
    img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError('downloaded data is not an image (%d bytes)' % len(raw))
    h, w = img.shape[:2]
    want = ms.get('original_size')
    if want and [w, h] != list(want):
        raise RuntimeError('original is %dx%d but routes were traced on a %dx%d original; the source changed. '
                           'Re-trace (see SKILL.md) or find the same image.' % (w, h, want[0], want[1]))
    if ms.get('crop'):
        x0, y0, x1, y1 = ms['crop']
        img = img[y0:y1, x0:x1]
    s = float(ms.get('scale') or 1.0)
    if s != 1.0:
        img = cv2.resize(img, (round(img.shape[1] * s), round(img.shape[0] * s)), interpolation=cv2.INTER_AREA)
    bs = ms.get('base_size')
    if bs and [img.shape[1], img.shape[0]] != list(bs):
        img = cv2.resize(img, tuple(bs), interpolation=cv2.INTER_AREA)
    if not ms.get('crop') and s == 1.0 and raw[:3] == b'\xff\xd8\xff':
        open(out_path, 'wb').write(raw)          # uncropped JPEG: keep the original bytes (no re-encode)
    elif (ms.get('jpeg') or {}).get('encoder') == 'pil':   # reproduce the exact encoder the routes were checked on
        from PIL import Image
        j = ms['jpeg']
        Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).save(out_path, 'JPEG', quality=int(j.get('quality', 95)),
                                                                    subsampling=int(j.get('subsampling', 0)))
    else:
        cv2.imwrite(out_path, img, [cv2.IMWRITE_JPEG_QUALITY, int((ms.get('jpeg') or {}).get('quality', 95))])
    return img.shape[1], img.shape[0]


def fetch(rid, local_file=None, force=False):
    rdir = os.path.join(RESORTS, rid)
    rj = json.load(open(os.path.join(rdir, 'resort.json'), encoding='utf-8'))
    ms = rj.get('map_source')
    out = os.path.join(rdir, rj.get('base', 'base.jpg'))
    if os.path.exists(out) and not force and not local_file:
        print('[%s] base.jpg already present (use --force to rebuild)' % rid)
        return True
    if not ms:
        print('[%s] resort.json has no map_source; put base.jpg there by hand' % rid)
        return False
    try:
        if local_file:
            raw = open(os.path.expanduser(local_file), 'rb').read()
            src = local_file
        else:
            src = resolve_url(ms)
            raw = http_get(src, referer=ms.get('page'))
        sha = hashlib.sha256(raw).hexdigest()
        if ms.get('sha256') and sha != ms['sha256']:
            print('[%s] note: sha256 differs from the recorded file (re-encoded copy?); size check decides.' % rid)
        os.makedirs(os.path.join(rdir, 'original'), exist_ok=True)
        ext = os.path.splitext(ms.get('original_file_name') or 'map.jpg')[1] or '.jpg'
        open(os.path.join(rdir, 'original', 'map' + ext), 'wb').write(raw)
        w, h = build_base(raw, ms, out)
        print('[%s] ok  %s -> %s (%dx%d)' % (rid, src if len(src) < 100 else src[:97] + '...', out, w, h))
        return True
    except Exception as e:  # noqa: BLE001
        print('[%s] FAILED: %s\n  page: %s\n  Download the map in a browser and run: fetch_maps.py --resort %s --file <path>'
              % (rid, e, ms.get('page'), rid))
        return False


def new_resort(a):
    rid = a.new
    rdir = os.path.join(RESORTS, rid)
    if os.path.exists(os.path.join(rdir, 'resort.json')):
        sys.exit('resorts/%s already exists' % rid)
    os.makedirs(rdir, exist_ok=True)
    raw = open(os.path.expanduser(a.file), 'rb').read() if a.file else http_get(a.url, referer=a.page)
    import numpy as np, cv2
    img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        sys.exit('not an image')
    h, w = img.shape[:2]
    crop = [int(v) for v in a.crop.split(',')] if a.crop else None
    ms = {'url': a.url, 'page': a.page, 'original_file_name': os.path.basename((a.url or a.file or 'map.jpg').split('?')[0]),
          'sha256': hashlib.sha256(raw).hexdigest(), 'original_size': [w, h], 'crop': crop, 'scale': a.scale,
          'resize': 'cv2.INTER_AREA', 'downloaded': datetime.date.today().isoformat(),
          'note': 'All coordinates in routes.json / trace_spec.json are in base.jpg pixels.'}
    os.makedirs(os.path.join(rdir, 'original'), exist_ok=True)
    open(os.path.join(rdir, 'original', 'map' + (os.path.splitext(ms['original_file_name'])[1] or '.jpg')), 'wb').write(raw)
    bw, bh = build_base(raw, ms, os.path.join(rdir, 'base.jpg'))
    ms['base_size'] = [bw, bh]
    rj = {'name': a.name or rid, 'name_en': a.name_en or rid, 'base': 'base.jpg', 'map_source': ms,
          'line_px': a.line_px, 'crop': None, 'cover': [],
          'legend': 'TODO: read the map legend, e.g. green=初级 blue=中级 black=高级',
          'style': {'theme': 'cyan'}}
    json.dump(rj, open(os.path.join(rdir, 'resort.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for fn, obj in (('routes.json', {}), ('trace_spec.json', {'resort': rid, 'base': 'base.jpg', 'line_px': a.line_px, 'routes': {}}),
                    ('trails.json', {'resort': a.name or rid, 'trails': []})):
        p = os.path.join(rdir, fn)
        if not os.path.exists(p):
            json.dump(obj, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(os.path.join(rdir, 'SOURCES.md'), 'w', encoding='utf-8') as f:
        f.write('# %s — trail map sources\n\n| file | size | url | page | official? | downloaded |\n|---|---|---|---|---|---|\n'
                '| original/%s | %dx%d | %s | %s | TODO | %s |\n\nbase.jpg = crop %s, scale %s -> %dx%d\n'
                % (a.name or rid, 'map' + os.path.splitext(ms['original_file_name'])[1], w, h, a.url or a.file, a.page,
                   ms['downloaded'], crop, a.scale, bw, bh))
    print('created resorts/%s (base.jpg %dx%d). Next: fill legend / line_px in resort.json, trails in trails.json, '
          'then trace routes (SKILL.md step 3).' % (rid, bw, bh))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--resort', help='resort id (comma-separated for several)')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--force', action='store_true', help='rebuild even if base.jpg exists')
    ap.add_argument('--file', help='use a local copy of the original map instead of downloading')
    ap.add_argument('--new', help='create a new resort id from --url/--file')
    ap.add_argument('--url'); ap.add_argument('--page', default='')
    ap.add_argument('--name'); ap.add_argument('--name-en')
    ap.add_argument('--crop', help='x0,y0,x1,y1 in original pixels (cut legend panels / watermarks)')
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--line-px', type=float, default=6.0, help='trail line width on base.jpg in px')
    a = ap.parse_args()
    ids = sorted(d for d in os.listdir(RESORTS) if os.path.isfile(os.path.join(RESORTS, d, 'resort.json')))
    if a.new:
        if not (a.url or a.file):
            sys.exit('--new needs --url or --file')
        return new_resort(a)
    if a.list:
        for rid in ids:
            rj = json.load(open(os.path.join(RESORTS, rid, 'resort.json'), encoding='utf-8'))
            have = os.path.exists(os.path.join(RESORTS, rid, rj.get('base', 'base.jpg')))
            print('%-16s %-28s base.jpg: %s' % (rid, rj.get('name', ''), 'yes' if have else 'missing'))
        return
    todo = ids if a.all else (a.resort.split(',') if a.resort else [])
    if not todo:
        ap.error('give --resort <id>, --all, --list or --new')
    ok = all([fetch(r.strip(), a.file, a.force) for r in todo])
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
