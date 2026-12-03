# RELEASE_CHECK · 发布自查（2026-12-03）

## 1. 私有信息 / 凭证 grep（只扫 git 跟踪的文件）

```bash
PAT='bedrock|anthropic|AKIA[0-9A-Z]{12,}|ABSK|sk-[A-Za-z0-9]{8,}|token|ec2-user|/efs|efs/|172\.31|caitq|tianqin|天勤|/home/|tmux|arn:aws|aws_|amazonaws|secret|password|authorization|@[A-Za-z0-9.-]+\.(com|cn|net|org)'
git ls-files -z | xargs -0 grep -nIiE "$PAT" | grep -v '^docs/preview/'
```

一共 14 处命中（不算 RELEASE_CHECK.md 自身，它里面写着检索词），逐条看过，**都不是私有信息或凭证**：

| 命中 | 文件 | 结论 |
|---|---|---|
| `caitq2024` ×2 | README.md、README.zh-CN.md | 本仓库自己的 clone 地址，有意保留 |
| `Tianqin Cai (caitq2024)` ×3 | LICENSE、README.md、README.zh-CN.md 的版权行 | 作者确认的版权人署名（2026-12-03），有意保留。除此之外，只有 mg-styles-15 的 Vincentwei1021 作为版权人出现（LICENSE-mg-styles-15、ATTRIBUTION.md、README 版权行） |
| `RELEASE_CHECK.md` | README.md 目录表 | 文件名 |
| `authorization=` 正则 | resorts/cuiyunshan/resort.json `url_regex` | 只是一条正则，用来在公开文章页里匹配图片链接；仓库里没有任何签名或 key。翠云山的图链带签名，所以运行时从页面上现抓 |
| `Secret Garden` ×4 | genting 的 resort.json / trails.json / SOURCES.md | 雪场英文名「密苑」和官网域名 secretgardenresorts.com |
| `api_key` / `Authorization` | scripts/vlm.py | 变量名和 HTTP 头。值只从用户自己设的环境变量 `SKI_VLM_API_KEY` 读，不内置任何 key |

其余逐项确认：

- **没有**：Bedrock、Anthropic、AWS 的绑定、ARN、账号、内网 IP、`/home/...` 路径、`/efs` 路径、tmux 名，也没有任何 key 或 token。
- 「Claude Code」只出现在说明 agent 兼容性的文字里，和 Codex、Cursor、OpenClaw 并列，没有绑定。
- 人名：原 skill 里的作者名一律改成「作者」（脚本注释、JSON 备注、CHANGELOG、SOURCES）；只有 LICENSE 和 README 的版权行按作者要求署了 Tianqin Cai (caitq2024)。键名 `on_tianqin_upload` 改成 `on_user_upload`，渲染不读这个键。
- 示例文案：`config/my_ski_log.example.yaml` 是作者已经公开发布的那支视频的原文，按 brief 允许保留。
- 原 skill 里阿那亚旧截图上的小红书号已经隐去（只在 SOURCES.md 的文字描述里出现过），那张截图本身也不在仓库里。
- 提交身份：`caitq2024 <167069970+caitq2024@users.noreply.github.com>`，是 GitHub 的 noreply 邮箱，没有用真实邮箱。
- 二进制文件只有 `docs/preview/` 下的 6 个：2 个 GIF、2 个 mp4（截自已发布的视频）、2 个 JPG。JPG 没有 EXIF；mp4 的元数据只有 `encoder=Lavf61.1.100`。
- `__pycache__`、`.env`、个人配置 `config/my_ski_log.yaml` 都写进了 `.gitignore`。

## 2. 版权 / 素材
- **仓库里没有雪道图**。`.gitignore` 挡住了 `resorts/*/base*.jpg|png`、`resorts/*/original/`、`route_check*.png`，`git ls-files` 里一张图都没有。
- 每个雪场的 `resort.json → map_source` 记了这些：公开 URL、所在页面、原图的 sha256、原图尺寸、裁剪、缩放、编码参数。`scripts/fetch_maps.py` 在用户本机下载，然后重建 base.jpg。
- 路线坐标只对 base.jpg 有效。原图尺寸对不上时 fetch_maps 会直接报错，不会拿错图硬套。
- 预览素材（docs/preview，共 16 MB）：两个 GIF 各 6–7 MB，两个 25 s 的 teaser mp4 各约 1.4 MB，单个文件都 ≤ 10 MB。全部截自作者已经公开发布的视频。
- mg-styles-15 是 MIT 许可：`LICENSE-mg-styles-15` 是原文，`ATTRIBUTION.md` 写了借鉴了哪些技法并 link back，README 的致谢里也有。代码没有从那个仓库复制，是另外实现的。
- 本仓库用 MIT 许可（`LICENSE`），并注明雪道图和预览素材不在许可范围内。

## 3. 模型无关
- 渲染管线（render、title_card、concat、make_video、fetch_maps、trace_*）**不调用任何大模型**。原 skill 本来就没有 VLM 调用。
- 需要判断的步骤（找图、写引导点、核对描线、整理用户的感受）都写成了说明，放在 `SKILL.md` 和 `prompts/*.md` 里，由用户自己的 agent 来做。
- 可选的 `scripts/vlm.py` 走 OpenAI 兼容的 `/chat/completions` 接口，用 `SKI_VLM_BASE_URL`、`SKI_VLM_API_KEY`、`SKI_VLM_MODEL` 三个环境变量配置，不设置就不会发出任何请求。
- `AGENTS.md` 给 Codex、Cursor 等 agent 指路，`SKILL.md` 的 frontmatter 给 Claude Code 和 OpenClaw 这类按 skill 加载的 agent 用。

## 4. 自测（2026-12-03）
| 项目 | 结果 |
|---|---|
| 干净目录 clone（空 HOME：没有 ~/.fonts，也没有任何 agent 配置），按 README 走一遍 | ✅ `pip install -r requirements.txt` → `fetch_maps.py` → `make_video.py`。字体自动兜底到系统黑体 |
| 从 GitHub clone 后，`make_video.py --check` 下载 8 张雪道图并重建 base.jpg | ✅ 8/8 和描线时用的底图**逐像素一致**（max diff 0） |
| 两页小配置（原特效）：页 → 开头卡 → 合集 → 总片 → 母版 | ✅ 2 分 11 秒 |
| 竖屏 9:16 + 科技特效，`--only purple.taiwu --stills-only` | ✅ 卡片在上方，路线完整 |
| **完整示例配置**（作者 13 页），原特效和科技特效各一遍 | ✅ 总共 27 分钟（16 核）。两版总片都是 74.6 s，手机版 21.7 MB / 21.5 MB |
| 和已经公开发布的那支视频比 | ✅ 两版**高清母版都和已发布文件逐字节相同**（cmp）；每页高清 mp4 解码后的帧 md5 也相同。手机版按码率重新压缩，字节不同（PSNR ≈ 38 dB），但压缩前的画面完全一样 |
| 回归（只出关键帧） | ✅ legacy 阿那亚 v0.1、科技版太舞、紫色国家高山，max diff 0 |
