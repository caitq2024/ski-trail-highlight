# 国家高山滑雪中心（雪飞燕，延庆小海坨）雪道图来源

> **本仓库不含任何雪道图图片**（版权属于雪场/原发布方）。下文的文件名是作者 2026-12-02 调研时下载的文件；运行 `python3 scripts/fetch_maps.py --resort <id>` 按 `resort.json → map_source` 自己下载推荐图并生成 base.jpg。
> This repo ships no map images. File names below refer to the author's research downloads; run `scripts/fetch_maps.py` to fetch the recommended map yourself.

下载日期：2026-12-02（全部文件）

## ⭐ 推荐：yanqing_olympic_zone_official_2024-25_baidu-repost_1594.jpg
- 内容：延庆奥林匹克园区 / 国家高山滑雪中心**官方**鸟瞰雪道图（雪山底图；每条雪道一根彩色线，带方向箭头和中英文名，例如海陀穿越 Haituo、岩石雪道 Rock、瑞雪雪道 Auspicious Snow；索道 A1–H2 用紫色线单独画；带图例和 12 条雪道参数表）
- 来源 URL：https://gips3.baidu.com/it/u=3228664920,3133364336&fm=3074&app=3074&f=JPEG （出自百度动态 http://mbd.baidu.com/newspage/data/dtlandingsuper?nid=dt_4849057913749375114 ，发布于 2025-01-30，我是通过 image.so.com 搜到的）
- 分辨率：1594×1156 JPEG
- 季节/年份：图上已经有瑞雪雪道（冬奥滑降段，2024-12 首次对公众开放）和 H1/H2 拖牵，所以至少是 **2024-25 雪季版**；转帖时间 2025-01。2025-26 和 2026-27 有没有新版官方图没能确认。
- 官方否：图是官方的，但这份文件是第三方转帖（四周被加了一圈手绘虚线相框，不是原图）
- 风格符合度：★★★★★ 高。和阿那亚参考图同类：俯视雪山底图，每条道一根线、带箭头和名字，有图例。注意配色：绿=初级、蓝=中级、**红=高级、黑=专家**（阿那亚是黑=高级）
- 推荐理由：在所有找到的图里，只有这一版官方图是"一道一线"的风格，线条清楚、参数表齐全，同版本里它分辨率最高
- 缺点：宽度不到 2000px；四周多一圈转帖加的相框，用之前要裁掉

## yanqing_olympic_zone_official_2024-25_baidu-repost_1440.jpg
- 和推荐图是同一张官方图，没有相框，但分辨率更低
- 来源 URL：https://gips2.baidu.com/it/u=2487502783,3303768496&fm=3074&app=3074&f=JPEG （出自百度动态 nid=dt_3903634534067328070）
- 分辨率：1440×1050；季节：2024-25 版；官方图，第三方转帖
- 风格符合度：★★★★★ 高（和推荐图一样）
- 推荐度：备选。需要一张没有相框的图来对位时用它

## yanqing_onsite_board_photo_baidu_1440.jpg
- 内容：现场雪道图展板的照片，和官方图是同一系列，英文名标得更清楚（Haituo、Rock、Ice River、Glacier、Galaxy、Rosy Clouds、Rainbow、Clouds Sea、Auspicious Snow、Ski Out）
- 来源 URL：https://gips1.baidu.com/it/u=2955421286,499255203&fm=3074&app=3074&f=JPEG （出自百度动态 nid=dt_2689638298240096877）
- 分辨率：1440×1050；季节：2024-25 前后；拍的是官方展板
- 风格符合度：★★★ 中。风格对，但它是斜着拍的照片，有反光，左侧图例被裁掉了，不适合当高光底图
- 推荐度：仅用来核对英文名

## yanqing_trail_data_table_baidu_1060.jpg
- 内容：第三方整理的雪道数据表（级别、长度、坡度、对应索道；冰川雪道、云海雪道标了"暂不开"）。**这不是雪道图**
- 来源 URL：https://gips2.baidu.com/it/u=443051284,1685534500&fm=3074&app=3074&f=JPEG （出自百度动态 nid=dt_5110988238091321778）
- 分辨率：1060×515；非官方
- 风格符合度：☆ 不适用（是表格）
- 推荐度：只作为 trails.json 的参考

## skiresort_lifts_2025-26.jpg
- 内容：skiresort.info 上的"Olympic Installations for Beijing 2022"索道示意图：灰色航拍底图上只画了 A1–G 索道，**没有画雪道**
- 来源 URL：https://www.skiresort.com/fileadmin/_processed_/b4/4d/da/a4/d61294ac4a.jpg （页面 https://www.skiresort.com/en/ski-resort/yanqing-national-alpine-ski-centre/trail-map/ ，页面上标的是 Season 2025/2026；curl 访问被拦，用 Playwright 下载）
- 分辨率：1364×884；非官方
- 风格符合度：★ 低（只有索道，底图是卫星或航拍）
- 推荐度：不推荐，只用来核对索道编号
- 同一页面另有一张 1500×700 的冬奥效果图渲染照片，属于写实图、不符合要求，已删除

## 没拿到的 / 原因
- **没有找到 ≥2000px 的原图**。官方原图应该在"延庆奥林匹克园区"微信公众号或小程序里：
  - 搜狗微信搜索（weixin.sogou.com 和 sogou.com/iweixin）对本机直接返回空页面或反爬验证页，搜不到 mp.weixin.qq.com 的原文
  - 微博：用 m.weibo.cn 接口能搜到帖子，但没找到园区的官方账号；首都建设报、北京日报等媒体帖里只有实景照片，没有雪道图
  - 百度网页搜索出现安全验证；Bing 和 DuckDuckGo 的结果没用
  - 北控集团官网 begcl.com 2026-11-20 的开板新闻里没有附雪道图
  - 尝试去掉百度图床 URL 里的尺寸参数，拿到的仍然是 1594px，看来这就是这份转帖的上限
  - 大河票务网的"雪道图"页面里图片是懒加载占位图，没有实际图片
- **没有找到 2026-27 新雪季的新版图**。2026-27 新增的"彩虹蘑菇、瑞雪大波浪、瑞雪小树林"等地形，现有图上都没有
- 小红书、大众点评、滑呗都需要 App 或登录，没有试成功；搜索结果里出现过一张小红书的"自制雪道图"（简陋示意图），不收
- 建议：作者可以在手机微信里打开"延庆奥林匹克园区"公众号或小程序的"雪道图"，保存原图后发过来替换
