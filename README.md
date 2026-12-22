# jingying-talk-video

《李刚只讲真话 · 医美经营笔记》经营口播 → 爆款成片的端到端 skill（V1.0，2026-12-22）。

- 与 AI 系列 [`ai-restructure-video`](https://github.com/yangfu20171212-hue/ai-restructure-video) **并行、互不替代**：
  - AI 系列：深色医疗工作台＋demo 演示＋PIP，讲「用 AI 重做一家医美机构」。
  - 经营系列（本仓库）：暖墨纸感＋纸感批注卡＋纯口播全屏，讲「14 年医美一线的经营真话」。
- 输入：一条竖直口播原片（李刚出镜）。
- 输出：爆款剪辑成片（钩子前置）＋暖纸封面（写成片第 1 帧）＋SRT＋纸感卡片样张＋视频号发布包＋交付说明＋模板包。

## 安装

```bash
cd ~/.workbuddy/skills
git clone git@github.com:yangfu20171212-hue/jingying-talk-video.git
# 或 https clone；本机已存在同目录时：cd jingying-talk-video && git remote add origin ...
```

依赖：macOS、ffmpeg（无 libass 亦可）、Python3（Pillow / numpy / playwright + Chrome）、`mlx_whisper`（转写，模型 `mlx-community/whisper-large-v3-turbo`）、思源黑体 SC（`~/Library/Fonts`）、DIN Alternate Bold、Songti SC、ImageGen（封面空镜）。

## 使用（给李刚）

只发原片路径＋一句话，例如：

> `~/Downloads/xxx.MOV 剪成经营口播 002，主题「带教要有回报」`

我会按 `SKILL.md` 十步流水线：转写 → 爆款 EDL（钩子前置/删过渡/压停顿）→ 人声母带 → 暖墨底片 → 逐字字幕 → 纸感卡片 → 暖纸封面 → 混音 → 合成 → QA → 01–07 交付。

## 自检

```bash
bash scripts/sync_pull.sh          # 开工先拉最新
python3 scripts/render_cards.py --help
python3 scripts/compose.py --help
```

## 目录

```
SKILL.md                 # 主流程与铁律（先读这个）
CHANGELOG.md
scripts/                 # 18 个脚本：EDL/母带/字幕/卡片/封面/合成/封装/QA/同步
references/              # 视觉与卡片规范、封面与发布规范、流水线踩坑
templates/               # cards_001.json / captions_src_001.txt / events.json
assets/example-001/      # 001 期真实数据样本（文案、cards、captions、edl、fixes、封面空镜）
```

## 同步

- 改完 skill：`bash scripts/sync_github.sh "本次改动说明"`（自动 rebase 远端后推送）。
- 换机器/开工：`bash scripts/sync_pull.sh`。
