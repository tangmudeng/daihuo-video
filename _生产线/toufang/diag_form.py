#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P1 双版本**逐镜产品形态**诊断（火娃 2026-12-10 质疑的复核工具）。

为什么不用 240px 宫格：宫格每格太小，灰尾被重画成独立灰球／垂下长腿这类
缺陷会被漏判（上一轮就是这么漏的）。本工具按**单元号＋单元内相对秒**抽
368px 大图，每行 A1A2A3 | B1B2B3，左右必然同一分镜，可直接判形态。

用法:
  python diag_form.py                 # 六单元全出（缺的单元自动跳过）
  python diag_form.py 1 2 3 4         # 只出指定单元
产物:
  work/diag/P1{A,B}_Uxx_{1,2,3}.jpg 与 cmp_U0102.jpg / cmp_U0304.jpg / cmp_U0506.jpg
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
import paths as P  # noqa: E402
sys.path.insert(0, str(P.ENGINE))
import comfy_driver as D          # noqa: E402

WORK = P.FILM_DIR["P1"] / "形态诊断" / "diag_AB逐镜"
WORK.mkdir(parents=True, exist_ok=True)
TS = [0.86, 2.59, 4.32]          # 单元内三刀各取一帧（5.184s 单元）
W = 368


def sh(args):
    subprocess.run(args, check=True, capture_output=True)


def grab(src, t, dst):
    sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", "%.3f" % t,
        "-i", str(src), "-frames:v", "1", "-vf", "scale=%d:-1" % W, str(dst)])


def unit(v, i):
    p = P.project_dirs(v)["units"] / ("%s-U%02d.mp4" % (v, i))
    return p if p.exists() else None


def main():
    want = [int(x) for x in sys.argv[1:] if x.isdigit()] or list(range(1, 7))
    got = []
    for i in want:
        fa, fb = unit("P1A", i), unit("P1B", i)
        if not (fa and fb):
            print("[skip] U%02d 缺单元（A=%s B=%s）" % (i, bool(fa), bool(fb)))
            continue
        for v, src in (("P1A", fa), ("P1B", fb)):
            for j, t in enumerate(TS, 1):
                grab(src, t, WORK / ("%s_U%02d_%d.jpg" % (v, i, j)))
        got.append(i)
        print("[ok] U%02d 六帧已抽（368px）" % i)
    # 两单元一张对照：每行 A1A2A3|B1B2B3
    for a, b in ((1, 2), (3, 4), (5, 6)):
        if a not in got or b not in got:
            continue
        rows = []
        for i in (a, b):
            ims = [WORK / ("%s_U%02d_%d.jpg" % (v, i, j))
                   for v in ("P1A", "P1B") for j in (1, 2, 3)]
            row = WORK / ("row_U%02d.jpg" % i)
            args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
            for p in ims:
                args += ["-i", str(p)]
            args += ["-filter_complex",
                     "".join("[%d:v]" % k for k in range(6)) + "hstack=inputs=6",
                     "-frames:v", "1", str(row)]
            sh(args)
            rows.append(row)
        dst = WORK / ("cmp_U%02d%02d.jpg" % (a, b))
        sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(rows[0]), "-i", str(rows[1]), "-filter_complex",
            "[0:v][1:v]vstack=inputs=2", "-frames:v", "1", str(dst)])
        print("对照 -> %s（上行 U%02d／下行 U%02d，每行左三 A 右三 B）" % (dst, a, b))


if __name__ == "__main__":
    main()
