# 雪如意滑雪场 Snow Ruyi Ski Resort：雪道图来源

> **本仓库不含任何雪道图图片**（版权属于雪场/原发布方）。下文的文件名是作者 2026-12-02 调研时下载的文件；运行 `python3 scripts/fetch_maps.py --resort <id>` 按 `resort.json → map_source` 自己下载推荐图并生成 base.jpg。
> This repo ships no map images. File names below refer to the author's research downloads; run `scripts/fetch_maps.py` to fetch the recommended map yourself.

雪场位于张家口崇礼区太子城/崇礼奥林匹克公园内，在国家跳台滑雪中心「雪如意」旁边，2025-11-18 开板。它**不是**阿那亚·崇礼，之前把两者弄混了。

| 文件 | 内容 | 尺寸 | 来源 | 备注 |
|---|---|---|---|---|
| `official_overview_chonglihuaxue_2000.jpg` | **官方总览图**《雪如意滑雪场总览 Overview of Snow Ruyi Ski Resort》，带难度图例（绿=初级道，蓝=中级道，红=高级道，黑=黑道）和 31 条雪道表（垂直落差、平均宽度、水平长度、平均坡度百分比） | 2000×1085，无水印 | https://www.chonglihuaxue.cn/uploadfile/image/x/xdt/2000xryq.jpg ，出自 https://www.chonglihuaxue.cn/info.asp?id=165 （张家口帝和旅游，页面写「来源：张家口崇礼雪如意滑雪场」，2026-06-11）。同一张图也在 http://www.aogew.com/info.asp?id=235 上 | **推荐，已用作 resorts/xueruyi/base.jpg（不裁不缩）**。转帖站是第三方，但图本身是雪场官方的设计稿（有雪场标题、图例，和雪道开放计划海报用的是同一张底图）。页面上写着「可加微信索取高清原图」，所以更高清的原图只能找雪场或代理商要。 |
| `official_opening_plan_20251118_weibo_1280.jpg` | 官方《雪道开放计划》海报，开板日版本（只开 A6、B1、G1）。和作者截图是同一种风格：同一张底图，开放的雪道用粗线重画 | 1280×720，右下角有微博水印 @刘晔爱旅行 | 微博转帖：http://wx4.sinaimg.cn/large/696f60ffly1i7g448gfl2j20zk0k0n0s.jpg ，出自 https://www.sina.cn/news/detail/5234275965206693.html | 只当参考，可以拿来证明海报上「A6 从 G1 上站画到 G1 下站」是重画出来的线 |
| `official_opening_plan_20251118_hebccw_800.jpg` | 同一张开板日海报，标题是「雪如意滑雪场开放雪道示意图，通讯员 周大伟 供图」 | 800×450 | 长城网 https://zjk.hebccw.cn/system/2025/11/18/102124558.shtml | 太小，只当参考 |
| `user_upload_20261202.jpg` | 作者上传的手机截图（**只读，没改动**）：后来某一版《雪道开放计划》海报，开了 A1、A5、A6、B9–B12、C1、C2、C5、C10，以及 G1/G2/G3/G6、M1。B9、B10、C5 上标着「封道」 | 1080×2340；图在 y≈652–1690（上面是黑边和蓝色标题条，下面是橙色页脚和黑边），地图区大约 y 680–1656；右边被截掉（「雪道开放计划」只剩「雪道」两个字，C2 和 G3/G6 的下站都在画面外） | 作者 2026-12-02 上传。原始出处不明，像是雪场公众号或小程序的开放计划页 | 没找到这一版的高清原图。图例只剩设施部分，难度那半边被截掉，所以只能读出线的颜色 |

## 官方数据（坡度、长度）
- 官方总览图左下表：平均坡度是**百分比**（垂直落差 ÷ 水平长度），已写进 trails.json 的 `official_table`。表上的小字是放大 4 倍读的，米数和 chonglihuaxue.cn 页面上的表逐条一致。
  - A5 高级道：落差 353 m，宽 37 m，水平长度 1477 m，均坡 24%
  - A6 中级道：落差 265 m，宽 53 m，水平长度 899 m，均坡 29%
  - C1 中级道：173 m / 50 m / 657 m / 26%
  - C5 高级道：242 m / 53 m / 800 m / 30%
  - C2 初级道：388 m / 45 m / 2562 m / 15%
- A6 另外有政府通报可以核对：张家口市文化广电和旅游局 2025-11-18「垂直落差265米，平均宽度53米，水平长度899米」，见 http://www.zjkchina.com.cn/index.php?c=show&id=2099 和 https://hbxw.hebnews.cn/news/569011.html
- chonglihuaxue.cn 给的是度数（A5 13.5°、A6 16.2°、C1 14.6°、C5 16.7°、C2 8.5°）。这些就是 arctan(官方百分比) 换算出来的，**不是官方原值**，只作为 `avg_slope_deg_thirdparty` 存着。
- xuenarui.com/resorts/241 上的坡度和长度（例如 A5 19.4°、1.21 km，A6「高级道」18.6°）是该站自己测算的，和官方表对不上，**没有采用**。

## 搜索记录（2026-12-02）
- Bing、DuckDuckGo 通过工具访问时返回的是无关结果或空页，百度要验证码。有用的结果都来自搜狗网页搜索。
- 用过的搜索词：「雪如意滑雪场 雪道图」「雪如意滑雪场 雪道开放 2025-2026 雪道图」「雪如意 索上站 Express 1 雪道图」「太子城 雪如意 雪道图」（后面两个搜狗没返回结果，可能被限流了）。
- 没找到作者截图那一版开放计划海报的高清原图。
