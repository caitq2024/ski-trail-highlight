#!/usr/bin/env python3
"""One command from your ski log to finished videos.

  make_video.py --config config/my_ski_log.example.yaml                 # default look
  make_video.py --config my_ski_log.yaml --style tech                   # tech / HUD look
  make_video.py --config my_ski_log.yaml --only green.wanlong --stills-only   # quick key frames of one page
  make_video.py --config my_ski_log.yaml --check                        # validate config + routes, render nothing
  make_video.py --config my_ski_log.yaml --dry-run                      # print the commands

Reads the config (YAML or JSON; see config/my_ski_log.example.yaml), downloads any missing trail maps
(fetch_maps.py), renders every page (render.py), one intro card per section (title_card.py), and joins them
(concat_pages.py) into:
  <out>/<style>/<section>/<page>.mp4, <page>_mobile.mp4, <page>_card.png   one page
  <out>/<style>/<section>/intro.mp4                                         section intro card
  <out>/<style>/<section>_mobile.mp4                                        one section
  <out>/<style>/<name>_mobile.mp4  (and <name>_master.mp4)                  everything
(<style> = default | tech, so both looks can live side by side.)
Pages are re-rendered only when their settings changed (a .args.json sits next to each page), so editing one
page's copy and re-running is cheap.  --force re-renders everything.
"""
import argparse, json, os, shlex, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
PY = sys.executable or 'python3'


def load_config(path):
    txt = open(path, encoding='utf-8').read()
    if path.endswith(('.yaml', '.yml')):
        try:
            import yaml
        except ImportError:
            sys.exit('PyYAML is needed for .yaml configs: pip install pyyaml  (or write the config as .json)')
        return yaml.safe_load(txt)
    return json.loads(txt)


def resort_dir(rid):
    d = os.path.join(os.environ.get('SKI_RESORTS_DIR') or os.path.join(SKILL, 'resorts'), rid)
    return d if os.path.isfile(os.path.join(d, 'resort.json')) else (rid if os.path.isfile(os.path.join(rid, 'resort.json')) else None)


def routes_arg(r):
    """'a,b' = one trail made of chained segments; a list = several trails on one page (joined with ';')."""
    if isinstance(r, (list, tuple)):
        return ';'.join(','.join(x) if isinstance(x, (list, tuple)) else str(x) for x in r)
    return str(r)


def flags(extra):
    out = []
    for k, v in (extra or {}).items():
        f = '--' + str(k).replace('_', '-')
        if v is True:
            out.append(f)
        elif v is False or v is None:
            continue
        else:
            out += [f, str(v)]
    return out


def page_cmd(cfg, sec, pg, style, aspect, out_mp4, mobile, stills, stills_only):
    g = cfg.get('defaults') or {}
    names = pg.get('names')
    routes = routes_arg(pg['routes'])
    cmd = [PY, os.path.join(HERE, 'render.py'), '--resort', pg['resort'], '--routes', routes,
           '--title', pg['title'], '--theme', pg.get('theme') or sec.get('theme') or 'cyan']
    for key, flag in (('subtitle', '--subtitle'), ('kicker', '--kicker'), ('tag', '--tag'),
                      ('pros', '--pros'), ('cons', '--cons'), ('difficulty', '--difficulty')):
        v = pg.get(key, sec.get(key) if key in ('kicker', 'tag') else None)
        if v:
            cmd += [flag, str(v)]
    if names is not None:
        cmd += ['--names', ','.join(names) if isinstance(names, (list, tuple)) else str(names)]
        if ';' not in routes:
            cmd.append('--multi')            # one trail with a name tag -> multi-trail layout (name tag + slope)
    if pg.get('route_themes'):
        rt = pg['route_themes']
        cmd += ['--route-themes', ','.join(x or '-' for x in rt) if isinstance(rt, (list, tuple)) else str(rt)]
    if style == 'tech':
        cmd += ['--style', 'tech']
    if aspect:
        cmd += ['--aspect', aspect]
    cmd += flags(g.get('render')) + flags(sec.get('render')) + flags(pg.get('render'))
    cmd += ['--out', out_mp4, '--stills', stills]
    if stills_only:
        cmd.append('--stills-only')
    elif mobile:
        cmd += ['--mobile', mobile]
    return cmd


def validate(cfg):
    errs = []
    secs = cfg.get('sections') or []
    if not secs:
        errs.append('config has no sections')
    for s in secs:
        for k in ('id', 'pages'):
            if k not in s:
                errs.append('section %r: missing %s' % (s.get('id'), k))
        for p in s.get('pages') or []:
            tag = '%s.%s' % (s.get('id'), p.get('id'))
            for k in ('id', 'resort', 'routes', 'title'):
                if k not in p:
                    errs.append('%s: missing %s' % (tag, k))
            rd = resort_dir(p.get('resort', ''))
            if not rd:
                errs.append('%s: resort %r not found under resorts/ (new resort? see SKILL.md step 2)' % (tag, p.get('resort')))
                continue
            known = json.load(open(os.path.join(rd, 'routes.json'), encoding='utf-8'))
            known = known.get('routes', known)
            groups = routes_arg(p.get('routes', '')).split(';')
            for grp in groups:
                for key in grp.split(','):
                    if key.strip() and key.strip() not in known:
                        errs.append('%s: route %r not traced yet in %s/routes.json (known: %s)'
                                    % (tag, key.strip(), p['resort'], ', '.join(sorted(known))))
            n = p.get('names')
            if isinstance(n, (list, tuple)) and len(n) != len(groups):
                errs.append('%s: %d names for %d trails' % (tag, len(n), len(groups)))
    return errs


def run(cmd, dry):
    print('$ ' + ' '.join(shlex.quote(c) for c in cmd), flush=True)
    if not dry:
        subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config', required=True)
    ap.add_argument('--style', choices=['default', 'tech'], help='overrides output.style')
    ap.add_argument('--aspect', choices=['16:9', '9:16'], help='overrides output.aspect')
    ap.add_argument('--out', help='output dir (overrides output.dir)')
    ap.add_argument('--only', help='comma list of section or section.page ids to render (no joining unless whole sections)')
    ap.add_argument('--stills-only', action='store_true', help='only key frames (fast preview of cards and routes)')
    ap.add_argument('--check', action='store_true', help='validate the config and routes, then stop')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--force', action='store_true', help='re-render pages even if unchanged')
    ap.add_argument('--no-master', action='store_true', help='skip the HD master of the whole film')
    ap.add_argument('--no-fetch', action='store_true', help='do not download missing trail maps')
    a = ap.parse_args()

    cfg = load_config(a.config)
    o = cfg.get('output') or {}
    style = a.style or o.get('style', 'default')
    aspect = a.aspect or o.get('aspect', '16:9')
    cfg_dir = os.path.dirname(os.path.abspath(a.config))
    out = os.path.join(os.path.abspath(a.out or os.path.join(cfg_dir, o.get('dir', 'out'))), style)
    name = o.get('name', 'ski_trails_full')
    stills = str(o.get('stills', '0.95,1.5,2.05,3.1,4.2'))
    card_t = str(o.get('card_still', '4.2'))
    if card_t not in stills.split(','):
        stills += ',' + card_t

    errs = validate(cfg)
    if errs:
        print('config problems:\n  - ' + '\n  - '.join(errs), file=sys.stderr)
        sys.exit(2)
    sections = cfg['sections']
    only = set((a.only or '').split(',')) - {''}

    def wanted(sid, pid=None):
        return not only or sid in only or (pid and '%s.%s' % (sid, pid) in only)

    if not a.no_fetch and not a.dry_run:
        import fetch_maps
        need = sorted({p['resort'] for s in sections for p in s['pages'] if wanted(s['id'], p['id'])})
        for rid in need:
            rd = resort_dir(rid)
            rj = json.load(open(os.path.join(rd, 'resort.json'), encoding='utf-8'))
            if not os.path.exists(os.path.join(rd, rj.get('base', 'base.jpg'))):
                if not fetch_maps.fetch(os.path.basename(os.path.normpath(rd))):
                    sys.exit('could not get the trail map for %s (see message above)' % rid)
    if a.check:
        print('config OK: %d sections, %d pages' % (len(sections), sum(len(s['pages']) for s in sections)))
        return

    full_mobile, full_master, report = [], [], []
    for s in sections:
        sid = s['id']
        sdir = os.path.join(out, sid)
        os.makedirs(sdir, exist_ok=True)
        pages_m, pages_hd = [], []
        for p in s['pages']:
            if not wanted(sid, p['id']):
                continue
            mp4 = os.path.join(sdir, p['id'] + '.mp4')
            mob = os.path.join(sdir, p['id'] + '_mobile.mp4')
            cmd = page_cmd(cfg, s, p, style, aspect, mp4, mob, stills, a.stills_only)
            sig = os.path.join(sdir, p['id'] + '.args.json')
            same = (not a.force and not a.stills_only and os.path.exists(mp4) and os.path.exists(mob)
                    and os.path.exists(sig) and json.load(open(sig, encoding='utf-8')) == cmd[1:])
            if same:
                print('= %s.%s unchanged, skipped' % (sid, p['id']))
            else:
                run(cmd, a.dry_run)
                if not a.dry_run and not a.stills_only:
                    json.dump(cmd[1:], open(sig, 'w', encoding='utf-8'), ensure_ascii=False)
            stem = os.path.splitext(mp4)[0]
            card = stem + '_t' + card_t.replace('.', 'p') + '.png'
            if os.path.exists(card) and not a.dry_run:
                import shutil
                shutil.copyfile(card, stem + '_card.png')
            pages_m.append(mob); pages_hd.append(mp4)
            report.append('%s.%s  %s' % (sid, p['id'], stem + '_card.png'))
        if a.stills_only or not pages_m:
            continue
        seq_m, seq_hd = list(pages_m), list(pages_hd)
        if s.get('intro') and wanted(sid):
            intro = os.path.join(sdir, 'intro.mp4')
            cmd = [PY, os.path.join(HERE, 'title_card.py'), '--bg', pages_hd[0], '--theme', s.get('theme', 'cyan'),
                   '--kicker', s.get('kicker', ''), '--line', s['intro'], '--out', intro, '--still', os.path.join(sdir, 'intro.png')]
            if style == 'tech':
                cmd += ['--style', 'tech']
            if s.get('intro_duration'):
                cmd += ['--duration', str(s['intro_duration'])]
            run(cmd, a.dry_run)
            seq_m.insert(0, intro); seq_hd.insert(0, intro)
        tr = ['--transition', o.get('transition') or ('scanwipe' if style == 'tech' else 'fadeblack')]
        if wanted(sid):
            run([PY, os.path.join(HERE, 'concat_pages.py')] + tr + seq_m +
                ['--out', os.path.join(out, sid + '_mobile.mp4'), '--max-mb', str(o.get('section_max_mb', 23))], a.dry_run)
        full_mobile += seq_m; full_master += seq_hd
    if not a.stills_only and full_mobile and not only:
        tr = ['--transition', o.get('transition') or ('scanwipe' if style == 'tech' else 'fadeblack')]
        run([PY, os.path.join(HERE, 'concat_pages.py')] + tr + full_mobile +
            ['--out', os.path.join(out, name + '_mobile.mp4'), '--max-mb', str(o.get('mobile_max_mb', 24))], a.dry_run)
        if o.get('master', True) and not a.no_master:
            run([PY, os.path.join(HERE, 'concat_pages.py')] + tr + full_master +
                ['--out', os.path.join(out, name + '_master.mp4'), '--crf', '18'], a.dry_run)
    print('\nDone. Look at every card before you share it:\n  ' + '\n  '.join(report))


if __name__ == '__main__':
    main()
