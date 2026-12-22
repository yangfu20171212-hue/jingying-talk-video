#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""由词级时间戳 + EDL 生成字幕（成片时间），并自动加关键词花字标记。

用法:
  python3 make_captions.py --edl edl.json --words audio_words.json --out captions.json \
      [--fixes fixes.json] [--max-chars 14] [--preview]

fixes.json: [{"idx": 628, "text": "客户"}, {"idx": 1042, "text": "带教"}, {"idx": 1043, "text": ""}]
  idx 为 EDL 顺序词表下标（先跑一次 --dump-tokens tokens.txt 查看）。
字幕 html 语法与 ai-restructure-video 一致：{y:高亮词}（暖金） / {a:强调词}（赭橙），
之后可用 cap_timing.py 补 ct[] 逐字时间。
"""
import argparse, json, re

KEYWORDS = [
    # (词, 样式 y=暖金 / a=赭橙)
    ("高估", "y"), ("老员工", "y"), ("特别能干", "y"), ("暴露", "a"), ("第一家", "y"), ("第二家", "y"),
    ("复制", "y"), ("搬运", "a"), ("管理成本", "y"), ("默默消化", "y"), ("最危险", "a"), ("很顺", "y"),
    ("流程", "y"), ("标准化", "y"), ("体系", "y"), ("带教", "y"), ("考核", "y"), ("分配机制", "y"),
    ("企业文化", "y"), ("客户至上", "a"), ("优秀的人", "y"), ("培养", "y"), ("沉淀", "y"),
    ("客户凭什么", "a"), ("打回原形", "a"), ("老板都不知道", "a"), ("老板不知道", "a"),
    ("只有一套", "a"), ("饿死", "a"), ("习以为常", "y"), ("经验", "y"), ("一把手", "y"),
]
END_WORDS = set("的了吗呢吧啊过地得么着")
START_WORDS = ("所以", "但是", "因为", "而且", "然后", "可是", "当然", "如果", "其实", "因为", "那", "而", "但", "可", "当", "你", "我", "他", "我们", "但")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--edl", default="edl.json")
    ap.add_argument("--words", required=True)
    ap.add_argument("--out", default="captions.json")
    ap.add_argument("--fixes", default="")
    ap.add_argument("--max-chars", type=int, default=14)
    ap.add_argument("--dump-tokens", default="")
    ap.add_argument("--lines", default="", help="人工分行字幕源文件（每行一条，可用 {y:..}/{a:..} 标注）")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--dump-text", default="", help="把校正后的口播全文写出来（便于人工分行）")
    a = ap.parse_args()
    edl = json.load(open(a.edl, encoding="utf-8"))
    W = json.load(open(a.words, encoding="utf-8"))
    if isinstance(W, dict):
        W = [{"w": x["word"].strip(), "s": x["start"], "e": x["end"]} for s in W["segments"] for x in s.get("words", [])]

    toks = []
    for s in edl["segs"]:
        for w in W:
            mid = (w["s"] + w["e"]) / 2
            if s["src_in"] - 0.02 <= mid < s["src_out"] - 0.01 and w["e"] > w["s"] + 0.02:
                x = max(0.0, s["start"] + w["s"] - s["src_in"])
                y = min(s["end"], s["start"] + w["e"] - s["src_in"])
                if x >= s["end"] - 0.02:
                    continue
                toks.append({"a": round(x, 3), "b": round(y, 3), "w": w["w"].strip(), "src": round(w["s"], 2)})
    # 去掉片尾异常噪声 token（最后一个孤立 0.0x 秒的“不”）
    if toks and toks[-1]["w"] in ("不", "买") and toks[-1]["b"] - toks[-1]["a"] < 0.06:
        toks.pop()
    if a.fixes:
        fx = json.load(open(a.fixes, encoding="utf-8"))
        for f in fx:
            i = f["idx"]
            if 0 <= i < len(toks):
                toks[i]["w"] = f["text"]
    if a.dump_tokens:
        with open(a.dump_tokens, "w", encoding="utf-8") as fh:
            for i, t in enumerate(toks):
                fh.write(f"{i}\t{t['a']:7.2f}\t{t['b']:7.2f}\t{t['w']}\n")
    # 合并空文本 token
    toks = [t for t in toks if t["w"]]
    if a.dump_text:
        open(a.dump_text, "w", encoding="utf-8").write("".join(t["w"] for t in toks))

    def kw_wrap(text):
        # 最长优先，最多 2 处
        hits = []
        for kw, cls in sorted(KEYWORDS, key=lambda x: -len(x[0])):
            p = text.find(kw)
            if p >= 0 and not any(not (p + len(kw) <= h0 or p >= h1) for h0, h1, _ in hits):
                hits.append((p, p + len(kw), cls))
        hits.sort()
        out, cur = [], 0
        for p, q, cls in hits[:2]:
            out.append(text[cur:p]); out.append("{%s:%s}" % (cls, text[p:q])); cur = q
        out.append(text[cur:])
        return "".join(out)

    if a.lines:
        # 人工分行模式：逐行按字对齐回 token，取首尾 token 时间
        import unicodedata
        raw_lines = [l.strip() for l in open(a.lines, encoding="utf-8") if l.strip() and not l.startswith("#")]
        stream = []
        for ti, t in enumerate(toks):
            for ch in t["w"]:
                stream.append((ch, ti))
        si, caps = 0, []
        def plain_line(l):
            l = re.sub(r"\{\s*\w?\s*:\s*([^}]*)\}", r"\1", l)
            l = re.sub(r"<[^>]+>", "", l)
            return l
        for ln in raw_lines:
            txt = plain_line(ln)
            chars = [c for c in txt if not unicodedata.category(c).startswith(("P", "Z")) and not c.isspace()]
            if si + len(chars) > len(stream):
                print("对齐超出：", ln); break
            got = "".join(stream[k][0] for k in range(si, si + len(chars)))
            if got != "".join(chars):
                raise SystemExit(f"分行文本与口播不一致：\n  行: {''.join(chars)}\n  稿: {got}\n  at token {stream[si][1]}")
            t0, t1 = stream[si][1], stream[si + len(chars) - 1][1]
            a0, b0 = toks[t0]["a"], toks[t1]["b"]
            if "{" not in ln:
                ln = kw_wrap("".join(chars))
            caps.append({"a": a0, "b": b0, "html": ln})
            si += len(chars)
        if si != len(stream):
            print(f"WARN 剩余未对齐字符 {len(stream)-si}: {''.join(c for c,_ in stream[si:])[:60]}")
        toks = []  # 跳过后面的贪心切分

    # 贪心切行：在 max_chars 窗口内挑得分最高的断点（停顿/句首词/句末语气词 + 长度奖励）
    caps, i, N = (caps if a.lines else []), 0, len(toks)
    while i < N:
        best, cur_len = None, 0
        j = i
        while j < N:
            w = toks[j]["w"]
            cur_len += len(w)
            if cur_len > a.max_chars and j > i:
                break
            if j == N - 1:
                cand = (j + 1, cur_len * 0.18 + 6)
                if best is None or cand[1] > best[1]:
                    best = cand
                break
            gap = toks[j + 1]["a"] - toks[j]["b"]
            nxt = toks[j + 1]["w"]
            if cur_len >= 6 or j == i:
                sc = cur_len * 0.18
                if gap > 0.30:
                    sc += 3.2
                elif gap > 0.16:
                    sc += 1.2
                if nxt.startswith(START_WORDS):
                    sc += 2.2
                if w in END_WORDS or w.endswith(("吗", "呢", "吧", "啊")):
                    sc += 1.0
                if best is None or sc > best[1]:
                    best = (j + 1, sc)
            j += 1
        if best is None:
            best = (min(N, i + 1), 0)
        end = max(best[0], i + 1)
        text = "".join(t["w"] for t in toks[i:end])
        caps.append({"a": toks[i]["a"], "b": toks[end - 1]["b"], "html": kw_wrap(text)})
        i = end
    # 相邻缝隙收紧：上一条 b 贴近下一条 a，且每条至少显示 0.55s
    for k in range(len(caps)):
        if k + 1 < len(caps):
            nxt = caps[k + 1]["a"]
            caps[k]["b"] = round(min(max(caps[k]["b"] + 0.06, caps[k]["a"] + 0.55), nxt), 3) if nxt - caps[k]["a"] > 0.5 else round(nxt, 3)
        else:
            caps[k]["b"] = round(min(edl["total"], max(caps[k]["b"] + 0.35, caps[k]["a"] + 0.8)), 3)
    caps[0]["a"] = 0.0

    json.dump(caps, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"captions {len(caps)}  chars {sum(len(re.sub(r'<[^>]+>', '', c['html'])) for c in caps)}")
    if a.preview:
        for k, c in enumerate(caps):
            print(f"{k:3d} {c['a']:7.2f}-{c['b']:7.2f} ({c['b']-c['a']:.2f})  {c['html']}")


if __name__ == "__main__":
    main()
