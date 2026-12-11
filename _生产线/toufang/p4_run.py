# -*- coding: utf-8 -*-
"""P4《街头问答》—— 番茄小说对标改编片 H3 提交/回收/合成驱动（独立于 films.py P1/P2/P3）。

复用 comfy_driver 提交链路与 assemble 工具；项目目录自持 `_对标新片/P4-街头问答/`。
接线裁定（自主决断 2026-12-11）：
- 4 单元×5s×3镜=12镜13句（U4 末镜女声两句同说话人合镜）；总20s+后期1.5s实机beat≈21.5s。
- 参考图按 P1B 产品占比教训：无产品登场的单元(U1/U4)喂 R1妈妈+R2骑手+R4街景(不喂R3)；
  有产品登场的单元(U2/U3)喂 R1+R2+R3(产品1/3)，街景用文字描述不喂照片。
- R2 槽位(原外星人)覆盖为骑手 R10；R4 槽位(原teddy)覆盖为街景 SCENE_STREET_wide。
- 稀疏对话语速镜像对标（不套10–15字/s满铺）；口型镜脸嘴入画；镜7/8 画外音唇不可见(后期替换)。
用法: python p4_run.py submit | assemble | all
"""
import json
import re
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
COMFY = ROOT / "_引擎" / ".comfy"
sys.path.insert(0, str(COMFY))
import comfy_driver as D
import assemble as A

P4 = ROOT / "_对标新片" / "P4-街头问答"
D.OUT = P4 / "单元"
D.ARCHIVE = P4 / "02-提示词与提交存档"
A.OUT_DIR = P4 / "成片"
for p in (D.OUT, D.ARCHIVE, A.OUT_DIR, P4 / "字幕", P4 / "验收"):
    p.mkdir(parents=True, exist_ok=True)

D.ASPECT = "9:16 (Portrait Widescreen)"
D.MEGAPIXELS = 0.9
D.MULTIPLE = 32

ASSETS = ROOT / "_公共资产"
RIDER_LOCAL = ASSETS / "R10_rider_turnaround.png"
SCENE_LOCAL = ASSETS / "SCENE_STREET_wide.png"

STYLE = ("Handheld smartphone-style live-action vertical 9:16 street drama, "
         "warm daylight, shallow depth of field, subtle natural camera drift. ")
MOM = ("a Chinese mother (Use R1 to preserve her face and look: oval face, low ponytail, "
       "cream knit sweater)")
RIDER = ("a Chinese male food-delivery rider (Use R2 to preserve his face and look: blue "
         "uniform, black helmet with clear visor, insulated delivery backpack)")
STREET_PHOTO = ("on a sunny cafe sidewalk (Use R4 to preserve the street: wooden outdoor "
                "chairs and tables, glass coffee storefront, brick and green shop fronts "
                "receding, blurred pedestrians far away)")
STREET_TEXT = ("on a sunny cafe sidewalk with wooden outdoor chairs and tables, a glass "
               "coffee storefront and brick and green shop fronts receding, blurred "
               "pedestrians far away")
CAT = ("the white plush cat Walulu (Use R3 to preserve its form: round soft white plush "
       "body, small pointed ears, single gray eye patch, fluffy gray tail, two black "
       "button eyes, small pink nose; no mouth, no glowing parts, no blinking; head and "
       "tail may move with small smooth servo motion)")
FRAME = (" Keep the same people, same clothes and same street across all shots. Frame "
         "faces in the upper two thirds and leave the bottom fifth of the frame clear. "
         "Render no text, captions, watermarks. ")
GUARD = (" No children, no child figures. Ordinary plush toys are treated with respect. "
         "The adults' skin shows real texture and natural pores, restrained conversational "
         "energy. ")


def shot(n, t, body):
    head = "[Shot %d] " % n if t is None else "[Shot %d] At 00:%06.3f " % (n, t)
    return head + body


def unit_prompt(shots, voices, soundscape_lines):
    p = "integrated_multimodal_description: " + STYLE
    p += "".join(shots)
    p += FRAME
    p += "voices appear: " + ", ".join(voices) + ". "
    p += GUARD
    p += "overall_soundscape: street ambience, distant traffic, " + soundscape_lines + ". "
    p += "No voices other than those listed lines. "
    p += "non_diegetic_music: light warm piano, sparse and unhurried."
    return p


L = {
    1: "宝妈你还不知道吧", 2: "陪孩子其实没那么麻烦", 3: "遇到不会的问题答不上来多尴尬",
    4: "不用你硬撑着答", 5: "你说说你有什么招", 6: "用这只WaluluAI毛绒玩具就行了",
    7: "你摸一下它就抬头看你", 8: "上班也能小程序喂它陪它", 9: "百科故事长记忆都接得住",
    10: "触摸指令语音要啥有啥", 11: "聊天要连网络我先说清", 12: "你知道的可真多我这就瞧瞧",
}


def spk(i, who, off=False):
    if off:
        return ("the %s speaks off-screen as voiceover, his lips not visible, Mandarin line "
                "(S%d) \"%s\"" % (who, i, L[i]))
    return ("the %s speaks, %s lips moving clearly in sync with the Mandarin line (S%d) "
            "\"%s\"" % (who, "his" if who == "rider" else "her", i, L[i]))


def build_units(rider_name, scene_name):
    us = []
    # U1 shots1-3 无产品
    s = [
        shot(1, None, "Medium two-shot, %s and %s %s; the rider turns toward the woman, %s. "
                      "The woman listens, curious." % (RIDER, MOM, STREET_PHOTO, spk(1, "rider"))),
        shot(2, 1.667, "Closer two-shot, the rider gestures with one hand, %s; the woman nods "
                       "slightly." % spk(2, "rider")),
        shot(3, 3.333, "Close view of the rider, empathetic emphasis, %s; the woman's brows "
                       "furrow in recognition at frame edge." % spk(3, "rider")),
    ]
    us.append(dict(unit_id="P4-U01", duration=5.0, refs=["R1", "R2", "R4"],
                   ref_files={"R2": rider_name, "R4": scene_name},
                   spoken=[L[i] for i in (1, 2, 3)],
                   prompt=unit_prompt(s, ["(S1) rider male warm confident", "(S2) rider male",
                                          "(S3) rider male empathetic"],
                                      "the rider says (S1) \"%s\", (S2) \"%s\", (S3) \"%s\""
                                      % (L[1], L[2], L[3]))))
    # U2 shots4-6 产品登场(shot6) 不喂场景照
    # v2(12-11火娃反馈)：镜4原「女听+男画外音」语气机位不合理→改过肩静态机位、
    # 骑手本人入画温和宽慰语气口型同步（说话人正脸近景、相机static）。
    s = [
        shot(4, None, "Over-the-shoulder view from behind the woman toward the rider at eye "
                      "level, camera static; the rider speaks in a gentle, reassuring, unhurried "
                      "tone, his face and lips clearly visible, %s; the woman's shoulder and low "
                      "ponytail soft in the foreground, her tension easing."
                      % spk(4, "rider")),
        shot(5, 1.667, "Close view of the woman asking, %s; the rider nods at frame edge."
                      % spk(5, "woman")),
        shot(6, 3.333, "Medium two-shot %s; the rider lifts and holds %s in both hands toward "
                       "the woman, %s." % (STREET_TEXT, CAT, spk(6, "rider"))),
    ]
    us.append(dict(unit_id="P4-U02", duration=5.0, refs=["R1", "R2", "R3"],
                   ref_files={"R2": rider_name},
                   spoken=[L[i] for i in (4, 5, 6)],
                   prompt=unit_prompt(s, ["(S4) rider male gentle reassuring", "(S5) woman curious",
                                          "(S6) rider male confident"],
                                      "the rider says gently (S4) \"%s\", the woman asks "
                                      "(S5) \"%s\", the rider says (S6) \"%s\""
                                      % (L[4], L[5], L[6]))))
    # U3 shots7-9 产品登场(7/8) 不喂场景照; 7/8 画外音(后期替换)
    s = [
        shot(7, None, "Macro close view of a bare hand stroking down over the head of %s; the "
                      "head lifts toward the hand through small smooth servo motion, the gray "
                      "tail sways slowly; %s." % (CAT, spk(7, "rider", off=True))),
        shot(8, 1.667, "Medium two-shot %s; the rider holds a smartphone with its screen toward "
                       "the woman and points at it, %s." % (STREET_TEXT, spk(8, "rider", off=True))),
        shot(9, 3.333, "Close view of the rider, assured, %s; the woman listens impressed at "
                       "frame edge." % spk(9, "rider")),
    ]
    us.append(dict(unit_id="P4-U03", duration=5.0, refs=["R1", "R2", "R3"],
                   ref_files={"R2": rider_name},
                   spoken=[L[i] for i in (7, 8, 9)],
                   prompt=unit_prompt(s, ["(S7) rider male off-screen", "(S8) rider male off-screen",
                                          "(S9) rider male assured"],
                                      "the rider says off-screen (S7) \"%s\", (S8) \"%s\", then "
                                      "(S9) \"%s\"" % (L[7], L[8], L[9]))))
    # U4 shots10-12 无产品
    s = [
        shot(10, None, "Medium two-shot %s; the rider enumerates with open palms, %s; the woman "
                       "listens." % (STREET_TEXT, spk(10, "rider"))),
        shot(11, 1.667, "Close view of the rider, honest and clear boundary tone, %s."
                        % spk(11, "rider")),
        shot(12, 3.333, "Close view of the woman, delighted then decided, %s, reaching slightly "
                        "forward as if to go look." % spk(12, "woman")),
    ]
    # v3r5(12-11)：U4连续四轮烧录字幕→降为3句/3声部(S12+S13合并一句,词全保留)＋去R4街景ref改文字
    us.append(dict(unit_id="P4-U04", duration=5.0, refs=["R1", "R2"],
                   ref_files={"R2": rider_name},
                   spoken=[L[i] for i in (10, 11, 12)],
                   prompt=unit_prompt(s, ["(S10) rider male", "(S11) rider male honest",
                                          "(S12) woman delighted decided"],
                                      "the rider says (S10) \"%s\", (S11) \"%s\". The woman says "
                                      "(S12) \"%s\"" % (L[10], L[11], L[12]))))
    return us


_orig = D.build_graph


def _wrap(prompt_text, duration, unit_id, seed=None, refs=None, ref_files=None):
    g = _orig(prompt_text, duration, unit_id, seed=seed, refs=refs, ref_files=ref_files)
    for key, nid in (("R1", D.N_IMG_MOM), ("R2", D.N_IMG_ALIEN)):
        if (ref_files or {}).get(key):
            g[nid]["inputs"]["image"] = ref_files[key]
    c = g[D.N_COND]["inputs"]
    wired = [k for k in c if k.startswith("ref_images.")]
    assert len(wired) == len(refs), (wired, refs)
    assert len(wired) <= 8
    return g


D.build_graph = _wrap


def cmd_submit():
    rider = D.upload_image(RIDER_LOCAL).get("name")
    scene = D.upload_image(SCENE_LOCAL).get("name")
    print("uploaded rider=%s scene=%s" % (rider, scene))
    us = build_units(rider, scene)
    (P4 / "units.json").write_text(json.dumps(us, ensure_ascii=False, indent=1), encoding="utf-8")
    for u in us:
        r = D.run_unit(u["unit_id"], u["prompt"], u["duration"], uuid.uuid4().hex,
                       refs=u["refs"], ref_files=u["ref_files"])
        if not (r or {}).get("ok"):
            raise SystemExit("单元 %s 失败：%s" % (u["unit_id"], (r or {}).get("reason")))
        if r.get("record"):
            D.collect_outputs(r["record"], u["unit_id"])
    print("SUBMIT DONE")


def cmd_submit2(only=("P4-U02", "P4-U04")):
    """v2 局部重生成：只重跑指定单元，units.json 其余条目原样保留。"""
    rider = D.upload_image(RIDER_LOCAL).get("name")
    scene = D.upload_image(SCENE_LOCAL).get("name")
    print("uploaded rider=%s scene=%s" % (rider, scene))
    fresh = {u["unit_id"]: u for u in build_units(rider, scene)}
    old = json.loads((P4 / "units.json").read_text(encoding="utf-8"))
    merged = [fresh[o["unit_id"]] if o["unit_id"] in only else o for o in old]
    (P4 / "units.json").write_text(json.dumps(merged, ensure_ascii=False, indent=1),
                                   encoding="utf-8")
    for u in merged:
        if u["unit_id"] not in only:
            continue
        r = D.run_unit(u["unit_id"], u["prompt"], u["duration"], uuid.uuid4().hex,
                       refs=u["refs"], ref_files=u["ref_files"])
        if not (r or {}).get("ok"):
            raise SystemExit("单元 %s 失败：%s" % (u["unit_id"], (r or {}).get("reason")))
        if r.get("record"):
            D.collect_outputs(r["record"], u["unit_id"])
    print("SUBMIT2 DONE", ",".join(only))


def _dur(fp):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", str(fp)], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def cmd_assemble():
    us = json.loads((P4 / "units.json").read_text(encoding="utf-8"))
    files = []
    for u in us:
        ex = D.OUT / ("%s.mp4" % u["unit_id"])
        files.append(ex if ex.exists() else sorted(D.OUT.glob("%s_*.mp4" % u["unit_id"]))[-1])
    info = A.probe(files[0])
    W = int(re.search(r"^width=(\d+)", info, re.M).group(1))
    H = int(re.search(r"^height=(\d+)", info, re.M).group(1))
    name = "walulu_P4_9x16"
    args = [A.FFMPEG, "-hide_banner", "-loglevel", "error", "-y"]
    for fp in files:
        args += ["-i", str(fp)]
    fc = []
    for i in range(len(files)):
        fc.append("[%d:v]scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=%d,format=yuv420p[v%d];"
                  % (i, W, H, W, H, A.FPS, i))
        fc.append("[%d:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a%d];" % (i, i))
    fc.append("".join("[v%d][a%d]" % (i, i) for i in range(len(files))))
    fc.append("concat=n=%d:v=1:a=1[vcat][aout];[vcat]null[vout]" % len(files))
    out = A.OUT_DIR / (name + ".mp4")
    args += ["-filter_complex", "".join(fc), "-map", "[vout]", "-map", "[aout]",
             "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(out)]
    A.run(args)
    durs = [_dur(f) for f in files]
    srt, idx, t = [], 1, 0.0
    for u, du in zip(us, durs):
        seg = du / len(u["spoken"])
        for k, line in enumerate(u["spoken"]):
            srt += [str(idx), "%s --> %s" % (A.ts(t + k * seg), A.ts(t + (k + 1) * seg)), line, ""]
            idx += 1
        t += du
    sp = P4 / "字幕" / (name + ".srt")
    sp.write_text("\n".join(srt), encoding="utf-8")

    def cuts(th):
        rr = subprocess.run([A.FFMPEG, "-hide_banner", "-nostats", "-i", str(out),
                             "-vf", "select=gt(scene\\,%s),showinfo" % th, "-f", "null", "-"],
                            capture_output=True, text=True)
        ts = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", rr.stderr)]
        o = []
        for x in ts:
            if not o or x - o[-1] > 0.1:
                o.append(x)
        return o
    c20, c08 = cuts("0.20"), cuts("0.08")
    sheet = P4 / "验收" / (name + "_sheet.jpg")
    A.run([A.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", str(out),
           "-vf", "fps=1/2,scale=240:-1,tile=6x3", "-frames:v", "1", str(sheet)])
    qc = dict(key="P4", width=W, height=H, film_sec=round(_dur(out), 3),
              units=[dict(unit_id=u["unit_id"], chars=sum(len(x) for x in u["spoken"]),
                          sec=round(d, 3), file=f.name) for u, d, f in zip(us, durs, files)],
              cuts_measured=len(c20), cuts_soft=len(c08), cut_times=c20,
              mp4=str(out), srt=str(sp), sheet=str(sheet))
    (P4 / "验收" / "P4_实测QC.json").write_text(json.dumps(qc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ASSEMBLE DONE", out, "cuts", len(c20), len(c08))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("submit", "all"):
        cmd_submit()
    if cmd == "submit2":
        only = tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 else ("P4-U02", "P4-U04")
        cmd_submit2(only)
    if cmd in ("assemble", "all"):
        cmd_assemble()