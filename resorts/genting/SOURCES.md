# 云顶滑雪公园 / 密苑云顶乐园 雪道图来源

> **本仓库不含任何雪道图图片**（版权属于雪场/原发布方）。下文的文件名是作者 2026-12-02 调研时下载的文件；运行 `python3 scripts/fetch_maps.py --resort <id>` 按 `resort.json → map_source` 自己下载推荐图并生成 base.jpg。
> This repo ships no map images. File names below refer to the author's research downloads; run `scripts/fetch_maps.py` to fetch the recommended map yourself.

下载日期：2026-12-02（全部文件）

| 文件 | 分辨率 | 季节/版本 | 官方? | 风格符合度（对照 aranya 样图） | 推荐度 |
|---|---|---|---|---|---|
| **sohu_official_2024-25_3200.jpg** | 3200x1750 JPEG | 约 2024-25 季版（有红旗HQ9 1号缆车、2100LIVE、山麓酒店已开业） | 官方设计稿（由搜狐文章转载） | **高（4.5/5）**：手绘鸟瞰雪山底图；每条雪道一根线，绿/蓝/黑分难度，配编号牌（1A、22D…）和中英文名；缆车是单独的红线并标了名字；有完整图例。唯一不同是雪道线上没有方向箭头 | **推荐** |
| 2000ydqq.jpg | 2000x1094 JPEG | 更早的版本（约 2020-22；山麓酒店标"即将开放"，合作方有 IKON） | 官方设计稿（经第三方转载） | 高（4/5）：和推荐图同一套画风、同样的线条和编号；但版本较旧（没有 2100LIVE、HQ9 冠名，部分雪道命名不一样），分辨率也低 | 备用 |
| wechat_official_2026-27_opening.jpg | 1280x787 JPEG | 2026-27 季开业开放图（新版底图，已改名"云顶滑雪公园 / Yunding Snow Park"，有 BIG AIR 平台和夜场雪道） | 官方（云顶公众号） | 低（2/5）：底图被淡化、像素化，只把当天开放的 1A、3A 和夜场道用粗线高亮，其他雪道的线和名字基本看不清 | 只作参考（版本最新） |
| skiresortinfo_2025-26.jpg | 960x525 JPEG | skiresort.info 标为"2025/2026"，但内容是旧版（有 BMW 和 Squaw Valley 字样，雪道英文名也不一样） | 第三方 | 中（3/5）：同类画风，但叠了大片黄色区块，分辨率太低，小字读不出来 | 低，仅存档 |

**推荐理由（按作者 02:43 的新标准重选，结果不变）：** sohu_official_2024-25_3200.jpg 是目前能拿到的唯一一张"鸟瞰底图 + 每条雪道一根彩色线 + 编号/名字 + 缆车单独画线 + 图例"的官方高清图（3200px），线条最清楚；只缺方向箭头。

## 来源详情

### sohu_official_2024-25_3200.jpg（推荐）
- URL：https://q5.itc.cn/images01/20250226/4dfd7900f1454f15ad05014f7cdde4fc.jpeg
  - 去掉 `q_70/` 参数后拿到的文件和 q_70 版字节数相同（1,186,282 B），所以应当就是上传的原图。
- 页面：搜狐《冰尚云顶滑雪冬令营，非一般的极致体验》 http://news.sohu.com/a/864260752_121098595 （2025-02-26）
- 线索来自百度图片搜索。图上有官方 logo 和完整图例，中英文雪道名和编号都看得清，适合后续矢量化。

### 2000ydqq.jpg
- URL：https://www.chonglihuaxue.cn/uploadfile/image/x/xdt/2000ydqq.jpg
- 页面：http://www.chonglihuaxue.cn/info.asp?id=169 （张家口帝和旅游，第三方旅行社）。aogew.com 也用同一张图。
- 页面写着"可加微信索取云顶滑雪场雪道高清原图"，说明更高清的版本只能私下要，没有公开下载。

### wechat_official_2026-27_opening.jpg
- 来源：云顶官方公众号文章《云顶新雪季10月31日正式启幕！尝鲜周开板福利…》 https://mp.weixin.qq.com/s/dnQrUsCh_k4L4QYI5Nh9CA （官网首页有链接）
- 图片：https://mmbiz.qpic.cn/mmbiz_jpg/RMQjKn2SIwHVx0bKoSq4h9bs7ImgbepNewKMHnhGoU6W2SltpV7DMicrW9dZt45gzSlibC7zic6m1jvx8QWWVstwp3et5kCH3HciaptICWdibTwE/0?wx_fmt=jpeg
  - 把 `/640` 改成 `/0` 拿到的是 1280px，这是微信图片的上限。

### skiresortinfo_2025-26.jpg
- 页面：https://www.skiresort.info/ski-resort/genting-resort-secret-garden/trail-map/
- 用 Playwright 抓 DZI 瓦片 `/uploads/tx_mgskiresort/trailmapsV2/trailmap_5028.xml` 后拼接。最高一层只有 960x525。

## 没拿到的 / 原因
- **新版（26-27，"Yunding Snow Park"）底图的高清原图没找到。** 官网 https://www.secretgardenresorts.com/ser/ 的"雪道地图"页只有占位文字（"这个是雪道地图内弄个"），没有图。"雪道及缆车开放情况"页也是占位。新版底图目前只在公众号里以 1280px 出现。官方小程序和 App 可能有高清版，但需要登录，没有尝试。
- 搜狗微信搜索、百度网页搜索（出现安全验证）、360 图片（访问异常）都被反爬挡住，没法系统地翻公众号的历史文章。
- 官网 `景区导览图` 页的 photo1753519155899.jpg（1024x560）是整个景区的导览图，不是滑雪雪道图，没有保存。

## 02:43 新标准下的补充搜索（2026-12-02）
- 小红书网页版：搜索结果要先登录（扫码或手机号），没法匿名看，未下载。
- 大众点评：被美团的滑块验证（spiderindefence）挡住。
- 滑呗：官网 fenxuekeji.com 只是公司介绍页，雪场雪道图只在 App 里，网页上没有。
- 官方公众号：从官网和已抓到的文章里又找到 4 篇云顶公众号文章（mid 2649344929 / 2649348440 / 2649348777 / 2649348803），但这一轮 curl 和无头 Chromium 都被微信"环境异常，完成验证"拦下了，没能检查里面的图。
- 官方小程序 / 云顶 App：需要微信环境或登录，没有尝试。
- 官网"雪道地图"页（/ser/）仍然只是占位文字。
- 结论：没有找到比推荐图更清楚、分辨率更高、又是同一画风的版本。新版"Yunding Snow Park"底图的高清版大概率只在小程序/App 或现场物料里，这一点需要作者在手机上从官方小程序截图或另外提供。
