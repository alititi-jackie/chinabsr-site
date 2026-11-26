# China BSR 内容维护

文章数据位于 content/articles.json，图片来源位于 data/image-credits.json。
更新文章后运行 python build.py，检查生成页面并一起提交。
文章 slug 是永久网址，发布后保持不变。日期使用实际发布日期。
模板位于 templates，首页、资讯和文章共用页头及页脚。
新增配图放在 assets，补充作者、来源、授权和现场背景。
Flickr 图片原页面标为 All Rights Reserved，现有下载记录不代表获得转载授权，后续须向权利人确认或替换为授权明确的图片。
所有文章是独立平台整理，地方队伍信息须注明来源，不可推算为全国统计。

## 蓝天视频

- 编辑 `data/videos.json`。由 YouTube Video ID 固定详情页网址。
- GitHub Actions 的 **YouTube catalog** 每天查官方 RSS，每周检查公开视频。也可手动选择 `sync` 或 `check`。有变化时会建立审核分支，运行摘要提供比较链接。编辑者可从比较页开 PR，审核后合并到 main。
- 默认以 RSS 发现近期上传，以官方 oEmbed 检查是否可嵌入，同时检查封面和原链接。可在仓库 **Settings → Secrets and variables → Actions** 设置 `YOUTUBE_API_KEY`，启用 YouTube Data API 完整上传列表，以及公开性、嵌入权限和地区限制核验。建议在 Google Cloud 将密钥限制为 YouTube Data API v3。
- 发布前确认频道、公开性、嵌入权限、画面隐私和授权。填写展示标题、简介、分类、标签，核实 Shorts 和比例，按需要添加关联文章 slug。确认可嵌入后设置 `embeddable: true` 并将 `status` 改为 `published`，在 `updatedAt` 填实际编辑日期。
- 自动核验不会改写编辑字段。两次不同日期的 Data API 核验均确认已不公开或已关闭嵌入时，会在审核分支建议退役。区域限制、封面异常或未配置 API 时的状态疑点进入 `data/video-health.json` 供审核。网络异常不据此退役。
- 出现确认失效的视频时保留原记录并将状态设为 `retired`，旧详情页将保留提示并从 Sitemap 排除。完成编辑后运行 `python3 build.py` 并一同提交生成页面，GitHub Pages 从 main 发布。
