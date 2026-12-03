"""Find usable fonts on Linux / macOS / Windows without hard-coded personal paths.

Priority for each role (bold CJK, regular CJK, monospace):
  1. environment variable  SKI_FONT_BOLD / SKI_FONT_REGULAR / SKI_FONT_MONO
  2. well-known install locations (Noto Sans CJK SC, Source Han Sans SC, PingFang, Microsoft YaHei ...)
  3. `fc-match` (fontconfig), if installed

A path may carry a face index for .ttc collections:  /path/NotoSansCJK-Bold.ttc#2
(NotoSansCJK-*.ttc: index 2 = Simplified Chinese; it is picked automatically when no index is given.)
"""
import glob, os, shutil, subprocess

_H = os.path.expanduser('~')

_CANDIDATES = {
    'bold': [
        _H + '/.fonts/NotoSansCJKsc-Bold.otf', _H + '/.local/share/fonts/NotoSansCJKsc-Bold.otf',
        '/usr/share/fonts/opentype/noto/NotoSansCJKsc-Bold.otf', '/usr/share/fonts/noto-cjk/NotoSansCJKsc-Bold.otf',
        '/usr/share/fonts/google-noto-cjk/NotoSansCJKsc-Bold.otf',
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', '/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc',
        '/usr/share/fonts/google-noto-cjk/NotoSansCJK-Bold.ttc',
        _H + '/Library/Fonts/NotoSansCJKsc-Bold.otf', '/Library/Fonts/NotoSansCJKsc-Bold.otf',
        _H + '/Library/Fonts/SourceHanSansSC-Bold.otf', '/Library/Fonts/SourceHanSansSC-Bold.otf',
        '/System/Library/Fonts/PingFang.ttc#0',
        'C:/Windows/Fonts/msyhbd.ttc', 'C:/Windows/Fonts/simhei.ttf',
        '/usr/share/fonts/wqy-microhei/wqy-microhei.ttc', '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
    ],
    'regular': [
        _H + '/.fonts/NotoSansCJKsc-Regular.otf', _H + '/.local/share/fonts/NotoSansCJKsc-Regular.otf',
        '/usr/share/fonts/opentype/noto/NotoSansCJKsc-Regular.otf', '/usr/share/fonts/noto-cjk/NotoSansCJKsc-Regular.otf',
        '/usr/share/fonts/google-noto-cjk/NotoSansCJKsc-Regular.otf',
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', '/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc',
        '/usr/share/fonts/google-noto-cjk/NotoSansCJK-Regular.ttc',
        _H + '/Library/Fonts/NotoSansCJKsc-Regular.otf', '/Library/Fonts/NotoSansCJKsc-Regular.otf',
        _H + '/Library/Fonts/SourceHanSansSC-Regular.otf', '/Library/Fonts/SourceHanSansSC-Regular.otf',
        '/System/Library/Fonts/PingFang.ttc#0',
        'C:/Windows/Fonts/msyh.ttc', 'C:/Windows/Fonts/simsun.ttc',
        '/usr/share/fonts/wqy-microhei/wqy-microhei.ttc', '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
    ],
    'mono': [
        '/usr/share/fonts/adobe-source-code-pro/SourceCodePro-Medium.otf',
        _H + '/.fonts/SourceCodePro-Medium.otf', _H + '/.local/share/fonts/SourceCodePro-Medium.otf',
        '/usr/share/fonts/opentype/source-code-pro/SourceCodePro-Medium.otf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', '/usr/share/fonts/dejavu/DejaVuSansMono.ttf',
        '/usr/share/fonts/dejavu-sans-mono-fonts/DejaVuSansMono.ttf',
        '/System/Library/Fonts/Menlo.ttc#0', '/System/Library/Fonts/SFNSMono.ttf',
        'C:/Windows/Fonts/consola.ttf',
    ],
}
_ENV = {'bold': 'SKI_FONT_BOLD', 'regular': 'SKI_FONT_REGULAR', 'mono': 'SKI_FONT_MONO'}
_FC = {'bold': 'Noto Sans CJK SC:style=Bold', 'regular': 'Noto Sans CJK SC:style=Regular', 'mono': 'monospace'}


def split(spec):
    """'file.ttc#2' -> ('file.ttc', 2); plain path -> (path, auto index)."""
    path, idx = spec, None
    if '#' in os.path.basename(spec):
        path, s = spec.rsplit('#', 1)
        idx = int(s)
    if idx is None:
        idx = 2 if os.path.basename(path).startswith('NotoSansCJK-') and path.endswith('.ttc') else 0
    return path, idx


def exists(spec):
    return bool(spec) and os.path.isfile(split(spec)[0])


def _fc_match(pattern, need_cjk):
    if not shutil.which('fc-match'):
        return None
    try:
        args = ['fc-match', '-f', '%{file}#%{index}', pattern + (':lang=zh-cn' if need_cjk else '')]
        out = subprocess.run(args, capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return None
    return out if out and exists(out) else None


def find(role):
    env = os.environ.get(_ENV[role])
    if env and exists(env):
        return env
    for c in _CANDIDATES[role]:
        if exists(c):
            return c
    for pat in sorted(glob.glob(_H + '/.fonts/*CJK*sc*' + ('Bold' if role == 'bold' else 'Regular') + '*')):
        return pat
    if role == 'regular':
        # fontconfig often maps "sans-serif:Regular" to a serif (Fang/Song) face; prefer the Regular sibling of
        # whatever bold sans face was found (e.g. FandolHei-Bold -> FandolHei-Regular)
        b = find('bold')
        if b:
            path, idx = split(b)
            for old, new in (('Bold', 'Regular'), ('bold', 'regular'), ('Bd', 'Rg')):
                sib = os.path.join(os.path.dirname(path), os.path.basename(path).replace(old, new))
                if sib != path and os.path.isfile(sib):
                    return sib
    return _fc_match(_FC[role], role != 'mono')


def load(spec, size):
    from PIL import ImageFont
    path, idx = split(spec)
    return ImageFont.truetype(path, size, index=idx)


def hint():
    return ('No CJK font found. Install Noto Sans CJK SC (Linux: `sudo apt install fonts-noto-cjk` / '
            '`sudo dnf install google-noto-sans-cjk-fonts`; macOS: `brew install --cask font-noto-sans-cjk-sc`) '
            'or point SKI_FONT_BOLD / SKI_FONT_REGULAR (and optionally SKI_FONT_MONO) at font files.')


FONT_BOLD = find('bold') or ''
FONT_REG = find('regular') or ''
FONT_MONO = find('mono') or ''
