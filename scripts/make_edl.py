#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""口播剪辑表 EDL（V1：支持任意区间重排 + 停顿自动压缩 + 帧对齐）。

用法:
  python3 make_edl.py --audio audio.wav --words audio_words.json \
      --spans "4.14-16.24,0.0-4.14,20.04-319.02" \
      --keep-gap 0.20 --pause-thr -28 --pause-min 0.30 --fps 30 --out edl.json

- --spans   保留的源片区间，**按成片顺序**给出（可重排＝爆款钩子前置/句序调整）。
- 停顿压缩 在 audio.wav 上按 dB 阈值找静音段（默认 ≤-28dB 且 ≥0.30s），每段只保留末尾
            --keep-gap 秒（保留说话前的自然吸气），其余删掉；跨越字幕词内的静音段不剪。
- 帧对齐   所有切点对齐到 1/fps，保证音画逐帧同步；edl.json 与 ai-restructure-video
            的 cap_timing.py 兼容（segs[].start/end/src_in/src_out/dur）。
"""
import argparse, json, wave
import numpy as np


def detect_pauses(audio, thr_db, min_dur):
    w = wave.open(audio, "rb")
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    w.close()
    if w.getnchannels() > 1:
        x = x.reshape(-1, w.getnchannels()).mean(1)
    hop = max(1, int(0.02 * sr))
    n = len(x) // hop
    rms = np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1))
    db = 20 * np.log10(rms + 1e-9)
    sil = db < thr_db
    runs, i = [], 0
    while i < n:
        if sil[i]:
            j = i
            while j < n and sil[j]:
                j += 1
            a, b = i * 0.02, j * 0.02
            if b - a >= min_dur:
                runs.append((round(a, 2), round(b, 2)))
            i = j
        else:
            i += 1
    return runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", required=True)
    ap.add_argument("--words", required=True, help="audio_words.json（[{w,s,e}]）")
    ap.add_argument("--spans", required=True, help="按成片顺序的源区间 a-b,a-b,...")
    ap.add_argument("--keep-gap", type=float, default=0.20)
    ap.add_argument("--pause-thr", type=float, default=-28.0)
    ap.add_argument("--pause-min", type=float, default=0.30)
    ap.add_argument("--no-compress", action="store_true")
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--out", default="edl.json")
    a = ap.parse_args()

    words = json.load(open(a.words, encoding="utf-8"))
    spans = []
    for p in a.spans.replace(" ", "").split(","):
        if not p:
            continue
        x, y = p.split("-")
        spans.append((float(x), float(y)))

    pauses = [] if a.no_compress else detect_pauses(a.audio, a.pause_thr, a.pause_min)
    # 跨词内静音（whisper 同一个词横跨静音段）不剪，避免把词剪断
    def inside_word(run):
        ra, rb = run
        for w in words:
            if w["s"] < ra + 0.08 and w["e"] > rb - 0.02 and (w["s"] - ra) < 0.12 and (rb - w["s"]) > 0.15:
                return True
        return False
    pauses = [p for p in pauses if not inside_word(p)]

    raw = []  # 源片保留区间（按成片顺序）
    cuts = []
    for (s, e) in spans:
        cur = s
        for (pa, pb) in pauses:
            if pa <= s + 0.05 or pb >= e - 0.05:
                continue
            ca, cb = pa, max(pa, pb - a.keep_gap)
            if cb - ca < 0.03:
                continue
            if ca <= cur + 0.02:
                cur = max(cur, cb)
                continue
            raw.append((cur, ca)); cuts.append((round(ca, 2), round(cb, 2)))
            cur = cb
        if cur < e - 0.01:
            raw.append((cur, e))

    # 帧对齐：源/成片同一 30fps 栅格；记录每段帧数
    segs, t_frames = [], 0
    for (s, e) in raw:
        f0, f1 = round(s * a.fps), round(e * a.fps)
        if f1 <= f0:
            continue
        d = (f1 - f0) / a.fps
        segs.append({"start": round(t_frames / a.fps, 4), "end": round((t_frames + f1 - f0) / a.fps, 4),
                     "src_in": round(f0 / a.fps, 4), "src_out": round(f1 / a.fps, 4), "dur": round(d, 4),
                     "sf0": f0, "sf1": f1, "f0": t_frames, "f1": t_frames + f1 - f0})
        t_frames += f1 - f0
    total = t_frames / a.fps
    edl = {"fps": a.fps, "total": round(total, 4), "frames": t_frames, "spans": spans,
           "keep_gap": a.keep_gap, "compressed": cuts, "segs": segs}
    json.dump(edl, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"TOTAL {total:.3f}s  frames={t_frames}  segments={len(segs)}  cuts={len(cuts)}")
    src_len = sum(e - s for s, e in spans)
    print(f"spans total {src_len:.2f}s -> {total:.2f}s  (saved {src_len - total:.2f}s)")


if __name__ == "__main__":
    main()
