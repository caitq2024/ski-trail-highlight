# Attribution · 致谢与来源

## mg-styles-15 (MIT) — design references
The look of this tool was designed with the style cards of **15 Motion Design Styles / mg-styles-15** by
Yihao ([@Vincentwei1021](https://github.com/Vincentwei1021)): https://github.com/Vincentwei1021/mg-styles-15 — Copyright (c) 2026 Vincentwei1021,
MIT License (full text: [`LICENSE-mg-styles-15`](LICENSE-mg-styles-15)). Thank you!

Techniques borrowed (re-implemented from scratch in Python/OpenCV; no code or asset from that repo is copied here):

| Here | Style card in mg-styles-15 |
|---|---|
| big canvas + camera push-in on the map | 19 Sticker Explainer (paperclip) |
| dark pool around the subject, glass card with lit top-left / dark bottom-right edges | 12 Aurora & Glassmorphism |
| self-drawing constant-width glowing line, follow-the-pen camera | 02 Line Art |
| lock-on rings / brackets, kicker typewriter, `--style tech` grid, scanlines, HUD panel | 22 Cyberpunk HUD / FUI |
| review loop (look at key frames, fix, re-render) | `rubric.md` workflow |

If you build on this, please link back to both repositories.

## Trail maps — not included
No trail-map image is committed. `resorts/<id>/resort.json → map_source` records the public URL, the page it was
published on, the sha256 of the exact file the routes were traced on, and the crop/scale applied.
`scripts/fetch_maps.py` downloads it on your machine. Maps belong to the resorts and their publishers; use them
for personal, non-commercial videos, credit the resort, and follow the publisher's terms.
Per-resort research notes (which maps were considered, which are official): `resorts/<id>/SOURCES.md`.

## Trail data
Trail names, lengths and slopes in `resorts/<id>/trails.json` come from the official map tables and, where noted
in each file, from third-party ski-travel sites. Each entry says where it came from; nothing is estimated.

## Route geometry
`routes.json` / `trace_spec.json` (polylines in base-map pixels) were traced by the author with the scripts in this
repo and are released under this repo's MIT licence.

## Fonts
Not bundled. Recommended: Noto Sans CJK SC (SIL OFL 1.1) and Source Code Pro (SIL OFL 1.1).

## Preview media
`docs/preview/` holds short clips / frames of the author's own published 2025-26 season video, made with this tool.
