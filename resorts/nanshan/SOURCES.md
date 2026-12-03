# 南山滑雪场 Nanshan Ski Village（北京密云，NAN SHAN RESORT）— 雪道图来源

> **本仓库不含任何雪道图图片**（版权属于雪场/原发布方）。下文的文件名是作者 2026-12-02 调研时下载的文件；运行 `python3 scripts/fetch_maps.py --resort <id>` 按 `resort.json → map_source` 自己下载推荐图并生成 base.jpg。
> This repo ships no map images. File names below refer to the author's research downloads; run `scripts/fetch_maps.py` to fetch the recommended map yourself.

下载日期：2026-12-02

| 文件 | 分辨率 | 季节/年份 | 是否官方 | 水印 | 风格符合度 | 推荐度 |
|---|---|---|---|---|---|---|
| `nanshanski_2026.jpg` | 4666×3499 JPEG（1.25 MB） | 2026-27 雪季（官网「南山简介」页，页面正文写「北京南山滑雪场2026-2027雪季」；同批上传的实时雪况图也标「2026-2027雪季」） | **官方**，南山官网原图 | 无 | 5/5：俯视矢量风，每条雪道一根彩色线 + 箭头 + 编号圆圈（A/B/C/D/E/M/P），缆车单独画深蓝粗线，右上完整图例（中英文名、长度、坡度），新增「新中级道4人缆车」「西区4人缆车」「中线4人缆车」标注和麦罗公园小图 | **推荐** |
| `skimap_2024.webp` | 1440×1080 WebP | 2024（skimap.org 标 Published 2024） | 官方图转载 | 无 | 5/5，同一套矢量图的上一版（缆车没有名字，右上没有麦罗公园小图） | 备用（小） |
| `skimap_smzdm_2025.webp` | 1080×903 WebP | 2025（skimap.org 标 2025） | 官方图转载（来自「什么值得买」） | 右下「什么值得买」水印 | 5/5，内容接近推荐图 | 不推荐（小 + 水印） |
| `skimap_2023.jpg` | 2266×1719 JPEG | 2023（skimap.org 标 2023） | 官方旧版手绘鸟瞰图（换了新 logo） | 无 | 3/5：写实手绘底图，雪道是细彩线 + 圈号，图例小 | 历史参考 |
| `skiresort_info_2025-26.jpg` | 1468×1113 JPEG | skiresort.info 页面标「Season 2025/2026」，但图本身是约 2013 年的旧版手绘图（Nanshan Ski Village / 密云南山滑雪度假村 标题） | 官方旧图转载 | 无 | 3/5 | 历史参考：图例写着 ④ 老中级道 Old Intermediate Trail 500m 18°、⑥ 新中级道 New Intermediate Trail 700m 15°，可以对照新版 C1/C2 |

## 来源明细

### nanshanski_2026.jpg（推荐）
- 图片：https://img.wanwang.xin/contents/sitefiles2059/10295688/images/177612854.jpg
- 所在页面：https://www.nanshanski.com/nsjj （关于南山 → 南山简介）。官网是万网建站；curl 直连超时，用 Python Playwright（无头 Chromium）能打开。
- 页面正文：「南山滑雪场拥有30条初、中、高级滑雪道…配备三条四人吊椅缆车、17条自动循环魔毯和6条地面拖牵」。图例正好 30 个编号，对得上。
- PIL 检查：4666×3499，JPEG，RGB，无 EXIF。文字和线条边缘干净。
- 第 2 步：已拿这张图做 ski-trail-highlight 的 resorts/nanshan/base.jpg（裁 x180:4620, y40:3499，缩 0.6 → 2664×2075）。

### skimap.org 系列
- 雪场页：https://skimap.org/skiareas/view/1180 （Nanshan，共 13 张图，skimap.org 直连 403，用 Playwright 抓的）
- `skimap_2024.webp` = https://skimap.org/skimaps/view/41486 → https://files.skimap.org/qedpgyy4h92hn8rgtr92zbgd4qki.webp
- `skimap_smzdm_2025.webp` = https://skimap.org/skimaps/view/43459 → https://files.skimap.org/2vdqm1q7679aep6q83bhd5ht8uij.webp
- `skimap_2023.jpg` = https://skimap.org/skimaps/view/30608 → https://files.skimap.org/2v7sxs232u1er58af67xiz8sjr7w.jpg
- 其余没保存：2020 基地平面图（652px，不是雪道图）、2003 夏季图、2004/2005/2012–2017 旧版手绘图（1400–1800px，同一套老底图）。

### skiresort_info_2025-26.jpg
- 页面：https://www.skiresort.info/ski-resort/nanshan/trail-map/ （跳转 skiresort.com）
- 图片：https://www.skiresort.com/fileadmin/_processed_/1b/b2/2c/c8/37f28ff610.jpg。深度缩放源 https://www.skiresort.com/uploads/tx_mgskiresort/trailmapsV2/trailmap_5024.xml 也只有 1468×1113，没有更大的。

## 也查过但没用上的
- 官网首页的 6732×9685 大图都是活动海报（亲子滑雪节、青少年冬令营），不是雪道图。
- 小红书、大众点评、滑呗、公众号：跟其他雪场一样拿不到（要登录、App 内、或反爬）。Bing 图片搜索在本机返回空结果。官网已经有 4666px 官方原图，就没有再往下找。
