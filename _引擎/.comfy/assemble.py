#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Walulu 成片合成（当前会话内，ffmpeg）v05
=========================================
把 14 个生成单元拼成 16:9 成片（全 14×10.125s ≈ 141.75s），并产出：
  1. walulu_main_16x9_v05.mp4   主片（硬切拼接，对齐对标片剪法）
  2. walulu_main_16x9_v05.srt   对白字幕（设计时码初版，生成后以逐单元 ASR 校准）
  3. walulu_main_sheet.jpg      每 5 秒一帧的验收宫格（6x5）
  4. 切镜检测报告（阈值 0.20，16:9 横版专用）

v05：--cert 把真实 CCC 证书页（assets/cert_ccc_cn_page1.png）叠加到
U12 shot5 的证书特写窗口（设计时码 118.175-121.5s，ASR 校准后需复核）。
字幕表按 v05 六条反馈重建（吃灰质问链、先问后答、玩具完整说完、
"你这台给我吧／想得美"冲突、双12 赠品）。

用法:
  python assemble.py            # 合成 + 字幕 + 验收
  python assemble.py --cert     # 合成时叠加真实证书页（U12 shot5）
  python assemble.py --no-subs  # 只合成视频
"""

import re
import subprocess
import sys
from pathlib import Path

VBD = Path(__file__).resolve().parent.parent.parent   # video-breakdown
LINE = VBD / "带货内容设计-投流素材"
H3LINE = VBD / "带货内容设计-MinimaxH3"
UNITS_DIR = H3LINE / "v05-16x9" / "单元"
OUT_DIR = H3LINE / "v05-16x9" / "成片"
SRT_DIR = H3LINE / "v05-16x9" / "字幕"
QC_DIR = H3LINE / "v05-16x9" / "验收"
CERT_PNG = LINE / "_公共资产" / "cert_ccc_cn_page1.png"
FFMPEG = "ffmpeg"
FFPROBE = "ffprobe"

UNITS = ["U01", "U02", "U03", "U04", "U05", "U06", "U07",
         "U08", "U09", "U10", "U11", "U12", "U13", "U14"]

W, H, FPS = 1280, 736, 24
OUT_NAME = "walulu_main_16x9_v05"

# ----------------------------------------------------------------------------
# 对白字幕表（v05：设计时码初版）
# 全 14 单元均为 10.125s（H3 17n+5 帧网格，243 帧）。
# ！！生成完成后必须用逐单元 ASR 真实时间戳替换本表（v02/v03 经验：切点系统性
# 后移 0.2-1.4s，设计时码不可直接用于成片字幕）。
# 说话人：外 = 外星人(S2)  妈 = 妈妈(S1)  玩 = Walulu(R3 玩具无嘴内心独白音 S3)
# ----------------------------------------------------------------------------
OFF = {"U01": 0.0, "U02": 10.125, "U03": 20.25, "U04": 30.375, "U05": 40.5,
       "U06": 50.625, "U07": 60.75, "U08": 70.875, "U09": 81.0, "U10": 91.125,
       "U11": 101.25, "U12": 111.375, "U13": 121.5, "U14": 131.625}

_RAW = [
    # U01 钩子（6 刀）——一轮 ASR 实测回填
    ("U01", 0.00, 4.24, "妈", "也不知道孩子会不会喜欢。"),
    ("U01", 4.24, 6.96, "外", "住手。"),
    ("U01", 6.96, 9.04, "妈", "干嘛？我正在包礼物呢。"),
    # U02 吃灰质问链＋光球科普（4 刀）——二轮 ASR 实测回填（2026-12-07）
    ("U02", 0.00, 2.40, "外", "你送了七八个玩具，个个吃灰。"),
    ("U02", 2.40, 5.28, "外", "是玩具的问题，还是你的问题？"),
    ("U02", 5.28, 7.48, "外", "凭这个。孩子每问一句，"),
    ("U02", 7.48, 10.12, "外", "大脑里就亮起一小簇光。"),
    # U03 科普声明＋发球回球掉球（4 刀）——一轮 ASR 实测回填（2.56-7.32 合两句按设计切点 5.0 拆）
    ("U03", 0.00, 2.56, "外", "科普示意，不是医学图像。"),
    ("U03", 2.56, 5.00, "外", "指给你看、问出口，是发球；"),
    ("U03", 5.00, 7.32, "外", "接住、回应，是回球。"),
    ("U03", 7.32, 10.08, "外", "球总掉地上，掉的是再问的意愿。"),
    # U04 妈妈转述＋锚点句（3 刀）——一轮 ASR 实测回填（2.6-7.2 合一句）
    ("U04", 0.00, 2.00, "外", "所以——他到底在问什么？"),
    ("U04", 2.60, 7.20, "妈", "他以前蹲在门口问我：妈妈，月亮为什么跟着我走？"),
    ("U04", 7.40, 10.10, "外", "他要的不是答案，是有人在吗。"),
    # U05 放回二代＋为什么软＋货架（5 刀）——一轮 ASR 实测回填（0-4.6 合两句按 2.0 拆；7.0-10.2 合两句按 8.5 拆）
    ("U05", 0.00, 2.00, "外", "毛绒玩具，人类做了几代。"),
    ("U05", 2.00, 4.60, "外", "软，是孩子最容易靠近的材质。"),
    ("U05", 7.00, 8.50, "外", "一代，给身体。"),
    ("U05", 8.50, 10.12, "外", "二代，给声音。"),
    # U06 自知 beat（5 刀）——一轮 ASR 实测回填
    ("U06", 0.00, 2.00, "外", "存好的歌，不听今天说的话。"),
    ("U06", 3.56, 5.20, "妈", "电池我去年就抠了。"),
    ("U06", 5.20, 6.48, "外", "它们都没坏。"),
    ("U06", 6.48, 7.96, "外", "那为什么都进了箱子？"),
    ("U06", 8.20, 10.12, "妈", "……因为它们接不住孩子说的话。"),
    # U07 拿出三代＋卖点＋先问后答（6 刀）——一轮 ASR 实测回填（0-3.68 合两句按 2.0 拆；3.68-5.96 合两句按 4.9 拆）
    ("U07", 0.00, 2.00, "外", "第三代。接得住话，"),
    ("U07", 2.00, 3.68, "外", "还都记得住。"),
    ("U07", 3.68, 4.90, "妈", "瓦露露，在吗？"),
    ("U07", 4.90, 5.96, "玩", "我在。"),
    ("U07", 5.96, 7.56, "妈", "我今天有点累。"),
    ("U07", 7.56, 10.12, "玩", "那你早点休息。我哪儿也不去。"),
    # U08 妈妈延续＋收旧（5 刀）——五轮 ASR 实测回填（2026-12-07）
    ("U08", 0.00, 2.64, "妈", "……那我明天带他去看月亮，好不好？"),
    ("U08", 2.64, 4.04, "玩", "好。我记下了。"),
    ("U08", 4.04, 6.08, "外", "一代给身体，二代给声音。"),
    ("U08", 8.72, 10.12, "外", "孩子等的是第三样。"),
    # U09 触摸回应＋语音对话（5 刀）——一轮 ASR 实测回填（玩/外句 ASR 分段合并）
    ("U09", 0.00, 2.00, "妈", "你知道我的手在哪吗？"),
    ("U09", 2.00, 4.20, "玩", "在我头顶。再往左，是耳朵。"),
    ("U09", 4.20, 6.40, "外", "不是马达震，是它知道手在哪。"),
    ("U09", 6.40, 7.80, "妈", "我们来玩猜动物吧？"),
    ("U09", 7.80, 10.10, "玩", "好呀，你说特征，我来猜。"),
    # U10 跨次记忆＋边界（5 刀）——一轮 ASR 实测回填（2.04-5.32 合一句）
    ("U10", 0.00, 2.04, "妈", "上次我们说到哪了？"),
    ("U10", 2.04, 5.32, "玩", "月亮。你说明天带他去看月亮。"),
    ("U10", 6.40, 8.32, "外", "它记的是你们之间的小事，"),
    ("U10", 8.56, 9.84, "外", "不是你的隐私。"),
    # U11 睡前故事由玩具讲完（5 刀）——五轮 ASR 实测回填（2026-12-07）
    ("U11", 0.00, 2.00, "妈", "讲个睡前故事吧。"),
    ("U11", 2.00, 5.00, "玩", "好。今天讲月亮跟着谁走。"),
    ("U11", 5.00, 7.00, "玩", "月亮不跟着谁走。"),
    ("U11", 7.00, 9.00, "玩", "它只是在等你抬头。"),
    # U12 品牌口播＋CCC 证书（5 刀）——三轮 ASR 实测回填（2026-12-07；同音误识：瓦鲁鲁→瓦露露、我都会用→我都会应、认监为→认监委）
    ("U12", 0.00, 1.76, "妈", "你叫什么名字，再说一遍。"),
    ("U12", 1.76, 3.44, "玩", "Walulu。"),
    ("U12", 3.44, 4.40, "妈", "瓦露露。"),
    ("U12", 4.40, 7.00, "玩", "怎么叫都是我，我都会应。"),
    ("U12", 7.00, 10.12, "外", "国家3C认证，编号认监委可查。"),
    # U13 红缎带回收＋锚点＋冲突引子（5 刀）——二轮 ASR 词级实测回填（2026-12-07）
    ("U13", 2.30, 3.40, "妈", "礼物可以小。"),
    ("U13", 4.12, 5.84, "妈", "但它得接得住孩子说的话。"),
    # U14 你这台给我吧／想得美＋双12 赠品（5 刀）——三轮 ASR 实测回填（2026-12-07；同音误识：瓦路路→瓦露露、給他→给它）
    ("U14", 0.00, 2.00, "妈", "你这台给我吧。"),
    ("U14", 2.00, 3.00, "外", "想得美。"),
    ("U14", 3.00, 5.00, "妈", "点左下角，看瓦露露怎么接话。"),
    ("U14", 5.00, 8.00, "妈", "双12下单，发卡、头套都送。"),
    ("U14", 8.00, 10.12, "妈", "今晚就给它一个接住的机会。"),
]

SUBS = [(OFF[u] + a, OFF[u] + b, w, t) for (u, a, b, w, t) in _RAW]

# U12 shot5 证书页叠加窗口（v05 设计：shot5 自 6.8s 起至单元末 10.125s；
# ASR/宫格校准后复核）
# U12 shot5 证书页叠加窗口（三轮实测切点 6.917s 起至单元末 10.125s）
CERT_WIN = (OFF["U12"] + 6.917, OFF["U12"] + 10.125)

# ----------------------------------------------------------------------------
# 冻帧补丁（v05 五轮后引入的确定性后期修复）
# H3 在镜头开头有概率性亚秒级缺陷（U08 shot2 玩具脸现小嘴约 0.5s、U11 shot4
# 妈妈嘴微张约 0.5s 并带叠化残影），五轮提示词迭代仍残留。改由后期确定性修复：
# 用镜头内后续干净帧冻结替换缺陷帧（音轨原样保留，总时长不变）。
# 玩具脸本就静止→冻帧不可见；妈妈聆听镜头 0.5s 定格读作反应停顿。
# 格式：(单元, 缺陷起s, 缺陷止s, 干净帧时刻s)
# ----------------------------------------------------------------------------
FREEZE_PATCH = [
    ("U08", 2.583, 3.000, 3.500),   # shot2 首帧玩具小嘴（帧62-71）→ 3.5s 干净帧
    ("U11", 6.166, 6.958, 7.200),   # shot3→shot4 叠化全程残影＋妈妈嘴微张（帧148-166）→ 7.2s 干净帧
]


def apply_freeze_patches():
    for uid, a, b, src_t in FREEZE_PATCH:
        path = UNITS_DIR / ("%s.mp4" % uid)
        raw = UNITS_DIR / "v05_r5_raw" / ("%s_raw.mp4" % uid)
        tmp = UNITS_DIR / ("%s_patched.mp4" % uid)
        raw.parent.mkdir(parents=True, exist_ok=True)
        if not raw.exists():
            import shutil
            shutil.copy2(path, raw)
        png = tmp.with_suffix(".png")
        run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
             "-ss", "%.3f" % src_t, "-i", str(raw),
             "-frames:v", "1", str(png)])
        run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
             "-i", str(raw), "-loop", "1", "-t", "%.3f" % (b - a), "-i", str(png),
             "-filter_complex",
             "[0:v]split=2[va][vb];"
             "[va]trim=duration=%.3f,setpts=PTS-STARTPTS[pre];"
             "[1:v]scale=%d:%d,setsar=1,fps=%d,format=yuv420p,setpts=PTS-STARTPTS[frz];"
             "[vb]trim=start=%.3f,setpts=PTS-STARTPTS[post];"
             "[pre][frz][post]concat=n=3:v=1:a=0[v]" % (a, W, H, FPS, b),
             "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "fast",
             "-crf", "18", "-c:a", "copy", str(tmp)])
        png.unlink(missing_ok=True)
        tmp.replace(path)
        print("freeze patch %s [%.3f-%.3f) <- frame@%.3f" % (uid, a, b, src_t))


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        print(r.stdout[-2000:])
        print(r.stderr[-3000:])
        raise SystemExit("命令失败: %s" % " ".join(cmd[:6]))
    return r


def probe(path):
    r = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries",
         "stream=codec_type,width,height,r_frame_rate,sample_rate,channels",
         "-of", "default=nw=1", str(path)],
        capture_output=True, text=True)
    return r.stdout


def ts(sec):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def write_srt(dest):
    lines = []
    for i, (a, b, who, txt) in enumerate(SUBS, 1):
        lines.append(str(i))
        lines.append("%s --> %s" % (ts(a), ts(b)))
        lines.append("[%s] %s" % (who, txt))
        lines.append("")
    Path(dest).write_text("\n".join(lines), encoding="utf-8")
    print("字幕 -> %s (%d 条)" % (dest, len(SUBS)))


def main():
    no_subs = "--no-subs" in sys.argv
    use_cert = "--cert" in sys.argv
    apply_freeze_patches()
    files = []
    for u in UNITS:
        exact = UNITS_DIR / ("%s.mp4" % u)
        if exact.exists():
            files.append(exact)
            continue
        cand = list(UNITS_DIR.glob("%s_*.mp4" % u))
        if not cand:
            raise SystemExit("缺少单元文件 %s（目录 %s）" % (u, UNITS_DIR))
        files.append(sorted(cand)[-1])

    print("输入单元:")
    for f in files:
        print("  %s  %s" % (f.name, probe(f).replace("\n", " | ")[:120]))

    # ---- 归一化 + concat ----
    n = len(files)
    args = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y"]
    for f in files:
        args += ["-i", str(f)]
    cert_in = -1
    if use_cert:
        if not CERT_PNG.exists():
            raise SystemExit("缺少证书页 %s" % CERT_PNG)
        args += ["-loop", "1", "-t", "%.3f" % CERT_WIN[1], "-i", str(CERT_PNG)]
        cert_in = n
    fc = []
    for i in range(n):
        fc.append(
            "[%d:v]scale=%d:%d:force_original_aspect_ratio=decrease,"
            "pad=%d:%d:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=%d,format=yuv420p[v%d];"
            % (i, W, H, W, H, FPS, i))
        fc.append(
            "[%d:a]aresample=48000,aformat=sample_fmts=fltp:"
            "channel_layouts=stereo[a%d];" % (i, i))
    fc.append("".join("[v%d][a%d]" % (i, i) for i in range(n)))
    fc.append("concat=n=%d:v=1:a=1[vcat][aout];" % n)
    if use_cert:
        # U12 shot5 整幅即证书页特写：真实证书居中插页叠加（高 92%），
        # 四周露出 AI 生成的持纸手与模糊纸边，读作"证书插页"。
        fc.append(
            "[%d:v]scale=-2:%d,format=rgba[cert];" % (cert_in, int(H * 0.92)))
        fc.append(
            "[vcat][cert]overlay=x=(W-w)/2:y=(H-h)/2:"
            "enable='between(t,%.3f,%.3f)'[vout]"
            % (CERT_WIN[0], CERT_WIN[1]))
    else:
        fc.append("[vcat]null[vout]")
    out_mp4 = OUT_DIR / (OUT_NAME + ".mp4")
    args += ["-filter_complex", "".join(fc),
             "-map", "[vout]", "-map", "[aout]",
             "-c:v", "libx264", "-crf", "19", "-preset", "medium",
             "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
             str(out_mp4)]
    print("合成中（%d 单元归一化 + concat%s）..." % (
        n, " + 证书叠加" if use_cert else ""))
    run(args)
    print("成片 -> %s" % out_mp4)

    if not no_subs:
        SRT_DIR.mkdir(parents=True, exist_ok=True)
        write_srt(SRT_DIR / (OUT_NAME + ".srt"))

    # ---- 验收：切镜检测（16:9 用阈值 0.20）----
    r = subprocess.run(
        [FFMPEG, "-hide_banner", "-nostats",
         "-i", str(out_mp4),
         "-vf", "select=gt(scene\\,0.20),showinfo", "-f", "null", "-"],
        capture_output=True, text=True)
    cuts = re.findall(r"pts_time:([0-9.]+)", r.stderr)
    print("\n成片切镜检测(阈值0.20): %d 刀" % len(cuts))
    print("  " + " ".join("%.2f" % float(c) for c in cuts))

    # ---- 验收宫格：每 5 秒一帧（141.75s -> 28 帧 -> 6x5 宫格）----
    run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
         "-i", str(out_mp4),
         "-vf", "fps=1/5,scale=320:-1,tile=6x5", "-frames:v", "1",
         str(QC_DIR / "walulu_main_sheet.jpg")])
    print("宫格 -> %s" % (QC_DIR / "walulu_main_sheet.jpg"))


if __name__ == "__main__":
    main()
