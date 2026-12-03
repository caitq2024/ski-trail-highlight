# 阿那亚·崇礼 Aranya Chongli（阿那亚拾雪川滑雪场）— 雪道图来源

> **本仓库不含任何雪道图图片**（版权属于雪场/原发布方）。下文的文件名是作者 2026-12-02 调研时下载的文件；运行 `python3 scripts/fetch_maps.py --resort <id>` 按 `resort.json → map_source` 自己下载推荐图并生成 base.jpg。
> This repo ships no map images. File names below refer to the author's research downloads; run `scripts/fetch_maps.py` to fetch the recommended map yourself.

下载日期：2026-12-02

雪场名称说明：崇礼本地代理商把这个雪场叫做「阿那亚拾雪川滑雪场」。用「拾雪川」去搜才找到了大图。skiresort.info 上的 "Duolemeidi Mountain Resort"（多乐美地）是另一个雪场，不是阿那亚。

| 文件 | 分辨率 | 季节/年份 | 是否官方 | 水印 | 风格符合度 | 推荐度 |
|---|---|---|---|---|---|---|
| `chonglihuaxue_2026.jpg` | 2000×1648 JPEG（372 KB） | 文章日期 2026-6-11，2026-27 雪季页面仍在用这张；画面与作者上传的是同一版 | 原图是阿那亚官方设计的雪道图（左上有 aranya chong li 标志），由第三方代理商 chonglihuaxue.com 转载 | 无（右下图例完整干净） | 完全符合：同一张矢量风图，彩色线、箭头、编号名称、索道、图例都有 | **推荐** |
| `user_upload_xhs_20261202.jpg` | 1311×1080 JPEG（182 KB） | 同一版（宽高比 1.2136 和 1.2139，内容一致） | 非官方渠道（小红书转发） | 有，右下角压在图例上：「小红书号：…（已隐去）」 | 完全符合（就是作者给的参考样图） | 备用；推荐图出问题时再用 |

## 来源明细

### chonglihuaxue_2026.jpg（推荐）
- 图片：https://www.chonglihuaxue.com/uploadfile/image/x/xdt/2000sxcq.jpg
- 所在页面：
  - https://www.chonglihuaxue.com/info.asp?id=164 《河北崇礼拾雪川滑雪场雪道参数及雪道总览图(8条雪道总长度约5公里)》，日期 2026-6-11
  - https://www.chonglihuaxue.com/info.asp?id=234 《2026-2027年雪季河北崇礼阿那亚拾雪川滑雪场价格体系及雪道参数》，日期 2026-9-18
  - https://www.chonglihuaxue.com/info.asp?id=214 （酒店价格页，2026-10-22），用的也是这张图
- 站长是张家口帝和旅游有限公司。页面写着「可加微信索取拾雪川滑雪场雪道高清原图」，说明它手里可能还有更大的原图，但没有公开。
- 同目录下试过 3000sxcq / 4000sxcq / 2500sxcq / sxcq.jpg / 2000sxcq.png，全部 404。还有一张 900sxcq.jpg（900×742）更小，没有保存。
- 这张图的 EXIF 里没有相机或软件信息。放大看文字边缘有轻微 JPEG 压缩痕迹，但比 1311px 那张清楚得多。
- 用 PIL 检查过：2000×1648，JPEG，RGB。
- 第 2 步（雪道高光特效）计划先拿这张图做试点：每条雪道是一根单色粗线加箭头，A6 下段是黑线，最容易描出路径。各雪道起止点坐标都记在 trails.json 里。

### user_upload_xhs_20261202.jpg
- 来源：作者上传，小红书来源，原帖 URL 未知。
- 和推荐图是同一张图的缩小版。右下角水印压在图例「医务室 / 卫生间」那几行上。
- 保留原样，未改动。

## 也查过但没拿到或没保存的
- **阿那亚官网**（https://www.aranya.cc/wen-lu-du-jia/chong-li.html）：崇礼页面只有照片（单板滑雪者、缆车、山地车、社区鸟瞰），没有雪道图。下载了几张 retina/xlarge 原图核对过，都是照片。aranya.com.cn 从这台服务器连不上。
- **skiresort.info**：没有阿那亚或拾雪川的条目（试过 /ski-resort/shixuechuan/ 和 /aranya-chongli/，都跳回首页）。河北列表里的 duolemeidi-mountain-resort-chongli 是多乐美地，旧手绘图只有 680×502，与阿那亚无关，没有保存。
- **微信公众号**：搜狗微信搜索（weixin.sogou.com）对 curl 和无头浏览器都只返回空页，没法定位阿那亚崇礼公众号的原文，所以 mmbiz.qpic.cn 原图拿不到。
- **小程序**：只能在微信里打开，这里抓不了。
- **微博**（weibo.com/u/2738639901，官网页脚链接）：m.weibo.cn 接口返回空，需要登录。
- **小红书**（官网页脚的官方号）：要登录，没抓。
- **滑呗**：网页版只有 App 下载页，雪场资料在 App 里。
- **马蜂窝**：返回 202 JS 反爬页。大众点评没试成（常规反爬）。
- **通用搜索引擎**：从这台服务器访问，Bing 返回完全无关的结果，百度和 360 弹出安全验证，DuckDuckGo、Brave、Mojeek 要么出验证码，要么直接 403。
- 如需更大的官方原图：可以在阿那亚崇礼公众号或小程序的「雪场地图」里找，也可以按代理商页面的说法加微信索取。
