#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""观感 QA（经营口播版）：抽帧联系表 + 手机宽度 390px 联系表 + 黑帧/长静帧检测。

用法:
  python3 qa_visual.py --video final.mp4 --times 0.5,3,10,22,58 --outdir qa \
      [--label 510_001] [--mobile-cols 4]

产出:
  qa/contact_sheet_<label>.jpg   —— 每帧带时间戳的接触表（原始比例缩略）
  qa/qa_mobile_390_<label>.jpg   —— 每帧缩到 390px 宽（模拟手机全屏宽度）的联系表
  qa/qa_visual.json              —— black_frames / freeze_segments / frames
任一黑帧（≥0.2s）或长静帧（≥2.5s）→ 退出码 1。
"""
import argparse, json, re, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def run(cmd):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def font(sz):
    for p in [Path.home() / "Library/Fonts/SourceHanSansSC-Bold.otf", Path("/Library/Fonts/SourceHanSansSC-Bold.otf")]:
        if p.exists():
            return ImageFont.truetype(str(p), sz)
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--times", default="0.5,2.5,5,11,18,22,30,45,59,78,112,128,135,152,166,176,200,207,214,230,250,258,270,278,288,300,310,315.5,317")
    ap.add_argument("--outdir", default="qa")
    ap.add_argument("--label", default="001")
    ap.add_argument("--mobile-cols", type=int, default=4)
    ap.add_argument("--thumb-w", type=int, default=270)
    ap.add_argument("--ignore-freeze-after", type=float, default=0.0,
                    help="此时间之后的静帧不计入（如片尾静态 endcard 卡 3.2s，传 base_end 314.6）")
    a = ap.parse_args()
    out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
    times = [float(x) for x in a.times.split(",") if x.strip()]
    tmp = Path(tempfile.mkdtemp(prefix="qav_"))
    fnt = font(26)
    # --- black / freeze detect（一次解码同时跑两个滤镜；先缩到 270x480 省算力，滤镜判定不受影响）
    r = run(["ffmpeg", "-hide_banner", "-i", a.video, "-vf",
             "scale=270:480:flags=fast_bilinear,blackdetect=d=0.2:pix_th=0.10,freezedetect=n=-55dB:d=2.5",
             "-an", "-f", "null", "-"])
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)
    fz_all = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", r.stderr)]
    fz = [x for x in fz_all if x < a.ignore_freeze_after] if a.ignore_freeze_after > 0 else fz_all
    # --- frames
    imgs = []
    for i, t in enumerate(times):
        p = tmp / f"{i:03d}.jpg"
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", a.video, "-frames:v", "1",
             "-vf", "scale=540:-2:flags=lanczos", "-q:v", "2", str(p)])
        if p.exists():
            imgs.append((t, Image.open(p).convert("RGB")))
    # contact sheet
    tw = a.thumb_w; th = int(tw * 1920 / 1080); cols = 5
    rows = (len(imgs) + cols - 1) // cols
    pad = 12
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad + 34) + pad), (24, 20, 17))
    d = ImageDraw.Draw(sheet)
    for i, (t, im) in enumerate(imgs):
        r_, c_ = divmod(i, cols)
        x = pad + c_ * (tw + pad); y = pad + r_ * (th + pad + 34)
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (x, y))
        d.text((x + 4, y + th + 3), f"{t:.2f}s", font=fnt, fill=(245, 225, 180))
    cs = out / f"contact_sheet_{a.label}.jpg"
    sheet.save(cs, quality=88)
    # mobile 390 sheet
    mw = 390; mh = int(mw * 1920 / 1080); mc = a.mobile_cols
    mr = (len(imgs) + mc - 1) // mc; mp = 10
    ms = Image.new("RGB", (mc * (mw + mp) + mp, mr * (mh + mp + 30) + mp), (20, 20, 22))
    dm = ImageDraw.Draw(ms)
    mf = font(22)
    for i, (t, im) in enumerate(imgs):
        r_, c_ = divmod(i, mc)
        x = mp + c_ * (mw + mp); y = mp + r_ * (mh + mp + 30)
        ms.paste(im.resize((mw, mh), Image.LANCZOS), (x, y))
        dm.text((x + 4, y + mh + 2), f"{t:.1f}s", font=mf, fill=(235, 215, 170))
    mob = out / f"qa_mobile_390_{a.label}.jpg"
    ms.save(mob, quality=86)
    res = {"video": a.video, "frames": len(imgs), "black_frames": blacks, "freeze_starts": fz,
           "freeze_starts_all": fz_all, "ignore_freeze_after": a.ignore_freeze_after,
           "contact_sheet": str(cs), "mobile_sheet": str(mob),
           "pass": (len(blacks) == 0 and len(fz) == 0)}
    (out / "qa_visual.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[{'PASS' if res['pass'] else 'FAIL'}] frames={len(imgs)} black={len(blacks)} freeze={len(fz)}  -> {cs.name}, {mob.name}")
    sys.exit(0 if res["pass"] else 1)


if __name__ == "__main__":
    main()
