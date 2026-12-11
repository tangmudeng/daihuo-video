# -*- coding: utf-8 -*-
"""P1A 正式混剪版（在 live_mix.py 一次测试基础上修三条）。

测试版遗留 → 正式版修法：
1) R3 实机发声实证：S8 妈妈口播铺满刀2窗、S11 是核心卖点 verbal 童声，均不能拿实机喵叫顶替。
   → 保留 18 句不动，在 S9「这不是装出来的」之后**新增一个纯产品实机发声实证 beat**：
     A 级素材 094843（产品滑音 0.6–7.3s 全保留、人声已除）画面微距 + 其**真同期声**。
     该 beat 无妈妈口播＝纯产品发声镜，满足「全片至少 1 条真发声镜」。
2) 背景穿帮：库内无客厅沙发背景触摸源（15=彩虹墙粉垫、162137=室外绿草更差）。
   → 刀2 沿用 15 收紧裁切；实证 beat 用 094843 猫头微距裁切排除餐盘/食堂背景。残留局限如实记录。
3) 色温跳变：clamp 放宽到 [0.75,1.40]，AI 段更贴近实拍基准。

结构（帧精确）：
  segA=film[0,287)  segB=live15[0,1.75)(42帧,刀2替换)  segC=film[287,373)
  segD=realbeat(36帧=1.5s,插在原frame373=15.5417)  segE=film[373,746)
  总 782 帧=32.5833s 视频 / 容器≈32.604s。切点 17+2=19（刀2边界与原切点重合不新增）。
音频：film[0,15.5417) + real43[1.2,2.7) + film[15.5417,end) concat。
  妈妈/verbal 18 句逐段 copy 保全（S9 尾 10ms 被 beat 边界截断，可忽略）；S10–S18 时码 +1.5s。
  刀2 窗音轨仍含 H3 合成软喵/舵机（妈妈口播铺满无法分离）→ 该窗**不作**实机发声实证；实证由 segD 承担。

用法：python live_mix_formal.py
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC_DIR = os.path.join(ROOT, "P1-瞒着老公买的", "A版-首轮基线")
OUT_DIR = os.path.join(ROOT, "P1-瞒着老公买的", "A版-正式混剪")
FILM = os.path.join(SRC_DIR, "成片", "walulu_P1A_9x16.mp4")
SRT_IN = os.path.join(SRC_DIR, "字幕", "walulu_P1A_9x16_calibrated.srt")
QC_IN = os.path.join(SRC_DIR, "验收", "P1A_实测QC.json")
IDX = os.path.join(ROOT, "_实拍素材", "索引.json")
TAG = os.path.join(ROOT, "_实拍素材", "标签.json")

W, H, FPS = 736, 1280, 24
TOUCH_ID = "15"
VOICE_KEY = "带背景音_20260512-094843"
T_SRC_IN, T_SRC_OUT = 0.0, 1.75          # 刀2 触摸源窗
V_SRC_IN, V_SRC_OUT = 1.2, 2.7           # 实证 beat 源窗（产品滑音 0.6–7.3 内）
BEAT_SEC = V_SRC_OUT - V_SRC_IN          # 1.5
CROP15 = (0.00, 0.28, 0.78, 0.72)
CROP43 = (0.36, 0.12, 0.64, 0.60)
GAIN_CLAMP = (0.75, 1.40)
NORM = "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d" % (W, H, W, H)


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode == 0, p.stdout, p.stderr


def probe_frames(path):
    ok, out, _ = run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                      "-count_frames", "-show_entries", "stream=nb_read_frames",
                      "-of", "default=nw=1:nk=1", path])
    return int(out.strip()) if ok else 0


def mean_rgb_bin(path, t, crop=None):
    vf = (crop + ",") if crop else ""
    vf += "scale=1:1"
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % t, "-i", path,
                        "-vf", vf, "-frames:v", "1", "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-"], capture_output=True)
    if p.returncode != 0 or len(p.stdout) < 3:
        return None
    return [p.stdout[0], p.stdout[1], p.stdout[2]]


def avg(s):
    s = [x for x in s if x]
    return [sum(x[i] for x in s) / len(s) for i in range(3)] if s else None


def scene_cuts(path, thr):
    ok, out, err = run(["ffmpeg", "-v", "info", "-i", path,
                        "-vf", "select='gt(scene,%f)',showinfo" % thr,
                        "-f", "null", "-"])
    times = []
    for line in (err + out).splitlines():
        if "pts_time:" in line:
            try:
                times.append(round(float(line.split("pts_time:")[1].split()[0]), 4))
            except ValueError:
                pass
    return times


def crop_expr(c):
    return "crop=iw*%.2f:ih*%.2f:iw*%.2f:ih*%.2f" % (c[2], c[3], c[0], c[1])


def main():
    os.makedirs(os.path.join(OUT_DIR, "成片"), exist_ok=True)
    os.makedirs(os.path.join(OUT_DIR, "验收"), exist_ok=True)
    os.makedirs(os.path.join(OUT_DIR, "字幕"), exist_ok=True)
    qc = json.load(open(QC_IN, encoding="utf-8"))
    cuts = qc["cut_times"]
    f_dao2_a, f_dao2_b = int(round(cuts[6] * FPS)), int(round(cuts[7] * FPS))  # 287,329
    f_beat = int(round(cuts[8] * FPS))                                       # 373
    n_src = probe_frames(FILM)
    idx = json.load(open(IDX, encoding="utf-8"))
    tag = json.load(open(TAG, encoding="utf-8"))
    live15 = idx[TOUCH_ID]["file"]
    live43 = tag[VOICE_KEY]["clean_file"]
    beat_frames = int(round(BEAT_SEC * FPS))                                 # 36

    # 调色基准：两实拍插入段均值色 vs AI 均值色
    lm = avg([mean_rgb_bin(live15, t, crop_expr(CROP15)) for t in (0.2, 0.6, 1.0, 1.4)] +
             [mean_rgb_bin(live43, t, crop_expr(CROP43)) for t in (1.4, 1.9, 2.4)])
    am = avg([mean_rgb_bin(FILM, t, NORM) for t in (2, 6, 10, 16, 20, 26, 30)])
    gains = [min(GAIN_CLAMP[1], max(GAIN_CLAMP[0], lm[i] / am[i])) for i in range(3)]
    ccm = "colorchannelmixer=rr=%.4f:gg=%.4f:bb=%.4f" % tuple(gains)
    print("live mean", [round(x, 1) for x in lm], "ai mean", [round(x, 1) for x in am])
    print("gains", [round(g, 4) for g in gains])

    out_mp4 = os.path.join(OUT_DIR, "成片", "walulu_P1A_formal.mp4")
    fc = (
        "[0:v]trim=start_frame=0:end_frame=%d,setpts=PTS-STARTPTS,%s,fps=%d,%s[a];"
        "[1:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,%s,%s,fps=%d[b];"
        "[0:v]trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS,%s,fps=%d,%s[c];"
        "[2:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,%s,%s,fps=%d[d];"
        "[0:v]trim=start_frame=%d,setpts=PTS-STARTPTS,%s,fps=%d,%s[e];"
        "[a][b][c][d][e]concat=n=5:v=1:a=0[v];"
        "[0:a]atrim=start=0:end=%.4f,asetpts=PTS-STARTPTS[a1];"
        "[2:a]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS[a2];"
        "[0:a]atrim=start=%.4f,asetpts=PTS-STARTPTS[a3];"
        "[a1][a2][a3]concat=n=3:v=0:a=1[au]"
    ) % (f_dao2_a, NORM, FPS, ccm,
         T_SRC_IN, T_SRC_OUT, crop_expr(CROP15), NORM, FPS,
         f_dao2_b, f_beat, NORM, FPS, ccm,
         V_SRC_IN, V_SRC_OUT, crop_expr(CROP43), NORM, FPS,
         f_beat, NORM, FPS, ccm,
         f_beat / FPS, V_SRC_IN, V_SRC_OUT, f_beat / FPS)
    ok, out, err = run(["ffmpeg", "-y", "-v", "error", "-i", FILM, "-i", live15,
                        "-i", live43, "-filter_complex", fc,
                        "-map", "[v]", "-map", "[au]",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", out_mp4])
    if not ok:
        print("FFMPEG FAIL", err[-2500:])
        sys.exit(1)

    # SRT：S9 尾截到 beat 边界；S10–S18 +BEAT_SEC
    beat_t = f_beat / FPS
    lines = open(SRT_IN, encoding="utf-8").read().strip().split("\n\n")
    out_lines = []
    for blk in lines:
        p = blk.split("\n")
        no = int(p[0])
        a, b = p[1].split(" --> ")

        def sec(s):
            h, m, s2 = s.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s2.replace(",", "."))

        def fmt(t):
            h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
            return ("%02d:%02d:%06.3f" % (h, m, s)).replace(".", ",")
        ta, tb = sec(a), sec(b)
        if no == 9:
            tb = min(tb, beat_t)
        elif no >= 10:
            ta += BEAT_SEC; tb += BEAT_SEC
        out_lines.append("%d\n%s --> %s\n%s" % (no, fmt(ta), fmt(tb), "\n".join(p[2:])))
    srt_out = os.path.join(OUT_DIR, "字幕", "walulu_P1A_formal.srt")
    open(srt_out, "w", encoding="utf-8").write("\n\n".join(out_lines) + "\n")

    # 验收
    n_out = probe_frames(out_mp4)
    okp, po, _ = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "default=nw=1:nk=1", out_mp4])
    dur = float(po.strip())
    c20s, c20o = scene_cuts(FILM, 0.20), scene_cuts(out_mp4, 0.20)
    c08s, c08o = scene_cuts(FILM, 0.08), scene_cuts(out_mp4, 0.08)
    # 实证 beat 音频响度（证明真同期声非静音）
    okv, ov, ev = run(["ffmpeg", "-v", "info", "-i", live43,
                       "-af", "atrim=start=%.3f:end=%.3f,volumedetect" % (V_SRC_IN, V_SRC_OUT),
                       "-f", "null", "-"])
    vol = [l.strip() for l in (ev + ov).splitlines() if "mean_volume" in l or "max_volume" in l]

    # 目视条带：刀2 + beat 前后
    tmp = os.path.join(OUT_DIR, "验收", "_tmp")
    os.makedirs(tmp, exist_ok=True)
    ts = [11.4, 12.4, 13.4, 15.2, 15.9, 16.5, 17.3]
    parts = []
    for i, t in enumerate(ts):
        fp = os.path.join(tmp, "f_%d.jpg" % i)
        run(["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % t, "-i", out_mp4,
             "-frames:v", "1", "-vf", "scale=220:-2", fp])
        parts.append(fp)
    strip = os.path.join(OUT_DIR, "验收", "formal_strip.jpg")
    run(["ffmpeg", "-y", "-v", "error"] + sum([["-i", p] for p in parts], []) +
        ["-filter_complex", "hstack=inputs=%d" % len(parts), strip])

    rep = {
        "source_frames": n_src, "out_frames": n_out, "out_duration": dur,
        "beat_insert_at": beat_t, "beat_sec": BEAT_SEC, "beat_frames": beat_frames,
        "voice_source": VOICE_KEY, "voice_file": live43,
        "voice_src_window": [V_SRC_IN, V_SRC_OUT], "voice_volume": vol,
        "touch_source": TOUCH_ID, "touch_src_window": [T_SRC_IN, T_SRC_OUT],
        "crop15": CROP15, "crop43": CROP43,
        "color_live_mean": lm, "color_ai_mean": am, "color_gains": gains,
        "cuts_src_020": c20s, "cuts_out_020": c20o,
        "cuts_src_008": c08s, "cuts_out_008": c08o,
        "delta_cuts_020": len(c20o) - len(c20s),
        "srt": srt_out, "strip": strip,
        "lines_kept": 18,
    }
    json.dump(rep, open(os.path.join(OUT_DIR, "验收", "正式混剪QC.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps({k: rep[k] for k in ("source_frames", "out_frames", "out_duration",
                                          "delta_cuts_020", "voice_volume")}, ensure_ascii=False))
    print("cuts_out_020", c20o)
    print("OK", out_mp4)


if __name__ == "__main__":
    main()