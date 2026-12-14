# -*- coding: utf-8 -*-
"""live_recheck.py — 12-14 火娃指令：重新验收实拍库（抚摸触发舵机证据复核）
用法：python live_recheck.py sheets   # 候选条按4条/张拼复核宫格（每条3帧按时间序）
候选口径：cats含物理触摸/舵机动作反馈 或 plays含P1/P2/P3/P5/P6 或 use_role为触摸/舵机类。
宫格行序映射打印到 stdout，供目视问答对照。
"""
import json, io, os, subprocess, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = os.path.normpath(os.path.join(HERE, "..", "..", "_实拍素材"))
FR = os.path.join(LIVE, "抽帧")
OUT = os.path.join(LIVE, "复核宫格")


def candidates():
    d = json.load(io.open(os.path.join(LIVE, "标签.json"), encoding="utf-8"))
    out = []
    for sid, v in d.items():
        cats = v.get("cats", []) or []
        plays = v.get("plays", []) or []
        role = v.get("use_role", "")
        if ("物理触摸" in cats) or ("舵机动作反馈" in cats) \
           or any(p in plays for p in ["P1", "P2", "P3", "P5", "P6"]) \
           or role in ("触摸互动镜", "舵机动作镜", "舵机幅度校准/产品特写插入"):
            out.append(sid)
    return out


def frames_of(sid):
    fs = sorted(glob.glob(os.path.join(FR, sid + "_*.jpg")))
    fs = [f for f in fs if os.path.basename(f).rsplit("_", 1)[-1].split(".")[0] in ("a", "b", "c", "d", "e")]
    if not fs:
        return []
    while len(fs) < 3:
        fs.append(fs[-1])
    return fs[:3]


def sheets():
    os.makedirs(OUT, exist_ok=True)
    cands = candidates()
    n = 0
    for i in range(0, len(cands), 4):
        batch = cands[i:i + 4]
        rows = []
        inputs = []
        filt = []
        idx = 0
        for sid in batch:
            fs = frames_of(sid)
            if not fs:
                print("NO FRAMES:", sid)
                continue
            tags = []
            for f in fs:
                inputs += ["-i", f]
                filt.append("[%d:v]scale=320:568:force_original_aspect_ratio=decrease,pad=320:568:(ow-iw)/2:(oh-ih)/2:black,setsar=1[v%d]" % (idx, idx))
                tags.append("[v%d]" % idx)
                idx += 1
            filt.append("".join(tags) + "hstack=inputs=3[r%d]" % len(rows))
            rows.append("[r%d]" % len(rows))
        if not rows:
            continue
        filt.append("".join(rows) + "vstack=inputs=%d[out]" % len(rows))
        n += 1
        outp = os.path.join(OUT, "recheck_%02d.jpg" % n)
        cmd = ["ffmpeg", "-y", "-loglevel", "error"] + inputs + ["-filter_complex", ";".join(filt), "-map", "[out]", "-frames:v", "1", "-q:v", "3", outp]
        r = subprocess.run(cmd, capture_output=True)
        if r.returncode != 0:
            print("FAIL", outp, r.stderr.decode("utf-8", "ignore")[-300:])
            continue
        print("SHEET %02d:" % n, " | ".join("row%d=%s" % (k + 1, s) for k, s in enumerate(batch)))
    print("done, sheets:", n, "candidates:", len(cands))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "sheets":
        sheets()
    else:
        print(__doc__)
