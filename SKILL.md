---
name: jingying-talk-video
description: 《李刚只讲真话 · 医美经营笔记》经营口播的「爆款剪辑」端到端流水线（与 AI 系列 ai-restructure-video 并行、互不混用）。当李刚提供一条经营类口播原片（本地视频路径/附件，如 .mov/.mp4）或说「剪经营口播」「经营视频」「李刚只讲真话」「做成经营笔记」「按爆款逻辑剪」「出成片+封面+标题标签」「剪 001 第二家店」时使用：转写→爆款重排 EDL（钩子前置/删过渡/压缩停顿）→暖墨调色→人声母带→逐字点亮字幕→纸感批注卡→暖纸封面写成片第 1 帧→纸感整幅 endcard＋CTA→响度混音→QA→视频号发布包（标题/描述/标签/置顶评论）→01–07 全套交付。
agent_created: true
---

# 李刚只讲真话 · 医美经营笔记：经营口播 → 爆款成片

> 版本 **V1.0**（2026-12-22）｜代码仓库 `github.com/yangfu20171212-hue/jingying-talk-video`｜首期 001《开好第二家店》
> 与 AI 系列 `ai-restructure-video` **并行、互不替代**：AI 系列讲「用 AI 重做机构」，本系列讲「14 年医美一线经营真话」。

## 和 AI 系列（ai-restructure-video）的区别（先看这张表）

| 维度 | AI 系列《AI重构医美》 | 经营系列《李刚只讲真话》（本 skill） |
|---|---|---|
| 内容 | 用 AI 解决 100 个经营难题（工具/演示） | 14 年医美一线的经营认知（真话/判断/故事） |
| 画面 | 真人全屏 ＋ AI 工作台演示 ＋ 人脸跟踪圆形 PIP | **纯口播全屏 ＋ 纸感批注卡**，无 demo、无 PIP |
| 调色 | 浅冷、干净、高亮 | **暖墨**：contrast 1.06 / brightness −0.018 / sat 0.93 / 暖色平衡 / 暗角 / 噪点 |
| 卡片 | 深色 UI 工作台（青绿＋工作台模块） | **暖纸批注卡**：纸底 rgba(249,243,233,.965)、砖红 #A8432B、琥珀荧光笔 mark |
| 顶栏 | 青绿「AI」logo ＋ AI重构医美 | 铜章「真」＋ 李刚只讲真话｜医美经营笔记 · 14 年一线 ＋ 001/100 经营手记 |
| 转场 | 场景缓出溶解（full↔demo） | 卡片淡入淡出（fade 0.3s），主体硬切 |
| 片尾 | 深色 CTA 场景＋资料卡 | **暖纸整幅 endcard**：问题式标题＋「评论区，说说你的答案」胶囊＋「真」章水印 |
| 封面 | 浅色产品摄影（青绿系列名＋两行标题） | 暖纸产品摄影（砖红系列名＋深墨/砖红两行标题＋古铜金线） |
| 资料卡 | 有（AI 提示词＋测算表） | 无（口播本身即交付，不硬凑资料） |
| 声音 | 原创音效（msg/tick/chime…）＋铺底 | 人声母带 ＋ 极轻铺底（−35.5dB，**不加音效**，保持「真话感」） |

共同不变的（品牌一致性）：1080×1920 / 30fps / H.264 High / 字幕坐标 top 1508 / 34–47px 思源黑体 / 逐字点亮＋关键词柔光 / 封面写成片第 1 帧 / 视频号发布包 05 / 交付 01–07 编号体系。

## 目标
输入一条竖直口播原片（李刚出镜，2–6 分钟），直接产出可发布的整套交付：**爆款剪辑成片**（钩子前置）、暖纸封面 PNG、SRT、视频号发布包、交付说明、模板包。用户只给视频时，其余全部自动完成；信息缺失用默认值推进并在 06 注明。

## 铁律
1. **不改人物**：五官/身材/服饰/声音不动；只做重排、删口误、压缩停顿、轻调色、响度归一。保留真人原声。
2. **爆款逻辑（每期固化）**：
   - **钩子前置**：从转录里挑出「最反常识/最有画面」的一句（001 是「你以为你的机构管理得很好……可能第二天就暴露出来了」）前置到 0s，再把原开头接回；被拆走的位置不留重复句。
   - **删过渡寒暄**：「今天又来跟大家聊一个我自己曾经踩过的坑」这类一律剪掉。
   - **压缩停顿**：按 −28dB / ≥0.30s 检测，保留 0.20s 尾留，其余剪掉（001 剪 3 处）；不剪词内静音。
   - **片尾留问题**：保留/强化结尾那句提问（001：「工资一样，你更愿意留哪一个店长」），endcard 用同一句＋「评论区，说说你的答案」。
   - EDL 一律 `make_edl.py --spans` 写清成片顺序（成片顺序＝spans 顺序），帧对齐 30fps。
3. **视觉 暖墨纸感**：见上表；卡片 8 类（corner/hook/chapter/quote/steps/compare/list/endcard）见 `references/card-and-style-spec.md`；版面硬约束：top 区底线 432、mid 区底线 1438、非 corner 卡最小字号 ≥22px；**卡片不遮脸、不压字幕（字幕 top 1508）**；同一时间最多 2 层卡（corner＋1 张内容卡）。
4. **字幕逐字点亮**：`cap_timing.py` 由词级时间戳生成 `ct[]`；未说 36% 暗显、说到亮起、`{y:}` 暖金 / `{a:}` 赤橙柔光；单行 ≤ 14 字（经营系列更短，便于手机一眼读完）；不得整句同时出现。ffmpeg 无 libass → `render_captions.py` 用 Pillow 渲染 RGBA 条带 → qtrle mov，叠 y=1420（文字顶 1508）。
5. **人工分行 + 同音校正**：`captions_src.txt` 逐行人工分行；`fixes.json` 收录 whisper 同音错字（Email→医美、众→客户、一分天→一分钱、代价→带教、我连锁→开连锁、五家电十家电→五家店十家店、怎么出你→怎么处理、打回原型→打回原形、作→做）。
6. **封面固定版式**：暖纸产品摄影（`make_cover.py` + `cover_template.html`），空镜用 ImageGen 生成（暖木桌面/空白工牌/黄铜笔/亚麻本，上半留白）；系列名「李刚只讲真话 · 医美经营笔记」、001/100、两行主标题（第一行深墨 #1F1712，第二行砖红 #A8432B）；主推行必须与封面大字逐字一致；`embed_cover.py` 写成片第 1 帧。
7. **每期必交视频号发布包**：标题（1 主推＋2 备选，≤20 字，冲突型优先）、描述（120–220 字）、话题标签 6–8 个（固定 `#李刚只讲真话`）、置顶评论（问题式，呼应片尾提问）、发布设置。
8. **合规**：只谈经营与管理，不谈疗效、不做案例暗示、不暴露真实客户/机构；不点名竞品；不承诺收益。
9. **交付后必须** `present_files` 成片及关键文件、写工作区记忆 `.workbuddy/memory/YYYY-MM-DD.md`。
10. **skill 双向同步**：开工先 `bash scripts/sync_pull.sh`；改完 skill 确认后 `bash scripts/sync_github.sh "说明"` 推送到 `yangfu20171212-hue/jingying-talk-video`。

## 工作区约定
- 工程目录：`~/Downloads/wb_jingying/<期号>/`（001 已建）
- 交付目录：`.../workbuddy/<会话目录>/李刚只讲真话_<NNN>_<主题>/`，固定 01–07：
  01 成片 ｜ 02 封面 PNG ｜ 03 字幕 SRT ｜ 04 纸感卡片样张（本期 30 张联系表）｜ 05 发布文案 ｜ 06 交付说明 ｜ 07 模板与 skill 包
- 全部脚本 `$SK/scripts/`（`SK=~/.workbuddy/skills/jingying-talk-video`），参考文档 `$SK/references/`，001 期样本 `$SK/assets/example-001/`。
- 本机执行环境：脚本一律用 `~/.hermes/video-venv/bin/python` 跑（系统 python3 没装 numpy/Pillow/mlx_whisper），ffmpeg 用 `~/.local/bin/ffmpeg`；建环境、下载思源黑体/转写模型、无真原片时做测试样片的做法见 references/hermes-host-env.md。
- 时间基准三处对齐（验过的口径）：`base_end`＝正片时长，`total`＝`base_end`＋片尾 3.2s；`render_captions.py --duration` 必须传 `total`（只渲到 base_end 会让 compose 在片尾段取字幕帧失败）；`qa_check.py --expect-frames` 传 `total×30`（正片帧数，脚本自己 +1 封面帧）。

## 十步流水线
| 步 | 动作 | 产物 | 门控 |
|---|---|---|---|
| 0 | `sync_pull.sh`；`ffprobe` 看时长/分辨率/帧率；抽 8 帧接触表看人物位置与光线 | — | 竖屏 9:16、人物居中、音轨正常 |
| 1 | 转写：`mlx_whisper.transcribe(..., path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language="zh", word_timestamps=True)`（本机 `python3 -m mlx_whisper` 不可用，走 Python API） | audio.wav（16k mono）/ audio.json / audio_words.json（扁平 `[{w,s,e}]`）/ words.txt | 有词级时间戳 |
| 2 | **爆款 EDL**：通读转录→定钩子句与过渡句→`make_edl.py --spans "4.14-16.24,0.0-4.14,20.04-319.02" --keep-gap 0.20 --pause-thr -28` → edl.json | edl.json（segs 帧对齐、TOTAL、cuts） | 帧数=round(total×30)；听/看拼接点无半句 |
| 3 | 人声：`voice_master.py --src SRC --edl edl.json --out voice_master.wav` | voice_master.wav（−15.5 LUFS） | 60s 左右 / 5min 左右，两遍 loudnorm |
| 4 | 底片：`cut_video.py --src --edl --out base_cut.mp4 --crf 16 --grade warm`（多段 trim→concat→scale 1080:1920→暖墨调色→vignette→noise） | base_cut.mp4 | 帧数=EDL frames；ffprobe 30/1 |
| 5 | 字幕：`make_captions.py --lines captions_src.txt --fixes fixes.json --dump-tokens tokens.txt` → `cap_timing.py --inplace` → `render_captions.py --duration <total>` | captions.json（含 ct）/ cap_track.mov（qtrle alpha） | fallback(linear)=0；抽帧：前半亮后半暗、关键词柔光 |
| 6 | 卡片：写 `cards.json`（id/type/t_in/t_out/fade）→ `render_cards.py --cards cards.json --out cards` | cards/*.png 30 张 / qa.json | `OK N cards, no layout issues`；拼 9 格缩略图目视 |
| 7 | 封面：ImageGen 出空镜 → `make_cover.py --bg ... --line1 --line2 --ep 001`；`make_srt.py` 出 SRT | 02 封面 / 03 SRT | 封面主推句 = 05 主推标题 |
| 8 | 混音：`events.json`（bed −35.5dB、dur=total，**无 events**）→ `make_audio.py --events events.json --voice voice_master.wav --out final_audio.wav --dur <total>` | final_audio.wav（I=−15.5 LUFS、TP ≤ −1） | 成片 I −15.5±0.6、TP ≤ −1.0 |
| 9 | 合成：`compose.py --base base_cut.mp4 --base-end <base_end> --total <total> --cards cards.json --card-dir cards --cap cap_track.mov --out cardcap.mp4 --crf 17 --workers 4`（按卡片边界切 50 段并行编码→concat；含 endcard 淡入） | cardcap.mp4（纯视频，含字幕+卡片+endcard） | frames = total×30；avg_frame_rate 30/1；抽帧核卡片/字幕/endcard |
| 9b | **CFR 归整**：`ffmpeg -i cardcap.mp4 -vf "setpts=N/30/TB" -r 30 -fps_mode cfr -c:v libx264 -crf 17 …（同 ENC 参数） cardcap_cfr.mp4`（消除 concat 段边界微秒抖动与重复 dts） | cardcap_cfr.mp4 | avg_frame_rate=30/1；帧间隔 0.033333/0.033334 |
| 10 | 封装交付：mux（`-c:v copy -c:a aac 256k -movflags +faststart`）→ `embed_cover.py`（+1 封面帧）→ `qa_check.py --expect-frames <total×30> --cover ...` → `qa_visual.py --ignore-freeze-after <base_end>` → 05/06/04/07 → `present_files` | 01–07 | 见「验收门控」 |

## compose.py 关键约定（踩过坑，必须遵守）
- **严格 CFR**：每段 filter 末尾 `setpts=N/30/TB`，否则 `-ss` 快进 seek 会让段首帧带亚帧偏移，concat 后 avg_frame_rate 不是 30/1、时长对不齐。
- **段边界**：所有卡片的 `t_in−0.05` / `t_out+0.05` 以及 `base_end×30`、`total×30` 为切点；**`base_end` 与 `total` 边界永不合并**（否则 endcard 落在 base 段内被跳过 → 结尾变真人定格）。
- 跨段卡片只在其真正开始/结束的一侧加 `fade`（`st` 不能为负，ffmpeg 会报 `Result too large`）。
- endcard 段：暖黑底 `0x17110E` + endcard.png `fade=t=in:st=0:d=0.45:alpha=1`，本段不叠字幕。
- 字幕轨按 `-ss (fa−0.25)/30` 取段（qtrle 全帧内编码，逐帧精确）。
- 渲染产物不入 git；`seg/` 段目录在 concat 成功后自动删（若被安全删除守卫拦截，手工 `rm -rf seg`）。

## 封面与发布规范（摘要，详见 references/cover-and-publish-spec.md）
- 封面三行层级：系列名（砖红 64px）→ `001 / 100`（DIN 47px，古铜金线 136px）→ 两行主标题（136px 起，自动缩到 ≤950px 宽，最小 92px）。
- 标题三选一：主推＝封面大字；备选 A＝主题冲突句；备选 B＝反常识判断句。
- 描述 120–220 字：一句反常识开头 → 两段故事/判断 → 一句收束提问 → 署名「我是李刚，14 年医美一线」。
- 标签 8 个：固定 `#李刚只讲真话` ＋ 行业圈层 2 ＋ 干货痛点 3 ＋ 泛商业 2。

## 验收门控（全过才交付）
- `qa_check.py`：1080×1920 / 30fps / H.264 High / yuv420p / bt709 / AAC 48k 立体声 / 帧数 = 期望正片 + 1 封面帧 / 解码无错 / faststart / 响度 −15.5±0.6 / TP ≤ −1.0 / 第 1 帧 = 封面（平均绝对差 ≤ 8）全 PASS。
- `qa_visual.py --ignore-freeze-after <base_end>`：无 ≥0.2s 黑帧、正文无 ≥2.5s 静帧（片尾静态 endcard 3.2s 豁免）；看 `contact_sheet` 与 `qa_mobile_390` 联系表（卡片不遮脸、不压字幕、字可读）。
- 文案一致性：封面大字 = 05 主推标题 = endcard 标题 = 口播最后一句提问；时长/帧数/大小以 ffprobe 为准写进 06。
- 交付：01–07 齐全；07 含 skill zip、cover_template、cards.json 样例；06 记录成片 MD5。

## 结束动作
1. `present_files`：成片、封面、04 卡片样张、05 发布文案、06 交付说明（按此顺序）。
2. 回复用户：结论先行；成片参数表；爆款剪辑思路（钩子前置了哪句、剪了哪段过渡、压了几处停顿）；与 AI 系列的差异化要点；视频号发布包要点；以后怎么用（只发原片＋一句话）。

## 资源
- `scripts/`：make_edl.py、cut_video.py、voice_master.py、make_captions.py、cap_timing.py、render_captions.py、render_cards.py、make_cover.py、cover_template.html、make_srt.py、audio_kit.py、make_audio.py、compose.py、embed_cover.py、qa_check.py、qa_visual.py、sync_pull.sh、sync_github.sh
- `references/`：card-and-style-spec.md（色彩/字体/卡片/调色/字幕）、cover-and-publish-spec.md（封面版式＋发布包规则＋标签池）、pipeline-details.md（逐步命令与坑）
- `templates/`：cards_001.json（30 卡时间表样例）、captions_src_001.txt（人工分行样例）、events.json（纯铺底样例）
- `assets/example-001/`：001 期成品样本（05 发布文案、06 交付说明、caption/cards 源数据、封面空镜、卡片样张联系表）
