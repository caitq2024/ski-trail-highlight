# Find a trail map · 找雪道图

Use with any agent that can browse / curl. Goal: the resort's **official** bird's-eye trail map in which every trail
is **one coloured line** (green = beginner, blue = intermediate, black/red = advanced, by that map's legend) with
trail names or numbers, lifts drawn separately, and a legend. That style is what the tracer and the glow look best on.

## Where to look (in this order)
1. Official site / official WeChat account article / mini-program assets / official Weibo / official app.
2. Ticket or travel agencies that repost the official map at full size (e.g. regional ski-trip sites), news articles.
3. skiresort.info / skiresort.com "trail map", skimap.org.
Search terms: `<resort> 雪道图`, `<resort> 雪道全景图`, `<resort> 雪道开放计划`, `<resort> trail map`, local nicknames
of the resort (some agencies use a different name).

## Pick
- Prefer: official, latest season, ≥ 2000 px wide, no watermark, clean lines, legend readable.
- Reject: satellite images, photos of signboards, hand-made sketches, maps where trails are not single lines.
- Same artwork in several sizes → take the largest. Watermark or a frame → note a crop rectangle
  (`--crop x0,y0,x1,y1`) that removes it without cutting trails. Very large maps (> 4000 px) → `--scale 0.5–0.6`.
- If several candidates remain, show the user thumbnails and ask which one matches their memory.

## Record (resorts/<id>/SOURCES.md)
For each candidate: file, resolution, season/year, official or repost, watermark, style fit, recommended or not,
image URL and the page it came from, download date, and what you tried that failed (login wall, 404, anti-bot).
Never claim an image is official unless the page says so. Never fabricate a URL.

## Also collect (resorts/<id>/trails.json)
Trail list with number, Chinese/English name, difficulty, **official** length / vertical drop / average & max slope
and which unit the source uses (degrees vs percent — never convert percent to degrees), and the source of each
number. Leave a field null if no source gives it.

## Then
```bash
python3 scripts/fetch_maps.py --new <id> --url <image-url> --page <page-url> --name "中文名" --name-en "Name" \
        [--crop x0,y0,x1,y1] [--scale s] [--line-px <trail line width on base.jpg>]
```
