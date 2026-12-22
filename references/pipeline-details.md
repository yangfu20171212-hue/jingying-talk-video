# 经营口播流水线 · 逐步命令与踩坑

`SK=~/.workbuddy/skills/jingying-talk-video`，工程目录示例 `~/Downloads/wb_jingying/001`（001 期）。
每期新建 `~/Downloads/wb_jingying/<NNN>/`，把该期素材（原片路径）记在命令里即可。

## Step 0 看片
```bash
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate,sample_rate,channels -of default=nw=1 "$SRC"
# 抽 8 帧接触表（源片 0/10/20…%），确认人物位置（脸 y≈250–1050）与白衬衫反光
```

## Step 1 转写（mlx_whisper Python API）
```python
import mlx_whisper, json
r = mlx_whisper.transcribe("audio.wav", path_or_hf_repo="mlx-community/whisper-large-v3-turbo",
                           language="zh", word_timestamps=True)
# audio_words.json = [{ "w": w, "s": start, "e": end }, ...]（扁平；cap_timing.py 已兼容）
```
- `ffmpeg -i "$SRC" -vn -ac 1 -ar 16000 audio.wav` 先出 16k 单声道。
- 本机 `python3 -m mlx_whisper` 报 “is a package and cannot be directly executed” —— 走 API。
- whisper 常见同音错字（写进 `fixes.json`，按 tokens 索引）：Email→医美、众预约→客户预约、一分天→一分钱、代价→带教、我连锁→开连锁、五家电十家电→五家店十家店、怎么出你→怎么处理、打回原型→打回原形、作→做；片尾常出幻觉词（「不买不买」）→ EDL 截尾。

## Step 2 爆款 EDL
```bash
python3 $SK/scripts/make_edl.py --audio audio.wav --words audio_words.json \
  --spans "4.14-16.24,0.0-4.14,20.04-319.02" --keep-gap 0.20 --pause-thr -28 --pause-min 0.30 --fps 30 --out edl.json
```
- `--spans` 是**成片顺序**：先钩子句，再原开头，再主体（跳过过渡句 16.24–20.04）。
- 停顿检测：20ms RMS 阈值 −28dB、≥0.30s 的段才剪，尾留 0.20s；跨词内静音不剪（001 剪 3 处：40.5–40.86、99.16–99.32、201.92–202.04）。
- 输出 `{fps,total,frames,segs[{start,end,src_in,src_out,dur,sf0,sf1,f0,f1}],cuts}`，帧对齐；`TOTAL` 校验 = 原片 − 删去时长。

## Step 3 人声母带
```bash
python3 $SK/scripts/voice_master.py --src "$SRC" --edl edl.json --out voice_master.wav --lufs -15.5 --tp -1.5
```
切（12ms 淡入出）→ highpass 75 / eq 250 −2dB / 3200 +2dB / acompressor → 两遍 loudnorm。

## Step 4 底片
```bash
python3 $SK/scripts/cut_video.py --src "$SRC" --edl edl.json --out base_cut.mp4 --crf 16 --grade warm
```
多段 `trim=start_frame:end_frame,setpts=PTS-STARTPTS` → concat → `scale=1080:1920:flags=lanczos` → 暖墨调色 → 30fps / H.264 High / g60。001 实测 9438 帧 / 314.6s / 约 30Mbps（CRF16，约 1.1GB）。
（若中途被杀：先 `rm -f base_cut.mp4` 重跑；不要对半成品 ffprobe 误判。）

## Step 5 字幕
```bash
python3 $SK/scripts/make_captions.py --edl edl.json --words audio_words.json --out captions.json \
   --fixes fixes.json --lines captions_src.txt --dump-tokens tokens.txt --preview
python3 $SK/scripts/cap_timing.py --captions captions.json --words audio_words.json --edl edl.json --inplace
python3 $SK/scripts/render_captions.py --captions captions.json --out cap_track.mov --duration 317.8
```
- `make_captions.py --lines`：人工分行（`captions_src.txt` 一行一条），逐字对齐 token 流，不一致直接报错 → 改行或补 fixes。
- `fixes.json` 的 `idx` 是**当前 tokens.txt 的去索引**；改 fixes 后 token 数可能变化，索引会漂移 → 每次改完重新 `--dump-tokens` 核对。
- `cap_timing` 必须 `fallback(linear)=0`；若全是 linear 说明 `load_words` 不认扁平格式（本 skill 已兼容）。
- `render_captions.py`：9534 帧约 14s；抽帧 `ffmpeg -ss 5.3 -i cap_track.mov -frames:v 1 t.png` 检查点亮与柔光。
- ffmpeg 本机**无 libass**（`No such filter: 'subtitles'`），`make_ass.py` 仅作备用。

## Step 6 卡片
```bash
python3 $SK/scripts/render_cards.py --cards cards.json --out cards
```
- 输出 `OK 30 cards, no layout issues`；`cards/qa.json` 记录每张 x/y/w/h/bottom/minfs。
- 版面超限（bottom>432/1438 或 minfs<22）→ 删字/缩短脚注/重渲。001 曾因 compare 卡 bottom 1449/1458 超限，把 `.col` padding、`.col .it` line-height 收到 1.42 后通过。
- 注意：`.step .sn` 20→22px、`.steps/.cmp` margin-top 14/10、`.lfoot` margin-top 12 是 001 调过的值，改动需重跑全量。

## Step 7 封面 + SRT
```bash
python3 $SK/scripts/make_cover.py --bg cover/cover_bg_001.png --line1 "工资一样" --line2 "你留哪一个店长？" --ep 001 --total 100 --out "02_封面_....png"
python3 $SK/scripts/make_srt.py --captions captions.json --out 03_字幕.srt
```

## Step 8 混音
`events.json`：`{"duration":317.8,"seed":11,"bed":{"level_db":-35.5,"seg":8.0,"xfade":3.0,"fade_in":1.6,"fade_out":3.4},"events":[]}`
```bash
python3 $SK/scripts/make_audio.py --events events.json --voice voice_master.wav --out final_audio.wav --dur 317.8 --lufs -15.5 --sfx-out /tmp/sfx.wav --bed-out bed.wav
```
001 实测：`I=-15.5 LUFS TP=-3.5 dBFS`（317.8s 约 5.5 分钟，numpy 单线程）。

## Step 9 合成（compose.py）
```bash
python3 $SK/scripts/compose.py --base base_cut.mp4 --base-end 314.6 --total 317.8 \
   --cards cards.json --card-dir cards --cap cap_track.mov --out cardcap.mp4 --crf 17 --workers 3 --seg seg --resume --keep-seg
```
- 52 段（卡片边界切），每段 base trim + 卡片 overlay（fade α）+ captions overlay（-ss (fa-0.25)/30）+ `setpts=N/30/TB`，最后 `-c copy` concat。
- **坑 1**：`fade st` 不能为负（跨段卡片）→ 只在其真正开始/结束的一侧加 fade。
- **坑 2**：`base_end×30` 与 `total×30` 边界不能被“合并近邻边界”吃掉 → 否则 endcard 落进 base 段被跳过（表现为片尾定格真人）。
- **坑 3**：`-ss` 快进 seek 会让段首帧带亚帧偏移 → 段尾必须 `setpts=N/30/TB`，否则 concat 后 avg_frame_rate ≠ 30/1、时长对不上。
- **坑 4**：长时后台跑可能被杀（段文件无 moov）→ `--resume` 会按 `nb_read_packets` 校验并重建不完整段；循环重跑直到 concat 成功。
- **坑 5**：脚本结尾清理 `seg/` 可能被安全删除守卫拦截 → 手工 `rm -rf seg` 释放空间。

## Step 9b CFR 归整（concat 后必做一次）
concat 是按微秒累加段偏移的，52 段会带来 0.x ms 级边界抖动，极端时出现重复 dts（qa_check 报 `non monotonically increasing dts`）。
```bash
ffmpeg -v error -y -i cardcap.mp4 -vf "setpts=N/30/TB" -r 30 -fps_mode cfr \
  -c:v libx264 -preset medium -crf 17 -pix_fmt yuv420p -g 60 -keyint_min 60 -sc_threshold 0 \
  -profile:v high -level 4.2 -x264-params keyint=60:min-keyint=60:scenecut=0:bframes=2 \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an -movflags +faststart cardcap_cfr.mp4
```
之后用 `cardcap_cfr.mp4` 替代 `cardcap.mp4` 进入封装。核验：`ffprobe ... avg_frame_rate` 应=30/1，帧间隔只出现 0.033333/0.033334。

## Step 10 封装 + 封面首帧 + QA
```bash
ffmpeg -v error -y -i cardcap_cfr.mp4 -i final_audio.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k -ar 48000 -ac 2 -movflags +faststart final_nocover.mp4
python3 $SK/scripts/embed_cover.py --video final_nocover.mp4 --cover "02_封面_....png" --out "01_成片_....mp4"
python3 $SK/scripts/qa_check.py --video "01_成片_....mp4" --cover "02_封面_....png" --expect-frames 9534 --expect-lufs -15.5 --json qa/qa_report.json
python3 $SK/scripts/qa_visual.py --video "01_成片_....mp4" --outdir qa --label 001 --ignore-freeze-after 314.6
```
- `--expect-frames` 是正片帧数（不含封面帧）；脚本自动 +1 比对。
- `embed_cover.py` 输出 `frames N -> N+1`；成片 9535 帧 / 317.833s。
- `qa_visual.py` 用 blackdetect(d=0.2) + freezedetect(d=2.5) 检查，并出 `contact_sheet_001.jpg`、`qa_mobile_390_001.jpg`。

## 目录 / 交付
工程目录（中间产物，不进 git）：audio.wav、audio.json、audio_words.json、edl.json、fixes.json、tokens.txt、captions_src.txt、captions.json、cap_track.mov、cards.json、cards/*.png、voice_master.wav、base_cut.mp4、events.json、final_audio.wav、cardcap.mp4、final_nocover.mp4、cover/。
交付目录 `李刚只讲真话_<NNN>_<主题>/`：
```
01_成片_李刚只讲真话001_<主题>_1080x1920.mp4
02_封面_李刚只讲真话001_<主题>_1080x1920.png
03_字幕_李刚只讲真话001.srt
04_纸感卡片_001_30张联系表.jpg
05_发布文案.md
06_交付说明_制作规范与时间线.md
07_模板_封面与skill包/{jingying-talk-video_skill.zip, cover_template.html, cards_001.json, ...}
```
