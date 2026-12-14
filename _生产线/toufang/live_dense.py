# -*- coding: utf-8 -*-
"""live_dense.py — 12-14 复核第二阶段：候选条从源片加密抽8帧（2行x4列宫格）
用于确认"先触摸→后头/尾舵机动作"的同镜因果与顺/逆摸方向。
用法：python live_dense.py run
输出：_实拍素材/复核宫格/dense_%02d.jpg，行序映射打印 stdout（row-major 时间序）。
"""
import json, io, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = os.path.normpath(os.path.join(HERE, "..", "..", "_实拍素材"))
OUT = os.path.join(LIVE, "复核宫格")
TMP = os.path.join(LIVE, "复核宫格", "_dense_tmp")

SIDS = [
    "15", "18", "16", "20251023-161717", "20251023-162137",
    "20251113-110405", "20251113-110521", "5（2）", "6", "j676",
    "带背景音_20260512-104932", "带背景音_20260512-105115",
    "飞书20251027-165807", "20251112-161109", "23", "20251028-194530",
]


def run():
    idx = json.load(io.open(os.path.join(LIVE, "索引.json"), encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    n = 0
    for sid in SIDS:
        meta = idx.get(sid)
        if not meta:
            print("NO INDEX:", sid)
            continue
        src = meta["file"]
        dur = float(meta.get("duration") or 5.0)
        pat = os.path.join(TMP, "d_%02d_%%d.jpg" % (n + 1))
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src,
                            "-vf", "fps=%.6f" % (8.0 / dur), "-frames:v", "8",
                            "-q:v", "3", pat], capture_output=True)
        fs = [os.path.join(TMP, "d_%02d_%d.jpg" % (n + 1, k)) for k in range(1, 9)]
        fs = [f for f in fs if os.path.exists(f)]
        if r.returncode != 0 or len(fs) < 8:
            print("EXTRACT FAIL", sid, len(fs), r.stderr.decode("utf-8", "ignore")[-200:])
            continue
        inputs, filt, tags = [], [], []
        for i, f in enumerate(fs):
            inputs += ["-i", f]
            filt.append("[%d:v]scale=320:568:force_original_aspect_ratio=decrease,pad=320:568:(ow-iw)/2:(oh-ih)/2:black,setsar=1[v%d]" % (i, i))
            tags.append("[v%d]" % i)
        filt.append("".join(tags[:4]) + "hstack=inputs=4[r0]")
        filt.append("".join(tags[4:]) + "hstack=inputs=4[r1]")
        filt.append("[r0][r1]vstack=inputs=2[out]")
        n += 1
        outp = os.path.join(OUT, "%s_%02d.jpg" % (PREFIX, n))
        cmd = ["ffmpeg", "-y", "-loglevel", "error"] + inputs + ["-filter_complex", ";".join(filt), "-map", "[out]", "-frames:v", "1", "-q:v", "3", outp]
        r2 = subprocess.run(cmd, capture_output=True)
        if r2.returncode != 0:
            print("SHEET FAIL", sid, r2.stderr.decode("utf-8", "ignore")[-200:])
            continue
        print("DENSE %02d: sid=%s dur=%.2f frames=8 (row1=f1-4, row2=f5-8, 时间序)" % (n, sid, dur))
    print("done:", n)


PREFIX = "dense"

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "run":
        if len(sys.argv) > 2:
            SIDS = sys.argv[2].split(",")
        if len(sys.argv) > 3:
            PREFIX = sys.argv[3]
        run()
    else:
        print(__doc__)