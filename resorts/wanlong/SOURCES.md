# 万龙滑雪场（万龙度假天堂）雪道图来源

> **本仓库不含任何雪道图图片**（版权属于雪场/原发布方）。下文的文件名是作者 2026-12-02 调研时下载的文件；运行 `python3 scripts/fetch_maps.py --resort <id>` 按 `resort.json → map_source` 自己下载推荐图并生成 base.jpg。
> This repo ships no map images. File names below refer to the author's research downloads; run `scripts/fetch_maps.py` to fetch the recommended map yourself.

下载日期：2026-12-02（四张都已用 PIL 打开确认是真实 JPEG）

**推荐（按 02:43 新标准重选，结果不变）：`66ski_wanlong_2025-10.jpg`**。理由：这是官方鸟瞰彩线图，每条道一根彩色线并标了编号和道名，索道单独画线，还有图例，完全符合 aranya 样图的风格；同风格的几张里它分辨率最高（7334px），线条也最清晰。2026.09 版风格一样，但只有 2000px，只拿来核对最新设施。

| 文件 | 分辨率 | 版本/季节 | 官方? | 推荐度 | 风格符合度（对照 aranya 样图） |
|---|---|---|---|---|---|
| `66ski_wanlong_2025-10.jpg` | 7334×5018 | 官方「萬龍度假天堂雪道全景图」**2025.10版**（25-26 雪季） | 官方原图（第三方站转载，未二次加工） | ★★★★★ **推荐** | ★★★★★ 高：手绘鸟瞰雪山底图，每条雪道一根彩色线（绿初/蓝中/黑高，双钻=专家）+ 编号道名，索道单独红线，有图例。不像 aranya 那样画方向箭头，靠线上的难度符号标难度 |
| `chonglihuaxue_2026-09.jpg` | 2000×1369 | 官方「萬龍度假天堂雪道全景图」**2026.09版**（26-27 雪季，最新） | 官方图，但是旅行社缩到 2000px 的版本 | ★★★★ 最新版参考 | ★★★★★ 高：和 2025.10 是同一套风格，但只有 2000px，小字发糊 |
| `skiresort_info_2025-26.jpg` | 3000×1655 | 旧版官方「万龙度假天堂雪道全景图」，31 条道（还没有 16 大奔头），编号体系和现在不一样；skiresort.info 标的是 "Season 2025/2026"，但内容明显是旧版 | 官方旧图，skiresort.info 处理过 | ★★ 历史参考 | ★★★★ 较高：同一类彩线鸟瞰图（旧版），有图例；但是 31 条道的旧编号，雪道布局也旧了 |
| `zhihu_wanlong_quanjingtu_old.jpg` | 4210×1769 | 很早的「万龙滑雪场全景图」（航拍照片底图、只标单字道名，年份不明，估计在 2015 年前后或更早） | 来源不明的旧官方图，从知乎转载 | ★ 只作历史/角度参考 | ★ 低：航拍/写实照片当底图，雪道只标单字，属于作者明确不要的那种 |

## 详细来源

1. **66ski_wanlong_2025-10.jpg**（推荐）
   - 图片 URL：https://66ski.com/img/trailmap/wanlong.jpg
   - 所在页面：https://66ski.com/pages/guides/wanlongguide.html（66ski「万龙滑雪攻略」）
   - 服务器 Last-Modified：2026-10-17。图右下角印着「张家口市万龙运动旅游有限公司 2025.10版」
   - 32 条雪道，带编号 01–32 和雪道信息表（海拔、长度、坡度、级别），野雪区 A–U，1–7 号索道
   - 推荐理由：分辨率最高（7334px 宽），线条和文字都清晰，适合第 2 步做矢量化和高光。雪道线形和 2026.09 版基本一样，两版表格的 32 条雪道也一致
2. **chonglihuaxue_2026-09.jpg**
   - 图片 URL：https://www.chonglihuaxue.com/uploadfile/image/x/xdt/2000wlqq.jpg（需要 Referer）
   - 所在页面：https://www.chonglihuaxue.com/info.asp?id=240（「2026-2027年雪季河北崇礼万龙滑雪场价格体系及雪道参数」，帝和旅游，2026-10-11）
   - todolist-china.com 也转载了同一张图，同为 2000×1369（wanlong-reference-piste-map-2026-09-readable.webp），没有更大的版本
   - 和 2025.10 版的区别：新增 8 号索道（新 7 索）、地形公园、U 形谷，山顶建筑标「万嵐 WANNMONT」，另外有单板练习区、自行车道等标注。雪道表还是 32 条
   - 网页上写着「可加微信索取万龙滑雪场雪道高清原图」，所以高清原图只能私下找客服要
3. **skiresort_info_2025-26.jpg**
   - 图片 URL：https://www.skiresort.info/fileadmin/_processed_/33/32/2e/ea/a13704cce1.jpg
   - 所在页面：https://www.skiresort.info/ski-resort/wanlong/trail-map/（curl 返回 403，用 Playwright 下的）
4. **zhihu_wanlong_quanjingtu_old.jpg**
   - 图片 URL：https://pica.zhimg.com/v2-2d239d46a986bc530faf69edb7c3ac78_r.jpg
   - 所在页面：https://www.zhihu.com/question/27319234

## 没拿到的 / 原因
- **按新标准补搜（2026-12-02）**：小红书网页版搜索要扫码登录才能看结果；大众点评跳到美团的滑块验证（spiderindefence）；滑呗（粉雪科技）官网只有公司页和三方后台，雪场地图只在 App 里。所以这几个地方都没找到比上面更清晰、同风格的图。万龙官方用的就是这种鸟瞰彩线全景图，上面列的 2025.10 / 2026.09 两版都属于这一类。
- **官网**：新官网 https://www.wlski.com/ 上没有雪道图（只有图文介绍，写的是「32 条雪道 · 6 条 FIS 认证」）。旧域名 www.wanlongski.com 被 Cloudflare 拦截（"Attention Required"，看起来是封了服务器 IP）。
- **官方公众号「万龙度假天堂（服务号/订阅号）」/ 小程序**：2026.09 版的高清原图很可能只在公众号文章或小程序里。搜狗微信搜索 weixin.sogou.com 对本机返回空页面，百度和搜狗网页版也弹了验证码，所以搜不到 mp.weixin.qq.com 的文章链接；小程序必须在微信客户端里才能打开。
- **微博 @万龙度假天堂**：m.weibo.cn 接口返回空内容（要登录），没拿到。
- 想要 2026.09 版高清的话：在微信里打开「万龙度假天堂」公众号或小程序找雪道图原图，或者按 chonglihuaxue 页面上的说明加客服微信要原图。
