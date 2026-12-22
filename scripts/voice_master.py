#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 edl.json 切出人声母带：原声切段（12ms 淡入出）→ 轻 EQ/压缩 → 两遍 loudnorm。

用法:
  python3 voice_master.py --src <原片.mov> --edl edl.json --out voice_master.wav [--lufs -15.5]

产出（当前目录）:
  audio48.wav       原片 48k 立体声 PCM（中间产物，可复用）
  voice_cut.wav     按 EDL 切好的人声
  voice_master.wav  处理完的人声母带（48k 立体声，-15.5 LUFS / TP -1.5）
"""
import argparse, json, os, re, subprocess, sys, wave
import numpy as np


def run(cmd, cap=False):
    r = subprocess.run(cmd, stdout=subprocess.PIPE if cap else None, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        sys.exit("命令失败: " + " ".join(map(str, cmd)) + "\n" + (r.stderr or "")[-1200:])
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--edl", default="edl.json")
    ap.add_argument("--out", default="voice_master.wav")
    ap.add_argument("--lufs", type=float, default=-15.5)
    ap.add_argument("--tp", type=float, default=-1.5)
    a = ap.parse_args()
    edl = json.load(open(a.edl, encoding="utf-8"))
    if not os.path.exists("audio48.wav"):
        run(["ffmpeg", "-v", "error", "-y", "-i", a.src, "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", "audio48.wav"])
    w = wave.open("audio48.wav", "rb")
    sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
    d = np.frombuffer(w.readframes(n), dtype=np.int16).reshape(-1, ch)
    w.close()
    out, f = [], int(0.012 * sr)
    for s in edl["segs"]:
        seg = d[int(s["src_in"] * sr):int(s["src_out"] * sr)].astype(np.float32).copy()
        if len(seg) > 2 * f:
            r = np.linspace(0, 1, f)[:, None]
            seg[:f] *= r
            seg[-f:] *= r[::-1]
        out.append(seg.astype(np.int16))
    y = np.concatenate(out)
    o = wave.open("voice_cut.wav", "wb")
    o.setnchannels(ch); o.setsampwidth(2); o.setframerate(sr); o.writeframes(y.tobytes()); o.close()
    print("voice_cut", round(len(y) / sr, 3), "s  (edl.total", edl["total"], ")")

    run(["ffmpeg", "-v", "error", "-y", "-i", "voice_cut.wav", "-af",
         "highpass=f=75,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1.2:g=2,"
         "acompressor=threshold=-18dB:ratio=2.5:attack=8:release=180:makeup=2", "-ar", "48000", "voice_proc.wav"])
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", "voice_proc.wav", "-af",
             f"loudnorm=I={a.lufs}:TP={a.tp}:LRA=9:print_format=json", "-f", "null", "-"], cap=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        sys.exit("loudnorm 第一遍测量失败:\n" + r.stderr[-800:])
    dd = json.loads(m.group(0))
    flt = (f"loudnorm=I={a.lufs}:TP={a.tp}:LRA=9:measured_I={dd['input_i']}:measured_TP={dd['input_tp']}:"
           f"measured_LRA={dd['input_lra']}:measured_thresh={dd['input_thresh']}:offset={dd['target_offset']}:linear=true")
    run(["ffmpeg", "-v", "error", "-y", "-i", "voice_proc.wav", "-af", flt, "-ar", "48000", "-c:a", "pcm_s16le", a.out])
    print("OK", a.out, "→", os.path.getsize(a.out), "bytes")


if __name__ == "__main__":
    main()
