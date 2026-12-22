#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""经营口播图层卡渲染器：cards.json → 透明 PNG（1080×1920）+ 版面自检 qa.json。

用法:
  python3 render_cards.py --cards cards.json --out cards [--only hook_a,ch01] [--preview]

cards.json 结构（时间均为成片时间秒）:
[
  {"id":"corner","type":"corner","t_in":0.55,"t_out":314.6,"fade":0.4, "ep":"001","total":"100"},
  {"id":"hook_a","type":"hook","t_in":0.12,"t_out":6.45,"fade":0.30,
   "kicker":"先问你一句","l1":"你以为机构管理得很好？","l2":"只是因为你有一批{mark}特别能干的老员工{/mark}"},
  {"id":"ch01","type":"chapter","t_in":20.5,"t_out":23.3,"num":"01","kicker":"现象","title":"...","sub":"..."},
  {"id":"q1","type":"quote","t_in":..,"t_out":..,"text":"...<br>...","foot":"..."},
  {"id":"s1","type":"steps","title":"...","steps":["...","..."],"foot":"..."},
  {"id":"c1","type":"compare","title":"...","left":{"head":"..","items":[..]},"right":{...},"foot":"..."},
  {"id":"l1","type":"list","title":"...","items":[..],"foot":"..."},
  {"id":"end","type":"endcard","t_in":314.6,"t_out":317.8,"fade":0.0}
]
文字标记：{mark}...{/mark} = 琥珀荧光笔底纹；*...* 不处理（用 <b class="red"> 直接写 HTML）。
图片输出到 <out>/<id>.png；版面指标写 <out>/qa.json。
"""
import argparse, html, json, os, re, sys
from pathlib import Path

CANVAS_W, CANVAS_H = 1080, 1920
ZONE = {"top": 156, "mid": 1130}
TOP_LIMIT, MID_LIMIT = 432, 1438

CSS = r"""
@font-face{font-family:'SHS';src:url('file:///Users/apple/Library/Fonts/SourceHanSansSC-Regular.otf');font-weight:400;}
@font-face{font-family:'SHS';src:url('file:///Users/apple/Library/Fonts/SourceHanSansSC-Medium.otf');font-weight:500;}
@font-face{font-family:'SHS';src:url('file:///Users/apple/Library/Fonts/SourceHanSansSC-Bold.otf');font-weight:700;}
@font-face{font-family:'SHS';src:url('file:///Users/apple/Library/Fonts/SourceHanSansSC-Heavy.otf');font-weight:900;}
@font-face{font-family:'DIN';src:url('file:///System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf');font-weight:700;}
*{margin:0;padding:0;box-sizing:border-box;} em{font-style:normal;}
html,body{width:1080px;height:1920px;background:transparent;overflow:hidden;}
body{font-family:'SHS','Source Han Sans SC',sans-serif;color:#1C1613;-webkit-font-smoothing:antialiased;}
.serif{font-family:'Songti SC','STSong',serif;font-weight:900;}
.din{font-family:'DIN','SHS',sans-serif;letter-spacing:1px;}

/* ---------- 常驻顶栏（与 AI 系列同坐标：left 56 top 62 w 968） ---------- */
.header{position:absolute;left:56px;top:62px;width:968px;display:flex;justify-content:space-between;align-items:flex-start;}
.brand{display:flex;gap:18px;align-items:center;}
.seal{width:54px;height:54px;border-radius:13px;background:linear-gradient(150deg,#BC4E33 0%,#A8432B 55%,#8B3220 100%);
  display:flex;align-items:center;justify-content:center;color:#FFF4E4;font-family:'Songti SC',serif;font-weight:900;font-size:31px;
  box-shadow:0 6px 16px rgba(120,40,20,.35), inset 0 1px 0 rgba(255,255,255,.35), inset 0 0 0 2px rgba(255,244,228,.28);}
.brand-name{font-size:36px;font-weight:900;letter-spacing:2px;line-height:1.05;color:#1C1613;}
.brand-sub{font-size:19px;color:#6E5B4A;letter-spacing:1.5px;margin-top:6px;font-weight:500;}
.hdr-right{text-align:right;}
.ep{font-size:44px;color:#A8432B;line-height:1;letter-spacing:1px;}
.ep small{font-size:27px;color:#8A7561;letter-spacing:1px;}
.hdr-note{font-size:19px;color:#6E5B4A;letter-spacing:2px;margin-top:9px;font-weight:500;}
.hdr-line{position:absolute;left:56px;top:166px;width:968px;height:2px;
  background:linear-gradient(90deg,rgba(28,22,19,.34),rgba(28,22,19,.12) 62%,rgba(168,67,43,.42));}

/* ---------- 纸感批注卡 ---------- */
.card{position:absolute;left:56px;width:968px;background:rgba(249,243,233,.965);border-radius:22px;
  border:1px solid rgba(80,54,32,.16);box-shadow:0 18px 46px rgba(0,0,0,.36), inset 0 2px 0 rgba(255,255,255,.6);
  padding:22px 34px 24px;overflow:hidden;}
.card.top{top:156px;}
.card.mid{top:1130px;}
.kicker{font-size:24px;font-weight:700;letter-spacing:5px;color:#A8432B;line-height:1.1;}
.hook-l1{font-size:48px;font-weight:800;line-height:1.3;margin-top:10px;color:#1C1613;letter-spacing:1px;}
.hook-l2{font-size:52px;font-weight:900;line-height:1.3;margin-top:2px;color:#1C1613;letter-spacing:1px;}
.hook-l1.small{font-size:40px;}
.hook-l2.big{font-size:62px;line-height:1.24;}
.mark{background:linear-gradient(transparent 58%,rgba(236,178,78,.62) 58%,rgba(236,178,78,.62) 94%,transparent 94%);padding:0 2px;}
.red{color:#A8432B;}

.chapter{display:flex;align-items:center;gap:26px;padding:22px 34px 22px 30px;}
.chapter .num{font-size:76px;color:#A8432B;line-height:1;}
.chapter .vr{width:2px;height:92px;background:linear-gradient(180deg,rgba(168,67,43,0),rgba(168,67,43,.55),rgba(168,67,43,0));}
.chapter .kicker{font-size:23px;letter-spacing:5px;}
.chapter .ctitle{font-size:40px;font-weight:900;line-height:1.25;margin-top:4px;letter-spacing:.5px;}
.chapter .csub{font-size:25px;color:#6B5A49;margin-top:5px;font-weight:500;letter-spacing:.5px;}

.quote{padding-left:40px;}
.quote:before{content:'';position:absolute;left:0;top:26px;bottom:26px;width:7px;border-radius:0 6px 6px 0;
  background:linear-gradient(180deg,#C25A3C,#A8432B);}
.qtext{font-size:46px;font-weight:800;line-height:1.36;letter-spacing:.8px;color:#1C1613;}
.qtext .big{font-size:54px;font-weight:900;}
.qfoot{font-size:26px;color:#6B5A49;margin-top:12px;font-weight:500;letter-spacing:.5px;}

.stitle{font-size:31px;font-weight:900;letter-spacing:.5px;line-height:1.25;}
.steps{display:flex;gap:14px;margin-top:14px;}
.step{flex:1;background:#EFE4D1;border:1px solid rgba(120,84,48,.18);border-radius:15px;padding:13px 10px 14px;text-align:center;}
.step .sn{font-family:'DIN',sans-serif;font-size:22px;color:#A8432B;letter-spacing:2px;line-height:1;margin-bottom:6px;}
.step .st{font-size:29px;font-weight:800;line-height:1.2;color:#1C1613;letter-spacing:.5px;}
.sfoot{font-size:26px;color:#6B5A49;margin-top:14px;font-weight:500;line-height:1.35;}

.cmp{display:flex;gap:16px;margin-top:10px;}
.col{flex:1;border-radius:15px;padding:11px 18px 12px;background:#F1E7D5;border:1px solid rgba(120,84,48,.16);}
.col.r{background:#F7E5DA;border-color:rgba(168,67,43,.24);}
.col .ch{display:inline-block;font-size:24px;font-weight:900;letter-spacing:2px;padding:5px 14px 6px;border-radius:999px;margin-bottom:6px;}
.col.l .ch{background:#1C1613;color:#F8F1E3;}
.col.r .ch{background:#A8432B;color:#FFF4E4;}
.col .it{font-size:29px;font-weight:700;line-height:1.42;color:#1C1613;letter-spacing:.3px;display:flex;gap:9px;align-items:baseline;}
.col .it:before{content:'';flex:0 0 7px;height:7px;border-radius:50%;background:#A8432B;opacity:.75;transform:translateY(-5px);}

.ltitle{font-size:32px;font-weight:900;letter-spacing:.5px;line-height:1.25;}
.litems{margin-top:12px;display:flex;flex-direction:column;gap:8px;}
.litem{display:flex;align-items:baseline;gap:12px;font-size:29px;font-weight:700;line-height:1.42;color:#1C1613;}
.litem .ld{flex:0 0 9px;height:9px;border-radius:50%;background:#A8432B;opacity:.8;transform:translateY(-4px);}
.lfoot{font-size:28px;font-weight:900;color:#A8432B;margin-top:12px;letter-spacing:.5px;line-height:1.35;}

/* ---------- 片尾卡（整幅纸感） ---------- */
.endcard{position:absolute;inset:0;background:
  radial-gradient(900px 620px at 50% 9%, rgba(255,252,244,.9), rgba(255,252,244,0) 70%),
  radial-gradient(700px 520px at 8% 96%, rgba(214,183,138,.28), rgba(214,183,138,0) 70%),
  linear-gradient(180deg,#F5EEE0 0%,#EFE5D3 58%,#E9DDC7 100%);overflow:hidden;}
.endcard .inner{position:absolute;left:0;top:0;width:1080px;height:1920px;padding:74px 70px 64px;display:flex;flex-direction:column;}
.endcard .ebrand{display:flex;align-items:center;gap:16px;}
.endcard .eseal{width:58px;height:58px;border-radius:14px;background:linear-gradient(150deg,#BC4E33,#8B3220);display:flex;align-items:center;
  justify-content:center;color:#FFF4E4;font-family:'Songti SC',serif;font-weight:900;font-size:33px;box-shadow:0 8px 18px rgba(120,40,20,.28);}
.endcard .ebn{font-size:36px;font-weight:900;letter-spacing:3px;}
.endcard .ebs{font-size:21px;color:#6E5B4A;letter-spacing:2px;margin-top:4px;font-weight:500;}
.endcard .erule{height:2px;background:linear-gradient(90deg,rgba(28,22,19,.35),rgba(28,22,19,.08));margin-top:34px;}
.endcard .ekick{font-size:27px;letter-spacing:8px;color:#A8432B;font-weight:700;margin-top:120px;}
.endcard .etitle{font-family:'Songti SC',serif;font-weight:900;font-size:102px;line-height:1.26;letter-spacing:2px;color:#1C1613;margin-top:22px;}
.endcard .etitle .red{color:#A8432B;}
.endcard .esub{font-size:33px;line-height:1.6;color:#584838;margin-top:30px;font-weight:500;letter-spacing:1px;}
.endcard .ecta{display:inline-flex;align-items:center;gap:16px;margin-top:64px;background:#1C1613;color:#F9F2E4;border-radius:999px;
  padding:24px 42px 25px;font-size:38px;font-weight:900;letter-spacing:2px;box-shadow:0 16px 36px rgba(28,22,19,.25);align-self:flex-start;}
.endcard .ecta .dot{width:12px;height:12px;border-radius:50%;background:#EBA94E;display:inline-block;}
.endcard .efollow{font-size:29px;color:#6B5A49;margin-top:28px;font-weight:500;letter-spacing:1px;}
.endcard .efollow b{color:#A8432B;font-weight:900;}
.endcard .efoot{margin-top:auto;padding-top:30px;border-top:1px solid rgba(28,22,19,.16);display:flex;justify-content:space-between;align-items:flex-end;}
.endcard .eauthor{font-size:27px;color:#4A3C2F;font-weight:700;letter-spacing:1px;}
.endcard .eauthor small{display:block;font-size:21px;color:#7B6A58;font-weight:500;margin-top:6px;letter-spacing:2px;}
.endcard .emark{font-family:'Songti SC',serif;font-size:120px;font-weight:900;color:rgba(168,67,43,.13);line-height:.8;letter-spacing:8px;}
"""

TITLE = "李刚只讲真话 · 经营笔记"


def esc(s):
    return s


def md(s):
    """{mark}..{/mark} → <span class=mark>"""
    s = re.sub(r"\{mark\}(.*?)\{/mark\}", r'<span class="mark">\1</span>', s)
    return s


def build_html(c, idx=0):
    t = c["type"]
    if t == "corner":
        ep = c.get("ep", "001"); total = c.get("total", "100"); note = c.get("note", "经营手记")
        inner = f'''<div class="header">
  <div class="brand"><div class="seal">真</div>
    <div><div class="brand-name">李刚只讲真话</div><div class="brand-sub">医美经营笔记 · 14 年一线</div></div>
  </div>
  <div class="hdr-right"><div class="ep din">{ep}<small> / {total}</small></div><div class="hdr-note">{note}</div></div>
</div><div class="hdr-line"></div>'''
    elif t == "hook":
        k = f'<div class="kicker">{c["kicker"]}</div>' if c.get("kicker") else ""
        l1 = f'<div class="hook-l1{" small" if c.get("l1small") else ""}">{md(c["l1"])}</div>' if c.get("l1") else ""
        l2 = f'<div class="hook-l2{" big" if c.get("l2big") else ""}">{md(c["l2"])}</div>' if c.get("l2") else ""
        inner = f'<div class="card top hook">{k}{l1}{l2}</div>'
    elif t == "chapter":
        inner = f'''<div class="card top chapter"><div class="num din">{c["num"]}</div><div class="vr"></div>
  <div><div class="kicker">{c["kicker"]}</div><div class="ctitle">{md(c["title"])}</div><div class="csub">{c.get("sub","")}</div></div></div>'''
    elif t == "quote":
        cls = "mid" if c.get("zone", "mid") == "mid" else "top"
        foot = f'<div class="qfoot">{md(c["foot"])}</div>' if c.get("foot") else ""
        inner = f'<div class="card {cls} quote"><div class="qtext">{md(c["text"])}</div>{foot}</div>'
    elif t == "steps":
        cls = "mid" if c.get("zone", "mid") == "mid" else "top"
        st = "".join(f'<div class="step"><div class="sn">{i+1:02d}</div><div class="st">{s}</div></div>' for i, s in enumerate(c["steps"]))
        foot = f'<div class="sfoot">{md(c["foot"])}</div>' if c.get("foot") else ""
        inner = f'<div class="card {cls}"><div class="stitle">{md(c["title"])}</div><div class="steps" style="--n:{len(c["steps"])}">{st}</div>{foot}</div>'
    elif t == "compare":
        cls = "mid" if c.get("zone", "mid") == "mid" else "top"
        def col(o, side):
            its = "".join(f'<div class="it">{md(x)}</div>' for x in o["items"])
            return f'<div class="col {side}"><div class="ch">{o["head"]}</div>{its}</div>'
        foot = f'<div class="lfoot" style="font-size:28px">{md(c["foot"])}</div>' if c.get("foot") else ""
        inner = f'<div class="card {cls}"><div class="stitle">{md(c["title"])}</div><div class="cmp">{col(c["left"],"l")}{col(c["right"],"r")}</div>{foot}</div>'
    elif t == "list":
        cls = "mid" if c.get("zone", "mid") == "mid" else "top"
        its = "".join(f'<div class="litem"><span class="ld"></span><span>{md(x)}</span></div>' for x in c["items"])
        foot = f'<div class="lfoot">{md(c["foot"])}</div>' if c.get("foot") else ""
        inner = f'<div class="card {cls}"><div class="ltitle">{md(c["title"])}</div><div class="litems">{its}</div>{foot}</div>'
    elif t == "endcard":
        e = c
        inner = f'''<div class="endcard"><div class="inner">
  <div class="ebrand"><div class="eseal">真</div><div><div class="ebn">李刚只讲真话</div><div class="ebs">医美经营笔记 · 14 年一线</div></div></div>
  <div class="erule"></div>
  <div class="ekick">{e.get("kicker","本期留一个问题")}</div>
  <div class="etitle">{e.get("t1","工资一样")}<br>{md(e.get("t2","你留<em class='red'>哪一个</em>店长？"))}</div>
  <div class="esub">{e.get("sub","一个在，业绩好；一个不在，店照转。")}</div>
  <div class="ecta"><span class="dot"></span>{e.get("cta","评论区，说说你的答案")}</div>
  <div class="efollow">关注 <b>「李刚只讲真话」</b> · 下期接着聊经营</div>
  <div class="efoot"><div class="eauthor">李刚<small>漾肤轻医美 创始人 / 14 年医美行业</small></div><div class="emark">经营</div></div>
</div></div>'''
    else:
        raise SystemExit("未知卡片类型: " + t)

    if t == "corner":
        body = inner
    else:
        body = inner
    return f'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head>
<body data-card="{c.get("id", "")}" data-type="{t}">{body}</body></html>'''


def fix_css_paths(css):
    """字体路径在其他机器不存在时，回退到可用字体目录。"""
    dirs = [Path.home() / "Library/Fonts", Path("/Library/Fonts"), Path("/System/Library/Fonts"),
            Path("/System/Library/Fonts/Supplemental")]
    def rep(m):
        name = m.group(1)
        for d in dirs:
            if (d / name).exists():
                return f"file://{d}/{name}"
        return m.group(0)
    return re.sub(r"file:///Users/[^/]+/Library/Fonts/([^')]+)", rep, css)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cards", required=True)
    ap.add_argument("--out", default="cards")
    ap.add_argument("--only", default="")
    ap.add_argument("--preview", action="store_true")
    a = ap.parse_args()
    cards = json.load(open(a.cards, encoding="utf-8"))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright
    only = set(x.strip() for x in a.only.split(",") if x.strip())
    qa, errs = [], []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--force-color-profile=srgb", "--disable-lcd-text"])
        pg = b.new_page(viewport={"width": CANVAS_W, "height": CANVAS_H}, device_scale_factor=1)
        for i, c in enumerate(cards):
            if only and c["id"] not in only:
                continue
            html_s = build_html(c, i).replace("</style>", fix_css_paths(CSS) + "</style>", 1) if False else build_html(c, i)
            if "file:///Users/apple/" in html_s:
                html_s = html_s.replace(CSS, fix_css_paths(CSS))
            # 用固定文件避免 data: URL 尺寸限制
            hp = out / f"_{c['id']}.html"
            hp.write_text(html_s, encoding="utf-8")
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(hp.resolve().as_uri())
            pg.evaluate("document.fonts.ready.then(()=>true)")
            pg.wait_for_timeout(120)
            info = pg.evaluate("""() => {
                const canvas={w:1080,h:1920};
                const root=document.querySelector('.card, .endcard, .header');
                const rr=root?root.getBoundingClientRect():null;
                const issues=[]; let minfs=999;
                if(!rr) issues.push('no root');
                const walk=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
                let n;
                while(n=walk.nextNode()){
                    const t=n.textContent.trim(); if(!t) continue;
                    const el=n.parentElement; const cs=getComputedStyle(el);
                    const r=document.createRange(); r.selectNodeContents(n);
                    const rects=Array.from(r.getClientRects());
                    if(!rects.length) continue;
                    const fs=parseFloat(cs.fontSize); minfs=Math.min(minfs,fs);
                    for(const rc of rects){
                        if(rc.left< -1 || rc.right>canvas.w+1 || rc.top< -1 || rc.bottom>canvas.h+1)
                            issues.push('越界: '+t.slice(0,12)+' '+JSON.stringify([Math.round(rc.left),Math.round(rc.top),Math.round(rc.right),Math.round(rc.bottom)]));
                        if(rr && (rc.left < rr.left-2 || rc.right > rr.right+2 || rc.top < rr.top-2 || rc.bottom > rr.bottom+2))
                            issues.push('溢出容器: '+t.slice(0,12)+' '+JSON.stringify([Math.round(rc.left),Math.round(rc.top),Math.round(rc.right),Math.round(rc.bottom)]));
                    }
                }
                return {x:rr?Math.round(rr.left):0,y:rr?Math.round(rr.top):0,w:rr?Math.round(rr.width):0,h:rr?Math.round(rr.height):0,
                        bottom:rr?Math.round(rr.bottom):0,minfs};
            }""")
            png = out / f"{c['id']}.png"
            pg.screenshot(path=str(png), omit_background=(c["type"] != "endcard"))
            # 版面规则
            t = c["type"]
            if t in ("hook", "chapter") or (t in ("quote", "steps", "compare", "list") and c.get("zone", "mid") == "top"):
                if info["bottom"] > TOP_LIMIT:
                    errs.append(f"{c['id']} 底部 {info['bottom']} 超过上区安全线 {TOP_LIMIT}")
            if t in ("quote", "steps", "compare", "list") and c.get("zone", "mid") == "mid":
                if info["bottom"] > MID_LIMIT:
                    errs.append(f"{c['id']} 底部 {info['bottom']} 超过中区安全线 {MID_LIMIT}")
            if t != "endcard" and t != "corner" and info["minfs"] < 22:
                errs.append(f"{c['id']} 最小字号 {info['minfs']} < 22")
            row = {"id": c["id"], "type": t, "t_in": c.get("t_in"), "t_out": c.get("t_out"), **info}
            qa.append(row)
            print(f"{c['id']:9s} {t:8s} y={info['y']:4d} h={info['h']:3d} bottom={info['bottom']:4d} minfs={info['minfs']:.0f} -> {png.name}")
        b.close()
    (out / "qa.json").write_text(json.dumps({"cards": qa, "errors": errs}, ensure_ascii=False, indent=1), encoding="utf-8")
    if errs:
        print("\n".join("[FAIL] " + e for e in errs)); sys.exit(1)
    print(f"OK {len(qa)} cards, no layout issues")


if __name__ == "__main__":
    main()
