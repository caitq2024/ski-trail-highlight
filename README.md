<div align="center">

# ski-trail-highlight · 雪道高光

**Log the runs you skied and how they felt. Your AI agent finds the official trail map, traces each run on it, and renders a glowing route video, ready to post, with one command.**<br>
**记下你滑过的雪道和感受，AI agent 自己找官方雪道图、描出路线，一条命令出一支能直接发的雪道高光视频。**

**English** | [简体中文](README.zh-CN.md)

![license](https://img.shields.io/badge/license-MIT-blue) ![python](https://img.shields.io/badge/python-3.9%2B-3776ab) ![agents](https://img.shields.io/badge/agents-Claude%20Code%20·%20Codex%20·%20Cursor%20·%20OpenClaw-555) ![models](https://img.shields.io/badge/model-any%20(bring%20your%20own)-2ea44f)

| Default look · 原特效 | Tech look · 科技特效 |
|---|---|
| <img src="docs/preview/default_aranya.gif" width="100%" alt="Default look: six blue runs at Aranya draw themselves down the map, then a glass card with pros and cons"> | <img src="docs/preview/tech_xueruyi.gif" width="100%" alt="Tech look: four runs at Snow Ruyi with lock-on brackets, rolling slope numbers and a HUD card"> |
| [▶ 25 s of the full film (default)](docs/preview/default_teaser.mp4) | [▶ 25 s of the full film (tech)](docs/preview/tech_teaser.mp4) |

</div>

## What it does

The author logged a 2025-26 season, three stages from snowplough to parallel, across eight resorts near Beijing and
Chongli. The repo turned that log into one 74.6 s film. The full log is
[`config/my_ski_log.example.yaml`](config/my_ski_log.example.yaml); copy it and put your own runs in.

Each page: the map dims and loses colour; your runs light up and **draw themselves from the top down** with a comet
of light. Name tags show the **official slope** for each run. A glass card slides in with the title, and then **your own
pros / cons** slide in with a one-second flash of colour. Each stage of your season has its own colour and a 3 s intro
card with your sentence. The output is a ≤ 24 MB phone version plus an HD master, 16:9 or 9:16.

### Three capabilities in one skill

| | | |
|---|---|---|
| ① **Find the trail map** | official, highest-resolution first; source, sha256 and crop are recorded so anyone can rebuild the same base image | `scripts/fetch_maps.py` · [`prompts/find_trail_map.md`](prompts/find_trail_map.md) |
| ② **Default look** | runs draw at 3× speed (about 1 s), 3 s intro card, pros/cons flash, colour themes green / light blue / purple / red / gold / grey "meh" | `make_video.py` |
| ③ **Tech look** | the same content with a HUD skin: grid and scanlines, data particles, lock-on brackets, slope numbers that count up, HUD card, scan-wipe transitions | `make_video.py --style tech` |

8 resorts ship with routes already traced (阿那亚, 万龙, 南山, 国家高山滑雪中心, 云顶, 雪如意, 太舞, 翠云山), 69
route keys in all. For a new resort, the agent finds the map and traces the runs you name; whenever it isn't sure
of a route, it asks you.

## Install

Requirements: Python 3.9+, ffmpeg, and a CJK font (Noto Sans CJK SC recommended).

```bash
git clone https://github.com/caitq2024/ski-trail-highlight.git
cd ski-trail-highlight
pip install -r requirements.txt
# fonts, if you have none: Ubuntu/Debian `sudo apt install fonts-noto-cjk ffmpeg` · macOS `brew install ffmpeg && brew install --cask font-noto-sans-cjk-sc`
```

**Use it with your agent.** No step depends on a particular model or vendor:

| Agent | How |
|---|---|
| Claude Code | clone into `~/.claude/skills/ski-trail-highlight` (it is a standard `SKILL.md` skill), then just ask: "用我的滑雪记录做雪道高光视频" |
| Codex · Cursor · Gemini CLI · Aider · others | open the repo folder: `AGENTS.md` points the agent to `SKILL.md`. Or say "read SKILL.md and follow it". If your agent has a skills folder for `SKILL.md`-style skills, clone the repo there |
| OpenClaw and other skill-based agents | put the folder wherever the agent loads skills from; the frontmatter in `SKILL.md` has the name, description and trigger words |
| No agent | everything is a plain CLI: fill in the config, run `make_video.py`. You trace new routes yourself (see SKILL.md step 3) |

## Quick start

```bash
# 1. Make your log (or ask your agent to interview you; see prompts/log_to_config.md)
cp config/my_ski_log.example.yaml config/my_ski_log.yaml      # then edit

# 2. Check it. This downloads any trail maps you need and lists routes that aren't traced yet
python3 scripts/make_video.py --config config/my_ski_log.yaml --check

# 3. Preview the key frames (fast), open out/default/*/*_card.png
python3 scripts/make_video.py --config config/my_ski_log.yaml --stills-only

# 4. Render
python3 scripts/make_video.py --config config/my_ski_log.yaml               # default look  -> out/default/
python3 scripts/make_video.py --config config/my_ski_log.yaml --style tech  # tech look     -> out/tech/
python3 scripts/make_video.py --config config/my_ski_log.yaml --aspect 9:16 # vertical, for Xiaohongshu / Douyin / Reels
```

Output: `out/<style>/ski_trails_full_mobile.mp4` (whole film, ≤ 24 MB), `<section>_mobile.mp4`, `ski_trails_full_master.mp4`
(HD, CRF 18), plus per-page mp4s and key-frame PNGs. When you run it again, only the pages you changed are re-rendered.

## The config

```yaml
sections:                                  # stages of your season, one colour each
  - id: lightblue
    theme: lightblue                       # cyan | lightblue | green | purple | red | gold | hard | meh
    kicker: "双板 · 半犁之后该玩"
    intro: "半犁式进阶平行阶段，我的速度一般在40以下"   # 3 s intro card, word for word
    tag: "双板 · 中级 ■"                    # ● ■ ◆ ★ become the map's own legend symbols
    pages:
      - id: wanlong
        resort: wanlong                    # folder in resorts/
        routes: [yulong, youlong]          # list = several runs on one page;  "a,b" = one run chained a → b
        names: ["玉龙", "游龙"]             # name tags; the official slope is appended automatically
        title: "万龙 · 玉龙 + 游龙"
        subtitle: "06 玉龙道 · 03 游龙道｜万龙滑雪场"
        pros: "游龙人超少且有意思。"         # your words, shown verbatim
        cons: "阴面风大很冷。"
        feeling: "notes for yourself, not rendered"
        render: {stagger: 0, pace_by: length}   # any render.py option for this page
```

The full annotated example is in [`config/my_ski_log.example.yaml`](config/my_ski_log.example.yaml) and a blank one in
[`config/my_ski_log.template.yaml`](config/my_ski_log.template.yaml). To list the route keys for a resort, run
`python3 scripts/route_check.py --resort wanlong --list`. All render options are in [`docs/RENDER_REFERENCE.md`](docs/RENDER_REFERENCE.md).

## Use your own model

Nothing in the pipeline calls an LLM API. The steps that need judgement are finding the map, placing guide points
and checking the traced line. They are written as instructions in [`SKILL.md`](SKILL.md) and [`prompts/`](prompts/),
and **your** agent carries them out by opening the PNGs, whichever model it runs on.

If your agent can't see images, plug in any vision model behind an OpenAI-compatible API:

```bash
export SKI_VLM_BASE_URL=https://api.openai.com/v1     # or OpenRouter, a LiteLLM / vLLM gateway, Ollama http://localhost:11434/v1, …
export SKI_VLM_API_KEY=your-own-key                # never committed; empty for local servers
export SKI_VLM_MODEL=your-vision-model
python3 scripts/route_check.py --resort aranya --routes "A5;A6_full"
python3 scripts/vlm.py --image route_check/aranya_overview.png --prompt-file prompts/check_route.md \
        --context "A5 流光 from the top of lift 2 to the base; A6 风谷 full"
```

## Trail maps and copyright

**No trail-map image is in this repo.** Each `resorts/<id>/resort.json` has a `map_source` entry: the public URL, the page
it was published on, the sha256 of the exact image the routes were traced on, and the crop/scale. `fetch_maps.py` downloads
it on your machine and rebuilds `base.jpg` pixel for pixel. Maps belong to the resorts and their publishers. Use them
for personal videos and credit the resort. Research notes for each map are in `resorts/<id>/SOURCES.md`.

## FAQ

**A download fails.** Sites move or block bots. Open the `page` listed in `resort.json → map_source` in a browser, save the
image, and run `fetch_maps.py --resort <id> --file <saved image>`. The size is checked, so a different image is rejected
instead of being used with routes that don't fit it.

**My resort isn't included.** Ask your agent. It follows `prompts/find_trail_map.md`, runs `fetch_maps.py --new …`, traces
your runs, shows you a `route_check` overview to confirm, and renders. Please contribute the resort folder back
(json files only, never the map).

**"font not found".** Install Noto Sans CJK SC, or point `SKI_FONT_BOLD` / `SKI_FONT_REGULAR` at any CJK font (`.ttc#index` is supported).

**Can it make up the copy for me?** It won't. The pros, cons and intro lines are shown exactly as you wrote them. Slopes come only from the official
tables in `trails.json`, and when there is no official number the slope is left out.

**How long does it take to render?** The author's 13-page season, both looks plus HD masters, took 27 min on a 16-core machine. Expect about 1–2 min
per page on a laptop. `--stills-only` previews take seconds.

**Vertical video?** `--aspect 9:16` (or `aspect: "9:16"` in the config). The card moves to the top or bottom automatically.

## Repository layout

| Path | Contents |
|---|---|
| `SKILL.md` | the agent instructions (workflow, config, tracing, checks) |
| `AGENTS.md` | pointer for Codex / Cursor / other agents |
| `scripts/` | `make_video.py` (one command), `fetch_maps.py`, `render.py`, `title_card.py`, `concat_pages.py`, `trace_route.py`, `trace_multi.py`, `route_check.py`, `vlm.py`, `fontutil.py` |
| `resorts/<id>/` | `resort.json` (map source, legend, style, slope mapping), `routes.json` (traced polylines), `trace_spec.json`, `trails.json` (official trail data), `SOURCES.md` |
| `config/` | the author's real example log, and a blank template |
| `prompts/` | model-agnostic instructions: finding a map, checking a route, turning notes into a config |
| `docs/` | render reference, preview media |
| `RELEASE_CHECK.md` | privacy / secrets audit of this release |

## Credits

The visual language was designed from the style cards in **[mg-styles-15](https://github.com/Vincentwei1021/mg-styles-15)** by
Yihao ([Vincentwei1021](https://github.com/Vincentwei1021)), MIT. The techniques used are 02 Line Art, 12 Aurora & Glass, 19 Sticker
Explainer and 22 HUD/FUI; the code here is a separate implementation, and the details are in [ATTRIBUTION.md](ATTRIBUTION.md).

MIT License · Copyright (c) 2026 Tianqin Cai ([caitq2024](https://github.com/caitq2024)). The mg-styles-15 style references remain Copyright (c) 2026 Vincentwei1021 (MIT, see [LICENSE-mg-styles-15](LICENSE-mg-styles-15)). Trail maps are not part of this repo; see [ATTRIBUTION.md](ATTRIBUTION.md).
