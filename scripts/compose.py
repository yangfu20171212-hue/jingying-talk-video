#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""经营口播合成器：base_cut（真人调色底片）＋ 纸感卡片层（透明 PNG，定时+淡入出）
＋ 逐字字幕轨（qtrle mov 带 alpha，叠在 y=1420）＋ 结尾纸感整幅 endcard（淡入）。

按卡片时间边界把整条时间轴切成若干段，每段独立编码（多进程并行），最后无损 concat。
好处：不一条命令挂 30+ 输入；任一段重做只重跑该段；字幕/卡片的 alpha 淡入淡出都在段内完成。

用法（在工程目录运行）:
  python3 compose.py --base base_cut.mp4 --base-end 314.6 --total 317.8 \
      --cards cards.json --card-dir cards --cap cap_track.mov \
      --out cardcap.mp4 [--crf 17] [--workers 3] [--seg seg]

约定:
  - cards.json: [{"id","type","t_in","t_out","fade"}]，t_in/t_out 为成片时间（秒）。
    alpha: t_in 起 fade 秒淡入；t_out 前 fade 秒淡出（fade=0 表示硬切）。
  - type=="endcard" 的卡片：整幅不透明，从 t_in 起到 total 结束，在暖黑底上淡入（0.45s）。
  - --base-end 之前的区间用 base_cut；之后只用 endcard。
  - cap_track.mov 需覆盖 0..total，本脚本按帧精确 -ss 取段（(fa-0.25)/30 保证不串帧）。
"""
import argparse, json, os, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FPS = 30
ENC = ['-c:v', 'libx264', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-r', '30',
       '-g', '60', '-keyint_min', '60', '-sc_threshold', '0', '-profile:v', 'high', '-level', '4.2',
       '-x264-params', 'keyint=60:min-keyint=60:scenecut=0:bframes=2',
       '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709']
ENDCARD_BG = '0x17110E'
ENDCARD_FADE = 0.45


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        print("FAIL:", " ".join(map(str, cmd[:14])), "\n", r.stderr[-1500:], flush=True)
        raise SystemExit(1)


def build_seg(seg, args, cards_by_id):
    sid, fa, fb = seg
    n = fb - fa
    t0, t1 = fa / FPS, fb / FPS
    out = str(Path(args.seg) / f"{sid:04d}.mp4")
    if args.resume and Path(out).exists() and Path(out).stat().st_size > 1024:
        r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets',
                            '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', out],
                           capture_output=True, text=True)
        try:
            pk = int(r.stdout.strip().split(',')[0])
        except Exception:
            pk = -1
        if pk == n:
            print(f"seg {sid:04d} skip (exists, {pk}f)", flush=True)
            return
        print(f"seg {sid:04d} incomplete ({pk}/{n}f) -> rebuild", flush=True)
    inputs, fc = [], []
    base_n = int(round(args.base_end * FPS))
    if fa < base_n:
        ss = max(0.0, fa / FPS - 0.2)
        bf = round(ss * FPS)
        off = fa - bf
        inputs += ['-ss', f'{ss:.4f}', '-i', args.base]
        fc.append(f"[0:v]trim=start_frame={off}:end_frame={off + n},setpts=PTS-STARTPTS[b]")
        idx = 1
    else:
        dur = n / FPS + 0.3
        inputs += ['-f', 'lavfi', '-i', f'color=c={ENDCARD_BG}:s=1080x1920:r={FPS}:d={dur:.3f}']
        fc.append("[0:v]format=yuv420p[b]")
        idx = 1
    cur = 'b'
    active = [c for c in args._cards if c['t_in'] < t1 - 1e-4 and c['t_out'] > t0 + 1e-4]
    card_layers = 0
    for c in active:
        if c['type'] == 'endcard' and fa < base_n:
            continue
        p = Path(args.card_dir) / f"{c['id']}.png"
        if not p.exists():
            sys.exit(f"缺少卡片 PNG: {p}")
        inputs += ['-loop', '1', '-framerate', str(FPS), '-i', str(p)]
        f = f"[{idx}:v]format=rgba"
        if c['type'] == 'endcard':
            st = max(0.0, c['t_in'] - t0)
            f += f",fade=t=in:st={st:.3f}:d={ENDCARD_FADE}:alpha=1"
        elif c.get('fade', 0) > 0:
            fd = float(c['fade'])
            # 跨段卡片：只有真正在本段内开始/结束的那一侧才加 fade（避免负 st 被 ffmpeg 拒绝）
            if c['t_in'] - t0 > 0.001:
                st_in = max(0.0, c['t_in'] - t0)
                f += f",fade=t=in:st={st_in:.3f}:d={fd:.3f}:alpha=1"
            if c['t_out'] < t1 - 0.001:
                st_out = max(0.0, c['t_out'] - fd - t0)
                f += f",fade=t=out:st={st_out:.3f}:d={fd:.3f}:alpha=1"
        f += f"[k{idx}]"
        fc.append(f)
        fc.append(f"[{cur}][k{idx}]overlay=0:0:format=auto:shortest=0[t{idx}]")
        cur = f"t{idx}"
        idx += 1
        card_layers += 1
    has_cap = False
    if args.cap and fa < base_n:
        ss = max(0.0, (fa - 0.25) / FPS)
        inputs += ['-ss', f'{ss:.6f}', '-i', args.cap]
        fc.append(f"[{idx}:v]format=rgba[cap]")
        fc.append(f"[{cur}][cap]overlay=0:1420:format=auto:shortest=0[tc]")
        cur = 'tc'
        has_cap = True
    # 关键：快进 seek 会让段首帧时间戳带亚帧偏移，统一用 setpts=N/30/TB 归零为严格 CFR 30fps
    fc.append(f"[{cur}]format=yuv420p,setpts=N/{FPS}/TB[vout]")
    cmd = ['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex', ';'.join(fc),
           '-map', '[vout]', '-frames:v', str(n)] + ENC + ['-crf', str(args.crf), out]
    ts = time.time()
    run(cmd)
    print(f"seg {sid:04d} [{t0:7.2f},{t1:7.2f}] n={n:4d} cards={card_layers} cap={int(has_cap)} "
          f"{time.time() - ts:5.1f}s", flush=True)


def boundaries(cards, base_end, total):
    B = {0, int(round(base_end * FPS)), int(round(total * FPS))}
    for c in cards:
        if c['type'] == 'endcard':
            continue
        a = max(0.0, c['t_in'] - 0.05)
        b = min(base_end, c['t_out'] + 0.05)
        B.add(int(round(a * FPS)))
        B.add(int(round(b * FPS)))
    bs = sorted(B)
    # 合并过近的边界（<0.3s），避免产生碎段；不会把边界合进卡片 fade 区间
    out = [bs[0]]
    protect = {int(round(base_end * FPS)), int(round(total * FPS))}
    for x in bs[1:]:
        if x - out[-1] < 9 and x != bs[-1] and x not in protect and out[-1] not in protect:
            continue
        if x - out[-1] < 1:
            continue
        out.append(x)
    if out[-1] != bs[-1]:
        out.append(bs[-1])
    return [(out[i], out[i + 1]) for i in range(len(out) - 1) if out[i + 1] > out[i]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='base_cut.mp4')
    ap.add_argument('--base-end', type=float, default=314.6)
    ap.add_argument('--total', type=float, default=317.8)
    ap.add_argument('--cards', default='cards.json')
    ap.add_argument('--card-dir', default='cards')
    ap.add_argument('--cap', default='cap_track.mov')
    ap.add_argument('--out', default='cardcap.mp4')
    ap.add_argument('--crf', type=int, default=17)
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--seg', default='seg')
    ap.add_argument('--only', default='', help='只重做这些段号（逗号分隔），如 3,7')
    ap.add_argument('--keep-seg', action='store_true', help='保留段文件不删')
    ap.add_argument('--no-concat', action='store_true', help='只生成段文件，不 concat / 不清理')
    ap.add_argument('--resume', action='store_true', help='已有段文件（>1KB）跳过，断点续跑')
    a = ap.parse_args()
    a._cards = json.loads(Path(a.cards).read_text(encoding='utf-8'))
    os.makedirs(a.seg, exist_ok=True)
    segs = boundaries(a._cards, a.base_end, a.total)
    print(f"segments={len(segs)} total_frames={segs[-1][1]}", flush=True)
    only = {int(x) for x in a.only.split(',') if x.strip()} if a.only else None
    todo = [(i, s) for i, s in enumerate(segs) if not only or i in only]
    # 长段优先调度
    todo.sort(key=lambda x: -(x[1][1] - x[1][0]))
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        list(ex.map(lambda x: build_seg((x[0], x[1][0], x[1][1]), a, None), [(i, s) for i, s in todo]))
    if a.no_concat:
        print('no-concat: 段文件已生成，未合并')
        return
    lst = Path(a.seg) / 'list.txt'
    lst.write_text(''.join(f"file '{Path(a.seg).resolve() / f'{i:04d}.mp4'}'\n" for i, s in enumerate(segs)), encoding='utf-8')
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst),
         '-c', 'copy', '-movflags', '+faststart', a.out])
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                        'stream=nb_frames,duration', '-of', 'json', a.out], capture_output=True, text=True)
    st = json.loads(r.stdout)['streams'][0]
    print(f"OK {a.out} frames={st.get('nb_frames')} dur={st.get('duration')} size={os.path.getsize(a.out) / 1e6:.1f}MB")
    if not a.keep_seg:
        for i, _ in enumerate(segs):
            p = Path(a.seg) / f'{i:04d}.mp4'
            if p.exists():
                p.unlink()


if __name__ == '__main__':
    main()
