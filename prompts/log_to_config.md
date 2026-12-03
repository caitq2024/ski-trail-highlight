# Turn the user's ski notes into my_ski_log.yaml · 把用户的雪道感受整理成配置

Ask (or read from their notes), then fill `config/my_ski_log.yaml` following `config/my_ski_log.example.yaml`.

1. **Stages** (sections): how did their skiing progress this season? e.g. 入门 / 半犁进阶平行 / 中级以上.
   For each stage: a short kicker (e.g. 「双板 · 入门道」), one sentence for the intro card in their words
   (e.g. what they could do and their speed), and a colour (green / lightblue / purple / … or let them pick).
2. **Pages** per stage: which resort, which trails (names or numbers as on the map), in skiing order, and whether
   several trails should share one page. If they chained trails in one run ("A then B"), use `"a,b"`.
3. **Feelings** per page: what they liked (优点) and disliked (缺点). Keep their wording. One short line each.
   If they give a long story, put it in `feeling:` and ask which part they want on screen.
4. Optional: a page title / subtitle style they like (default: 「雪场 · 雪道」 / 「编号 英文名｜雪场全名」), a tag line
   such as 「双板 · 中级 ■」, vertical 9:16 or landscape 16:9, default or tech look.

Rules: never invent feelings, slopes or lengths; don't "polish" their sentences (fixing line breaks or adding a full
stop is fine); trails you can't find on the map → ask, don't guess. Run `make_video.py --check` when done.
