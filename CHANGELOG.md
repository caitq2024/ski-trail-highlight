# CHANGELOG · ski-trail-highlight

## v2.0 — 2026-12-03（公开发布版 / public release）
- 新入口 `scripts/make_video.py`：读 `config/my_ski_log.yaml`（阶段 → 雪场页 → 雪道 + 优缺点），自动下载底图、逐页渲染（按参数缓存）、开头卡、分段合集、总片手机版 + 高清母版；`--style tech` 出科技特效版，`--stills-only` 快速预览，`--check` 校验配置和路线键名。
- 新 `scripts/fetch_maps.py`：雪道图不再随仓库分发；`resort.json → map_source` 记录 URL / 页面 / sha256 / 裁剪 / 缩放 / 编码，运行时下载并逐像素复原 base.jpg（8 个雪场都已验证）；`--new` 从找到的图新建雪场。
- 新 `scripts/route_check.py`（路线核对总览 + 放大裁图）、`scripts/vlm.py`（可选，任意 OpenAI 兼容视觉模型）、`scripts/fontutil.py`（跨平台字体发现，`SKI_FONT_*` 环境变量）。
- 渲染结果和 v1.8 逐像素一致（回归：legacy 阿那亚、科技版太舞、紫色国家高山）。
- 去掉所有私有路径、人名和环境绑定；示例配置是作者已公开发布的那支视频的完整内容。

## v1.8 — 2026-12-02（第五轮）
- title_card.py 默认时长 3.5 s → **3.0 s**（作者最终偏好：3.5 s 又有点长）。`--duration 3.5`（v1.7）和 `--duration 2.5`（v1.2–v1.6）都可以重现旧卡。
- 内容：浅蓝开头卡的句子改成「半犁式进阶平行阶段，我的速度一般在40以下。」（作者原话，只补了句末「。」），在「，」处断行。

## v1.7 — 2026-12-02（第四轮）
- `--style tech` 定为**可选风格**（作者 12-02：「科技版很好看」），SKILL.md 写了用法；默认风格不变。
- title_card.py 默认时长 2.5 s → **3.5 s**（作者：三段开头文案停留有点短，每张多 1 s）。旧卡用 `--duration 2.5` 可以逐像素重现。
- 内容：浅蓝阿那亚页 A6 改用 `A6_full`（含下段一小截黑道）；浅蓝国家高山页截止到回村上段（`haituo_upper,ski_out_upper`）。

## v1.6 — 2026-12-02（`--style tech` 科技感皮肤，作者：「出一个带科技感特效的第二版」）
- render.py `--style tech`（默认 `default`，旧片逐像素不变）。参考 mg-motion-styles 22 HUD/FUI 风格卡，只取克制的几样：
  - 压暗的底图上叠屏幕空间 64 px 网格 + 每 4 格一个「+」、3 px 扫描线、一条慢慢下移的扫描光带；路线附近不叠。
  - 路线：光管略压暗，上面有短亮段（数据粒子）顺着已描部分往下流。
  - 每条道的起点、终点：四角锁定框，1.4 → 1.0 快出缓入吸附，保留原来的圆环。
  - 名牌：淡边框 + 亮角标；坡度数字用等宽字体（`--font-mono`，默认 Source Code Pro Medium；中文部分仍用 CJK 字体），出现时从 0 数到官方值，约 0.33 s，小数位数不变、右对齐，宽度不跳（`--tech-roll off` 关掉）。不会出现官方以外的终值。
  - 文字卡：更通透的方角玻璃面板 + 吸附的四角括号 + 卡片出现时一条扫描线从上扫到下 + 右下角刻度尺。文字、字号、版式不变。
  - 只做多道版式（现在所有页都是多道版式）；单道 START/FINISH 版式只有底图网格和文字卡，没有粒子和锁定框。
- title_card.py `--style tech`：网格 + 扫描线底、画面四角括号和文字块括号吸附、扫描光带扫一次、kicker 和句子打字机出字 + 闪烁光标。时长仍是 2.5 s。
- concat_pages.py `--transition scanwipe`：一条细亮扫描线从上往下擦，新页在线上方（xfade 自定义表达式；表达式里不能用 st()/ld()，多线程会花屏）。
- 回归（不加 `--style`）：v0.1 阿那亚、v0.2 丝绸之路（legacy）、紫色国家高山 / 万龙 / 太舞多道页、紫色开头卡，max diff 都是 0。

## v1.5 — 2026-12-02（优缺点「一秒高光」，作者的偏好）
- render.py：有优点/缺点的页，默认在卡片出完后（快节奏约 3.0 s）让优缺点行滑入，并闪一下页面主题色的光（高斯脉冲，约 0.25 s；第二行晚 0.12 s）。光晕在加了边距的画布上做模糊，不会出现方框。
- 这类页的最后停留默认加 0.6 s（`--note-hold-extra`，只延长最后一段停留，描线和卡片节奏不变），页长 5.0 → 5.6 s。闪光结束后，到页尾还有约 2.3 s（扣掉 0.4 s 黑场过渡约 1.9 s）。
- `--note-flash off` 回到 v1.4：优缺点跟着小字一起淡入，页长不变。
- 回归：v0.1 阿那亚、v0.2 丝绸之路（legacy，1.9 / 3.5 / 7.0）、紫色万龙（无优缺点，3.4）、紫色国家高山加 `--note-flash off`（1.5 / 3.4），max diff 都是 0。
- 新增雪场 `thaiwoo`（太舞），紫色合集加了太舞页（4C 华尔兹紫色 + 4J 萨莎浅蓝，用 v1.4 的 `--route-themes`）。

## v1.4 — 2026-12-02（同一页不同颜色）
- render.py 新增 `--route-themes "purple,lightblue"`：和 `--routes` 的 `;` 分组一一对应，写 '' 或 '-' 表示用页面主题。
  - 每条道的芯线、辉光、bloom、光点、彗尾、起终点圈、名牌（字、边框、引线、坡度强调色）和 glow/bloom 增益都跟着它自己的主题走；文字卡、kicker、名牌底色还是页面主题。
  - 实现方式：按主题分组，每组各算一遍辉光层，再叠加起来。
  - 不给这个参数时走原来的代码路径。回归：v0.1 阿那亚、v0.2 丝绸之路（legacy），以及紫色国家高山多道页（t = 1.5 / 3.4），max diff 都是 0。
  - 共用路段（比如玉龙、游龙共用的长龙道山脊）两种颜色会叠在一起，看起来是混色。
- 计划用在紫色合集的太舞页（4C 紫、4J 浅蓝），等 resorts/thaiwoo/ 描好再出片。

## v1.3 — 2026-12-02（第三轮：总片）
- `concat_pages.py` 加了 `--crf`：按画质编码，不限大小，用来做高清母版。不给 `--crf` 时还是原来的按大小定码率。
- 总片 out/full/：绿色 → 浅蓝 → 紫色 三段，61.9 s。手机版 22.0 MB（约 3 Mbit/s）；高清母版 CRF 18，130.6 MB。「不喜欢的」不进总片；「有难度」合集移到了 out/prev/hard_1202b/。
- 紫色合集：开头卡改成「漫长的平行进阶，速度在60以下。」；国家高山页加了 rock_upper（紫色主题）。金龙加了又撤回（作者 08:33），万龙页恢复成 4 条。

## v1.2.1 — 2026-12-02
- render.py：`--names` 里留空的一项（如 `"A5,A6,C1,C5,"`）表示这条道不挂名牌，也不标坡度，但线照样画、照样发光。用 `--empty-name-hides 0` 可以恢复原来的行为：空名牌显示 route key。以前没有页面传过空名，所以旧页面不受影响。回归：v0.1 阿那亚、v0.2 丝绸之路的 max diff 都是 0。
- 紫色雪如意页（第 15 项）：标题、副标题去掉 C2；C2_lower 只画线，不挂名牌。

## v1.2 — 2026-12-02（第二轮：开头卡 2.5 s、官方坡度、新主题）
- 作者 07:11：开头卡 1.5 s 太短，改成 2.5 s；高亮雪道时把官方坡度标上；另外还有两套新合集「有难度」「不喜欢」。
- `title_card.py`：默认时长改成 2.5 s；断行在近似平局时取靠后的逗号。
- **render.py `--slope on|off`（默认 on）+ `--slope-map`**：多道页的名牌后面加官方坡度，用强调色、小一号字。
  - 数据来自 resort.json `slopes` 映射 + trails.json，字段缺失就不标，不编；延庆按 % 显示，不换算。
  - 拼接路线按段用「→」连起来；有一段没有官方数据，整组就不标。
  - 单道页和没有 `slopes` 映射的雪场不受影响。回归：v0.1 阿那亚、v0.2 丝绸之路（legacy）t = 1.9 / 3.5 / 7.0 的 max diff 都是 0。
- 新主题 `hard`（红黑，有难度）、`meh`（灰冷，不推荐）。
- 坡度映射的状态：
  - 已写进 resort.json：aranya（第三方旅行社表：平均/最大）、nanshan（官方图例单一坡度）。
  - 只放在暂存文件里：wanlong、yanqing_alpine、cuiyunshan、genting 这几个雪场的目录正有其他 agent 在描线，等他们描完再合并进 resort.json。这一轮用 `--slope-map` 读暂存文件。
- 坡度映射已合并进 wanlong / yanqing_alpine / cuiyunshan / genting 的 resort.json，新键也都加上了：
  - wucai、yunlong、jinlong（显示 金龙道 18°/26°）；
  - rock_upper（标「岩石全段 30%/70%」）；
  - 翠云山 5 条中级道（海报表，只有均坡）；
  - 云顶 1A、6A（第三方表）。
  - 映射值可以写成 `{"trail", "format"}` 给单条路线单独定格式；云顶 `8E_22G_22A_lower` 映射成 null，不标坡度：22A 的 37° 包括路线没走的上段陡坡。
- `--pros` / `--cons` 可以重复给多行（翠云山：「陡一段平一段风格。」+「白羊特别陡。」）。
- 交付：浅蓝（加了单独一页「万龙 · 五彩龙」，开头卡「半犁式进阶平行，速度一般在40以下。」）、新合集 out/hard/（theme hard）和 out/meh/（theme meh），见 out/ROUND_1202B_READY.md。
- 紫色万龙页加了 17 威龙道（`weilong`，18°/26°）：`yinlong;tenglong;hailong;weilong`。
- **更正**：紫色「雪如意」页之前用的是阿那亚的图，这是错的，雪如意不是阿那亚。错页已移到 out/purple/prev_1202b_wrong_aranya/。新做的雪如意页用 resorts/xueruyi/（官方总览图，均坡 %；C2_lower 标「全段」），路线 `A5;A6;C1;C5;C2_lower`，紫色合集已重拼。
- 紫色合集文案：万龙标题改成「万龙 · 简单黑道」；雪如意页 优点「3公里中上难度人不多。」、缺点「大冰面。」；国家高山页 缺点「雪硬且大冰面。」。绿色、紫色两套按新版重渲，旧输出移到 prev_1202b/。

## v1.1 — 2026-12-02（三套合集：文案 + 顺序）
- 作者 06:38：三套合集换顺序，加合集一句话和每页的优点 / 缺点。文案一字不改，只调了断行和标点。
- **render.py**：
  - 新增 `--pros` / `--cons`（另有 `--pros-label`、`--cons-label`、`--note-order`）。文字卡小字下面多一两行：主题色小胶囊（优点 / 缺点）+ 正文，跟在小字后面错峰出现。
    卡片宽高自动撑开（在 v1.0.3 的高度自适应上再加 note 行高），多道页的取景按更高的卡片重新算，路线不进卡片。
  - 不给这些参数时，画面逐像素不变。回归：v0.1 阿那亚、v0.2 丝绸之路（`--pace legacy --end-reveal always`）t = 1.9 / 3.5 / 7.0 的 max diff 都是 0。
- **新脚本 `scripts/title_card.py`**：合集开头卡，1.5 s，主题和页面一致。
  - 背景：第 1 页首帧模糊、压暗，叠主题玻璃色。
  - 文字：kicker → 发光分隔线 → 白色粗体合集句子。句子超过画面 62 % 宽时，在「，」处断成两行。
  - 三套合集都用这种方式：合集的那句话放在开头卡里，不放在每页卡片上；用 concat_pages.py 拼在最前面。
- 交付（详见 （作者的样片目录））：
  - 绿：开头卡 + 万龙 → 翠云山 → 国家高山。
  - 浅蓝：开头卡 + 南山 → 万龙 → 阿那亚 → 国家高山 → 云顶 v2。
  - 紫：开头卡 + 万龙 → 阿那亚 → 国家高山。
  - 各页都用 v1.0 默认（描线，×3）重渲；旧输出移到各合集的 prev_copy/。

## v1.0.3 — 2026-12-02（genting route fix）
- 作者 06:23 纠正云顶路线：「我要的是22A下段，上段蓝刺头巨难。22G是拐弯那里。我想让你标的是8E（索道出来蓝刺头右手边那个），接22G拐上去一点接22A下半部分。」
  - v1.0.1 的默认 `8D_22A_22G`（8D 上段 → 22A 上段 → 22G）**作废**：键保留在 routes.json，label 加了【作废】，不再使用。
  - 新默认 **`8E_22G_22A_lower`**（1414 px）：22 号缆车上站 → 8E 水杨梅（经 1C 交汇处折返）→ 汇入后的蓝色主干 → 在 8C 分岔处转黑，约 126 px 的连接段（图上画的是 8D 的黑线，这是从 8E 到 22G 下端的唯一一条线）→ 22G 从下端 ≈(1235,1008) 进，经过拐弯回环，往上到 22 号缆车交叉处 ≈(1140,905) → 22A 下段沿缆车左侧往下（22C 在 ≈(1064,970) 汇入）→ 在 ≈(928,1214) 汇入 22D 百里香，黑线到这里结束。坐标都是原图坐标。
  - 新增组件键：`8E_to_22G`、`22G_rev`、`22A_lower`。v1.0.1 那 7 个键用 trace_multi 重描后逐点不变（max 0）。
- **render.py 修复**：文字卡高度原来只跟标题字号走（`3.3 × 字号`）。标题断成两行又被缩小字号时（如「云顶 / 8E→22G→22A下段」），字号不变的副标题和小字会掉到卡片外面。现在卡片高度取 max(原公式, 实际内容高度)。
  - 回归：v0.1 阿那亚（`--pace legacy --end-reveal always`，t = 1.9 / 3.5 / 7.0）和 v1.0.1 云顶旧页（t = 2.05 / 3.4）都逐像素一致（max diff 0）。
- 浅蓝合集：云顶页换成新路线，all_lightblue_mobile.mp4 23.4 s、20.9 MB。旧页移到 out/lightblue/prev/genting_v1/，旧合集是 prev/all_lightblue_mobile_5pages_genting_v1.mp4。

## v1.0.2 — 2026-12-02（绿色「入门道」合集 + 翠云山）
- 作者 06:01：「万龙的长龙和翠云山的处女座，海坨穿越全程，画绿色，属于我觉得入门道。」
- **+ cuiyunshan 雪场**（翠云山银河滑雪场）：`resorts/cuiyunshan/`。
  - base.jpg：官方 2023-12-29《雪道开放计划》海报（1873×1068），裁 x56:1818、y44:810，scale 1 → 1762×766。去掉了底部雪道表和圆角框；标题块、日期块在画面里面，保留。
  - resort.json：line_px 6.5，theme green，初级 = 绿 ●。另有 trace_spec.json、routes.json，trails.json 从 trail_maps 复制。
  - `virgo`（B5 处女座，1216 px）：线上 3 个徽标都核对过，都是 ♍B5 处女座。
- **新路线**（trace_multi.py `--merge-new --only`；已有键逐字节不变，包括 LOCKED 的 rock_silkroad）：
  - wanlong `changlong`（01 长龙道全程，3171 px）：复用 yulong/youlong 山脊的 4 个 stroke；经 B/C 上方回环、八角亭、A/D 大回环、盛龙公寓，止于 04 中华龙道汇入处。
  - wanlong `changlong_to_lift`（3913 px）：备选终点，接 05 卧龙道到 1/2 号索道底站。
  - yanqing_alpine `haituo_full`（1571 px）：前 15 个 stroke 复用 haituo_upper_alt（方案 B，四个「海陀穿越 Haituo」标签都在这一路上），再从瑞雪汇合处到 VIP 接待大厅交汇点。
    新增段用亮绿质心固定样条：这张图上的 green 预设会把蓝绿色树林也算进来，track 会偏 2–4 px。
- **render.py**：
  - `green` 主题重调，和 lightblue/purple 同一套：芯 #F1FFF3、辉光 #86EE9C、bloom #3DBA6E、kicker #AEF2BF，sub/tagc/glass/lift 跟主题，glow/bloom 1.5/1.45，width 1.4。旧霓虹绿保留为 `green_v01`。
  - difficulty_symbols 可写 `"shape": "circle"`（画圆点 + 辉光描边）；`--tag` 末尾的 ●○ 也会被替换成画出来的符号。默认还是方块，旧页面不受影响。
  - wanlong、yanqing_alpine、cuiyunshan 的 初级 改成 circle（按各自图例的绿 ●）。
- 回归：v0.1 阿那亚、v0.2 丝绸之路（`--pace legacy --end-reveal always`）t = 1.9 / 3.5 / 7.0 三帧和已交付关键帧逐像素一致（max diff 0）。
- 交付 out/green/：三页（各 5.0 s，draw ×3，`--multi` + 名牌）和 `all_green_mobile.mp4`（14.2 s，14.4 MB）。待确认的问题见 out/green/PREVIEW_READY.md。

## v1.0.1 — 2026-12-02
- **+ genting 雪场**（云顶滑雪公园）：新增 `resorts/genting/`，含 base.jpg（3200 官方 2024-25 图裁 x430:3200，不缩放，line_px 4）、resort.json（theme lightblue）、trace_spec.json、routes.json、trails.json。
  - 用 trace_multi.py 描了 7 个键：`8D_22A_22G`（默认，692 px，蓝/黑/蓝）、`8D_upper`、`22A`、`22G`、`8E`、`8D_mid`、`8E_8D`。scripts/ 没有改。
  - 图上的连接：8D 和 8E 都从 22 号缆车上站出发；22A 从 8D 牌下面分出去，8E 在它下方才汇入 8D，所以只有 8D 能接 22A。顺序是 22A → 22G，22G 回到 8D 黑线。
- 浅蓝合集加了第 5 页「云顶 · 8D→22A→22G」：all_lightblue_mobile.mp4 23.4 s、21 MB（`--max-mb 23`）；旧的 4 页版本移到 out/lightblue/prev/。

## v1.0 — 2026-12-02（定版）
- 作者 05:21 拍板：「两种都不错，向下描线 ×3 的速度很好，skill 就用这个版本」。
- **默认锁定**：`--reveal draw` + `--speed 3`（约 1 s 描线，5 s 一页）。代码里的默认值没变（v0.4 起就是这样），这一版只是定版、写进文档。
- `--reveal all` / `glow`（整条同时亮，3 s 一页）保留为可选快速模式；`--pace legacy` 保留，用于复现旧样片。
- 各雪道待确认的问题（阿那亚 A3 是否收、海坨上段截到哪、回村上/下、万龙玉龙/游龙起点和游龙终点、南山 C2 分支）作者暂时没答，先按现在的默认路线：
  `haituo_upper,ski_out_upper,ski_out_lower`、`yulong`/`youlong`（从山顶起）、`A3;A4;A5;A6_blue;A7;A8`、`mid_old;mid_new`。

## v0.5 — 2026-12-02
- **`scripts/trace_multi.py`**：把 5 个临时描线包装脚本合并进 skill，原来 /tmp 一清就没了。
  - 来源：（临时脚本）、（临时脚本）、（临时脚本） 下的 trace_multi.py，（临时脚本），（临时脚本）。
  - 能力：逐笔 `color` 和 `color_segments`、`lightblue` 色门限、`mode: track` 稠密质心跟踪、`fit: false` 固定样条段（雪道名、索道线、牌子下面）、`fit_red_fill` / `fit_inpaint_red`、spec 多节（`routes_track`、`routes_percolor`）。
  - 安全：不覆盖 routes.json。默认写 /tmp/trace_multi/<id>_traced.json 并输出对比，`--merge-new` 只添加新键。
  - 核对：wanlong、aranya、yanqing_alpine、nanshan 四个雪场共 28 条已有路线全部逐点一致（max 0 px）。wanlong spec 里的 `youlong_from_summit` 没进 routes.json，没有合并。
  - 四个 trace_spec.json 顶层加了 `"tracer"` 字段；延庆几条路线原来写的 `tracer: （临时脚本）` 改成指向 scripts/trace_multi.py。只改了这几个字段，其他内容逐键不变。
- render.py：
  - `--pace-by length`：各道速度相同。配合 `--stagger 0` 用在共用路段上，比如万龙玉龙、游龙共用 01 长龙道山脊约 640 px，这样共用段只描一次。
  - 重合的光点、重合的起点锁定圈只画一次。
  - 新增 `--tag-text-weight`（默认 120，和原来一样）。
- 交付浅蓝合集 out/lightblue/：万龙、阿那亚（6 条蓝道）、国家高山（海坨上段 → 回村，一条拼接路线）、南山（新老中级道），加 `all_lightblue_mobile.mp4`。
  - 速度用默认的 ×3，描线模式，`--theme lightblue`。
  - 南山底图偏亮，加了 `--spot 0.5` 提高对比。

## v0.4.1 — 2026-12-02
- **整条同时亮** `--reveal all`（别名 `glow`；默认仍是 `--reveal draw`）。作者 04:42：「不用从上到下，改成雪道直接一起亮紫色」。
  - 所有高亮雪道同一时刻整条亮起：0.4 s 淡入，一次 bloom 脉冲后稳定呼吸，不出流光点和彗尾。
  - 名牌、起终点圈和亮起同时出现；线下压暗（防透字）照常生效。
  - 这个模式总是用多道版式：单组也会挂名牌，不出 START/FINISH。
  - 专用时间轴，整页 3.0 s：0–0.7 s 推镜加压暗；0.62 s 起亮；1.1–1.7 s 文字卡；1.7–3.0 s 完整停留 1.3 s。`--duration` 会等比拉伸。
- 交付：out/purple_allatonce/ 下三页各 3.0 s，合集 `all_purple_allatonce_mobile.mp4` 8.5 s、8.6 MB（页间 0.25 s 过渡）。

## v0.4 — 2026-12-02
- **默认速度 ×3**（作者偏好 2026-12-02：「雪道标亮太慢，速度要快 3 倍」）：新增 `--speed`（默认 3）和 `--pace fast|legacy`（`legacy` = `--speed 1`）。
  - 描线 / 光点走完全程从 3 s 缩到 1 s。前后节奏一起收紧：推镜加压暗 2 s → 1 s，文字卡构建 1.75 s → 0.8 s，结尾完整停留约 2 s。整页 8 s → 5 s。
  - 实现方式：`T()` 从「×D/8」改成按关键点分段线性映射（0→0, 1→0.55, 2→1.0, 5→2.0, 5.3→2.2, 7.05→3.0, 8→5.0）。
  - 几个按绝对秒写的微节奏乘 0.6：逐字间隔、到达闪光、光点熄灭。
  - 多道错峰间隔、名牌出现、终点显现都按描线窗口的比例缩放（错峰默认 0.5 → 约 0.17 s）。
  - `--duration` 不写时：fast 为 4 + 3/S s，legacy 为 8 s。
- 回归：v0.1 阿那亚和 v0.2 延庆加 `--pace legacy --end-reveal always`（或 `--speed 1`）后，t = 1.9 / 3.5 / 7.0 三帧逐像素一致（max diff 0）。
- 新增 `--theme lightblue`（别名 `light-blue`），给作者的浅蓝合集用：冰白芯 #EEF6FF、浅天蓝内辉光 #8EC2FF、柔和青蓝 bloom #6FA8F5，glow / bloom 1.55 / 1.45，width 1.35（测试图：阿那亚 A4;A5;A6_upper，因为 A3 还没描）。
  - 比 v0.1 的 cyan 更浅、更柔、偏天蓝不偏青；芯线加粗，在图上原有的深蓝（中级）线上也读得出来。
  - 副标题、小字、玻璃卡、难度方块都跟着主题走。
- 修复：`--resort <id>` 优先找 skill 下的 resorts/<id>。原来当前目录里有同名文件夹（比如在 trail_maps/ 下运行时的 wanlong/）会被当成路径。
- 重渲：紫色三页加合集（旧版移到 out/purple/slow_v03/），另出阿那亚 v0.1、丝绸之路 v2 的 *_fast 版，见 out/SPEED3X_READY.md。

## v0.3 — 2026-12-02
- 起因：作者要做「双板 · 中级以上练活」合集（万龙银龙/腾龙/海龙、雪如意 A5/A6、国家高山彩虹/彩霞），紫色系，一个雪场一页、多条道同标。
- **多道同标**（`render.py`）：`--routes` 用 `;` 分道（组内仍用 `,` 拼段），如 `yinlong;tenglong;hailong`、`A5;A6_upper,A6_lower`；`--multi` 让单组也用多道版式。
  错峰起笔 `--stagger`（默认 0.5 s），每条道各有一颗流光点和彗尾，描线时长相同，最后一条在 5 s 前描完（间隔放不下时自动压缩，每条至少 1.35 s）；全部描完后一起呼吸，每条道都有流光脉冲。
- **名牌** `--names`（默认 route key）：在定格镜头里贪心摆放，避开文字卡、其他名牌、所有路线，以及底图的边缘密度（≈图上的雪道名、文字）。名牌在该道光点到达后出现，带引线。
- **多道 HUD**：不再出 START/FINISH 标签，只留每条道的起点锁定圈和终点冲击环加锁定圈。
- **自动取景**：按所有道的外接框取景，每边留 `--margin`（多道默认 0.18）；定格时自动选文字卡位置（左右 × 上中下，竖屏是底或顶），
  再搜索镜头缩放和平移，保证路线不在卡片下面。单道模式只有给了 `--margin` 才改变取景。
- **长标题**：超出卡片宽度（16:9 约 0.46 W）时先缩字号（不小于 80 px），再在「 · / + / → 」处断成两行。原来的短标题版式不变。
- **紫色预设** `--theme purple`（别名 `--preset`）：芯 #FBF0FF、辉光 #B061FF、bloom #C42BD9、kicker #D8B4FF，glow/bloom 增益 1.35/1.9。
  主题可以带 `sub`、`tagc`、`glass`、`lift` 四个键（副标题、小字、玻璃卡和 HUD 框底色、难度方块提亮色），也可以用 `--sub-color`、`--tag-color`、`--glass-color` 单独覆盖。
  这样就完成了 v0.2 TODO「副标题和小字跟着主题走」，不过目前只有 purple 定义了这些键（cyan/red 不变，保证逐像素一致）。
- **防透字** `--underdim`（多道默认 1，单道默认 0）：发光前把已描部分正下方的底图压暗并模糊（半径约 7.5 × 线宽，`--underdim-radius` 可调）。
  修掉 v0.2 延庆 key3「岩石雪道 Rock」标签透过红光显成红字的问题（近景用 `--underdim-radius 1.7`）。
- **终点延迟显现** `--end-reveal arrive`（**新默认，所有模式都生效**）：光点到达前不提亮终点附近的原图，图上的终点圈、交叉点不会提前露出来，
  比如延庆终点的海陀穿越绿点原来从 1.9 s 就亮着。`always` = 旧行为。
- 多道页实测：延庆彩虹 + 彩霞的外接框只有约 140×100 px，按 margin 0.18 取景会放大约 8 倍，bloom 会把整个画面染成粉紫色。这种小范围的页要加 `--fill 0.40 --spot 0.3 --width 1.0 --underdim-radius 1.7`。
  标题断行时去掉行首的「·」「｜」，保留「+」。
- **交付（紫色合集 #3）**：（作者的样片目录） 下三页 + 合集。
  - 万龙：`yinlong;tenglong;hailong`，新雪场 resorts/wanlong/（3666×1625，line_px 7）。
  - 阿那亚：`A5;A6_full`。
  - 国家高山：`rainbow;rosy_clouds`，加 `--fill 0.40 --spot 0.3 --width 1.0 --underdim-radius 1.7`。
  - 合集 `all_purple_mobile.mp4`：23.2 s，17.2 MB。
  - 另出丝绸之路 v2：`--fill 0.48 --underdim 1 --underdim-radius 1.7`，end-reveal 用默认的 arrive；输出 `yanqing_silkroad_highlight_v2*.mp4`、`yanqing_v2_key*.png`。
  - 待作者确认的 4 个问题见 out/purple/PREVIEW_READY.md：雪如意是哪个雪场、银龙长度、腾龙起点、彩虹左腿。
- 新增 `scripts/concat_pages.py`：用 ffmpeg xfade 拼接多页（默认 0.4 s fadeblack，可选 wipeleft 等），按总时长定码率，输出 ≤20 MB 的手机版。
- 回归（t = 1.9 / 3.5 / 7.0，对比已交付的关键帧）：v0.1 阿那亚和 v0.2 延庆加 `--end-reveal always` 后逐像素一致（max diff 0）。
  用新默认时，7.0 s 帧仍然逐像素一致；1.9 和 3.5 s 只有终点周围一小块不同（阿那亚约 26×26 px，延庆 32–54 px），即终点圈被压暗的那一块。这个差异是有意的。

## v0.2 — 2026-12-02
- 第二支样片：国家高山滑雪中心「丝绸之路」（岩石雪道中上段，两处海陀穿越交叉之间），红色系、短段近景。时间轴和风格与 v0.1 相同。
- **多雪场**：新增 `resorts/yanqing_alpine/`：base.jpg（1594 转帖图裁掉手绘相框后 1436×1046，坐标 +(77,51) = 原图）、resort.json、
  trace_spec.json、routes.json（`rock_silkroad`，长 106 px）、trails.json（从 trail_maps 复制）、route_check.png。
  resort.json 新增两个可选键：`style`（这个雪场的默认画面参数）和 `difficulty_symbols`（按这张图的图例画难度符号）。
- **可配色**（`render.py`）：`--theme cyan|red|gold|green` 预设，加上 `--accent-color`（kicker 文字，原来写死成青色）、`--glow-gain`、`--bloom-gain`、`--width`。
  原有的 `--core/glow/bloom-color` 保留。优先级：CLI > resort.json `style` > theme 预设；默认 cyan，就是 v0.1 的原样。
- **短段近景**：`--fill F` 让路线外接框占画面约 F（默认不变）；放大倍数超过全图 2.5 倍时自动改成对数插值推镜，并以固定点为锚。
  `--spot` 缩放路线周围被照亮的雪地范围（近景用 0.3，不然白雪会冲淡 bloom）。
- **难度符号**：新增「专家」= 黑方块 + 白星（延庆图例）；深色符号不再往浅蓝提亮，而是在后面垫一圈柔光。`--tag` 末尾的 ◆/■/★ 会被替换成画出来的符号。
- `--start-label`、`--end-label`、`--kicker` 也可以写进 resort.json `style`。
- 回归测试：阿那亚 v0.1 命令重渲 t=1.9/3.5/7.0 三帧，和已交付的 key1/2/3 逐像素一致（max diff 0）。
- 描线经验（写进 SKILL.md 流程 3.5）：线被黑底标签盖住时拆成标签两侧两个 stroke，中间靠 Bézier 桥接；如果让多项式硬穿过标签（deg 3），会被白字拉偏 2–3 px。

## v0.1 — 2026-12-02
- 第一版，来自 样片「阿那亚 A6 风谷 → A5 流光」。
- `scripts/trace_route.py`：半自动描线。输入人工/VLM 给的粗略引导点（按笔画分段，方向箭头打断的地方另起一笔），
  先按颜色门限过滤，再沿法线取暗度加权质心（亚像素），去掉箭头、圆圈、文字、索道交叉这些离群点，
  然后拟合法向偏移多项式，笔画之间用切线连续的三次 Bézier 接上。同时输出 route_check.png 和 8 倍放大裁图。
- `scripts/render.py`：按 renderAt(t) 写的纯函数渲染，输出 16:9 / 9:16。效果：推镜 → 压暗、降饱和、暗角
  （路线保持原色）→ 青白发光描边加彗尾光点、镜头跟随 → HUD 锁定圈和起终点标签 → 呼吸辉光加流光脉冲
  → 磨砂玻璃文字卡（逐字升起）。可调时长、颜色、字体、压暗强度，另出 ≤20 MB 手机版和关键帧静帧。
- `scripts/routelib.py`：重采样、桥接、多段路线拼接。
- `resorts/aranya/`：2000×1648 官方无水印底图；routes.json 里有 A6_upper、A6_lower、A5、A4（A4 是草稿）；
  另有 trace_spec.json 和 trails.json（雪道属性，坐标同是 2000px 图）。

## TODO（待优化）
- [ ] 音效：加光点滑行的 whoosh、到达终点的 chime、文字卡出现的 tick，可以用 mg-motion-styles 的 mgaudio（-14 LUFS）。
- [ ] 描线：把 trails.json 的 start/end/label 坐标当引导点自动起步；再加一个可选的 VLM 自检环节（把 8 倍放大裁图交给模型判断是否偏线）。
- [ ] 描线：A4 下段有约 0.5 px 漂移，还要再核；A1/A2/A3/A7/A8 还没描。
- [ ] 换乘段：现在用 Bézier 直接横切（A6→A5 从索道 2 顶站旁斜穿过去），以后可以支持按图上的连接道路由。
- [ ] 文字卡：加数据行（长度 / 平均坡度，取自 trails.json），并做 HUD 数字滚动；目前只放了可靠的文字。
- [ ] 9:16：START 标签靠近顶边时的避让；竖屏文字卡改成更大的字号版式。
- [ ] 渲染速度：现在 8 s 1080p 约 60 s（16 核）；可以把 bloom 改到 1/4 分辨率。
- [ ] 多雪场：已支持（aranya、yanqing_alpine，v0.3 加了 wanlong）；还差一个 new_resort.sh 脚手架。
- [ ] 延庆：换 ≥2000 px 的官方原图（现在近景放大约 5 倍会发软）；彩虹、彩霞已在 v0.3 描好，海陀穿越等还没描。
- [x] 文字颜色：副标题和小字跟着 theme 走（v0.3，purple 已定义；red/gold/green 想换色可以在 THEMES 里补 sub/tagc/glass，或者用 CLI 覆盖，但这样 v0.2 延庆样片就不再逐像素一致）。
- [ ] 多道：名牌的「避开图上文字」现在靠边缘密度近似，可以换成 OCR 或 VLM 给出的文字框；描线时长也可以按各道长度分配。
- [ ] 单道模式也可以改用自动取景加文字卡避让（现在只有 `--margin` 能改取景，卡片固定在右侧）。
