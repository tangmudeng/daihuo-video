# -*- coding: utf-8 -*-
"""P5《不用时刻陪》—— 番茄小说对标改编片 H3 提交/回收/合成驱动（独立于 films.py，镜像 p4_run）。

复用 comfy_driver 提交链路与 assemble 工具；项目目录自持 `_对标新片/P5-不用时刻陪/`。
接线裁定（2026-12-14，依据火娃当日硬约束与裁定 v3/v4）：
- 4 叙事单元×5s×3镜=12镜 ＋ 2 实拍插入(S10≈1.4s / S11≈1.68s慢放强调) = 14镜13切；总≈23.75s（ASR实声定刀窗）。
  实物产品 65.9% 介入（S10 @15.1875s）作反转手段（跨样本结论 65–75%）。
- P5-U05 = 2.8s **音频-only 单元**：S10/S11 两句画外音由 H3 生成后抽音轨铺实拍插入，
  画面丢弃（P4 镜7/8「画外音后期替换」先例的延伸）。
- **UI 角标＝后期叠画，绝不做全屏独立镜头**（火娃 12-14 原话：「这次的UI展示我希望按照
  对标的视频，在屏幕的某个角落展示，而不是全屏独立镜头去展示」）。窗几何
  (0.05W, 0.05H, 0.20W, 0.60H)；ON reveal起–S13末（≈15.5–21.9，ASR校准），其余 OFF（CTA 反应镜隐藏，
  镜像对标 12–13.9 / 20–22.9 隐藏节奏）。源＝_实拍素材/原始/UI录屏.mp4（1080×1920）
  屏幕区(108,86,875,1747) 中心竖切片 crop=334:1747:378:86 → scale 147:768 → overlay(37,64)。
  四段源窗：S10[2.0,3.4] 猫窝房间 / S11[3.4,5.08] 食物栏 / S12[6.0,7.64] 相册明信片 /
  S13[8.0,9.8] 旅行简介页（避开 1–2s 黄色加载页）。叠画层保真不调色（P4 UI 镜8 先例）。
- 无产品单元(U1/U2/U3)喂 R1妈妈+R2骑手+R4街景；有产品单元(U4)喂 R1+R2+R3，不喂街景照。
- U4 构图左上留空（左 1/4 宽、上 3/5 高）给角标；插入实拍左上 likewise 避主体。
- 妈妈持收拢粉折叠伞（对标撑伞剪影的道具迁移，收拢保口型清晰）；叔＝P4 骑手 R10（安全帽
  劳动者权威感迁移），街景＝P4 SCENE_STREET_wide（系列同街宇宙＝信任资产）。
- C3 台词（S12）H3 原声仅作兜底，后期替换为**固定合成声线**（声线锚 hibernation_10，
  voice_id 首次合成锁定登记），跨视频统一（裁定 v3）。
用法: python p5_run.py emit | submit | submit2 | assemble | all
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

P5 = ROOT / "_对标新片" / "P5-不用时刻陪"
D.OUT = P5 / "单元"
D.ARCHIVE = P5 / "02-提示词与提交存档"
A.OUT_DIR = P5 / "成片"
for p in (D.OUT, D.ARCHIVE, A.OUT_DIR, P5 / "字幕", P5 / "验收"):
    p.mkdir(parents=True, exist_ok=True)

D.ASPECT = "9:16 (Portrait Widescreen)"
D.MEGAPIXELS = 0.9
D.MULTIPLE = 32

ASSETS = ROOT / "_公共资产"
RIDER_LOCAL = ASSETS / "R10_rider_turnaround.png"
SCENE_LOCAL = ASSETS / "SCENE_STREET_wide.png"
UI_SRC = ROOT / "_实拍素材" / "原始" / "UI录屏.mp4"

STYLE = ("Handheld smartphone-style live-action vertical 9:16 street drama, "
         "warm daylight, shallow depth of field, subtle natural camera drift. ")
MOM = ("a Chinese mother (Use R1 to preserve her face and look: oval face, low ponytail, "
       "cream knit sweater); her left hand holds a closed pink folding umbrella low at her "
       "side, tip toward the ground, her right hand free for small gestures")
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
FRAME_U4 = (FRAME + "In this unit keep the upper-left corner region (left quarter of the "
            "width, top three fifths of the height) as empty readable background: faces, "
            "hands and the toy stay in the right two thirds and the lower middle.")
GUARD = (" No children, no child figures. Ordinary plush toys are treated with respect. "
         "The adults' skin shows real texture and natural pores, restrained conversational "
         "energy. ")

# ---------------------------------------------------------------- 台词（15 句标签 / 14 镜）
L = {
    1: "陪娃玩这事，其实不用时刻守在身边。",
    2: "每天下班还得陪过家家，我是真的累。",
    3: "那你说怎么办？别又让我买毛绒玩具。",
    4: "你换只会回应抚摸的AI毛绒猫试试吧。",
    5: "毛绒还能回应人？你别逗我了，不信。",
    6: "它连孩子昨天说过的话都记得住。",
    7: "就一只毛绒怎么会记得？你又骗我。",
    8: "骗没骗你，你仔细看就知道，别眨眼啊。",
    9: "那你快演示啊，我可盯着呢，别拖。",
    10: "摸它它就动，你亲眼看看，不假的。",
    11: "它真出声了，真的好可爱。",
    12: "昨天你说想吃草莓蛋糕，我都记得。",
    "13a": "六十多种行为全敞开。",
    "13b": "聊天要联网，抚摸不用。",
    14: "我这就去搜瓦露露，给娃来一只呀。",
}
SPK = {1: "C1", 2: "C2", 3: "C2", 4: "C1", 5: "C2", 6: "C1", 7: "C2", 8: "C1",
       9: "C2", 10: "C1", 11: "C2", 12: "C3", "13a": "C1", "13b": "C1", 14: "C2"}
MOOD = {1: "过来人的笃定", 2: "疲惫的坦白", 3: "不耐将信将疑", 4: "温和推荐", 5: "怀疑反问",
        6: "抛卖点", 7: "升级质疑", 8: "邀请验证", 9: "催促盯着", 10: "画外笃定",
        11: "画外惊喜", 12: "固定合成声线的柔软记忆", "13a": "敞开枚举", "13b": "清楚边界",
        14: "决定行动"}

OVERLAY_REASON = ("火娃12-14裁定：UI按对标作角落叠画证据层、非全屏独立镜头；真录屏保真不调色"
                  "（P4 UI录屏镜8 R1豁免先例）；叠画在后期overlay完成、不进H3生成内容")


def SH(no, dur, size, visual, camera, ids, sfx, gaze, overlay=None, osrc=None):
    d = dict(no=no, duration_sec=dur, shot_size=size, visual=visual, camera=camera,
             voiceover_ids=["L%s" % i for i in ids], sfx=sfx, transition="硬切", gaze=gaze)
    if overlay:
        d["post_overlay"] = overlay
        d["overlay_reason"] = OVERLAY_REASON
        d["overlay_src"] = osrc
    return d


def _ov(seg, page):
    return ("后期角标叠画：云养宠小程序录屏竖切片小窗(0.05W,0.05H,0.20W,0.60H)，"
            "源UI录屏.mp4 %s %s；白描边2px；保真不调色" % (seg, page))


SHOTS = [
    SH(1, 1.7222, "中景双人", "骑手叔侧身朝妈妈，掌心朝上开口；妈妈收拢粉伞垂在身侧倾听", "固定", [1], "街景环境声、远车流", "C2"),
    SH(2, 1.7222, "近景", "妈妈眉头微皱坦白疲惫，右手轻摆；叔在画缘点头", "固定", [2], "街景环境声", "C1"),
    SH(3, 1.7222, "近景", "妈妈把伞换到左肘、右手一摊质问；叔接话前倾", "固定", [3], "街景环境声", "C1"),
    SH(4, 1.7222, "中景双人", "叔抬右手食指温和推荐；妈妈抱臂怀疑", "固定", [4], "街景环境声", "C2"),
    SH(5, 1.7222, "近景", "妈妈挑眉反问不信；叔在画缘摊掌", "固定", [5], "街景环境声", "C1"),
    SH(6, 1.7222, "近景", "叔抛出记忆卖点、眼神笃定；妈妈画缘侧耳", "固定", [6], "街景环境声", "C2"),
    SH(7, 1.7222, "近景", "妈妈升级质疑、嘴角下压；叔不急着反驳", "固定", [7], "街景环境声", "C1"),
    SH(8, 1.7222, "近景", "叔邀请验证、掌心朝下轻压示意仔细看；妈妈盯住", "固定", [8], "街景环境声", "C2"),
    SH(9, 1.7222, "近景", "妈妈催促演示、身体前倾盯着；叔侧身让出桌面方向", "固定", [9], "街景环境声", "C1"),
    SH(10, 1.4, "实拍微距", "实拍插入：裸手手背逆毛流刮白猫背→灰尾慢摆卷起（源15[1.5,3.1]，逆摸裁定v3：有人手逆摸即可）", "固定侧机位", [10], "街景环境声＋画外音", "none",
       _ov("[2.0,3.4]", "猫窝房间页"), "[2.0,3.4]"),
    SH(11, 1.68, "实拍近景", "实拍插入：白猫机身喇叭真同期声喵叫（源去背景音094843[1.2,2.4]，A级实证，产品滑音0.6–7.3s内）", "固定", [11], "产品真同期声喵叫（A级源音）", "none",
       _ov("[3.4,5.08]", "食物栏弹窗"), "[3.4,5.08]"),
    SH(12, 1.7222, "产品特写", "AI产品特写：白猫独在浅木桌、猫头舵机小幅抬向画外妈妈、面部闭合无口型；Walulu固定合成声线演绎记忆（裁定v3 P14：标演绎非实证）", "固定", [12], "固定合成声线（后期替换H3兜底原声）", "none",
       _ov("[6.0,7.64]", "相册明信片页"), "[6.0,7.64]"),
    SH(13, 1.7222, "中景双人", "AI中景：叔摊双掌枚举敞开、再竖一指说边界；妈妈右手扶猫背、白猫在桌右下；左上留空背景给后期角标", "固定", ["13a", "13b"], "街景环境声", "C2",
       _ov("[8.0,9.8]", "旅行简介页"), "[8.0,9.8]"),
    SH(14, 1.7222, "近景", "妈妈决定行动、嘴角上扬前倾如要去搜；角标隐藏（镜像对标反应镜隐藏）", "固定", [14], "街景环境声、钢琴收束", "camera"),
]

LINES = [dict(id=("L%s" % k), speaker=SPK[k], address=("camera" if k == 14 else ("C3" if k == 12 else ("C2" if SPK[k] == "C1" else "C1"))),
              mood=MOOD[k], text=L[k]) for k in L]

FILM_P5 = dict(
    key="P5", name="不用时刻陪", dur=23.7467, ratio="9:16", platform="douyin",
    model="minimax-h3", lines=LINES, shots=SHOTS,
    chars=[("C1", "骑手叔", RIDER), ("C2", "妈妈", MOM), ("C3", "瓦露露", CAT)],
    bench=["番茄小说·不用一集一集往下滑·街头问答录屏(20261214115452)"],
    formula="否定默认动作钩子 → 麻烦具象 → 问答乒乓球 → 65.9%实物介入反转(双实拍实证) → 记忆演绎 → 边界 → 行动CTA",
    hook=L[1], cta=L[14],
    notes=[
        "Ⅱ类非同行对标：迁移骨架＝否定钩子＋问答乒乓球＋角标UI作证＋行动CTA（拆解报告§7）。",
        "UI角标叠画硬约束（火娃12-14）：角落小窗证据层、非全屏独立镜；ON 15.1875–21.3625，CTA镜OFF。",
        "语速10.06字/s（232字/23.05s），单元字数51/50/50/53＋音频单元28，均≤62且≥T×10。",
        "S12记忆＝裁定v3允许的旁白演绎（固定合成声线），标演绎非实证；实证由S10/S11实拍承担。",
    ],
    ruling_overrides=[
        dict(shot=12, cats=["记忆召回演示", "产品发声对话"], kind="裁定v3",
             reason="裁定v3(12-14)：P14/P15记忆/亲密度允许Walulu旁白演绎、固定合成声线跨视频统一；"
                    "本镜标演绎非实机实证，实机实证由S10逆摸/S11真同期声喵叫实拍插入承担"),
        dict(shot=1, cats=["物理触摸"], kind="设计澄清",
             reason="掌心朝上为说话手势构图、非产品互动；屏上无触摸动作，AI街剧镜可生成"),
        dict(shot=4, cats=["物理触摸"], kind="设计澄清",
             reason="命中来自台词「回应抚摸」口头命名方案；屏上无触摸动作，AI街剧镜可生成"),
        dict(shot=6, cats=["记忆召回演示"], kind="设计澄清",
             reason="记忆卖点口头抛出（台词「记得住」）；屏上无召回演示，实证后置到S12演绎＋S10/S11实拍"),
        dict(shot=7, cats=["记忆召回演示"], kind="设计澄清",
             reason="质疑台词「怎么会记得」命中；屏上无召回演示，AI街剧镜可生成"),
        dict(shot=8, cats=["物理触摸"], kind="设计澄清",
             reason="掌心朝下轻压为邀请手势、非产品互动；屏上无触摸动作，AI街剧镜可生成"),
        dict(shot=13, cats=["物理触摸"], kind="设计澄清",
             reason="命中来自边界台词「抚摸不用」＋扶猫背静态姿态；无触摸过程动作，AI镜可生成"
                    "（扶背静态姿态不构成互动实证需求）"),
    ],
)

# ---------------------------------------------------------------- H3 单元提示词


def shot(n, t, body):
    head = "[Shot %d] " % n if t is None else "[Shot %d] At 00:%06.3f " % (n, t)
    return head + body


def unit_prompt(shots, voices, soundscape_lines, frame=FRAME):
    p = "integrated_multimodal_description: " + STYLE
    p += "".join(shots)
    p += frame
    p += "voices appear: " + ", ".join(voices) + ". "
    p += GUARD
    p += "overall_soundscape: street ambience, distant traffic, " + soundscape_lines + ". "
    p += "No voices other than those listed lines. "
    p += "non_diegetic_music: light warm piano, sparse and unhurried."
    return p


def spk(i, who, off=False):
    if off:
        return ("the %s speaks off-screen as voiceover, his lips not visible, Mandarin line "
                "(S%d) \"%s\"" % (who, i, L[i])) if who == "rider" else \
               ("the %s speaks off-screen as voiceover, her lips not visible, Mandarin line "
                "(S%d) \"%s\"" % (who, i, L[i]))
    return ("the %s speaks, %s lips moving clearly in sync with the Mandarin line (S%d) "
            "\"%s\"" % (who, "his" if who == "rider" else "her", i, L[i]))


def build_units(rider_name, scene_name):
    us = []
    # U1 镜1-3 无产品
    s = [
        shot(1, None, "Medium two-shot, %s and %s %s; the rider turns toward the woman, %s; "
                      "the woman listens with the closed pink umbrella at her side."
             % (RIDER, MOM, STREET_PHOTO, spk(1, "rider"))),
        shot(2, 1.667, "Close view of the woman, tired confession, %s; the rider nods at "
                       "frame edge." % spk(2, "woman")),
        shot(3, 3.333, "Close view of the woman, impatient challenge, %s; the rider leans in "
                       "to answer." % spk(3, "woman")),
    ]
    us.append(dict(unit_id="P5-U01", duration=5.0, refs=["R1", "R2", "R4"],
                   ref_files={"R2": rider_name, "R4": scene_name},
                   spoken=[L[i] for i in (1, 2, 3)],
                   prompt=unit_prompt(s, ["(S1) rider male warm assured", "(S2) woman tired",
                                          "(S3) woman impatient"],
                                      "the rider says (S1) \"%s\", the woman says (S2) \"%s\", "
                                      "(S3) \"%s\"" % (L[1], L[2], L[3]))))
    # U2 镜4-6 无产品（方案口头命名）
    s = [
        shot(4, None, "Medium two-shot %s; the rider raises one index finger, gentle "
                      "recommendation, %s; the woman folds her arms, doubtful."
             % (STREET_TEXT, spk(4, "rider"))),
        shot(5, 1.667, "Close view of the woman, skeptical question, %s; the rider opens a "
                       "palm at frame edge." % spk(5, "woman")),
        shot(6, 3.333, "Close view of the rider, assured selling point, %s; the woman tilts "
                       "her ear at frame edge." % spk(6, "rider")),
    ]
    us.append(dict(unit_id="P5-U02", duration=5.0, refs=["R1", "R2", "R4"],
                   ref_files={"R2": rider_name, "R4": scene_name},
                   spoken=[L[i] for i in (4, 5, 6)],
                   prompt=unit_prompt(s, ["(S4) rider male gentle", "(S5) woman skeptical",
                                          "(S6) rider male assured"],
                                      "the rider says (S4) \"%s\", the woman asks (S5) \"%s\", "
                                      "the rider says (S6) \"%s\"" % (L[4], L[5], L[6]))))
    # U3 镜7-9 无产品（质疑升级→邀请验证）
    s = [
        shot(7, None, "Close view of the woman, escalating doubt, %s; the rider stays calm "
                      "at frame edge." % spk(7, "woman")),
        shot(8, 1.667, "Close view of the rider, inviting proof, palm pressing down gently, "
                       "%s; the woman stares." % spk(8, "rider")),
        shot(9, 3.333, "Close view of the woman, urging the demo, leaning forward, %s; the "
                       "rider steps aside toward the table direction." % spk(9, "woman")),
    ]
    us.append(dict(unit_id="P5-U03", duration=5.0, refs=["R1", "R2", "R4"],
                   ref_files={"R2": rider_name, "R4": scene_name},
                   spoken=[L[i] for i in (7, 8, 9)],
                   prompt=unit_prompt(s, ["(S7) woman doubtful", "(S8) rider male inviting",
                                          "(S9) woman urging"],
                                      "the woman says (S7) \"%s\", the rider says (S8) \"%s\", "
                                      "the woman says (S9) \"%s\"" % (L[7], L[8], L[9]))))
    # U4 镜12-14 产品登场；左上留空给角标；不喂街景照
    s = [
        shot(12, None, "Close-up of %s alone on a pale wood cafe table, its head lifting "
                       "slightly toward the woman off-frame through small smooth servo "
                       "motion; the white plush toy answers in its soft childlike synthetic "
                       "voice from a body speaker, its plush face staying soft and closed "
                       "without any mouth movement: Mandarin line (S12) \"%s\"."
             % (CAT, L[12])),
        shot(13, 1.667, "Medium two-shot %s; the rider opens both palms enumerating, his lips "
                        "moving clearly in sync with the Mandarin line (S13a) \"%s\", then "
                        "raises one finger for the boundary, (S13b) \"%s\"; the woman's right "
                        "hand rests on the cat's back at the lower right."
             % (STREET_TEXT, L["13a"], L["13b"])),
        shot(14, 3.333, "Close view of the woman, delighted then decided, %s, reaching "
                        "slightly forward as if to go search." % spk(14, "woman")),
    ]
    us.append(dict(unit_id="P5-U04", duration=5.0, refs=["R1", "R2", "R3"],
                   ref_files={"R2": rider_name},
                   spoken=[L[12], L["13a"], L["13b"], L[14]],
                   prompt=unit_prompt(s, ["(S12) plush toy soft childlike synthetic",
                                          "(S13a) rider male enumerating",
                                          "(S13b) rider male honest boundary",
                                          "(S14) woman delighted decided"],
                                      "the plush toy says (S12) \"%s\", the rider says (S13a) "
                                      "\"%s\" and (S13b) \"%s\", the woman says (S14) \"%s\""
                                      % (L[12], L["13a"], L["13b"], L[14]), frame=FRAME_U4)))
    # U05 音频-only：S10/S11 画外音（画面丢弃，音轨铺实拍插入）
    s = [
        shot(1, None, "Static empty view of %s, no people in frame; %s."
             % (STREET_TEXT, spk(10, "rider", off=True))),
        shot(2, 1.4, "Static empty view of the same street, no people in frame; %s."
             % spk(11, "woman", off=True)),
    ]
    us.append(dict(unit_id="P5-U05", duration=2.8, refs=["R1", "R2"],
                   ref_files={"R2": rider_name}, audio_only=True,
                   spoken=[L[10], L[11]],
                   prompt=unit_prompt(s, ["(S10) rider male off-screen assured",
                                          "(S11) woman off-screen delighted"],
                                      "the rider says off-screen (S10) \"%s\", the woman says "
                                      "off-screen (S11) \"%s\"" % (L[10], L[11]))))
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

# ---------------------------------------------------------------- 形态A / 形态B / 断言


def cn_len(s):
    return len([c for c in s if not c.isspace()])


UNIT_MAP = [("P5-U01", [1, 2, 3], 5.0), ("P5-U02", [4, 5, 6], 5.0),
            ("P5-U03", [7, 8, 9], 5.0), ("P5-U04", [12, "13a", "13b", 14], 5.0),
            ("P5-U05", [10, 11], 2.8)]


def stats():
    total = sum(cn_len(x) for x in L.values())
    return dict(chars=total, dur=23.7467, speed=round(total / 23.7467, 2),
                max_line=max(cn_len(x) for x in L.values()),
                unit_chars=[sum(cn_len(L[i]) for i in ids) for _, ids, _ in UNIT_MAP],
                unit_durs=[d for _, _, d in UNIT_MAP])


def form_a():
    st = stats()
    vl = {"C1": "音色 清亮笃定的成年男声", "C2": "音色 温和偏哑的成年女声",
          "C3": "音色 固定合成声线（声线锚hibernation_10，跨视频统一）"}
    lines = []
    for l in LINES:
        lines.append("%s｜%s → %s｜%s｜语气 %s" % (l["id"], l["speaker"], l["address"],
                                                 vl[l["speaker"]], l["mood"]))
        lines.append('口播文案："%s"' % l["text"])
    shots = []
    for s in SHOTS:
        shots.append("镜%d｜%ss｜%s｜画面：%s｜运镜：%s｜口播：%s｜音效：%s｜转场：硬切%s" % (
            s["no"], s["duration_sec"], s["shot_size"], s["visual"], s["camera"],
            "、".join(s["voiceover_ids"]), s["sfx"],
            ("｜角标叠画：" + s["post_overlay"]) if s.get("post_overlay") else ""))
    return "\n".join([
        "【任务】生成一条 23.75 秒竖屏 9:16 带货短视频，投放抖音千川，目标模型 MiniMax H3。",
        "【场景/背景】晴天咖啡街人行道，木外摆桌椅、玻璃咖啡门面、砖绿店招纵深、远处虚化行人；暖日光。",
        "【人物角色】C1 骑手叔＝蓝制服黑盔清 visor 外卖背包；C2 妈妈＝鹅蛋脸低马尾米白针织衫、左手收拢粉折叠伞；C3 瓦露露＝白绒灰眼斑灰尾粉鼻黑纽扣眼、面部闭合、头尾小幅舵机。",
        "【口播文案】共 %d 句标签，只有引号内的字要念" % len(LINES),
        *lines,
        "【分镜拆解】", *shots,
        "【节奏】语速 %s 字/秒（%d 字/23.75s）；单元字数 %s；句间留半拍。" % (
            st["speed"], st["chars"], st["unit_chars"]),
        "【表演】问答乒乓球：叔笃定温和、妈妈从疲惫质疑到盯着验证再到决定行动；克制对话能量、真实皮肤纹理。",
        "【口齿与发声】字头字尾发全、唇形完整入画不被伞/手遮挡；句尾不收小；标点真停。",
        "【一致性锁定】同P4街景宇宙：同一妈妈同一骑手同一街；产品形态锁R3；U4左上留空给角标。",
        "【UI角标｜后期叠画非生成】窗(0.05W,0.05H,0.20W,0.60H)；ON 15.1875–21.3625；源UI录屏四段竖切片；CTA镜OFF；绝不做全屏独立镜头。",
        "【CTA】口播落到「%s」。" % L[14],
        "【画面文字】画面只有人与物，干净；不写字幕/贴片/价格/AI字样。",
        "【负面提示词】画面撕裂、人物变形、多手多指、文字乱码。",
    ])


def form_b():
    st = stats()
    return dict(
        title="Walulu《不用时刻陪》｜%s" % FILM_P5["formula"],
        platform="douyin", video_model="minimax-h3", total_duration_sec=23.7467,
        aspect_ratio="9:16", chars_per_sec=st["speed"], voiceover_chars=st["chars"],
        benchmark_type="Ⅱ类·非同行（番茄小说街头问答）",
        ui_overlay=dict(mode="corner_pip_not_fullscreen",
                        window=[0.05, 0.05, 0.20, 0.60], on=[15.1875, 21.3625],
                        source=str(UI_SRC), crop="334:1747:378:86", scale="147:768",
                        overlay_xy=[37, 64], border="white 2px", grade="保真不调色",
                        segments=[dict(shot=s["no"], src=s["overlay_src"])
                                  for s in SHOTS if s.get("overlay_src")],
                        ruling="火娃12-14：角落叠画证据层、非全屏独立镜头"),
        voiceover=[dict(id=l["id"], speaker=l["speaker"], address=l["address"],
                        text=l["text"], mood=l["mood"]) for l in LINES],
        shots=[dict(no=s["no"], duration_sec=s["duration_sec"], shot_size=s["shot_size"],
                    visual=s["visual"], camera=s["camera"],
                    voiceover_ids=s["voiceover_ids"], sfx=s["sfx"],
                    transition="cut", gaze=s["gaze"],
                    **({"post_overlay": s["post_overlay"],
                        "overlay_reason": s["overlay_reason"]} if s.get("post_overlay") else {}))
               for s in SHOTS],
        inserts=[dict(shot=10, sid="15", window=[1.5, 3.1], audio="U05画外音＋环境"),
                 dict(shot=11, sid="带背景音_20260512-094843", window=[1.2, 2.4],
                      audio="A级真同期声（去背景音版）")],
        ruling_overrides=FILM_P5["ruling_overrides"],
        negative_prompt="画面撕裂、人物变形、多手多指、文字乱码",
    )


def cmd_emit():
    st = stats()
    sd = P5 / "01-脚本与分镜"
    (sd / "P5_gate_film.json").write_text(json.dumps(FILM_P5, ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    (sd / "P5_形态A.txt").write_text(form_a(), encoding="utf-8")
    (sd / "P5_形态B.json").write_text(json.dumps(form_b(), ensure_ascii=False, indent=1),
                                     encoding="utf-8")
    us = build_units("R10_rider_turnaround.png", "SCENE_STREET_wide.png")
    (sd / "P5_H3单元.json").write_text(json.dumps(us, ensure_ascii=False, indent=1),
                                      encoding="utf-8")
    print("P5 %d字 / %.2f字每秒 / 最长句%d / 单元字数%s / 单元时长%s" % (
        st["chars"], st["speed"], st["max_line"], st["unit_chars"], st["unit_durs"]))
    assert 6 <= st["speed"] <= 15, "语速越界"  # 稀疏镜像口径(P4先例5.9字/s)；单元内仍≥10
    assert st["max_line"] <= 20, "单句超20字"
    for (uid, ids, d), c in zip(UNIT_MAP, st["unit_chars"]):
        assert c <= 62, "%s 超62字" % uid
        assert c >= d * 10, "%s 低于T×10" % uid
    assert abs(4 * 5.1666667 + 1.4 + 1.68 - 23.7467) < 0.01, "时间轴不齐"
    print("EMIT DONE 基线断言通过")


def cmd_submit():
    rider = D.upload_image(RIDER_LOCAL).get("name")
    scene = D.upload_image(SCENE_LOCAL).get("name")
    print("uploaded rider=%s scene=%s" % (rider, scene))
    us = build_units(rider, scene)
    (P5 / "units.json").write_text(json.dumps(us, ensure_ascii=False, indent=1), encoding="utf-8")
    for u in us:
        r = D.run_unit(u["unit_id"], u["prompt"], u["duration"], uuid.uuid4().hex,
                       refs=u["refs"], ref_files=u["ref_files"])
        if not (r or {}).get("ok"):
            raise SystemExit("单元 %s 失败：%s" % (u["unit_id"], (r or {}).get("reason")))
        if r.get("record"):
            D.collect_outputs(r["record"], u["unit_id"])
    print("SUBMIT DONE")


def cmd_submit2(only=("P5-U04",)):
    rider = D.upload_image(RIDER_LOCAL).get("name")
    scene = D.upload_image(SCENE_LOCAL).get("name")
    fresh = {u["unit_id"]: u for u in build_units(rider, scene)}
    old = json.loads((P5 / "units.json").read_text(encoding="utf-8"))
    merged = [fresh[o["unit_id"]] if o["unit_id"] in only else o for o in old]
    (P5 / "units.json").write_text(json.dumps(merged, ensure_ascii=False, indent=1),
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
    """基线concat＝U01–U04（U05音频-only不入时间轴）；插入/角标/声线替换在 p5_mix 完成。"""
    us = json.loads((P5 / "units.json").read_text(encoding="utf-8"))
    us = [u for u in us if not u.get("audio_only")]
    files = []
    for u in us:
        ex = D.OUT / ("%s.mp4" % u["unit_id"])
        files.append(ex if ex.exists() else sorted(D.OUT.glob("%s_*.mp4" % u["unit_id"]))[-1])
    info = A.probe(files[0])
    W = int(re.search(r"^width=(\d+)", info, re.M).group(1))
    H = int(re.search(r"^height=(\d+)", info, re.M).group(1))
    name = "walulu_P5_base"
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
    print("ASSEMBLE DONE", out, "dur", round(_dur(out), 3))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "emit"
    if cmd == "emit":
        cmd_emit()
    if cmd in ("submit", "all"):
        cmd_submit()
    if cmd == "submit2":
        only = tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 else ("P5-U04",)
        cmd_submit2(only)
    if cmd in ("assemble", "all"):
        cmd_assemble()