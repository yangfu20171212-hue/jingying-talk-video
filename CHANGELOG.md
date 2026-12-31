# CHANGELOG

## V1.0.1（2026-12-31）真原片试跑修复

- `cut_video.py`：按 EDL 帧号裁剪前先 `fps=<edl.fps>` 归一化。原片不是 30fps（手机 50/60fps）时 `trim=start_frame` 会按源帧号错位（3286 帧只出 1973 帧、时长缩水）。现在先转 30fps 再裁。
- 停顿检测阈值要用本片音量：源片音量偏低（mean −32.7dB）时 `--pause-thr -28` 会把大量说话声当静音（114.6s 被剪成 40.8s、掉字）。先把 audio.wav +12dB 再检测，阈值 −34dB / ≥0.45s，并核对「缺词 0」。
- 已知：`--lines` 人工分行时行文本必须与校正后的词流逐字一致（含「呢/啊」等语气词），不一致会报 `at token N`，照报错补齐即可。

## V1.0（2026-12-22）

首版，001《开好第二家店》（原片 319.5s → 成片 314.6s 正片 + 3.2s endcard = 317.8s / 9534 帧，加封面帧 9535 帧）。

### 新增
- 全流水线脚本：`make_edl.py`（爆款重排 EDL：spans 顺序、−28dB 停顿压缩、尾留 0.20s、帧对齐）、`cut_video.py`（多段 trim+concat+1080×1920+lanczos+暖墨调色）、`voice_master.py`（EDL 切音+EQ+压缩+两遍 loudnorm −15.5 LUFS）、`make_captions.py`（人工分行+fixes 同音校正+关键词标记+贪心自动分行）、`cap_timing.py`（扁平词表兼容+逐字 ct）、`render_captions.py`（Pillow RGBA 条带→qtrle mov，无 libass 方案）、`render_cards.py`（8 类纸感卡+版面 QA）、`make_cover.py` + `cover_template.html`（暖纸封面）、`make_srt.py`、`compose.py`（按卡片边界 52 段并行合成+严格 CFR+resume）、`make_audio.py` + `audio_kit.py`（纯铺底 −35.5dB）、`embed_cover.py`、`qa_check.py`（+`--expect-frames`）、`qa_visual.py`（接触表+390px 手机联系表+黑帧/静帧检测）、`sync_pull.sh` / `sync_github.sh`。
- 视觉体系「暖墨纸感」：深墨 #1C1613 / 砖红 #A8432B / 琥珀 mark / 纸底 #F9F3E9；顶栏铜章「真」；Songti SC 用于 endcard 标题与「经营」水印；与 AI 系列的青绿工作台明确区分。
- 卡片类型：corner / hook / chapter / quote / steps / compare / list / endcard。
- 文档：`references/card-and-style-spec.md`、`references/cover-and-publish-spec.md`、`references/pipeline-details.md`；`templates/`、`assets/example-001/`。

### 踩坑修复（已写进 pipeline-details.md）
- ffmpeg 无 libass → 启用 Pillow+qtrle 字幕轨方案。
- compose.py：`fade st` 负值报错 → 跨段卡片单向加 fade；`base_end` 边界被合并导致 endcard 丢失 → 保护边界；`-ss` 快进导致亚帧时间戳偏移 → `setpts=N/30/TB`；后台长跑被杀产生无 moov 残段 → `--resume` 按包数校验重建。
- render_cards：相对路径 `as_uri()` 报错 → `resolve()`；compare 卡 bottom 超 1438 → 收紧 `.col` padding / line-height / margins。
- cap_timing 不认扁平 `[{w,s,e}]` → `load_words` 增加兼容；whisper 幻觉尾词 → EDL 截尾。
