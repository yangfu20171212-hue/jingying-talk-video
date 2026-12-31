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

- 本机 git 全局配了 `http.proxy`：HTTPS 推送常超时或报 `request_failed`，**改 SSH 远端**（`git remote set-url origin git@github.com:<owner>/<repo>.git`）能直通。公钥在 `~/.ssh/id_ed25519.pub`，用户贴到 https://github.com/settings/ssh/new 。
- 贴完先 `ssh -T git@github.com`：`Hi <username>!` 只说明密钥挂在哪个账号，**不一定是仓库主人**。本机曾贴到别的账号，push 报 `Permission to <owner>/<repo> denied to <user>`；同一把公钥可同时加到多个账号（换 owner 账号再贴一次，或加为协作者），不要重新生成密钥。
- 提交前确认 `git config --global user.name / user.email` 已设，否则 commit 失败；凭据助手用 `osxkeychain`。
- 没凭据就如实说「改在本地了但推不上去」，不要假装推过。

## 本机实际拓扑（2026-12-31 起）

- GitHub 账号：`z13035272819-cyber`（用户本人）；原仓库属 `yangfu20171212-hue`（李刚），**本机无写权限，不要往上游直推**。
- 两个技能仓库都已 fork 到 `z13035272819-cyber/<repo>`：`origin`＝自己的 fork（SSH，可推），`upstream`＝李刚的原仓库（只读）。
- 流程：改技能 → commit → `git push origin HEAD` → 开 PR 给上游（`gh pr create --repo yangfu20171212-hue/jingying-talk-video --head z13035272819-cyber:main --base main`）。`sync_pull.sh` 拉 `origin`（fork），同步上游用 `git fetch upstream && git merge upstream/main`。
- 令牌：`~/.hermes/github_token`（0600，已 gh auth 入钥匙串）；SSH 公钥 `~/.ssh/id_ed25519.pub` 已挂 `z13035272819-cyber`。
