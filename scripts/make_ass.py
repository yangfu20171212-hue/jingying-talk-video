#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""captions.json（含 ct[] 逐字时间与 {y:..}/{a:..} 标记）→ ASS 卡拉 OK 逐字点亮字幕。

用法:
  python3 make_ass.py --captions captions.json --out captions.ass [--font "Source Han Sans SC"] [--size 47]

- 未说到的字 = 36% 半透明（\\2c + alpha 5C）；说到即实色（\\1c）；y=暖金 / a=赤橙。
- 与 ai-restructure-video 字幕同坐标：居中、距顶 1508px（AI 系列 .cap top:1508）、字号 47。
"""
import argparse, json, re

COLORS = {"": ("&H00EFF7FB", "&H5CEFF7FB"), "y": ("&H007AD2FF", "&H5C7AD2FF"), "a": ("&H00789CFF", "&H5C789CFF")}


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


def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def cs(t):
    return int(round(t * 100))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--captions", default="captions.json")
    ap.add_argument("--out", default="captions.ass")
    ap.add_argument("--font", default="Source Han Sans SC")
    ap.add_argument("--size", type=int, default=47)
    ap.add_argument("--top", type=int, default=1508)
    ap.add_argument("--fade", type=int, default=50, help="淡入淡出 ms")
    a = ap.parse_args()
    caps = json.load(open(a.captions, encoding="utf-8"))
    lines = [
        "[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 2",
        "ScaledBorderAndShadow: yes", "YCbCr Matrix: TV.709", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{a.font},{a.size},&H00EFF7FB,&H5CEFF7FB,&H0008121C,&H7A000000,-1,0,0,0,100,100,0.4,0,1,3.2,2.4,8,62,62,{a.top},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    nbad = 0
    for c in caps:
        chars = parse(c["html"])
        ct = c.get("ct") or []
        if len(ct) != len(chars):
            # ct 不匹配 → 线性兜底
            n = len(chars); span = max(0.2, c["b"] - c["a"] - 0.15)
            ct = [c["a"] + span * (i + 0.5) / max(1, n) for i in range(n)]
            nbad += 1
        parts, prev_cs = [], None
        for i, (ch, cls) in enumerate(chars):
            c0 = cs(ct[i])
            c1 = cs(ct[i + 1]) if i + 1 < len(chars) else cs(c["b"])
            if prev_cs is None:
                d0 = max(0, c0 - cs(c["a"]))
                if d0 > 0:
                    parts.append("{\\kf%d}" % d0)
            if c1 <= c0:
                c1 = c0 + 1
            col1, col2 = COLORS.get(cls, COLORS[""])
            parts.append("{\\kf%d\\1c%s\\2c%s}%s" % (c1 - c0, col1, col2, ch))
            prev_cs = c1
        txt = "".join(parts)
        lines.append(f"Dialogue: 0,{ts(c['a'])},{ts(c['b'])},Default,,0,0,0,,{{\\fad({a.fade},{a.fade})}}{txt}")
    open(a.out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"OK {a.out} events={len(caps)} ct_fallback={nbad}")


if __name__ == "__main__":
    main()
