# -*- coding: utf-8 -*-
"""P5《不用时刻陪》正式混剪 v8：U01–U03 ＋ 实拍插入S10/S11 ＋ U04 ＋ 音轨/SRT/QC ＋ **角落UI叠画恢复**。

v8（火娃12-14请求51三条整改）：①口播重写145字降节奏至6.11字/s（对标≈5.9）；②玩法引入
（L6小程序喂食出游/L13a亲密度解锁）；③恢复角落UI叠画证据层（v5一刀切移除＝误判）。
UI源＝官方UI录屏.mp4 cleaned crop+stack 去旧烧字幕；角落bottom-left窗(27,702,225,516)＋
icon(29,1098,118,118)；解释在窗/反应隐藏乒乓（icon=L4；窗=L6/L8/L12/L13a）；零基pts＋tpad头垫。

v7（火娃12-14 16:06四条指控整改）：U01–U04 换 v7 重生成件（蹲姿修理开场/妈手机beat/
仅两人无领夹麦）；实拍插入**主动轮换新源**：S10=105115原片[2.6,2.6+ins10]静音、
S11=104932去背景音[16.2,17.8667]原速（slow≈1.0）；U05 音频/15句口播/时间轴/SRT工艺/
不调色/无UI 沿用。U03_CROP 开关：v7 新 U03 全分辨率复查烧字幕带后定夺。

口径（分镜脚本§5/§6＋ASR校准节＋火娃12-14请求48四条整改裁定）：
- 时码＝asr_cal.line_spans 字符级校准（whisper 分段数≠句数，不能按下标对应，P4教训）。
- 插入刀窗跟随画外实声：S10=U05 L10 实长(≈1.4167s)源窗[2.6,2.6+ins10]；S11=L11 实长
  (≈1.6667s)源窗[16.2,17.8667]**原速 slow≈1.0**（v7 不再慢放）；总时长≈23.75s、
  语速≈9.8字/s＝稀疏镜像口径（P4先例5.9字/s、对标5.9字/s；单元内仍≥10字/s）。
- 帧精确 trim 保切点/时长；concat 各段 setsar=1＋aresample=48000/aformat 立体声（P4教训）。
- **不调色（全局裁定，请求48①）**：AI 与实拍各自保持原生色彩，整条 colorchannelmixer/curves
  移除（推翻我此前"P4专属不扩大"的错误解读；v4 高光保护curve随之作废）。
- **等比缩放（请求48②）**：U03 去烧字幕带＝crop 顶69% 后 scale=-2:H 等比放大＋crop=W:H 中心裁
  （旧 scale=W:H 非等比致垂直拉伸1.449×脸变长；非分辨率问题）。所有 live 插入 norm 亦等比。
- **实拍主动轮换（v7，火娃12-14 16:06 standing指令）**：S10=105115原片[2.6,2.6+ins10]静音
  （掌压头顶→猫头抬同镜因果,裁定v4,木纹隔断新场景）；S11=104932去背景音[16.2,17.8667]
  （产品音16.3–17.9离散短带频谱自证,白裙抱猫中景新构图）。旧11补充3/104936/15/094843排除。
- **UI叠画移除（请求48④）**：本片分镜无 app 玩法口播→UI 无叙事动机；中心竖切片亦残字。
  角标四路 overlay 整体移除（角落叠画硬约束仅适用于"有玩法口播"的片，如对标原片）。
- S10 音＝U05 L10 全句（源音静音）；S11 音＝源同期声[16.2,17.8667]＋U05 L11 全句叠铺
  （产品音非语言声，P1镜3先例）；c0 volume=0.40 垫画外下。
- C3 固定声线替换：--voice <mp3/wav> 可选；未提供时保留 H3 U04 原声兜底（待核验项#2）。
- v4 自审保留修：①amix normalize=0＋limiter（默认减半致S11凹-3dB）②全链路帧精确（单元nb_frames/
  插入round(ins*FPS)/音轨atrim/apad；容器时长双网格曾致跳角1帧+CTA泄漏2帧+音画≤52ms）
  ④S11源音atempo=1/slow（慢放画配实时音漂移≤0.27s）。③高光curve随不调色裁定作废。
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
TAG = json.loads((ROOT / "_实拍素材" / "标签.json").read_text(encoding="utf-8"))
IDX = json.loads((ROOT / "_实拍素材" / "索引.json").read_text(encoding="utf-8"))
# v7 实拍主动轮换（火娃12-14 16:06 standing指令：自己找/不复用同批；旧11补充3/104936/15/094843排除）
LIVE10 = Path(IDX["带背景音_20260512-105115"]["file"])        # S10 原片静音：掌压头顶→猫头抬同镜(裁定v4)，720x1280
LIVE36 = Path(TAG["带背景音_20260512-104932"]["file_use"])    # S11 去背景音版：产品音16.3–17.9保留+人声已避让
S10_START = 2.6                    # 掌压头顶段起（刀窗自证 v7_live/s10_win_2.6_4.0.jpg）
S11_SRC = (16.2, 17.8667)          # 原速源窗＝产品音16.3–17.9离散短带（频谱自证 v7_live/s11_spec）
CROP36 = None                      # v7 S11 白裙抱猫中景＝全帧取景（猫头+膝上构图完整），不zoom
# v6：U03 烧字幕带开关——v6c 全分辨率单帧复查＝无烧字幕带＋无毛绒熊→全帧不crop（zoom景别跳记录项消解）
U03_CROP = False
# v9：U01 单长镜去猫名词后全单元无猫（底缘四帧自证）→raw全帧；v8 crop仅前段zoom对单长镜不适用
U01_CROP = False

# ---- v8 角落UI叠画（请求51①③恢复；v5移除＝误判）----
UI_SRC = ROOT / "_实拍素材" / "原始" / "UI录屏.mp4"   # 官方1080x1920/30fps/10.03s
UI_TMP = P5 / "_tmp_v8"
# 角落几何（portrait736x1280，bottom-left避脸；白描边2px；等比contain禁竖切片裁字）
# v9（19:52「没按玩法展示」整改）：按句zoom到对应玩法区域；窗高贴合内容消大白垫；
# 四窗统一左下角dock底边y=1216（与icon底边齐），向上生长；w/h必须偶数(yuv420p pad奇数报错)
UI_WIN = (27, 764, 300, 452)     # 默认窗(segA)；各段自带win覆盖
UI_ICON = (29, 1098, 118, 118)   # icon tile（底边1216＝dock基准）
# cleaned 源窗（去旧烧字幕带）＋v9玩法zoom：
#  segA首页=仅顶段(猫窝场景+HUD+header；底stack含tab栏New!烧贴+home黑条+字幕残边→弃)；
#  segB=食物栏面板zoom(肠粉/冻梨+心情/饱腹tag+添加食物按钮)＝喂食玩法；
#  segD=相册明信片polaroid zoom＝出游记忆玩法；
#  segI=亲密度卡纯文字块zoom(提升亲密度解锁…/Lv.1浅语相安0/50；左猫头像/右GO/上字幕全排除)
#      ＝亲密度解锁玩法实证；独立小窗340x72使字号≈17/20px可读
UI_SEGS = {
    "segA": dict(ss=0.1, to=1.0, fc="[0:v]crop=880:1310:100:120", win=(27, 764, 300, 452)),
    "segB": dict(ss=3.3, to=4.2, fc="[0:v]crop=700:1000:260:250", win=(27, 784, 300, 432)),
    "segD": dict(ss=7.7, to=8.3, fc="[0:v]crop=520:520:150:300", win=(27, 912, 300, 304)),
    "segI": dict(ss=0.1, to=1.0, fc="[0:v]crop=445:82:372:1540", win=(27, 1144, 340, 72)),
}
UI_ICON_CROP = "crop=780:440:150:380"   # 加载页 Walulu小窝 wordmark（t1.5，无烧字幕）


def build_ui_assets():
    """生成 cleaned 角标素材：三段窗视频(等比fill到UI_WIN+白边)＋icon png。返回路径dict。"""
    UI_TMP.mkdir(parents=True, exist_ok=True)
    paths = {}
    for key, cfg in UI_SEGS.items():
        w, h = cfg.get("win", UI_WIN)[2], cfg.get("win", UI_WIN)[3]
        out = UI_TMP / ("ui_%s.mp4" % key)
        # 等比contain＋白垫＝整页干净区域全显、不裁字（v5裁字教训）；外白描边2px
        # setsar=1 必须在 pad 前：scale decrease 残留 SAR>1 致 pad 按显示宽判「更小」报错
        fc = cfg["fc"] + ",scale=%d:%d:force_original_aspect_ratio=decrease,setsar=1,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:color=white,drawbox=x=0:y=0:w=iw:h=ih:color=white:t=2,fps=%d,format=yuv420p[v]" % (w, h, w, h, FPS)
        ok, _, err = run([FF, "-hide_banner", "-loglevel", "error", "-y",
                          "-ss", "%.2f" % cfg["ss"], "-to", "%.2f" % cfg["to"], "-i", str(UI_SRC),
                          "-filter_complex", fc, "-map", "[v]", "-an",
                          "-c:v", "libx264", "-crf", "16", "-preset", "fast", str(out)])
        if not ok:
            raise SystemExit("UI seg %s 构建失败: %s" % (key, err[-800:]))
        paths[key] = out
    iw, ih = UI_ICON[2], UI_ICON[3]
    ic = UI_TMP / "ui_icon.png"
    ok, _, err = run([FF, "-hide_banner", "-loglevel", "error", "-y", "-ss", "1.5", "-i", str(UI_SRC),
                      "-frames:v", "1", "-vf",
                      UI_ICON_CROP + ",scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,drawbox=x=0:y=0:w=iw:h=ih:color=white:t=2" % (iw, ih, iw, ih),
                      str(ic)])
    if not ok:
        raise SystemExit("UI icon 构建失败: %s" % err[-800:])
    paths["icon"] = ic
    return paths


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode == 0, p.stdout, p.stderr


def dur(fp):
    ok, out, _ = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "default=nw=1:nk=1", str(fp)])
    return float(out.strip())


def crop_expr(c):
    return "crop=iw*%.2f:ih*%.2f:iw*%.2f:ih*%.2f" % (c[2], c[3], c[0], c[1])


def unit_file(uid):
    # v7r6/v8：U01 猫先验→S1 物理裁切派生件（仅前段crop＋lanczos回736×1280）。
    # v9：单长镜去猫名词后全单元无猫（底缘四帧自证）→U01_CROP=False 用raw全帧，
    #     旧v8 crop件（前2.333s zoom）对单长镜不适用，flag关闭忽略。
    if uid == "P5-U01" and U01_CROP:
        c = UNITS / "P5-U01_crop.mp4"
        if c.exists():
            return c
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
    # v9：U04 单长镜无内切→f4 空→S12/S13 边界回退音频句界 sp4（v8 跟视频内切 f4）
    s12e = r2 + (f4[0] / FPS if f4 else sp4[0][1])
    s13mid = r2 + sp4[1][1]
    s13e = r2 + (f4[1] / FPS if len(f4) > 1 else sp4[2][1])
    total = r2 + nf[3] / FPS
    slow = ins11 / (S11_SRC[1] - S11_SRC[0])
    info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                           "-show_entries", "stream=width,height", "-of", "csv=p=0",
                           str(u[0])], capture_output=True, text=True).stdout.strip()
    W, H = (int(x) for x in info.split(","))
    norm = "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d" % (W, H, W, H)

    # v5（请求48①全局裁定）：不调色——AI 与实拍各自保持原生色彩，无 mixer/curves。
    nchars = sum(len([c for c in t if not c.isspace()]) for t in txt.values())
    print("ins10=%.3f ins11=%.3f slow=%.3f total=%.3f chars=%d speed=%.2f"
          % (ins10, ins11, slow, total, nchars, nchars / total))

    fc = []
    # 视频段：A=U01-03(原生色) B=11补充3插入 C=104936插入(慢放) D=U04(原生色)
    # U03 烧录字幕带 y≈0.70–0.75H（v4/v5 全分辨率实测）→ crop 去带＋**等比** zoom 回原尺寸
    # （v5 请求48②：旧 scale=W:H 非等比致垂直拉伸1.449×；改 scale=-2:H＋crop=W:H 中心裁）
    # v6：新 U03 重生成后全分辨率复查（#56）→ U03_CROP 开关定夺去留
    if U03_CROP:
        fc.append("[2:v]crop=iw:ih*0.69:0:0,scale=-2:%d,crop=%d:%d,setsar=1[v2f];" % (H, W, H))
    else:
        fc.append("[2:v]setsar=1[v2f];")
    fc.append("[0:v][1:v][v2f]concat=n=3:v=1:a=0,setpts=PTS-STARTPTS,fps=%d,setsar=1[va];"
              % FPS)
    # S10 逆摸段=[0.10,0.10+ins10]（裁定v3：f1–f5掌尾根→颈＝逆摸；黄格桌布新场景）；全帧不裁
    fc.append("[5:v]trim=start=%.4f:end=%.4f,setpts=PTS-STARTPTS,%s,fps=%d,setsar=1[vb];"
              % (S10_START, S10_START + ins10, norm, FPS))
    c36 = (crop_expr(CROP36) + ",") if CROP36 else ""
    fc.append("[6:v]trim=start=%.3f:end=%.3f,setpts=(PTS-STARTPTS)*%.4f,%s%s,fps=%d,setsar=1[vc];"
              % (S11_SRC[0], S11_SRC[1], slow, c36, norm, FPS))
    fc.append("[3:v]setpts=PTS-STARTPTS,fps=%d,setsar=1[vd];" % FPS)
    fc.append("[va][vb][vc][vd]concat=n=4:v=1:a=0[vcat];")
    # v8（请求51①③）：恢复角落UI叠画证据层——解释在窗/反应隐藏乒乓；零基pts＋tpad透明头垫（v4工艺）
    ui_paths = build_ui_assets()
    ui_windows = [
        (t1 + sp2[0][0], t1 + sp2[0][1], "icon"),   # L4 命名 icon phase（U02起=t1）
        (t1 + sp2[2][0], t1 + sp2[2][1], "segB"),   # L6 小程序玩法·喂食面板zoom（U02起=t1）
        (t2 + sp3[1][0], t2 + sp3[1][1], "segA"),   # L8 邀请验证·首页
        (r2 + sp4[0][0], r2 + sp4[0][1], "segD"),   # L12 记忆·相册明信片
        (r2 + sp4[1][0], r2 + sp4[1][1], "segI"),   # L13a 亲密度解锁·亲密度卡zoom(可读)
    ]
    ui_base = 7 + (1 if voice else 0)   # inputs: u0-3,u5,LIVE10,LIVE36,[voice],UI...
    prev = "vcat"
    for i, (a, b, key) in enumerate(ui_windows):
        idx = ui_base + i
        ln = b - a
        if key == "icon":
            fc.append("[%d:v]trim=end=%.4f,setpts=PTS-STARTPTS,tpad=start_duration=%.4f:color=black@0[ui%d];"
                      % (idx, ln, a, i))
            gx, gy = UI_ICON[0], UI_ICON[1]
        else:
            sd = dur(ui_paths[key])
            fc.append("[%d:v]setpts=(PTS-STARTPTS)*%.4f,tpad=start_duration=%.4f:color=black@0[ui%d];"
                      % (idx, ln / sd, a, i))
            win = UI_SEGS[key].get("win", UI_WIN)   # v9 按段win（dock底边1216向上生长）
            gx, gy = win[0], win[1]
        fc.append("[%s][ui%d]overlay=x=%d:y=%d:enable='between(t,%.4f,%.4f)'[ov%d];"
                  % (prev, i, gx, gy, a, b, i))
        prev = "ov%d" % i
    # 音轨：A=U01-03 B=U05 L10全句 C=104936同期滑音+U05 L11全句 D=U04(可选C3替换)
    # v4自审：音轨atrim到视频帧网格（容器音频尾垫曾致累积音画偏移）；插入音轨apad补齐帧长
    for k in range(3):
        fc.append("[%d:a]atrim=end=%.4f,asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a%d];"
                  % (k, nf[k] / FPS, k))
    fc.append("[a0][a1][a2]concat=n=3:v=0:a=1[aa];")
    fc.append("[4:a]atrim=start=%.4f:end=%.4f,asetpts=PTS-STARTPTS,apad=pad_dur=0.05,atrim=end=%.4f,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[ab];"
              % (sp5[0][0], sp5[0][1], fpb / FPS))
    # v4自审：慢放视频配实时音→滑音与动作漂移≤0.27s→源音atempo=1/slow(变 tempo 不变调)
    # 产品滑音＝证据beat垫在画外之下：c0 volume0.40、c1人声unity（normalize=0全幅叠加曾致S11凸+2.6dB）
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
        fc.append("[7:a]atrim=start=0:end=%.4f,asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[d0];" % sp4[0][1])
        fc.append("[d0][d1]concat=n=2:v=0:a=1[ad];")
    else:
        fc.append("[3:a]atrim=end=%.4f,asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[ad];"
                  % (nf[3] / FPS))
    fc.append("[aa][ab][ac][ad]concat=n=4:v=0:a=1[aout]")

    out = OUT / "walulu_P5_v1.mp4"
    args = [FF, "-hide_banner", "-loglevel", "error", "-y"]
    for f in u + [u5f, LIVE10, LIVE36]:
        args += ["-i", str(f)]
    if voice:
        args += ["-i", str(voice)]
    # v9 UI inputs（顺序＝ui_windows：icon,segB,segA,segD,segI）
    for (a, b, key) in ui_windows:
        if key == "icon":
            args += ["-loop", "1", "-i", str(ui_paths["icon"])]
        else:
            args += ["-i", str(ui_paths[key])]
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

    # QC：切点/宫格/全分辨率单帧（U3/U4烧字幕检查＋U03等比脸＋新实拍源取证）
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
                    ("u03_face", t2 + 1.0), ("s10_new", r0 + 0.7),
                    ("s11_new", r1 + 0.8), ("s12_noui", r2 + 0.8),
                    ("ui_L4_icon", (ui_windows[0][0] + ui_windows[0][1]) / 2),
                    ("ui_L6_win", (ui_windows[1][0] + ui_windows[1][1]) / 2),
                    ("ui_L8_win", (ui_windows[2][0] + ui_windows[2][1]) / 2),
                    ("ui_L12_win", (ui_windows[3][0] + ui_windows[3][1]) / 2),
                    ("ui_L13a_win", (ui_windows[4][0] + ui_windows[4][1]) / 2),
                    ("ui_off_L7", t2 + sp3[0][0] + 0.3)]:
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
              grade="none(v5全局裁定:AI与实拍各保原生色)",
              ui_overlay=True,
              ui_windows=[dict(line=lid, seg=key, on=round(a, 4), off=round(b, 4))
                          for (a, b, key), lid in zip(ui_windows, ("L4", "L6", "L8", "L12", "L13a"))],
              ui_geometry=dict(win=list(UI_WIN), icon=list(UI_ICON),
                               seg_wins={k: list(c.get("win", UI_WIN)) for k, c in UI_SEGS.items()}),
              live_s10="带背景音_20260512-105115(原片静音)", live_s10_src=[round(S10_START, 4), round(S10_START + ins10, 4)],
              live_s11="带背景音_20260512-104932(去背景音)", live_s11_src=list(S11_SRC),
              u03_zoom=("crop顶69%+scale=-2:H+crop=W:H(等比)" if U03_CROP
                        else "none(v6新U03无烧字幕带,全帧)"),
              voice_replaced=bool(voice),
              cuts_measured=len(c20), cuts_soft=len(c08), cut_times=c20,
              mp4=str(out), srt=str(sp), checks=checks)
    (QC_DIR / "P5_v1_QC.json").write_text(json.dumps(qc, ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    print("MIX DONE", out, "dur", round(dur(out), 3), "cuts", len(c20), len(c08))


if __name__ == "__main__":
    main()