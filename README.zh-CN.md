<div align="center">

# ski-trail-highlight · 雪道高光

**记下你滑过的雪道和感受，AI agent 自己找官方雪道图、描出路线，一条命令出一支能直接发的雪道高光视频。**

[English](README.md) | **简体中文**

![license](https://img.shields.io/badge/license-MIT-blue) ![python](https://img.shields.io/badge/python-3.9%2B-3776ab) ![agents](https://img.shields.io/badge/agents-Claude%20Code%20·%20Codex%20·%20Cursor%20·%20OpenClaw-555) ![models](https://img.shields.io/badge/模型-任意（自带）-2ea44f)

| 原特效（默认） | 科技特效（`--style tech`） |
|---|---|
| <img src="docs/preview/default_aranya.gif" width="100%" alt="原特效：阿那亚六条蓝道依次从山顶描到山脚，再滑入玻璃文字卡和优缺点"> | <img src="docs/preview/tech_xueruyi.gif" width="100%" alt="科技特效：雪如意四条道，锁定框、滚动坡度数字、HUD 文字卡"> |
| [▶ 总片前 25 秒（原特效）](docs/preview/default_teaser.mp4) | [▶ 总片前 25 秒（科技特效）](docs/preview/tech_teaser.mp4) |

</div>

## 这是什么

作者把 2025-26 雪季记成三个阶段（入门 → 半犁进阶平行 → 中级以上），一共 8 个雪场，用这个仓库出成了一支 74.6 秒的总片。
那份记录原样放在 [`config/my_ski_log.example.yaml`](config/my_ski_log.example.yaml)，复制一份，换成你自己的雪道就能用。

每一页是这样的：整张雪道图压暗、降饱和；你滑过的道亮起来，**从山顶往山脚自己描一遍**，前面带一颗流光；名牌上标着这条道的**官方坡度**；
接着玻璃文字卡滑进来，最后**你写的优点 / 缺点**滑入，同时闪一下光。每个阶段一种颜色，开头有一张 3 秒的开头卡，放你自己的那句话。
输出一个 ≤ 24 MB 的手机版和一个高清母版，16:9 或 9:16 都行。

### 一个 skill，三个能力

| | | |
|---|---|---|
| ① **找雪道图** | 官方、高清优先；记下来源、sha256 和裁剪参数，任何人都能复原同一张底图 | `scripts/fetch_maps.py` · [`prompts/find_trail_map.md`](prompts/find_trail_map.md) |
| ② **原特效** | 向下描线 ×3（约 1 秒描完）、3 秒开头卡、优缺点一秒高光、绿 / 浅蓝 / 紫 / 红 / 金 / 灰（meh）主题 | `make_video.py` |
| ③ **科技特效** | 内容不变，只换 HUD 皮肤：网格 + 扫描线、数据粒子、四角锁定框、坡度数字滚动、HUD 文字卡、扫描线转场 | `make_video.py --style tech` |

仓库自带 8 个已经描好路线的雪场（阿那亚、万龙、南山、国家高山滑雪中心、云顶、雪如意、太舞、翠云山），共 69 条路线。
遇到新雪场，agent 会自己去找图，按你说的雪道描线；路线拿不准的地方会先问你。

## 安装

需要：Python 3.9+、ffmpeg、一套中文字体（推荐 Noto Sans CJK SC）。

```bash
git clone https://github.com/caitq2024/ski-trail-highlight.git
cd ski-trail-highlight
pip install -r requirements.txt
# 没有中文字体：Ubuntu/Debian `sudo apt install fonts-noto-cjk ffmpeg` · macOS `brew install ffmpeg && brew install --cask font-noto-sans-cjk-sc`
```

**交给你的 agent 用**，哪家的模型都可以：

| Agent | 怎么用 |
|---|---|
| Claude Code | clone 到 `~/.claude/skills/ski-trail-highlight`（标准 `SKILL.md` skill），然后直接说「用我的滑雪记录做雪道高光视频」 |
| Codex / Cursor / Gemini CLI / Aider 等 | 打开这个仓库目录即可：`AGENTS.md` 会让它去读 `SKILL.md`；也可以直接说「读 SKILL.md 照着做」。如果你的 agent 有 `SKILL.md` 式的 skills 目录，clone 到那里 |
| OpenClaw 等基于 skill 的 agent | 放到它加载 skill 的目录；`SKILL.md` 的 frontmatter 里有名字、描述和触发词 |
| 不用 agent | 全部是普通命令行：填好配置，跑 `make_video.py`。新雪道要自己描（见 SKILL.md 第 3 步） |

## 快速开始

```bash
# 1. 写你的记录（也可以让 agent 来问你，见 prompts/log_to_config.md）
cp config/my_ski_log.example.yaml config/my_ski_log.yaml      # 然后改

# 2. 检查：自动下载要用的雪道图，并列出还没描的路线
python3 scripts/make_video.py --config config/my_ski_log.yaml --check

# 3. 先出关键帧预览（很快），打开 out/default/*/*_card.png 看
python3 scripts/make_video.py --config config/my_ski_log.yaml --stills-only

# 4. 出片
python3 scripts/make_video.py --config config/my_ski_log.yaml               # 原特效 -> out/default/
python3 scripts/make_video.py --config config/my_ski_log.yaml --style tech  # 科技特效 -> out/tech/
python3 scripts/make_video.py --config config/my_ski_log.yaml --aspect 9:16 # 竖屏（小红书 / 抖音）
```

产出：`out/<style>/ski_trails_full_mobile.mp4`（总片，≤ 24 MB）、每个阶段的 `<section>_mobile.mp4`、高清母版 `ski_trails_full_master.mp4`（CRF 18），
还有每页的 mp4 和关键帧 PNG。改了某一页的文案再跑一遍，只会重渲改过的那几页。

## 配置说明

```yaml
sections:                                  # 雪季的几个阶段，每个阶段一种颜色
  - id: lightblue
    theme: lightblue                       # cyan | lightblue | green | purple | red | gold | hard | meh
    kicker: "双板 · 半犁之后该玩"
    intro: "半犁式进阶平行阶段，我的速度一般在40以下"   # 3 秒开头卡，原样显示
    tag: "双板 · 中级 ■"                    # 末尾的 ● ■ ◆ ★ 会换成这张图自己的图例符号
    pages:
      - id: wanlong
        resort: wanlong                    # resorts/ 下的目录名
        routes: [yulong, youlong]          # 列表 = 同一页标多条道；"a,b" = 一条道，a 接 b
        names: ["玉龙", "游龙"]             # 名牌，后面自动接官方坡度
        title: "万龙 · 玉龙 + 游龙"
        subtitle: "06 玉龙道 · 03 游龙道｜万龙滑雪场"
        pros: "游龙人超少且有意思。"         # 你的原话，一字不改
        cons: "阴面风大很冷。"
        feeling: "随手记，不进视频"
        render: {stagger: 0, pace_by: length}   # 这一页额外的 render.py 参数
```

完整的带注释示例在 [`config/my_ski_log.example.yaml`](config/my_ski_log.example.yaml)，空白模板在 [`config/my_ski_log.template.yaml`](config/my_ski_log.template.yaml)。
查某个雪场有哪些路线：`python3 scripts/route_check.py --resort wanlong --list`。全部渲染参数见 [`docs/RENDER_REFERENCE.md`](docs/RENDER_REFERENCE.md)。

## 接入你自己的模型

整条管线**不调用任何大模型 API**。需要判断的几步（找图、写引导点、核对描线）都写成了说明，放在 [`SKILL.md`](SKILL.md) 和 [`prompts/`](prompts/) 里，
由**你的** agent 打开 PNG 自己看着做，背后用什么模型都行。

如果你的 agent 看不了图，可以接任何一个 OpenAI 兼容接口的视觉模型：

```bash
export SKI_VLM_BASE_URL=https://api.openai.com/v1     # 或 OpenRouter、LiteLLM / vLLM 网关、本地 Ollama http://localhost:11434/v1、各家的 OpenAI 兼容模式……
export SKI_VLM_API_KEY=your-own-key                   # 你自己的 key，不进仓库；本地服务可以留空
export SKI_VLM_MODEL=your-vision-model
python3 scripts/route_check.py --resort aranya --routes "A5;A6_full"
python3 scripts/vlm.py --image route_check/aranya_overview.png --prompt-file prompts/check_route.md \
        --context "A5 流光：2 号索道上站到山脚；A6 风谷全程"
```

## 雪道图与版权

**仓库里没有任何雪道图。** 每个 `resorts/<id>/resort.json` 的 `map_source` 记着公开的图片地址、它所在的页面、描线时用的那张原图的 sha256，以及裁剪和缩放参数。
`fetch_maps.py` 在你本机下载原图，逐像素复原 `base.jpg`。雪道图归雪场和原发布方所有，请用于个人视频，并注明雪场。
每张图的调研记录在 `resorts/<id>/SOURCES.md`。

## 常见问题

**下载失败？** 网站会改版，也会拦爬虫。用浏览器打开 `resort.json → map_source` 里的 `page`，把图存下来，再跑
`fetch_maps.py --resort <id> --file <存下来的图>`。脚本会核对尺寸，换了一张不同的图会直接报错，不会拿对不上的路线硬套。

**我的雪场没有？** 交给 agent 就行：它会照 `prompts/find_trail_map.md` 找图，跑 `fetch_maps.py --new …`，按你说的雪道描线，
出一张 `route_check` 总览图请你确认，然后出片。欢迎把新雪场的目录提 PR 回来（只要 json，不要图）。

**提示 "font not found"？** 装 Noto Sans CJK SC，或者用 `SKI_FONT_BOLD` / `SKI_FONT_REGULAR` 指向任意一套中文字体（支持 `.ttc#序号`）。

**能帮我编文案吗？** 不会。优点、缺点、开头卡那句话都按你写的原样上屏；坡度只取 `trails.json` 里的官方数据，没有官方数据就不标。

**渲染要多久？** 作者那份 13 页的雪季，两种风格加高清母版，在 16 核机器上用了 27 分钟；普通笔记本上大约每页 1–2 分钟。`--stills-only` 预览几秒钟就出来。

**竖屏？** 加 `--aspect 9:16`（或在配置里写 `aspect: "9:16"`），文字卡会自动挪到上方或下方。

## 仓库结构

| 路径 | 内容 |
|---|---|
| `SKILL.md` | 给 agent 看的说明（流程、配置、描线、核对） |
| `AGENTS.md` | 给 Codex / Cursor 等 agent 的入口指引 |
| `scripts/` | `make_video.py`（一条命令出片）、`fetch_maps.py`、`render.py`、`title_card.py`、`concat_pages.py`、`trace_route.py`、`trace_multi.py`、`route_check.py`、`vlm.py`、`fontutil.py` |
| `resorts/<id>/` | `resort.json`（底图来源、图例、默认风格、坡度映射）、`routes.json`（描好的路线）、`trace_spec.json`、`trails.json`（官方雪道数据）、`SOURCES.md` |
| `config/` | 作者的真实示例和空白模板 |
| `prompts/` | 和模型无关的说明：找图、核对路线、把随手记整理成配置 |
| `docs/` | 渲染参数参考、预览素材 |
| `RELEASE_CHECK.md` | 这次发布的隐私 / 凭证自查结果 |

## 致谢

视觉风格参考了 Yihao（[Vincentwei1021](https://github.com/Vincentwei1021)）的 **[mg-styles-15](https://github.com/Vincentwei1021/mg-styles-15)**（MIT）里的风格卡：
02 线条一笔画、12 Aurora 玻璃拟态、19 回形针贴纸、22 HUD/FUI。代码是另外独立实现的，详见 [ATTRIBUTION.md](ATTRIBUTION.md)。

MIT 许可 · Copyright (c) 2026 Tianqin Cai（[caitq2024](https://github.com/caitq2024)）。mg-styles-15 风格参考部分的版权仍属 Copyright (c) 2026 Vincentwei1021（MIT，见 [LICENSE-mg-styles-15](LICENSE-mg-styles-15)）。雪道图不在本仓库内，见 [ATTRIBUTION.md](ATTRIBUTION.md)。
