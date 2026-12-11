# -*- coding: utf-8 -*-
"""P4《街头问答》混剪 ＋ ASR 校准 ＋ 验收（独立于 P1 的 live_mix 链路）。

结构（帧精确，沿用 live_mix_formal 的 trim/concat 保切点做法）：
  segA = film[0, f7a)            U1+U2（AI，调色）
  segB = live15[0, n7帧)         镜7 手顺摸猫头+舵机抬头（实拍D级静音，男画外音S7来自film音轨）
  segC = UI录屏[3.8, 3.8+n8/24)  镜8 云养宠小程序真实录屏（静音，男画外音S8来自film音轨；真实UI豁免R1）
  segD = beat43[1.2, 2.7)        8b 实机发声beat 36帧=1.5s（A级真同期声＝R3实证）
  segE = film[f8b, end)          镜9–12（AI，调色）
  f7a = U1+U2 帧数和（单元边界）；f7b/f8b = U3 内两个实测切点。
音频：film[0,beat_t) + beat43[1.2,2.7) + film[beat_t,end) concat → 13句口播全保留。
SRT：calib 阶段逐单元 whisper→line_spans 校准纯AI片；mix 阶段 beat 后各句 +1.5s，
  beat 前最后一句尾截到 beat_t。
调色(v2反转，12-11火娃反馈)：AI段保持原生；实拍段(15+094843)按AI均值逐通道压暗
  colorchannelmixer gain=AI/live clamp[0.45,1.00]；UI段保真不调色。

用法: python p4_mix.py calib | mix | all
"""
import difflib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import asr_cal as C  # noqa: E402  复用 norm / line_spans（繁简/数字归一＋字符级对齐）

P4 = os.path.join(ROOT, "_对标新片", "P4-街头问答")
FILM = os.path.join(P4, "成片", "walulu_P4_9x16.mp4")
UNITS_JSON = os.path.join(P4, "units.json")
ASR_DIR = os.path.join(P4, "单元", "asr")
SRT_CAL = os.path.join(P4, "字幕", "walulu_P4_9x16_calibrated.srt")
OUT_MP4 = os.path.join(P4, "成片", "walulu_P4_final_v3.mp4")
OUT_SRT = os.path.join(P4, "字幕", "walulu_P4_final_v3.srt")
QC_DIR = os.path.join(P4, "验收")
IDX = os.path.join(ROOT, "_实拍素材", "索引.json")
TAG = os.path.join(ROOT, "_实拍素材", "标签.json")
UI_SRC = os.path.join(ROOT, "_实拍素材", "原始", "UI录屏.mp4")

W, H, FPS = 736, 1280, 24
TOUCH_ID = "15"
VOICE_KEY = "带背景音_20260512-094843"
T_SRC_IN, T_SRC_MAX = 0.0, 1.87      # 镜7 源窗上限（顺摸+抬头良好段）
UI_IN, UI_MAX = 3.8, 5.6             # 镜8 源窗（食物栏→出游；上限内不足则末帧克隆补齐）
V_SRC_IN, V_SRC_OUT = 1.2, 2.7       # 8b 源窗（产品滑音 0.6–7.3 内）
BEAT_SEC = V_SRC_OUT - V_SRC_IN
CROP15 = (0.00, 0.28, 0.78, 0.72)    # P1 混剪已目视验证：排除彩虹墙上方
CROP43 = (0.36, 0.12, 0.64, 0.60)    # P1 正式混剪已目视验证：排除餐盘/食堂
GAIN_CLAMP = (0.45, 1.00)   # v2遗留参数：v3仅测量不施加（火娃裁定实拍保原色调、与AI互不影响）
U4_CROP = 0.69   # v3：U4连续5轮烧录字幕(单元级glitch)→裁掉底部字幕带再zoom回画布；音轨不动保发音/口型
NORM = "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d" % (W, H, W, H)


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode == 0, p.stdout, p.stderr


def dur_of(path):
    ok, out, _ = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "default=nw=1:nk=1", path])
    return float(out.strip()) if ok else 0.0


def frames_of(path):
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
    o = []
    for x in times:
        if not o or x - o[-1] > 0.1:
            o.append(x)
    return o


def crop_expr(c):
    return "crop=iw*%.2f:ih*%.2f:iw*%.2f:ih*%.2f" % (c[2], c[3], c[0], c[1])


def sec(s):
    h, m, s2 = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s2.replace(",", "."))


def fmt(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return ("%02d:%02d:%06.3f" % (h, m, s)).replace(".", ",")


# ----------------------------------------------------------------------------
# calib：逐单元 whisper → line_spans → 纯AI片校准 SRT ＋ 丢句检查
# ----------------------------------------------------------------------------
def cmd_calib():
    us = json.load(open(UNITS_JSON, encoding="utf-8"))
    os.makedirs(ASR_DIR, exist_ok=True)
    measured, missing = [], 0
    durs, spans_all = [], []
    for u in us:
        uid = u["unit_id"]
        src = os.path.join(P4, "单元", uid + ".mp4")
        du = dur_of(src)
        durs.append(du)
        wav = os.path.join(ASR_DIR, uid + ".wav")
        js = os.path.join(ASR_DIR, uid + ".json")
        if not os.path.exists(js):
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                            "-i", src, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
            subprocess.run(["whisper", wav, "--model", "small", "--language", "zh",
                            "--output_format", "json", "--output_dir", ASR_DIR,
                            "--fp16", "False"], check=True, capture_output=True, text=True)
        jd = json.load(open(js, encoding="utf-8"))
        segs = [(s["start"], s["end"], s["text"].strip()) for s in jd.get("segments", [])]
        got = C.norm("".join(t for _, _, t in segs))
        pos, rows = 0, []
        for line in u["spoken"]:
            want = C.norm(line)
            win = got[pos:pos + len(want) + 4]
            ratio = difflib.SequenceMatcher(None, want, win).ratio()
            ok = ratio >= 0.72
            missing += 0 if ok else 1
            print("  [%s] %.2f %s" % ("OK" if ok else "!!", ratio, line))
            rows.append((line, ok, round(ratio, 3)))
            pos += len(want)
        spans = C.line_spans(u["spoken"], segs, du)
        spans_all.append(spans)
        measured.append(dict(unit=uid, dur=du, segs=segs, rows=rows))
    out, idx, t = [], 1, 0.0
    for u, du, spans in zip(us, durs, spans_all):
        for line, (a, b) in zip(u["spoken"], spans):
            out += [str(idx), "%s --> %s" % (fmt(t + a), fmt(t + b)), line, ""]
            idx += 1
        t += du
    open(SRT_CAL, "w", encoding="utf-8").write("\n".join(out))
    json.dump(measured, open(os.path.join(QC_DIR, "P4_ASR校准.json"), "w",
                             encoding="utf-8"), ensure_ascii=False, indent=1)
    print("CALIB DONE 疑似丢句=%d -> %s" % (missing, SRT_CAL))
    return missing


# ----------------------------------------------------------------------------
# mix：五段帧精确替换/插入 ＋ 音轨 beat ＋ SRT 平移 ＋ 验收
# ----------------------------------------------------------------------------
def cmd_mix():
    us = json.load(open(UNITS_JSON, encoding="utf-8"))
    idx = json.load(open(IDX, encoding="utf-8"))
    tag = json.load(open(TAG, encoding="utf-8"))
    live15 = idx[TOUCH_ID]["file"]
    beat43 = tag[VOICE_KEY]["clean_file"]
    ufiles = [os.path.join(P4, "单元", u["unit_id"] + ".mp4") for u in us]
    nfs = [frames_of(f) for f in ufiles]
    f7a = nfs[0] + nfs[1]                    # U3 起点（单元边界，帧精确）
    u3_start, u3_end = f7a / FPS, (f7a + nfs[2]) / FPS
    c20 = scene_cuts(FILM, 0.20)
    c08 = scene_cuts(FILM, 0.08)
    inner = [x for x in c20 if u3_start + 0.3 < x < u3_end - 0.3]
    thr_used = 0.20
    if len(inner) < 2:
        inner = [x for x in c08 if u3_start + 0.3 < x < u3_end - 0.3]
        thr_used = 0.08
    if len(inner) < 2:
        raise SystemExit("U3 内切点不足2个（%s），无法定位镜7/8窗" % inner)
    f7b, f8b = int(round(inner[0] * FPS)), int(round(inner[1] * FPS))
    n7, n8 = f7b - f7a, f8b - f7b
    if not (12 <= n7 <= 60 and 12 <= n8 <= 60):
        raise SystemExit("镜7/8窗长异常 n7=%d n8=%d" % (n7, n8))
    beat_t = f8b / FPS
    n_src = frames_of(FILM)
    print("U3=[%.3f,%.3f) 镜7=%d帧 镜8=%d帧 beat@%.4f thr=%.2f"
          % (u3_start, u3_end, n7, n8, beat_t, thr_used))

    # v3（12-11火娃二轮反馈）：实拍段恢复原色调、与AI互不影响→全片不调色。
    # 均值仍测量仅作QC记录；gains不施加。U2已splice＝v2镜4＋v1镜5-6（帧37零音差）。
    lm = avg([mean_rgb_bin(live15, t, crop_expr(CROP15)) for t in (0.2, 0.6, 1.0, 1.4)] +
             [mean_rgb_bin(beat43, t, crop_expr(CROP43)) for t in (1.4, 1.9, 2.4)])
    am = avg([mean_rgb_bin(FILM, t, NORM) for t in (2, 6, 10, 14, 18)])
    gains = [min(GAIN_CLAMP[1], max(GAIN_CLAMP[0], am[i] / lm[i])) for i in range(3)]
    ccm = "colorchannelmixer=rr=%.4f:gg=%.4f:bb=%.4f" % tuple(gains)
    print("live mean", [round(x, 1) for x in lm], "ai mean", [round(x, 1) for x in am],
          "live->ai gains", [round(g, 4) for g in gains])

    fc = (
        "[0:v]trim=start_frame=0:end_frame=%d,setpts=PTS-STARTPTS,%s,fps=%d,setsar=1[va];"
        "[1:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,fps=%d,"
        "tpad=stop_mode=clone:stop_duration=1,trim=start_frame=0:end_frame=%d,"
        "setpts=PTS-STARTPTS,%s,%s,setsar=1[vb];"
        "[2:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,fps=%d,"
        "tpad=stop_mode=clone:stop_duration=1,trim=start_frame=0:end_frame=%d,"
        "setpts=PTS-STARTPTS,%s,setsar=1[vc];"
        "[3:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,%s,%s,fps=%d,setsar=1[vd];"
        "[0:v]trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS,%s,fps=%d,setsar=1[ve];"
        "[0:v]trim=start_frame=%d,setpts=PTS-STARTPTS,crop=iw:ih*%.3f:0:0,%s,fps=%d,setsar=1[vf];"
        "[va][vb][vc][vd][ve][vf]concat=n=6:v=1:a=0[v];"
        "[0:a]atrim=start=0:end=%.4f,asetpts=PTS-STARTPTS,"
        "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a1];"
        "[3:a]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS,"
        "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a2];"
        "[0:a]atrim=start=%.4f,asetpts=PTS-STARTPTS,"
        "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a3];"
        "[a1][a2][a3]concat=n=3:v=0:a=1[au]"
    ) % (f7a, NORM, FPS,
         T_SRC_IN, T_SRC_MAX, FPS, n7, crop_expr(CROP15), NORM,
         UI_IN, UI_MAX, FPS, n8, NORM,
         V_SRC_IN, V_SRC_OUT, crop_expr(CROP43), NORM, FPS,
         f8b, f7a + nfs[2], NORM, FPS,
         f7a + nfs[2], U4_CROP, NORM, FPS,
         beat_t, V_SRC_IN, V_SRC_OUT, beat_t)
    ok, out, err = run(["ffmpeg", "-y", "-v", "error", "-i", FILM, "-i", live15,
                        "-i", UI_SRC, "-i", beat43, "-filter_complex", fc,
                        "-map", "[v]", "-map", "[au]",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", OUT_MP4])
    if not ok:
        print("FFMPEG FAIL", err[-2500:])
        sys.exit(1)

    # SRT：beat 后 +1.5s；跨越 beat 的句尾截断
    lines = open(SRT_CAL, encoding="utf-8").read().strip().split("\n\n")
    out_lines, shifted = [], 0
    for blk in lines:
        p = blk.split("\n")
        ta, tb = sec(p[1].split(" --> ")[0]), sec(p[1].split(" --> ")[1])
        if ta >= beat_t - 0.05:
            ta += BEAT_SEC; tb += BEAT_SEC; shifted += 1
        elif tb > beat_t:
            tb = beat_t
        out_lines.append("%s\n%s --> %s\n%s" % (p[0], fmt(ta), fmt(tb), "\n".join(p[2:])))
    open(OUT_SRT, "w", encoding="utf-8").write("\n\n".join(out_lines) + "\n")

    # 验收
    n_out = frames_of(OUT_MP4)
    dur = dur_of(OUT_MP4)
    c20o, c08o = scene_cuts(OUT_MP4, 0.20), scene_cuts(OUT_MP4, 0.08)
    okv, ov, ev = run(["ffmpeg", "-v", "info", "-i", beat43,
                       "-af", "atrim=start=%.3f:end=%.3f,volumedetect" % (V_SRC_IN, V_SRC_OUT),
                       "-f", "null", "-"])
    vol = [l.strip() for l in (ev + ov).splitlines()
           if "mean_volume" in l or "max_volume" in l]
    tmp = os.path.join(QC_DIR, "_tmp")
    os.makedirs(tmp, exist_ok=True)
    ts = [u3_start - 0.4, u3_start + 0.5, (f7b / FPS) + 0.5,
          beat_t + 0.7, beat_t + BEAT_SEC + 0.5, u3_end + BEAT_SEC + 0.5]
    parts = []
    for i, t in enumerate(ts):
        fp = os.path.join(tmp, "m_%d.jpg" % i)
        run(["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % max(0, t), "-i", OUT_MP4,
             "-frames:v", "1", "-vf", "scale=220:-2", fp])
        parts.append(fp)
    strip = os.path.join(QC_DIR, "p4_mix_strip_v3.jpg")
    run(["ffmpeg", "-y", "-v", "error"] + sum([["-i", p] for p in parts], []) +
        ["-filter_complex", "hstack=inputs=%d" % len(parts), strip])
    sheet = os.path.join(QC_DIR, "walulu_P4_final_v3_sheet.jpg")
    run(["ffmpeg", "-y", "-v", "error", "-i", OUT_MP4,
         "-vf", "fps=1/2,scale=240:-2,tile=6x3", "-frames:v", "1", sheet])

    # 最终音轨 ASR 复核（13句保全；beat 产品声可能产生幻听段，按字符对齐容忍）
    wav = os.path.join(ASR_DIR, "final_v3.wav")
    js = os.path.join(ASR_DIR, "final_v3.json")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-i", OUT_MP4, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
    subprocess.run(["whisper", wav, "--model", "small", "--language", "zh",
                    "--output_format", "json", "--output_dir", ASR_DIR,
                    "--fp16", "False"], check=True, capture_output=True, text=True)
    jd = json.load(open(js, encoding="utf-8"))
    segs = [(s["start"], s["end"], s["text"].strip()) for s in jd.get("segments", [])]
    got = C.norm("".join(t for _, _, t in segs))
    all_lines = [l for u in us for l in u["spoken"]]
    pos, rows, miss = 0, [], 0
    for line in all_lines:
        want = C.norm(line)
        win = got[pos:pos + len(want) + 6]
        ratio = difflib.SequenceMatcher(None, want, win).ratio()
        ok = ratio >= 0.72
        miss += 0 if ok else 1
        rows.append((line, ok, round(ratio, 3)))
        pos += len(want)

    rep = {
        "source_frames": n_src, "out_frames": n_out, "out_duration": dur,
        "expected_frames": n_src + int(round(BEAT_SEC * FPS)),
        "unit_frames": nfs, "u3_window": [u3_start, u3_end],
        "shot7_frames": n7, "shot8_frames": n8, "cut_threshold_used": thr_used,
        "beat_insert_at": beat_t, "beat_sec": BEAT_SEC,
        "touch_source": TOUCH_ID, "touch_src_window": [T_SRC_IN, T_SRC_MAX],
        "ui_source": UI_SRC, "ui_src_window": [UI_IN, min(UI_MAX, UI_IN + n8 / FPS)],
        "voice_source": VOICE_KEY, "voice_src_window": [V_SRC_IN, V_SRC_OUT],
        "voice_volume": vol,
        "crop15": CROP15, "crop43": CROP43,
        "color_direction": "v3: no grading (AI native, live original tone, UI untouched) per user 12-11",
        "u2_splice": "v2 shot4 frames[0,37) + v1 shots5-6 frames[37,124); audio seam 1.541667s zero-delta (S5 start 1.4 both)",
        "u4_subtitle_fix": "U4 burned-in captions 5/5 rounds (unit-level glitch); crop bottom 31% (subtitle band y>0.69) + zoom back to 736x1280; audio untouched; S12+S13 merged one line (12 lines total)",
        "color_live_mean": lm, "color_ai_mean": am, "color_gains": gains,
        "cuts_src_020": c20, "cuts_out_020": c20o,
        "cuts_src_008": c08, "cuts_out_008": c08o,
        "delta_cuts_020": len(c20o) - len(c20),
        "srt_shifted_lines": shifted, "final_asr_missing": miss,
        "final_asr_rows": rows, "srt": OUT_SRT, "strip": strip, "sheet": sheet,
    }
    json.dump(rep, open(os.path.join(QC_DIR, "P4_混剪QC_v3.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: rep[k] for k in ("source_frames", "out_frames", "out_duration",
                                          "expected_frames", "delta_cuts_020",
                                          "final_asr_missing", "voice_volume")},
                     ensure_ascii=False))
    print("OK", OUT_MP4)
    return miss


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    m = 0
    if cmd in ("calib", "all"):
        m += cmd_calib()
    if cmd in ("mix", "all"):
        m += cmd_mix()
    print("TOTAL MISSING=%d" % m)