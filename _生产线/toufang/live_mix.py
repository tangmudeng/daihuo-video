# -*- coding: utf-8 -*-
"""实拍混剪链路（一次测试版）。

以 P1A 首轮基线成片为源，独立复制出混剪测试版，不动原 P1A。
做法：把「镜3·刀2」（S8 画外音微距、妈妈脸不入画＝唯一安全画面替换窗）
的 1.75s 画面换成实拍「15」的手摸猫＋舵机反馈段；音轨整条 copy 原片。

硬口径：
- 画布 736x1280 / 24fps，优先裁切不补边。
- 调色以实拍为基准：AI 段用 colorchannelmixer 增益向实拍插入段均值色靠拢（clamp 0.8~1.25）。
- 帧精确 trim：seg1=287帧 + 插入42帧 + seg3=417帧 = 746帧，原17切点时码不变、仅+2插入边界切点。
- R3 红线：插入窗音轨仍为 H3 合成软喵/舵机声 → 该秒段**不计作实机发声实证**；
  正式版需换实拍同期声窗（A/B 方案素材）或静音只留妈妈画外音。本测试版如实标注。

用法：python live_mix.py
产出：P1-瞒着老公买的/A版-混剪测试/成片/walulu_P1A_mixtest.mp4 ＋ 验收报告.md ＋ 混剪QC.json
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))          # 带货内容设计-投流素材
SRC_DIR = os.path.join(ROOT, "P1-瞒着老公买的", "A版-首轮基线")
OUT_DIR = os.path.join(ROOT, "P1-瞒着老公买的", "A版-混剪测试")
FILM = os.path.join(SRC_DIR, "成片", "walulu_P1A_9x16.mp4")
QC_IN = os.path.join(SRC_DIR, "验收", "P1A_实测QC.json")
IDX = os.path.join(ROOT, "_实拍素材", "索引.json")

W, H, FPS = 736, 1280, 24
INSERT_ID = "15"                 # 主库·D无声·触摸+舵机·gate none
SRC_IN, SRC_OUT = 0.0, 1.75      # 实拍手窗（条带目视 0~2.0s 有手）
# 插入段收紧裁切（微距化，去掉大部分彩虹墙背景）：分数表达，分辨率无关
INS_CROP = (0.00, 0.28, 0.78, 0.72)   # x0,y0,w,h
GAIN_CLAMP = (0.80, 1.25)
NORM = "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d" % (W, H, W, H)


def run(cmd, **kw):
    p = subprocess.run(cmd, capture_output=True, text=True, **kw)
    return p.returncode == 0, p.stdout, p.stderr


def probe_frames(path):
    ok, out, _ = run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                      "-count_frames", "-show_entries", "stream=nb_read_frames",
                      "-of", "default=nw=1:nk=1", path])
    return int(out.strip()) if ok else 0


def mean_rgb_bin(path, t, crop=None):
    """取 t 秒单帧均值色（先按 crop 裁再缩到 1x1，rgb24 三字节）。"""
    vf = (crop + ",") if crop else ""
    vf += "scale=1:1"
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % t, "-i", path,
                        "-vf", vf, "-frames:v", "1", "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-"], capture_output=True)
    if p.returncode != 0 or len(p.stdout) < 3:
        return None
    return [p.stdout[0], p.stdout[1], p.stdout[2]]


def avg(samples):
    samples = [s for s in samples if s]
    if not samples:
        return None
    return [sum(s[i] for s in samples) / len(samples) for i in range(3)]


def scene_cuts(path, thr):
    ok, out, err = run(["ffmpeg", "-v", "info", "-i", path,
                        "-vf", "select='gt(scene,%f)',showinfo" % thr,
                        "-f", "null", "-"])
    txt = err + out
    times = []
    for line in txt.splitlines():
        if "pts_time:" in line:
            seg = line.split("pts_time:")[1].split()[0]
            try:
                times.append(round(float(seg), 4))
            except ValueError:
                pass
    return times


def audio_md5(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0",
                        "-c", "copy", "-f", "md5", "-"], capture_output=True)
    return p.stdout.decode().strip() if p.returncode == 0 else None


def main():
    os.makedirs(os.path.join(OUT_DIR, "成片"), exist_ok=True)
    os.makedirs(os.path.join(OUT_DIR, "验收"), exist_ok=True)
    qc = json.load(open(QC_IN, encoding="utf-8"))
    cuts = qc["cut_times"]
    # 镜3·刀2 = cut_times[6] ~ cut_times[7]
    t0, t1 = cuts[6], cuts[7]
    f0, f1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    n_src = probe_frames(FILM)
    idx = json.load(open(IDX, encoding="utf-8"))
    live = idx[INSERT_ID]["file"]
    ins_crop = "crop=iw*%.2f:ih*%.2f:iw*%.2f:ih*%.2f" % (
        INS_CROP[2], INS_CROP[3], INS_CROP[0], INS_CROP[1])

    # 调色基准：实拍插入窗均值色 vs AI 全片（避开插入窗）均值色
    live_samples = [mean_rgb_bin(live, t, ins_crop) for t in (0.2, 0.6, 1.0, 1.4)]
    ai_times = [2, 6, 10, 16, 20, 26, 30]
    ai_samples = [mean_rgb_bin(FILM, t, NORM) for t in ai_times]
    lm, am = avg(live_samples), avg(ai_samples)
    gains = [min(GAIN_CLAMP[1], max(GAIN_CLAMP[0], lm[i] / am[i])) for i in range(3)]
    ccm = "colorchannelmixer=rr=%.4f:gg=%.4f:bb=%.4f" % tuple(gains)
    print("live mean", [round(x, 1) for x in lm], "ai mean", [round(x, 1) for x in am])
    print("gains", [round(g, 4) for g in gains])

    out_mp4 = os.path.join(OUT_DIR, "成片", "walulu_P1A_mixtest.mp4")
    fc = (
        "[0:v]trim=start_frame=0:end_frame=%d,setpts=PTS-STARTPTS,%s,fps=%d,%s[a];"
        "[1:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,%s,%s,fps=%d[b];"
        "[2:v]trim=start_frame=%d,setpts=PTS-STARTPTS,%s,fps=%d,%s[c];"
        "[a][b][c]concat=n=3:v=1:a=0[v]"
    ) % (f0, NORM, FPS, ccm,
         SRC_IN, SRC_OUT, ins_crop, NORM, FPS,
         f1, NORM, FPS, ccm)
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", FILM, "-i", live, "-i", FILM,
           "-filter_complex", fc, "-map", "[v]", "-map", "0:a:0",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", out_mp4]
    ok, out, err = run(cmd)
    if not ok:
        print("FFMPEG FAIL", err[-2000:])
        sys.exit(1)

    # 验收
    n_out = probe_frames(out_mp4)
    okp, po, _ = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "default=nw=1:nk=1", out_mp4])
    dur_out = float(po.strip())
    src_c20, out_c20 = scene_cuts(FILM, 0.20), scene_cuts(out_mp4, 0.20)
    src_c08, out_c08 = scene_cuts(FILM, 0.08), scene_cuts(out_mp4, 0.08)
    md5_src, md5_out = audio_md5(FILM), audio_md5(out_mp4)

    # 插入前后抽帧条带（目视）
    tmp = os.path.join(OUT_DIR, "验收", "_tmp")
    os.makedirs(tmp, exist_ok=True)
    ts = [11.4, 11.9, 12.4, 12.9, 13.4, 13.9]
    parts = []
    for i, t in enumerate(ts):
        fp = os.path.join(tmp, "m_%d.jpg" % i)
        run(["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % t, "-i", out_mp4,
             "-frames:v", "1", "-vf", "scale=240:-2", fp])
        parts.append(fp)
    strip = os.path.join(OUT_DIR, "验收", "mix_insert_strip.jpg")
    run(["ffmpeg", "-y", "-v", "error"] +
        sum([["-i", p] for p in parts], []) +
        ["-filter_complex", "hstack=inputs=%d" % len(parts), strip])

    rep = {
        "source_film": FILM, "source_frames": n_src,
        "insert_id": INSERT_ID, "insert_file": live,
        "insert_src_window": [SRC_IN, SRC_OUT],
        "replace_window": [t0, t1], "replace_frames": [f0, f1],
        "insert_crop_frac": INS_CROP,
        "color_basis_live_mean": lm, "color_ai_mean": am, "color_gains": gains,
        "out_frames": n_out, "out_duration": dur_out,
        "cuts_src_020": src_c20, "cuts_out_020": out_c20,
        "cuts_src_008": src_c08, "cuts_out_008": out_c08,
        "delta_cuts_020": len(out_c20) - len(src_c20),
        "delta_cuts_008": len(out_c08) - len(src_c08),
        "audio_md5_src": md5_src, "audio_md5_out": md5_out,
        "audio_untouched": md5_src == md5_out and md5_src is not None,
        "strip": strip,
    }
    json.dump(rep, open(os.path.join(OUT_DIR, "验收", "混剪QC.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps({k: rep[k] for k in (
        "source_frames", "out_frames", "out_duration", "delta_cuts_020",
        "delta_cuts_008", "audio_untouched")}, ensure_ascii=False))
    print("cuts_out_020", out_c20)
    print("OK", out_mp4)


if __name__ == "__main__":
    main()