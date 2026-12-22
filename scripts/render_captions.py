#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""逐字点亮字幕轨（PIL 渲染 RGBA 条带 → qtrle 带 alpha 的 mov），不依赖 ffmpeg libass。

用法:
  python3 render_captions.py --captions captions.json --out cap_track.mov \
      --duration 317.8 [--y0 1420 --h 420] [--font-size 47] [--fps 30]

- 字幕区：1080×420 透明条带，叠在成片 y=1420（文字顶 ≈1508，与 AI 系列同坐标）。
- 样式：思源黑体 Bold 47px；未说到 36% 暗显，说到亮起；{y:} 暖金 / {a:} 赤橙，关键词亮起带柔光；
        深色描边 + 投影（白衬衫上也清晰）。
- 依赖：Pillow、numpy、ffmpeg（qtrle 编码器）。
"""
import argparse, json, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

CSS_W, CSS_H = 1080, 420
COL = {"": (251, 247, 239), "y": (255, 210, 122), "a": (255, 156, 120)}
DIM_A = 0.36


def parse(html):
    out = []
    for m in re.finditer(r"\{\s*(\w?)\s*:\s*([^}]*)\}|<br\s*/?>|([^<{]+)", html):
        if m.group(0).startswith("<br"):
            continue
        cls = m.group(1) if m.group(1) is not None else ""
        seg = m.group(2) if m.group(1) is not None else m.group(3)
        for ch in seg:
            out.append((ch, cls))
    return out


def find_font(sz):
    for p in [Path.home() / "Library/Fonts/SourceHanSansSC-Bold.otf", Path("/Library/Fonts/SourceHanSansSC-Bold.otf"),
              Path("/System/Library/Fonts/SourceHanSansSC-Bold.otf")]:
        if p.exists():
            return ImageFont.truetype(str(p), sz)
    sys.exit("找不到 SourceHanSansSC-Bold.otf")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--captions", default="captions.json")
    ap.add_argument("--out", default="cap_track.mov")
    ap.add_argument("--duration", type=float, required=True)
    ap.add_argument("--y0", type=int, default=1420)
    ap.add_argument("--h", type=int, default=CSS_H)
    ap.add_argument("--font-size", type=int, default=47)
    ap.add_argument("--fps", type=int, default=30)
    a = ap.parse_args()
    caps = json.load(open(a.captions, encoding="utf-8"))
    font = find_font(a.font_size)
    asc, desc = font.getmetrics()
    top_y = 1508 - a.y0                     # 文字顶在条带内的 y
    base_y = top_y + asc - 2                # 基线
    track = 0.6
    # 预处理每条字幕的字符布局
    for c in caps:
        chars = parse(c["html"])
        ct = c.get("ct") or []
        if len(ct) != len(chars):
            n = len(chars); span = max(0.2, c["b"] - c["a"] - 0.15)
            ct = [c["a"] + span * (i + 0.5) / max(1, n) for i in range(n)]
        adv = [font.getlength(ch) + track for ch, _ in chars]
        total = sum(adv) - track
        x = (CSS_W - total) / 2.0
        xs = []
        for w in adv:
            xs.append(x); x += w
        c["_chars"] = chars; c["_ct"] = ct; c["_xs"] = xs
    caps.sort(key=lambda c: c["a"])

    nframes = int(round(a.duration * a.fps))
    W, H = CSS_W, a.h
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(a.fps),
           "-i", "-", "-an", "-c:v", "qtrle", "-pix_fmt", "argb", "-r", str(a.fps), a.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    blank = Image.new("RGBA", (W, H), (0, 0, 0, 0)).tobytes()

    def render_state(c, lit_n):
        """渲染 caption 条带：前 lit_n 个字已点亮，其余暗显。返回 RGBA Image。"""
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh = Image.new("L", (W, H), 0)
        dsh = ImageDraw.Draw(sh)
        for i, (ch, cls) in enumerate(c["_chars"]):
            if ch == " ":
                continue
            dsh.text((c["_xs"][i], base_y), ch, font=font, fill=255, anchor="ls", stroke_width=3, stroke_fill=255)
        sh = sh.filter(ImageFilter.GaussianBlur(4.5))
        # 投影（偏移 +3px）与描边层
        shadow = Image.new("RGBA", (W, H), (8, 5, 3, 0))
        shadow.putalpha(sh.point(lambda v: int(v * 0.88)))
        img = Image.alpha_composite(img, Image.new("RGBA", (W, H), (0, 0, 0, 0)))
        img.alpha_composite(shadow, (0, 4))
        # 描边层（深色）
        ol = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dol = ImageDraw.Draw(ol)
        for i, (ch, cls) in enumerate(c["_chars"]):
            if ch == " ":
                continue
            dol.text((c["_xs"][i], base_y), ch, font=font, fill=(20, 12, 7, 235), anchor="ls", stroke_width=3.2, stroke_fill=(20, 12, 7, 235))
        img = Image.alpha_composite(img, ol)
        # 关键词柔光
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dg = ImageDraw.Draw(glow)
        any_glow = False
        for i, (ch, cls) in enumerate(c["_chars"]):
            if cls and i < lit_n and ch != " ":
                r, g, b = COL.get(cls, COL["y"])
                dg.text((c["_xs"][i], base_y), ch, font=font, fill=(r, g, b, 150), anchor="ls")
                any_glow = True
        if any_glow:
            glow = glow.filter(ImageFilter.GaussianBlur(9))
            img = Image.alpha_composite(img, glow)
        # 文字层
        d = ImageDraw.Draw(img)
        for i, (ch, cls) in enumerate(c["_chars"]):
            if ch == " ":
                continue
            r, g, b = COL.get(cls, COL[""])
            al = 255 if i < lit_n else int(255 * DIM_A)
            d.text((c["_xs"][i], base_y), ch, font=font, fill=(r, g, b, al), anchor="ls")
        return img

    cur_ci, states = -1, {}
    for f in range(nframes):
        t = f / a.fps
        ci = -1
        for i, c in enumerate(caps):
            if c["a"] - 0.0001 <= t < c["b"]:
                ci = i
                break
        if ci < 0:
            proc.stdin.write(blank)
            continue
        c = caps[ci]
        lit = sum(1 for x in c["_ct"] if t >= x - 0.02)
        if ci != cur_ci:
            cur_ci, states = ci, {}
        if lit not in states:
            states[lit] = render_state(c, lit)
        im = states[lit]
        fade = min(1.0, (t - c["a"]) / 0.11, (c["b"] - t) / 0.09)
        if fade < 0.999:
            arr = np.asarray(im).copy()
            arr[..., 3] = (arr[..., 3].astype(np.float32) * max(0.0, fade)).astype(np.uint8)
            proc.stdin.write(arr.tobytes())
        else:
            proc.stdin.write(im.tobytes())
        if f % 1500 == 0:
            print(f"  caption frames {f}/{nframes}", flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        sys.exit("ffmpeg caption track 失败")
    print(f"OK {a.out}  frames={nframes}  dur={nframes / a.fps:.3f}s")


if __name__ == "__main__":
    main()
