# -*- coding: utf-8 -*-
"""P5《不用时刻陪》正式混剪：U01–U03 ＋ 实拍插入S10/S11 ＋ U04 ＋ UI角标叠画 ＋ 音轨/SRT/QC。

口径（分镜脚本§5/§6＋ASR校准节）：
- 时码＝asr_cal.line_spans 字符级校准（whisper 分段数≠句数，不能按下标对应，P4教训）。
- 插入刀窗跟随画外实声：S10=U05 L10 实长(≈1.4s)；S11=L11 实长(≈1.68s)，画面源窗[1.2,2.6]
  以 1.2x 慢放强调喵叫（meow slow-mo＝有意强调beat）；总时长≈23.75s、语速≈9.8字/s＝
  稀疏镜像口径（P4先例5.9字/s、对标5.9字/s；单元内仍≥10字/s）。
- 帧精确 trim 保切点/时长；concat 各段 setsar=1＋aresample=48000/aformat 立体声（P4教训）。
- 调色＝工作流§5 实拍基准 clamp[0.75,1.40]（AI 段向实拍靠拢）；**角标叠画层保真不调色**；
  P4 v3「全片不调色」为 P4 专属裁定，不扩大到 P5。
- 角标＝后期 overlay（火娃12-14硬约束：角落叠画、非全屏独立镜）：
  窗(37,64,147,768)、白描边2px；ON＝reveal 起至 S13 末；四段源窗单调递增、避1–2s加载页；
  对齐＝零基 pts＋tpad 透明头垫（非零偏移 setpts 触发 vsync 漂移≈0.9s，12-14 实测弃用）。
- S10 音＝U05 L10 全句；S11 音＝源A级同期声[1.2,1.2+INS11]＋U05 L11 全句叠铺
  （喵叫非语言声，P1镜3先例）。
- C3 固定声线替换：--voice <mp3/wav> 可选；未提供时保留 H3 U04 原声兜底（待核验项#2）。
- v4 自审四修：①amix normalize=0＋limiter（默认减半致S11凹-3dB）②全链路帧精确（单元nb_frames/
  插入round(ins*FPS)/音轨atrim/apad/ON窗跟视频切点；容器时长双网格曾致跳角1帧+CTA泄漏2帧+音画≤52ms）
  ③mixer后高光保护curve（顶格gain死白8.08%→0）④S11源音atempo=1/slow（慢放画配实时音漂移≤0.27s）。
用法: python p5_mix.py [--voice path]
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import asr_cal  # noqa: E402
P5 = ROOT / "_对标新片" / "P5-不用时刻陪"
UNITS = P5 / "单元"
OUT = P5 / "成片"
QC_DIR = P5 / "验收"
SRT_DIR = P5 / "字幕"
for p in (OUT, QC_DIR, SRT_DIR):
    p.mkdir(parents=True, exist_ok=True)
FF = "ffmpeg"
FPS = 24
GAIN_CLAMP = (0.75, 1.40)
LIVE15 = ROOT / "_实拍素材" / "原始" / "15.mp4"
TAG = json.loads((ROOT / "_实拍素材" / "标签.json").read_text(encoding="utf-8"))
LIVE43 = Path(TAG["带背景音_20260512-094843"]["clean_file"])
UI = ROOT / "_实拍素材" / "原始" / "UI录屏.mp4"
CROP15 = (0.00, 0.28, 0.78, 0.72)   # 15 触摸微距取景（P1 已验；左上28%裁掉利于角标避让）
CROP43 = (0.36, 0.12, 0.64, 0.60)   # 094843 猫脸取证景（P1 已验）
S11_SRC = (1.2, 2.6)               # 慢放前源窗（产品滑音0.6–7.3内）
BADGE_CROP = "crop=334:1747:378:86"
BADGE_XY = (37, 64)
BADGE_WH = (147, 768)


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode == 0, p.stdout, p.stderr


def dur(fp):
    ok, out, _ = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "default=nw=1:nk=1", str(fp)])
    return float(out.strip())


def mean_rgb(path, t, crop=None):
    vf = (crop + ",") if crop else ""
    vf += "scale=1:1"
    p = subprocess.run([FF, "-v", "error", "-ss", "%.3f" % t, "-i", str(path),
                        "-vf", vf, "-frames:v", "1", "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-"], capture_output=True)
    if p.returncode != 0 or len(p.stdout) < 3:
        return None
    return [p.stdout[0], p.stdout[1], p.stdout[2]]


def avg(s):
    s = [x for x in s if x]
    return [sum(x[i] for x in s) / len(s) for i in range(3)] if s else None


def crop_expr(c):
    return "crop=iw*%.2f:ih*%.2f:iw*%.2f:ih*%.2f" % (c[2], c[3], c[0], c[1])


def unit_file(uid):
    ex = UNITS / ("%s.mp4" % uid)
    return ex if ex.exists() else sorted(UNITS.glob("%s_*.mp4" % uid))[-1]


def spans_of(name, lines, d):
    jp = P5 / "验收" / "asr" / (name + ".json")
    if jp.exists():
        ss = json.loads(jp.read_text(encoding="utf-8")).get("segments", [])
        segs = [(float(s["start"]), float(s["end"]), s["text"]) for s in ss]
        return asr_cal.line_spans(lines, segs, d)
    seg = d / len(lines)
    return [(k * seg, (k + 1) * seg) for k in range(len(lines))]


def main():
    voice = None
    if "--voice" in sys.argv:
        voice = Path(sys.argv[sys.argv.index("--voice") + 1])
    u = [unit_file("P5-U0%d" % i) for i in (1, 2, 3, 4)]
    u5f = unit_file("P5-U05")
    ds = [dur(f) for f in u]
    d5 = dur(u5f)
    film = json.loads((P5 / "01-脚本与分镜" / "P5_gate_film.json").read_text(encoding="utf-8"))
    txt = {l["id"]: l["text"] for l in film["lines"]}
    # v4自审：视频＝帧网格、容器时长含音频尾垫→双网格曾致角标跳角1帧/CTA泄漏2帧/音画累积≤52ms。
    # 一律帧精确：单元视频帧数probe、插入帧数round(ins*FPS)、音轨atrim对齐视频帧、ON窗跟视频切点。
    nf = []
    for f in u:
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                            "-show_entries", "stream=nb_frames", "-of", "default=nw=1:nk=1",
                            str(f)], capture_output=True, text=True).stdout.strip()
        nf.append(int(o))
    sp1 = spans_of("P5-U01", [txt["L1"], txt["L2"], txt["L3"]], nf[0] / FPS)
    sp2 = spans_of("P5-U02", [txt["L4"], txt["L5"], txt["L6"]], nf[1] / FPS)
    sp3 = spans_of("P5-U03", [txt["L7"], txt["L8"], txt["L9"]], nf[2] / FPS)
    sp4 = spans_of("P5-U04", [txt["L12"], txt["L13a"], txt["L13b"], txt["L14"]], nf[3] / FPS)
    sp5 = spans_of("P5-U05", [txt["L10"], txt["L11"]], d5)
    ins10 = sp5[0][1] - sp5[0][0]
    ins11 = sp5[1][1] - sp5[1][0]
    fpb, fpc = round(ins10 * FPS), round(ins11 * FPS)
    t1, t2, t3 = nf[0] / FPS, (nf[0] + nf[1]) / FPS, sum(nf[:3]) / FPS
    r0 = t3                      # reveal / S10 起
    r1 = r0 + fpb / FPS          # S11 起
    r2 = r1 + fpc / FPS          # U4 起
    # U04 内部切点帧（S12/S13 角标 ON 边界跟视频切点，不跟音频句界）
    _, _, er4 = run([FF, "-hide_banner", "-nostats", "-i", str(u[3]),
                     "-vf", "select=gt(scene\\,0.20),showinfo", "-f", "null", "-"])
    f4 = [round(float(x) * FPS) for x in re.findall(r"pts_time:([0-9.]+)", er4)]
    f4 = [x for i, x in enumerate(f4) if i == 0 or x - f4[i - 1] > 2]
    s12e = r2 + f4[0] / FPS
    s13mid = r2 + sp4[1][1]
    s13e = r2 + f4[1] / FPS
    total = r2 + nf[3] / FPS
    on = [(r0, r1), (r1, r2), (r2, s12e), (s12e, s13e)]
    src_win = [(2.0, 2.0 + ins10), (2.0 + ins10, 2.0 + ins10 + ins11),
               (6.0, 6.0 + sp4[0][1]), (8.0, 8.0 + (sp4[2][1] - sp4[0][1]))]
    slow = ins11 / (S11_SRC[1] - S11_SRC[0])
    info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                           "-show_entries", "stream=width,height", "-of", "csv=p=0",
                           str(u[0])], capture_output=True, text=True).stdout.strip()
    W, H = (int(x) for x in info.split(","))
    norm = "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d" % (W, H, W, H)

    # 调色基准：实拍插入均值色 vs AI 均值色
    lm = avg([mean_rgb(LIVE15, t) for t in (0.2, 0.6, 1.0, 1.3)] +
             [mean_rgb(LIVE43, t, crop_expr(CROP43)) for t in (1.4, 1.8, 2.2)])
    am = avg([mean_rgb(f, t) for f in u for t in (1, 3)])
    gains = [min(GAIN_CLAMP[1], max(GAIN_CLAMP[0], lm[i] / am[i])) for i in range(3)]
    # v4自审：顶格gain1.4致死白(==255 0.00%→8.08%)→mixer后加高光保护curve(中段不动,0.9→0.82,1→0.90)
    ccm = ("colorchannelmixer=rr=%.4f:gg=%.4f:bb=%.4f,"
           "curves=master='0/0 0.6/0.6 0.9/0.82 1/0.90'") % tuple(gains)
    print("live mean", [round(x, 1) for x in lm], "ai mean", [round(x, 1) for x in am],
          "gains", [round(g, 4) for g in gains])
    print("ins10=%.3f ins11=%.3f slow=%.3f total=%.3f speed=%.2f"
          % (ins10, ins11, slow, total, 232 / total))

    fc = []
    # 视频段：A=U01-03(调色) B=15插入 C=43插入(慢放) D=U04(调色)
    # U03 烧录字幕带 y≈0.70–0.75H（全分辨率实测）→ P4 式确定性 crop 去带＋zoom 回原尺寸，音轨不动
    fc.append("[2:v]crop=iw:ih*0.69:0:0,scale=%d:%d,setsar=1[v2f];" % (W, H))
    fc.append("[0:v][1:v][v2f]concat=n=3:v=1:a=0,setpts=PTS-STARTPTS,%s,fps=%d,setsar=1[va];"
              % (ccm, FPS))
    # S10 手接触段=[0,1.4]（8帧专扫：手0–1.34s、尾卷2.69–4.03s无手）；全帧不裁（手从左入）
    fc.append("[5:v]trim=start=0:end=%.4f,setpts=PTS-STARTPTS,%s,fps=%d,setsar=1[vb];"
              % (ins10, norm, FPS))
    fc.append("[6:v]trim=start=%.3f:end=%.3f,setpts=(PTS-STARTPTS)*%.4f,%s,%s,fps=%d,setsar=1[vc];"
              % (S11_SRC[0], S11_SRC[1], slow, crop_expr(CROP43), norm, FPS))
    fc.append("[3:v]setpts=PTS-STARTPTS,%s,fps=%d,setsar=1[vd];" % (ccm, FPS))
    fc.append("[va][vb][vc][vd]concat=n=4:v=1:a=0[vcat];")
    # 角标四路叠画（保真不调色）
    prev = "vcat"
    for i, ((a, b), (s, e)) in enumerate(zip(src_win, on)):
        # badge 零基 pts＋tpad 透明头垫对齐主时间轴（overlay 按 pts 取帧自然对齐）。
        # 教训：setpts=PTS-STARTPTS+非零偏移 会触发 vsync 重采样漂移（实测成片超前≈0.9s），弃用；
        # 头垫透明帧由 enable=between(t,s,e) 隐藏，窗内帧 pts=t → src=a+(t-s) 逐帧对齐。
        fc.append("[7:v]trim=start=%.4f:end=%.4f,setpts=PTS-STARTPTS,%s,scale=%d:%d,setsar=1,"
                  "format=rgba,tpad=start_duration=%.4f:color=black@0,fps=%d,"
                  "drawbox=x=0:y=0:w=%d:h=%d:color=white@0.95:t=2[b%d];"
                  % (a, b, BADGE_CROP, BADGE_WH[0], BADGE_WH[1], s, FPS,
                     BADGE_WH[0], BADGE_WH[1], i))
        # S10 手从左入→角标改右上角；其余左上（火娃约束＝某个角落，非固定左上）
        bx = W - BADGE_XY[0] - BADGE_WH[0] if i == 0 else BADGE_XY[0]
        fc.append("[%s][b%d]overlay=x=%d:y=%d:enable='between(t,%.4f,%.4f)'[v%d];"
                  % (prev, i, bx, BADGE_XY[1], s, e, i))
        prev = "v%d" % i
    # 音轨：A=U01-03 B=U05 L10全句 C=源同期声+U05 L11全句 D=U04(可选C3替换)
    # v4自审：音轨atrim到视频帧网格（容器音频尾垫曾致累积音画偏移）；插入音轨apad补齐帧长
    for k in range(3):
        fc.append("[%d:a]atrim=end=%.4f,asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a%d];"
                  % (k, nf[k] / FPS, k))
    fc.append("[a0][a1][a2]concat=n=3:v=0:a=1[aa];")
    fc.append("[4:a]atrim=start=%.4f:end=%.4f,asetpts=PTS-STARTPTS,apad=pad_dur=0.05,atrim=end=%.4f,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[ab];"
              % (sp5[0][0], sp5[0][1], fpb / FPS))
    # v4自审：慢放视频配实时音→喵叫与动作漂移≤0.27s→源音atempo=1/slow(变 tempo 不变调)
    # 喵叫＝证据beat垫在画外之下：c0 -8dB、c1人声unity（normalize=0全幅叠加曾致S11凸+2.6dB）
    fc.append("[6:a]atrim=start=%.3f:end=%.4f,asetpts=PTS-STARTPTS,atempo=%.4f,volume=0.40,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[c0];"
              % (S11_SRC[0], S11_SRC[1], 1.0 / slow))
    fc.append("[4:a]atrim=start=%.4f:end=%.4f,asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[c1];"
              % (sp5[1][0], sp5[1][1]))
    # v4自审：amix默认normalize=1各输入减半→S11音量凹-3dB→normalize=0＋limiter防叠加削顶
    fc.append("[c0][c1]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95:level=false,atrim=end=%.4f,asetpts=PTS-STARTPTS[ac];"
              % (fpc / FPS))
    if voice:
        fc.append("[3:a]atrim=start=%.4f:end=%.4f,asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[d1];"
                  % (sp4[0][1], nf[3] / FPS))
        fc.append("[8:a]atrim=start=0:end=%.4f,asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[d0];" % sp4[0][1])
        fc.append("[d0][d1]concat=n=2:v=0:a=1[ad];")
    else:
        fc.append("[3:a]atrim=end=%.4f,asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[ad];"
                  % (nf[3] / FPS))
    fc.append("[aa][ab][ac][ad]concat=n=4:v=0:a=1[aout]")

    out = OUT / "walulu_P5_v1.mp4"
    args = [FF, "-hide_banner", "-loglevel", "error", "-y"]
    for f in u + [u5f, LIVE15, LIVE43, UI]:
        args += ["-i", str(f)]
    if voice:
        args += ["-i", str(voice)]
    args += ["-filter_complex", "".join(fc), "-map", "[%s]" % prev, "-map", "[aout]",
             "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(out)]
    ok, _, err = run(args)
    if not ok:
        print("FFMPEG FAIL", err[-2500:])
        sys.exit(1)

    # SRT（15句标签；单元内用 line_spans 实测，插入＝刀窗）
    spans = [(a + 0, b, lid) for (a, b), lid in zip(sp1, ("L1", "L2", "L3"))]
    spans += [(t1 + a, t1 + b, lid) for (a, b), lid in zip(sp2, ("L4", "L5", "L6"))]
    spans += [(t2 + a, t2 + b, lid) for (a, b), lid in zip(sp3, ("L7", "L8", "L9"))]
    spans += [(r0, r1, "L10"), (r1, r2, "L11")]
    spans += [(r2 + a, r2 + b, lid) for (a, b), lid in
              zip(sp4, ("L12", "L13a", "L13b", "L14"))]

    def ts(t):
        h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
        return ("%02d:%02d:%06.3f" % (h, m, s)).replace(".", ",")
    srt = []
    for i, (a, b, lid) in enumerate(spans, 1):
        srt += [str(i), "%s --> %s" % (ts(a), ts(b)), txt[lid], ""]
    sp = SRT_DIR / "walulu_P5_v1.srt"
    sp.write_text("\n".join(srt), encoding="utf-8")

    # QC：切点/宫格/全分辨率单帧（U4烧字幕检查＋角标遮挡检查）
    def cuts(th):
        ok2, _, er = run([FF, "-hide_banner", "-nostats", "-i", str(out),
                          "-vf", "select=gt(scene\\,%s),showinfo" % th, "-f", "null", "-"])
        ts2 = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", er)]
        o = []
        for x in ts2:
            if not o or x - o[-1] > 0.1:
                o.append(x)
        return o
    c20, c08 = cuts("0.20"), cuts("0.08")
    run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", str(out),
         "-vf", "fps=1/2,scale=240:-1,tile=6x4", "-frames:v", "1",
         str(QC_DIR / "P5_v1_sheet.jpg")])
    checks = {}
    for name, t in [("u03_burn_a", t2 + 0.4), ("u03_burn_b", t2 + 2.2),
                    ("u03_burn_c", t2 + 4.2), ("u4_burn_a", r2 + 0.8),
                    ("badge_s10", r0 + 0.7), ("badge_s11", r1 + 0.8),
                    ("badge_s12", r2 + 0.8), ("badge_s13", s12e + 0.9)]:
        fp = QC_DIR / ("P5_v1_%s.jpg" % name)
        run([FF, "-hide_banner", "-loglevel", "error", "-y", "-ss", "%.3f" % t,
             "-i", str(out), "-frames:v", "1", str(fp)])
        checks[name] = str(fp)
    qc = dict(key="P5", width=W, height=H, film_sec=round(dur(out), 3),
              timeline=dict(U01_end=round(t1, 4), U02_end=round(t2, 4), U03_end=round(t3, 4),
                            reveal=round(r0, 4), S11=round(r1, 4), U04=round(r2, 4),
                            S12_end=round(s12e, 4), S13_mid=round(s13mid, 4),
                            S13_end=round(s13e, 4)),
              ins10=round(ins10, 4), ins11=round(ins11, 4), slow=round(slow, 4),
              frame_grid=dict(units=nf, ins_frames=[fpb, fpc], u04_cuts=f4),
              badge_on=[[round(a, 4), round(b, 4)] for a, b in on],
              badge_src=[[round(a, 4), round(b, 4)] for a, b in src_win],
              gains=[round(g, 4) for g in gains], voice_replaced=bool(voice),
              cuts_measured=len(c20), cuts_soft=len(c08), cut_times=c20,
              mp4=str(out), srt=str(sp), checks=checks)
    (QC_DIR / "P5_v1_QC.json").write_text(json.dumps(qc, ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    print("MIX DONE", out, "dur", round(dur(out), 3), "cuts", len(c20), len(c08))


if __name__ == "__main__":
    main()