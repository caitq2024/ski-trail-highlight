---
name: ski-trail-highlight
description: 滑雪雪道高光视频：用户记录自己滑过的雪道和感受（阶段 → 雪场 → 雪道 + 优点/缺点），agent 找官方雪道图、在图上精确描出路线，一条命令渲染成带发光描线、文字卡、优缺点高光的合集视频（16:9 或 9:16，原特效或科技特效）。Ski trail highlight videos - the user logs the runs they skied and how each felt; the agent finds the official trail map, traces the exact route on it, and renders glowing route-draw pages with text cards and a pros/cons flash into one film (default or tech/HUD look). Triggers - 滑雪 vlog、雪道高光、雪道特效、路线高亮、今日路线、滑雪路线动画、雪季总结、雪场 + 雪道名（如「万龙 长龙道」「阿那亚 A5」）、ski trail highlight、ski run map animation、ski season recap.
---

# ski-trail-highlight · 雪道高光特效

**What it makes**: one 5–6 s page per resort. The trail map dims; the user's trails light up and draw themselves
from the top down with a glowing comet; a glass card slides in with the title, the trail names with official
slopes, and the user's own pros / cons, which flash once. Pages are grouped into sections (stages of the user's
progress, one colour per stage), each opened by a 3 s intro card, then joined into one mobile-sized film
(≤ 24 MB) plus an HD master.

**This file is for the agent** (Claude Code, Codex, Cursor, OpenClaw, Gemini CLI, or any agent that can run shell
commands and look at images). No step calls a particular model or cloud: the vision steps ("look at the map",
"check the red line") are done by *you*, the agent, by opening the PNGs. If you cannot see images, use
`scripts/vlm.py`, which calls any OpenAI-compatible endpoint the user configures (see "No vision?" below).

Paths below are relative to this skill folder (`SK`).

## Three capabilities

| # | Capability | Entry point |
|---|---|---|
| ① | Find / download the trail map (official, high-res first) and record its source | `scripts/fetch_maps.py`, `prompts/find_trail_map.md` |
| ② | Default look 原特效: draw downward ×3 speed, 3 s intro card, pros/cons one-second flash, themes green / lightblue / purple / meh … | `scripts/make_video.py` (default) |
| ③ | Tech look 科技特效: grid + scanlines, data particles, lock-on brackets, rolling slope numbers, HUD card, scan-wipe transitions | `scripts/make_video.py --style tech` |

## Workflow (do these in order)

### 0. Setup (once)
```bash
pip install -r requirements.txt          # numpy opencv-python scipy Pillow PyYAML
ffmpeg -version                          # must exist
python3 scripts/fetch_maps.py --list     # resorts that ship with traced routes
```
Fonts: a CJK font is found automatically (Noto Sans CJK SC / Source Han Sans / PingFang / YaHei). If render.py
says "font not found", install Noto Sans CJK SC or set `SKI_FONT_BOLD` / `SKI_FONT_REGULAR`.

### 1. Get the user's log into a config
- If the user already has `config/my_ski_log.yaml`, read it. Otherwise copy `config/my_ski_log.template.yaml`
  (blank) or `config/my_ski_log.example.yaml` (the author's real season) and fill it **from what the user tells you**
  (`prompts/log_to_config.md` has the interview questions).
- **Copy rule**: `intro`, `pros`, `cons`, `title` are shown word for word. Use the user's own words. You may fix line
  breaks and add a full stop; never invent, embellish or "improve" them. A page without pros/cons is fine.
- Never invent slopes or lengths. Slopes on name tags come only from `resorts/<id>/trails.json` (official tables).

### 2. Make sure every resort has its map
```bash
python3 scripts/make_video.py --config config/my_ski_log.yaml --check
```
`--check` downloads missing maps for known resorts and lists every route key that is not traced yet.
- Known resort, map missing → `fetch_maps.py --resort <id>` (make_video does this for you).
- Download blocked (site down, needs login) → ask the user to download the page's image in a browser, then
  `fetch_maps.py --resort <id> --file <path>`. The image must be the same size as recorded (`original_size`).
- **New resort** → capability ①: follow `prompts/find_trail_map.md` to find the official map (coloured line per
  trail + names + legend, ≥ 2000 px, no watermark), then
  ```bash
  python3 scripts/fetch_maps.py --new <id> --url <image-url> --page <page-url> --name "中文名" --name-en "English" \
          [--crop x0,y0,x1,y1] [--scale 0.5] [--line-px 6]
  ```
  Fill `legend`, `difficulty_symbols`, `line_px` in `resorts/<id>/resort.json`, the trail list + official
  length/slope in `trails.json`, and write `SOURCES.md` (URL, date, resolution, official or not, why this one).

### 3. Trace missing routes (only for trails not in routes.json)
1. Open `base.jpg` and 3–8× zoomed crops. Write rough guide points along each trail **in skiing direction** into
   `trace_spec.json` (format: header of `scripts/trace_route.py`; example: `resorts/aranya/trace_spec.json`).
   Arrows or labels break the line → split into strokes; straight bits `deg:1`, bends `deg:2–5`; pin start/end
   circles with `pin_start` / `pin_end`; `color`: blue / green / black / red / orange / lightblue.
2. Run `python3 scripts/trace_route.py resorts/<id>/trace_spec.json --only <key>` (single colour), or
   `python3 scripts/trace_multi.py resorts/<id>/trace_spec.json --only <key> --merge-new` for colour changes along a trail, light-blue lines,
   long bends (`mode: track`), stretches hidden by labels (`fit: false`), or red lift lines on top of the trail.
3. **Check it**: `python3 scripts/route_check.py --resort <id> --routes "<key>;<key2>"` and open every PNG. The
   red line must sit on the dark core of the map's coloured line for the whole length; start and end must be where
   the user said. Where lines run close together (lift top stations), confirm which line it is from the label and
   the start circle. **If you are not sure, stop and show the user the overview image and ask.** Do not render a
   route you have not checked.
4. Only part of a trail (e.g. "between the two crossings") → start/end at the centre line of the crossing trail;
   write in `notes` which crossing it is.

### 4. Preview the cards
```bash
python3 scripts/make_video.py --config config/my_ski_log.yaml --stills-only [--only green.wanlong]
```
Open every `<page>_card.png` (t = 4.2 s) and `_t1p5.png` (mid-draw). Check: text matches the user's words, card
does not cover a route, name tags do not overlap, the legend symbol on the tag line matches the map's legend.

### 5. Render everything
```bash
python3 scripts/make_video.py --config config/my_ski_log.yaml               # default look  -> out/default/
python3 scripts/make_video.py --config config/my_ski_log.yaml --style tech  # tech look     -> out/tech/
```
Unchanged pages are skipped on re-runs. Vertical (小红书 / 抖音): `--aspect 9:16`.

### 6. Deliver
Tell the user where `ski_trails_full_mobile.mp4` (≤ 24 MB, for phones), `<section>_mobile.mp4` and the HD
`ski_trails_full_master.mp4` are, the total length, and anything you were unsure about (route ends, guessed
connectors between trails: the bridge between two segments is a smooth curve, not a trail drawn on the map).

## Config cheat sheet (`config/my_ski_log.example.yaml` has the full annotated example)
```yaml
output: {dir: ../out, style: default, aspect: "16:9", mobile_max_mb: 24, master: true}
sections:
  - id: green                 # one stage of your progress
    theme: green              # cyan | lightblue | green | purple | red | gold | hard | meh
    kicker: "双板 · 入门道"
    intro: "这时候我学会了犁式转弯，滑行速度只能控制在30以下。"   # intro card, verbatim
    tag: "双板 · 初级 ●"       # ● ■ ◆ ★ at the end -> the map's legend symbol
    pages:
      - id: wanlong
        resort: wanlong                      # folder under resorts/
        routes: changlong_to_lift            # "a,b" = one trail chained; [a, b] = several trails on one page
        names: ["01 长龙道"]                  # name tags (+ official slope); "" = no tag for that trail
        title: "万龙 · 长龙道"
        subtitle: "01 长龙道 · 4.16 km｜万龙滑雪场"
        pros: "最佳体验，5公里长度适中。"        # verbatim
        cons: "贵。"                          # verbatim
        feeling: "free notes, not rendered"
        render: {spot: 0.5}                  # any render.py flag (underscores ok): stagger, pace_by, fill, width ...
```
Useful per-page `render:` flags: `stagger: 0, pace_by: length` when trails share their upper part (draws the shared
stretch once); `spot: 0.3, width: 1.0, underdim_radius: 1.7` for short trails; `route_themes: [purple, lightblue]`
(page key, not under render) for one colour per trail; `reveal: all` lights all trails at once (3 s page).
Full flag list: `python3 scripts/render.py --help` and `docs/RENDER_REFERENCE.md`.

## Resorts that ship traced (maps are downloaded at run time, never committed)

| id | resort | traced route keys | legend |
|---|---|---|---|
| `aranya` | 阿那亚·崇礼 | A3 A4 A5 A6_upper A6_lower A6_full A6_blue A7 A8 | blue=中级 black=高级 |
| `wanlong` | 万龙滑雪场 | changlong changlong_to_lift yinlong tenglong hailong weilong yulong yulong_blue youlong youlong_east youlong_blue wucai(_from_summit) yunlong(_from_summit) jinlong jinlong_upper | green●/blue■/black◆/双黑 |
| `nanshan` | 北京南山 | mid_old (C1) mid_new (C2) | 浅天蓝=中级 |
| `yanqing_alpine` | 国家高山滑雪中心 | rock_silkroad rock_upper(_from_h2) rainbow rainbow_peak rosy_clouds haituo_upper(_alt) haituo_full ski_out_upper ski_out_lower | green/blue/**red=高级**/**black=专家** |
| `genting` | 云顶滑雪公园 | 8E_22G_22A_lower 8E 8E_to_22G 22G 22G_rev 22A 22A_lower 8D_upper 8D_mid 8E_8D mantuoluo_1a shaoyao_6a | green●/blue■/black◆ |
| `xueruyi` | 雪如意 | A5 A6 A5_red A6_blue A6_lower_shared C1 C2 C2_lower C5 | green/blue/red=高级/black |
| `thaiwoo` | 太舞 | waltz_4c salsa_4j | green●/blue■/black◆ |
| `cuiyunshan` | 翠云山银河 | virgo scorpio_b1 pisces_b2 cancer_b3 capricorn_a6 aries_a8 | green/blue/black |

`python3 scripts/route_check.py --resort <id> --list` prints every key with its label. Each map's legend differs
(延庆 red = 高级, black = 专家); `difficulty_symbols` in resort.json keeps card symbols consistent with the map.

## Look and timing (defaults chosen by the author after several review rounds; keep them unless the user asks)
- `--reveal draw --speed 3`: ~1 s draw from top to bottom, 5 s page; pages with pros/cons get +0.6 s hold (5.6 s).
- Intro card 3.0 s. Mobile film: 0.4 s dip-to-black between pages (tech: scan-wipe).
- Timeline (default): 0–0.64 s push-in · 0.55–1.0 s dim · 1.0–2.0 s draw · 2.0 s finish ring · 2.2–3.0 s card
  · ~3.0 s pros/cons slide in with a 0.25 s theme-colour flash · hold to the end.
- `--style tech` changes only the skin; content, routes and timing are identical.

## No vision? Use any model you like
All vision steps are "open this PNG and look". Agents without image input can call:
```bash
export SKI_VLM_BASE_URL=https://your-openai-compatible-endpoint/v1   # OpenAI, OpenRouter, Ollama, vLLM, LiteLLM, ...
export SKI_VLM_API_KEY=...        # your own key; nothing is bundled
export SKI_VLM_MODEL=<a vision model id on that endpoint>
python3 scripts/vlm.py --image route_check/aranya_overview.png --prompt-file prompts/check_route.md \
        --context "user said: A5 流光, from the top of lift 2 to the base"
```

## Files
| path | what |
|---|---|
| `scripts/make_video.py` | config → all pages, intro cards, section films, full film (cached per page) |
| `scripts/fetch_maps.py` | download + verify + crop/scale maps into `resorts/<id>/base.jpg`; `--new` starts a resort |
| `scripts/render.py` | one page (multi-process frames → ffmpeg x264); `--help` lists every flag |
| `scripts/title_card.py` | section intro card |
| `scripts/concat_pages.py` | join pages with transitions under a size budget, or CRF master |
| `scripts/trace_route.py`, `trace_multi.py`, `routelib.py` | semi-automatic tracing (colour segmentation + centre snapping) |
| `scripts/route_check.py` | overview + zoomed crops of traced routes for checking |
| `scripts/vlm.py` | optional OpenAI-compatible vision call |
| `scripts/fontutil.py` | cross-platform font discovery |
| `resorts/<id>/` | resort.json (map_source, legend, style, slopes), routes.json, trace_spec.json, trails.json, SOURCES.md |
| `config/` | example + template ski logs |
| `prompts/` | model-agnostic instructions for the agent's judgement steps |
| `docs/RENDER_REFERENCE.md` | every render option, themes, timelines |

## Known pitfalls
- Changing the base image (other size, other season) invalidates every coordinate: re-trace and re-check.
- Multi-trail pages push name tags away from busy areas of the map (dense forest can look like text); look at the card.
- The final framing may zoom out a little to make room for the card; `render: {margin: 0.12}` or `--aspect 9:16`.
- A transfer between two trails that the map does not draw is a smooth Bézier; say so when delivering.
- Very short trails on a small map get soft when zoomed; prefer the largest official map.
