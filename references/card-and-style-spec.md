# 经营系列视觉规范（暖墨纸感）

> 适用 skill：`jingying-talk-video` V1.0｜基准：001《开好第二家店》
> 与 AI 系列（`ai-restructure-video`，深冷医疗青绿＋工作台演示）区分的唯一正本。

## 1. 色彩语义

| 角色 | 色值 | 用法 |
|---|---|---|
| 深墨（正文 / 第一行主标题） | `#1C1613` / 封面 `#1F1712` | 卡片正文、封面第一行 |
| 砖红（品牌强调） | `#A8432B`（渐变 `#BC4E33→#A8432B→#8B3220`） | 「真」章、kicker、关键词、第二行主标题 |
| 琥珀（荧光笔 mark） | `rgba(236,178,78,.62)` / 字幕 `#FFD27A` | `{mark}` 底纹、字幕关键词暖金 |
| 赤橙（强调字幕） | 字幕 `#FF9C78` | `{a:}` 关键词 |
| 纸底（卡片） | `rgba(249,243,233,.965)` | 批注卡 |
| 纸底（endcard） | 径向＋线性 `#F5EEE0→#EFE5D3→#E9DDC7` | 整幅片尾 |
| 暖黑底（endcard 淡入底） | `#17110E` | compose 里 endcard 段的底色 |
| 辅助灰褐 | `#6B5A49` / `#6E5B4A` | 副题、脚注 |
| 古铜金线 | `#C49654` | 封面期数两侧、字幕装饰不用 |

**禁用**：AI 系列的青绿 `#026757/#035143`、蒂芙尼蓝、深色面板。

## 2. 字体

| 用途 | 字体 | 备注 |
|---|---|---|
| 卡片正文 / 标题 / 字幕 | 思源黑体 SC Regular/Medium/Bold/Heavy | `~/Library/Fonts/SourceHanSansSC-*.otf` |
| 编号 / 期数 | DIN Alternate Bold | `/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf` |
| 「真」章、endcard 主标题、水印 | Songti SC（宋体-简 900） | 书卷感，与 AI 系列的纯无衬线区分 |

## 3. 常驻顶栏（corner 卡，全片常显）

- 坐标与 AI 系列一致：`left 56 / top 62 / width 956–968`，底线 y=166（2px 渐隐线）。
- 左：砖红「真」字章 54×54 圆角 13（宋体 31px，内描边）＋ **李刚只讲真话**（36px/900）＋ 副行 **医美经营笔记 · 14 年一线**（19px，`#6E5B4A`）。
- 右：**001**（DIN 44px 砖红） `/ 100`（27px）＋ 下方小字 **经营手记**（19px）。
- 出现 0.55s 起 → 314.55s（与正文同长），fade 0.4。

## 4. 卡片系统（cards.json 8 类）

时间单位：秒（成片时间）；透明度由 `compose.py` 按 `fade` 做 α 淡入淡出（t_in 起淡入 fade 秒，t_out 前 fade 秒淡出）。

| type | 位置 | 结构 / 字段 | 字号要点 |
|---|---|---|---|
| `corner` | top 常驻 | 固定顶栏，无需字段（ep/total 可在 cards.json 顶层或默认 001/100） | 见 §3 |
| `hook` | `card top`(y=156) 或 `card mid`(y=1130) | `kicker` `l1` `l2`（可带 `{mark}`、`<em class='red'>`；`l2big:true` → 62px） | kicker 24 / l1 48 / l2 52 |
| `chapter` | top | `num` `kicker`(通道名) `title` `sub` | num DIN 76 / ctitle 40 / csub 25 |
| `quote` | top 或 mid | `text`（可 `<br>`）`foot`；左侧 7px 砖红竖条 | qtext 46（big 54）/ qfoot 26 |
| `steps` | top 或 mid | `title` `steps[2–4]` `foot` | stitle 31 / step .sn 22 / .st 29 / sfoot 26 |
| `compare` | top 或 mid | `title` `left{head,items[]}` `right{head,items[]}` `foot` | 左黑胶囊头＋米底，右砖红胶囊头＋浅红底；it 29 |
| `list` | top 或 mid | `title` `items[]` `foot` | ltitle 32 / litem 29 / lfoot 28 砖红 900 |
| `endcard` | 整幅 1080×1920（不透明） | 固定版式：左上品牌「真」章＋李刚只讲真话/医美经营笔记·14年一线 → rule → kicker「本期留一个问题」→ 宋体 102px 两行标题（`<em class='red'>` 强调）→ 副题 → 黑底胶囊「● 评论区，说说你的答案」→ 关注引导 → 底部作者「李刚 / 漾肤轻医美 创始人 / 14 年医美行业」＋右下宋体水印「经营」 | etitle 102 宋体 / ecta 38 / esub 33 |

**版面硬约束（render_cards.py 自动 QA，输出 cards/qa.json）**
- 画布 1080×1920；卡片 `left 56 / width 968`。
- top 区卡片 bottom ≤ **432**；mid 区卡片 bottom ≤ **1438**（字幕文字顶 1508，留 70px 安全距）。
- 非 corner / endcard 卡最小字号 **≥ 22px**；所有元素不得越出 1080 宽。
- 任一 FAIL 必须调文案/间距重渲，不得带病合成。

**节奏原则**
- 开头 2 张 hook 卡（0.12–6.45、6.65–11.90）配钩子前置；title 卡（16.4–20.15）落在主题句。
- 6 个章节卡（ch01–ch06）各 2.9s，编号 01–06，kicker 为二字通道名（现象/真相/解法/机制/文化/收束）。
- 讲观点 → quote 卡（金句）；讲做法 → steps 卡；讲对比 → compare 卡；讲原因清单 → list 卡。
- 卡片只占上区或下区之一，**不遮脸**：人物脸部大致 y 300–1050，mid 卡放 1130 以下刚好在胸前。整片约 30 张内容卡（含 corner/endcard），密度约 1 张 / 10 秒，同屏最多 2 层（corner＋1 内容卡）。

**文字标记**
- `{mark}文字{/mark}` → 琥珀荧光笔底纹（卡片）；字幕里改用 `{y:文字}`（暖金）/ `{a:文字}`（赤橙）。
- `<em class='red'>文字</em>` → 砖红强调。

## 5. 真人底片（base_cut）

- 输出 1080×1920 / 30fps / H.264 High / yuv420p / bt709 / CRF 16。
- 暖墨调色（`cut_video.py --grade warm`）：
  `eq=contrast=1.06:brightness=-0.018:saturation=0.93:gamma=0.98`，
  `colorbalance=rs=.02:gs=.005:bs=-.02:rm=.03:gm=.01:bm=-.025:rh=.02:gh=.005:bh=-.02`，
  `vignette=angle=PI/5.2`，`noise=alls=3:allf=t`。
- 不加 PIP、不加 demo、不加转场特效；镜头切换全靠 EDL 重排与卡片节奏。

## 6. 字幕（逐字点亮）

- 坐标：文字顶 y=1508（条带 y0=1420、高 420、宽 1080）；水平居中；字距 0.6。
- 字体：思源黑体 Bold **47px**；单行 ≤ 14 字，人工分行（`captions_src.txt`），每条约 1.2–2.4s。
- 颜色：正文 `#FBF7EF`；`{y:}` `#FFD27A`；`{a:}` `#FF9C78`。
- 描边 `(20,12,7)` 3.2px ＋ 45° 投影（(8,5,3) 偏移 +4px、模糊 4.5、α .88）；白衬衫上仍清晰。
- 逐字：未说到 α=0.36，说到 100%；关键词亮起时加 blur 9 柔光；入场 0.11s 淡入 / 出场 0.09s 淡出。
- 关键词池（在 `make_captions.py KEYWORDS`）：高估/老员工/特别能干/第一家/第二家/复制/搬运/管理成本/最危险/很顺/流程/标准化/体系/带教/考核/分配机制/企业文化/客户至上/优秀的人/培养/沉淀/客户凭什么/打回原形/老板都不知道/只有一套/饿死/经验。

## 7. 声音

- 人声母带：原声按 EDL 切（12ms 淡入出）→ highpass 75 / eq 250 −2dB / 3200 +2dB / acompressor → 两遍 loudnorm → **−15.5 LUFS / TP −1.5**。
- 成片铺底：`events.json` 只放 `bed`（`level_db: -35.5, seg: 8.0, xfade: 3.0, fade_in: 1.6, fade_out: 3.4`），**`events: []` 不加任何音效**。
- 成片交付：AAC 256k / 48kHz / 立体声；成片整体 I=−15.5±0.6 LUFS、TP ≤ −1.0 dBFS（001 实测 −15.5 / −3.5）。
