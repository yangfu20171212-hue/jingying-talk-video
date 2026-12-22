#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""captions.json → SRT 字幕文件（去 {y:}/{a:} 标记，保留纯文本）。

用法:
  python3 make_srt.py --captions captions.json --out 03_字幕.srt
"""
import argparse, json, re
from pathlib import Path


def plain(html):
    html = re.sub(r"\{\s*\w?\s*:", "", html).replace("}", "")
    html = re.sub(r"<br\s*/?>", "\n", html)
    return re.sub(r"<[^>]+>", "", html).strip()


def ts(t):
    t = max(0.0, t)
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--captions", default="captions.json")
    ap.add_argument("--out", default="03_字幕.srt")
    a = ap.parse_args()
    caps = json.loads(Path(a.captions).read_text(encoding="utf-8"))
    lines = []
    for i, c in enumerate(caps, 1):
        lines.append(f"{i}\n{ts(c['a'])} --> {ts(c['b'])}\n{plain(c['html'])}\n")
    Path(a.out).write_text("\n".join(lines), encoding="utf-8")
    print(f"OK {a.out}  {len(caps)} captions")


if __name__ == "__main__":
    main()
