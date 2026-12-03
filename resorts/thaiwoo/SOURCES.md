# 太舞滑雪小镇 Thaiwoo — 雪道图来源

> **本仓库不含任何雪道图图片**（版权属于雪场/原发布方）。下文的文件名是作者 2026-12-02 调研时下载的文件；运行 `python3 scripts/fetch_maps.py --resort <id>` 按 `resort.json → map_source` 自己下载推荐图并生成 base.jpg。
> This repo ships no map images. File names below refer to the author's research downloads; run `scripts/fetch_maps.py` to fetch the recommended map yourself.

下载日期：2026-12-02

| 文件 | 分辨率 | 季节/年份 | 是否官方 | 风格符合度（对照 aranya 样图） | 推荐度 |
|---|---|---|---|---|---|
| `skiresort_info_2025-26.jpg` | 2375×1323 JPEG (685 KB) | skiresort.info 标为 "Season 2025/2026"；画面是 2019 年后的官方版（有 8 索、儿童嬉雪乐园、帕思顿酒店） | 原图是太舞官方手绘图，由第三方 skiresort.info 转载 | **高（4/5）**：鸟瞰雪山底图；每条雪道一根彩色线（绿/蓝/黑）+ 箭头 + 中英文名 + 编号（如「Polka-波尔卡-◆-4B」）；索道是单独的红线并标站名和海拔；有图例。扣分点：底图是写实手绘，树林纹理较密，不如 aranya 的扁平矢量干净；部分标签较小，北侧/东侧有大片「未来雪道区域」 | **推荐** |
| `aogew_2016-17.jpg` | 2000×1334 JPEG (602 KB) | 约 2016/17 雪季（图上有 "Future Terrain Expansion Opening 2017"，没有 8 索和儿童嬉雪乐园） | 原图是太舞官方手绘图，由崇礼代理商网站 aogew.com / chonglihuaxue.com 转载 | 中（3/5）：线条风格和推荐图一样，但版本过时（缺 8 索、7 号道、儿童嬉雪乐园，还有「规划索道」虚线），分辨率也更低 | 只作历史对照，不推荐 |

**推荐理由（按 02:43 新标准重选，结论不变）**：`skiresort_info_2025-26.jpg` 是已找到的唯一一张最新版官方「彩色线 + 箭头 + 编号 + 图例」鸟瞰图，线条清晰度和分辨率都是现有最好的。

## 来源明细

### skiresort_info_2025-26.jpg（推荐）
- 页面：https://www.skiresort.com/en/ski-resort/thaiwoo/trail-map/ （skiresort.info 跳转到 .com；resort uid 27767，trailmap uid 17621）
- 图片：https://www.skiresort.com/fileadmin/_processed_/83/38/81/19/77da8f343f.jpg
- 站上 DeepZoom 的描述文件 `/uploads/tx_mgskiresort/trailmapsV2/trailmap_17621.xml` 写的最大尺寸也是 2375×1323，这张已经是该站的最高分辨率。
- 用 Playwright 无头浏览器抓取（curl 会返回 403）。

### aogew_2016-17.jpg
- 图片：http://www.aogew.com/uploadfile/image/x/xdt/2000twqq.jpg
- 所在页面：http://www.aogew.com/info.asp?id=238 ，与 https://www.chonglihuaxue.com/info.asp?id=238 是同一家代理商的同一篇文章，现在标题是《2026-2027年雪季河北崇礼太舞滑雪场价格体系及雪道参数》，但配的图仍是旧版。

## 没拿到官方高清原图的原因
- **官网 www.thaiwoo.com**：从当前服务器（海外 IP）连 80 和 443 端口都超时，DNS 能解析到 60.8.110.130，推测只对境内开放。用 images.weserv.nl 代取也超时。
- **官网历史页**：Wayback 存档里官网的「滑雪地图」页 `/p/huaxueditu2018` 指向 `uploads/images/20191107/15731160047317.jpg`（页面写着"查看高清大图"，是 2019/20 版），但这张图本身没有被存档。
- **微信公众号**：搜狗微信搜索对无头浏览器返回空白页，没能找到公众号原文。360 搜索后来也弹出了滑块验证码。
- 代理商页面写着"可加微信索取太舞滑雪场雪道高清原图"，说明官方高清原图主要通过私下渠道流转，网上没有公开的直链。
- 如需更高清：在境内网络打开 http://www.thaiwoo.com/uploads/images/20191107/15731160047317.jpg ，或在太舞官方公众号或小程序里找新雪季的雪道图。

## 02:43 之后按新标准重新搜索（2026-12-02）
- 小红书：网页版搜索要求登录（扫码/手机号），看不到结果。
- 大众点评：跳转到 verify.meituan.com 反爬验证页。
- 微信公众号：搜狗微信对无头浏览器返回空白页。
- 滑呗、太舞小程序：只有 App / 小程序入口，没有可以访问的网页图片地址。
- 官网：仍然超时。Wayback 有 23-24 雪季页《一篇全览23-24雪季新变化》的记录，但里面的图（uploads/images/20231110/…）没有被存档。
- 通用图片搜索：Bing（无头浏览器下没有结果）、Google、Yandex、百度、搜狗图片、360 图片都被验证码或「forbid spider」拦住了。
- 结论：没有找到比现有推荐图更符合新标准或更新的版本。太舞的官方图本身就是这种「彩色线 + 箭头 + 编号」风格，只是底图为写实手绘。如需更新的原图，要在境内网络或手机上从太舞公众号、小程序、小红书取。

## 也看过但没有保存的图
- 知乎 picx.zhimg.com v2-8dd9d20bf9a4a78b21a679a73f254d0b_r.jpg（1920×1275）和百度 gips1.baidu.com u=420282939（1800×1052）：都是 2016/17 前后的旧版，比 aogew 那张小，所以没有保存。
