# 本机（Hermes macOS）跑经营口播流水线的执行环境

系统自带 `python3`（3.9）没装任何依赖，所有 `scripts/*.py` 一律用专用环境跑：

```bash
VENV=~/.hermes/video-venv
$VENV/bin/python "$SK/scripts/xxx.py" ...
# bash 里 ffmpeg/ffprobe 写 ~/.local/bin/ffmpeg
```

建环境（换机照拄）：

```bash
~/.local/bin/python3.11 -m venv ~/.hermes/video-venv
~/.hermes/video-venv/bin/pip install numpy scipy pillow playwright mlx-whisper
~/.hermes/video-venv/bin/python -c "from huggingface_hub import snapshot_download as d; print(d('mlx-community/whisper-large-v3-turbo'))"
cd ~/Library/Fonts && for w in Regular Medium Bold Heavy; do curl -sL -o SourceHanSansSC-$w.otf \
  https://github.com/adobe-fonts/source-han-sans/raw/release/OTF/SimplifiedChinese/SourceHanSansSC-$w.otf; done
```

（AI 系列的 `check_env.py` 可用来自检这两套环境；playwright 走 `channel='chrome'`，不需 `playwright install`。）

## 无真原片时做测试样片

验证脚本可用性时，用 001 真文案造一条**测试样片**（交付说明里必须标明是测试样片）：

```bash
# 1) 语音：macOS say（写完文件会卡住，timeout 收尾；文件是完整的）
timeout 60 say -v Tingting --file-format=WAVE --data-format=LEI16@48000 -f text.txt -o tts.wav
# 2) 画面：~/Desktop/remotion-broll/public/口播_正脸_A.png + 缓慢推近
#    （静态图会触发 qa_visual 的 ≥2.5s 静帧检测，必须用 zoompan 持续微动）
ffmpeg -loop 1 -i 口播_正脸_A.png -i tts.wav -filter_complex \
  "[0:v]scale=1620:2880,zoompan=z='1+0.00018*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,format=yuv420p[v]" \
  -map "[v]" -map 1:a -t <时长> -r 30 -c:v libx264 -preset fast -crf 18 -profile:v high \
  -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart src_test.mov
```

封面背景可直接用 `$SK/assets/example-001/001_cover_bg.jpg` 充当空镜（ImageGen 不在手边时）。

## 推 GitHub

`sync_github.sh` 走 https；本机没有 `gh` 登录、没配 `git config --global user.email` 时 commit/push 会失败 → 如实告知用户「改在本地了但推不上去」，不要假装推过。
