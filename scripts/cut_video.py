#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 edl.json 从原片一次编码切出 1080×1920 正片底（无字幕/无图层/无音轨）。

用法:
  python3 cut_video.py --src <原片.mov> --edl edl.json --out base_cut.mp4 [--crf 16] [--grade warm]

- 任意区间重排（钩子前置）也支持：同一输入多段 trim 后 concat，帧号对齐 edl.segs[].sf0/sf1。
- 调色 warm = 「经营笔记」暖墨版（轻暖、低饱和、轻暗角、细颗粒）；none = 只缩放。
"""
import argparse, json, subprocess, sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--edl", default="edl.json")
    ap.add_argument("--out", default="base_cut.mp4")
    ap.add_argument("--crf", type=int, default=16)
    ap.add_argument("--grade", default="warm", choices=["warm", "none"])
    a = ap.parse_args()
    edl = json.load(open(a.edl, encoding="utf-8"))
    segs = edl["segs"]
    FPS = int(round(edl.get("fps", 30)))  # EDL 的帧号基准；原片不是 30fps（如手机 50/60fps）时必须先转 30fps 再按帧号裁剪
    parts = []
    for i, s in enumerate(segs):
        parts.append(f"[0:v]fps={FPS},trim=start_frame={s['sf0']}:end_frame={s['sf1']},setpts=PTS-STARTPTS[v{i}]")
    fc = ";".join(parts) + ";" + "".join(f"[v{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0"
    if a.grade == "warm":
        fc += (",scale=1080:1920:flags=lanczos,"
               "eq=contrast=1.06:brightness=-0.018:saturation=0.93:gamma=0.98,"
               "colorbalance=rs=0.02:gs=0.005:bs=-0.02:rm=0.03:gm=0.01:bm=-0.025:rh=0.02:gh=0.005:bh=-0.02,"
               "vignette=angle=PI/5.2,noise=alls=3:allf=t")
    else:
        fc += ",scale=1080:1920:flags=lanczos"
    fc += ",format=yuv420p[v]"
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", a.src, "-filter_complex", fc, "-map", "[v]",
           "-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf), "-pix_fmt", "yuv420p",
           "-r", "30", "-g", "60", "-keyint_min", "60", "-sc_threshold", "0", "-profile:v", "high", "-level", "4.2",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-an", a.out]
    r = subprocess.run(cmd, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        sys.exit("ffmpeg 失败:\n" + r.stderr[-1500:])
    print("OK", a.out, "期望帧数", edl["frames"])


if __name__ == "__main__":
    main()
