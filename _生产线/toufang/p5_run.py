# -*- coding: utf-8 -*-
"""P5《不用时刻陪》—— 番茄小说对标改编片 H3 提交/回收/合成驱动（独立于 films.py，镜像 p4_run）。

复用 comfy_driver 提交链路与 assemble 工具；项目目录自持 `_对标新片/P5-不用时刻陪/`。
v6 接线裁定（2026-12-14 火娃 15:00 答复＋对标重核纠正，工作流_v2 §9）：
- 对标重核（验收/audit/bench_recheck_8f.jpg）：男＝水管工（白安全帽＋蓝背带工装＋白手套＋
  管钳＋墙水管龙头），女＝撑开透明伞＋粉裙＋手机，场景＝雨后居民巷（白瓷砖房/湿反光路面/
  盆栽/藤）。旧「安全帽叔→骑手R10」误识与「收拢粉折叠伞」自批偏离作废；SCENE_STREET_wide 作废。
- 资产复用强制反问（§9）裁定＝**仅延用产品锁 R3**；C1/C2/场景按对标新生＝
  R11_plumber_turnaround.png / R12_mom_umbrella_turnaround.png / SCENE_RAINLANE_wide.png
  （gpt-image-2.6-sunburst，1536×1024，入库 MD5 与生成件一致）。
- handedness 适配（prompt 层收敛、不重生成 ref）：R12 伞在右手（同对标）、手机左手→
  口播期手机入外套袋、左手做手势、右手撑伞（伞面后倾不遮脸）；R11 管钳 ref 握右手→
  视频里入背带裤胸袋、双手自由做手势。
- v6 范围：仅 U01–U04 视频重生成（submit2 only）；U05 音频/15 句口播/时间轴/SRT/
  实拍插入（S10=11补充3[0.10,1.50] / S11=104936[10.2,11.6]仅降噪）/不调色/无UI 全部不变。
- v5 裁定仍有效：全局不调色；UI 四路 overlay 整层移除（无 app 玩法口播＝无叠画动机）；
  U03 等比 crop（新 U03 烧字幕带有无待 #56 检查后由 p5_mix U03_CROP 开关决定）。
- 4 叙事单元×5s×3镜=12镜 ＋ 2 实拍插入(S10≈1.4s / S11≈1.68s慢放强调) = 14镜13切；
  总≈23.75s（ASR实声定刀窗）。实物产品 65.9% 介入（S10 @15.1875s）作反转手段。
- P5-U05 = 2.8s **音频-only 单元**：S10/S11 两句画外音音轨铺实拍插入，画面丢弃
  （v4 生成件沿用，v6 不重跑；submit2 合并 units.json 时保留旧 U05 条目）。
- C3 台词（S12）H3 原声仅作兜底，后期替换为**固定合成声线**（声线锚 hibernation_10，
  voice_id 首次合成锁定登记），跨视频统一（裁定 v3）。
用法: python p5_run.py emit | submit | submit2 [P5-U01,P5-U02,...] | assemble | all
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
PLUMBER_LOCAL = ASSETS / "R11_plumber_turnaround.png"   # v6 C1（对标水管工新生）
MOM_LOCAL = ASSETS / "R12_mom_umbrella_turnaround.png"  # v6 C2（对标撑透明伞妈新生）
SCENE_LOCAL = ASSETS / "SCENE_RAINLANE_wide.png"        # v6 场景（雨后居民巷新生）
# R3 产品锁＝comfy_driver 默认 REF_WALULU，唯一延用资产（火娃 12-14 15:00 裁定）

STYLE = ("Handheld smartphone-style live-action vertical 9:16 street drama, "
         "overcast soft diffuse daylight just after rain, wet reflective pavement, "
         "shallow depth of field, subtle natural camera drift. ")
MOM = ("a Chinese mother around 32 (Use R1 to preserve her face and look: oval face, "
       "gentle tired warmth, long black hair in a low loose ponytail with face-framing "
       "strands, soft pink midi dress under a light pink open coat); her right hand "
       "holds an OPEN transparent vinyl umbrella (clear canopy, visible metal ribs, "
       "black handle) above her head tilted slightly back so her face and mouth stay "
       "fully visible; her smartphone is put away in her coat pocket and her left hand "
       "is free for small gestures")
PLUMBER = ("a Chinese male plumber around 45 (Use R2 to preserve his face and look: "
           "weathered friendly round face, short black hair with slight gray at the "
           "temples, white safety helmet, blue denim work overalls with shoulder straps "
           "over a navy long-sleeve work shirt, white cotton work gloves); his steel "
           "pipe wrench is tucked into the bib chest pocket so both hands are free for "
           "gestures")
STREET_PHOTO = ("in a narrow residential lane just after rain (Use R4 to preserve the "
                "lane: two-story white-tiled houses, wet reflective asphalt with shallow "
                "puddles, a chrome water faucet and exposed pipe on the left wall at "
                "waist height, potted plants along the wall bases, green vines on the "
                "right wall, lane receding to a soft blurred background)")
STREET_TEXT = ("in a narrow residential lane just after rain between two-story "
               "white-tiled houses, wet reflective asphalt with shallow puddles, a "
               "chrome water faucet and exposed pipe on the left wall, potted plants "
               "along the wall bases and green vines on the right wall, lane receding "
               "to a soft blurred background")
CAT = ("the white plush cat Walulu (Use R3 to preserve its form: round soft white plush "
       "body, small pointed ears, single gray eye patch, fluffy gray tail, two black "
       "button eyes, small pink nose; no mouth, no glowing parts, no blinking; head and "
       "tail may move with small smooth servo motion)")
FRAME = (" Keep the same people, same clothes and same lane across all shots. Frame "
         "faces in the upper two thirds and leave the bottom fifth of the frame clear. "
         "The umbrella canopy stays above and behind her head, never covering her face "
         "or mouth. Render no text, captions, watermarks. ")
# v6 U03 教训链：v6a 台词「毛绒」＋「桌面方向」语境具现化非品牌毛绒熊（右下角桌上）；
# v6b「空桌」指令点名 table 反而召唤回桌子（S9 熊仍在且位置更高 0.62–0.80H）、手机被赶入手。
# v6c：完全不提桌子/手机，只声明巷侧空景＋禁毛绒（场景状态指令，非 ref 吸引，文本可压）。
U03_EMPTY = (" The lane side behind and beside them is only empty wet pavement and house "
             "walls: no table, no furniture, no plush toys, no stuffed animals. No plush "
             "toys or stuffed animals appear anywhere in this unit. ")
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


def SH(no, dur, size, visual, camera, ids, sfx, gaze):
    return dict(no=no, duration_sec=dur, shot_size=size, visual=visual, camera=camera,
                voiceover_ids=["L%s" % i for i in ids], sfx=sfx, transition="硬切", gaze=gaze)


SHOTS = [
    SH(1, 1.7222, "中景双人", "水管工叔侧身朝妈妈，掌心朝上开口；妈妈右手撑开透明伞倾听、左手自然垂放", "固定", [1], "巷景环境声、远车流", "C2"),
    SH(2, 1.7222, "近景", "妈妈眉头微皱坦白疲惫，左手轻摆；叔在画缘点头", "固定", [2], "巷景环境声", "C1"),
    SH(3, 1.7222, "近景", "妈妈右手稳伞、左手一摊质问；叔接话前倾", "固定", [3], "巷景环境声", "C1"),
    SH(4, 1.7222, "中景双人", "叔抬右手食指温和推荐；妈妈左手半抬怀疑", "固定", [4], "巷景环境声", "C2"),
    SH(5, 1.7222, "近景", "妈妈挑眉反问不信；叔在画缘摊掌", "固定", [5], "巷景环境声", "C1"),
    SH(6, 1.7222, "近景", "叔抛出记忆卖点、眼神笃定；妈妈画缘侧耳", "固定", [6], "巷景环境声", "C2"),
    SH(7, 1.7222, "近景", "妈妈升级质疑、嘴角下压；叔不急着反驳", "固定", [7], "巷景环境声", "C1"),
    SH(8, 1.7222, "近景", "叔邀请验证、掌心朝下轻压示意仔细看；妈妈盯住", "固定", [8], "巷景环境声", "C2"),
    SH(9, 1.7222, "近景", "妈妈催促演示、身体前倾盯着；叔侧身让出巷侧空间（v6：空桌指令，无毛绒无物）", "固定", [9], "巷景环境声", "C1"),
    SH(10, 1.4, "实拍微距", "实拍插入：裸手手背逆毛流刮白猫背→灰尾慢摆卷起（源11补充3[0.10,1.50]，逆摸裁定v3：有人手逆摸即可；黄格桌布）", "固定侧机位", [10], "巷景环境声＋画外音", "none"),
    SH(11, 1.68, "实拍近景", "实拍插入：白猫机身喇叭真同期声喵叫（源带背景音_20260512-104936[10.2,11.6]仅降噪，产品滑音窗10.2–10.6/11.0–11.6，红沙发）", "固定", [11], "产品真同期声喵叫（104936仅降噪源音）", "none"),
    SH(12, 1.7222, "产品特写", "AI产品特写：白猫独在浅木桌、猫头舵机小幅抬向画外妈妈、面部闭合无口型；Walulu固定合成声线演绎记忆（裁定v3 P14：标演绎非实证）", "固定", [12], "固定合成声线（后期替换H3兜底原声）", "none"),
    SH(13, 1.7222, "中景双人", "AI中景：叔摊双掌枚举敞开、再竖一指说边界；妈妈左手扶猫背、右手撑开透明伞、白猫在桌右下", "固定", ["13a", "13b"], "巷景环境声", "C2"),
    SH(14, 1.7222, "近景", "妈妈决定行动、嘴角上扬前倾如要去搜", "固定", [14], "巷景环境声、钢琴收束", "camera"),
]

LINES = [dict(id=("L%s" % k), speaker=SPK[k], address=("camera" if k == 14 else ("C3" if k == 12 else ("C2" if SPK[k] == "C1" else "C1"))),
              mood=MOOD[k], text=L[k]) for k in L]

ASSET_REUSE = dict(
    ruling="火娃12-14 15:00 AskUserQuestion答复：仅延用产品锁R3；角色/场景按对标新生（工作流_v2 §9强制反问）",
    reused=["R3_walulu_turnaround.jpg（产品锁，默认跨片延用）"],
    new={"C1": "R11_plumber_turnaround.png", "C2": "R12_mom_umbrella_turnaround.png",
         "scene": "SCENE_RAINLANE_wide.png"},
    model="gpt-image-2.6-sunburst",
    handedness="R12伞右手/手机左手→口播期手机入袋左手手势；R11管钳入胸袋双手自由（prompt层收敛不重生成）")

FILM_P5 = dict(
    key="P5", name="不用时刻陪", dur=23.7467, ratio="9:16", platform="douyin",
    model="minimax-h3", lines=LINES, shots=SHOTS,
    chars=[("C1", "水管工叔", PLUMBER), ("C2", "妈妈", MOM), ("C3", "瓦露露", CAT)],
    scene="雨后居民巷（SCENE_RAINLANE_wide.png：白瓷砖房/湿反光路面/左墙龙头明管/盆栽/右墙藤）",
    asset_reuse=ASSET_REUSE,
    bench=["番茄小说·不用一集一集往下滑·街头问答录屏(20261214115452)"],
    formula="否定默认动作钩子 → 麻烦具象 → 问答乒乓球 → 65.9%实物介入反转(双实拍实证) → 记忆演绎 → 边界 → 行动CTA",
    hook=L[1], cta=L[14],
    notes=[
        "Ⅱ类非同行对标：迁移骨架＝否定钩子＋问答乒乓球＋行动CTA（拆解报告§7）；对标角标UI证据层v5整层移除（本片无app玩法口播＝无叠画动机，火娃12-14裁定）。",
        "v5四整改（火娃12-14）：全局不调色；U03等比crop；实拍轮换S10=11补充3[0.10,1.50]/S11=104936[10.2,11.6]仅降噪；UI四路overlay整层移除。",
        "v6对标重核纠正（bench_recheck_8f.jpg）：男＝水管工、女＝撑开透明伞＋粉裙＋手机、场景＝雨后居民巷；旧「安全帽叔→骑手R10」误识与「收拢粉折叠伞」自批偏离作废。",
        "v6资产复用裁定（火娃12-14 15:00答复）：仅延用产品锁R3；C1/C2/场景按对标新生R11/R12/SCENE_RAINLANE（gpt-image-2.6-sunburst）；handedness适配见asset_reuse。",
        "v6范围：仅U01–U04视频重生成；U05音频/15句口播/时间轴/SRT/实拍插入/不调色/无UI全部不变。",
        "v6 U03教训链：v6a烧字幕带消失但语境具现化非品牌毛绒熊(右下桌上)；v6b空桌指令点名table反召唤回桌(S9熊仍在0.62–0.80H)；v6c不提桌/手机只声明巷侧空景＋禁毛绒＝熊/桌全消、无烧字幕→定稿v6c、U03_CROP=False全帧(zoom景别跳消解)。v6c轻微偏差记录：右缘路人侧脸/领夹麦/手机左手持握(仅U03，街头写实元素，非硬否决)。",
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
             reason="命中来自边界台词「抚摸不用」＋左手扶猫背静态姿态；无触摸过程动作，AI镜可生成"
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
    p += "overall_soundscape: quiet residential lane ambience after rain, distant traffic, " + soundscape_lines + ". "
    p += "No voices other than those listed lines. "
    p += "non_diegetic_music: light warm piano, sparse and unhurried."
    return p


def spk(i, who, off=False):
    if off:
        return ("the %s speaks off-screen as voiceover, his lips not visible, Mandarin line "
                "(S%d) \"%s\"" % (who, i, L[i])) if who == "plumber" else \
               ("the %s speaks off-screen as voiceover, her lips not visible, Mandarin line "
                "(S%d) \"%s\"" % (who, i, L[i]))
    return ("the %s speaks, %s lips moving clearly in sync with the Mandarin line (S%d) "
            "\"%s\"" % (who, "his" if who == "plumber" else "her", i, L[i]))


def build_units(mom_name, plumber_name, scene_name):
    us = []
    # U1 镜1-3 无产品
    s = [
        shot(1, None, "Medium two-shot, %s and %s %s; the plumber turns toward the woman, %s; "
                      "the woman listens, her right hand keeping the open transparent umbrella "
                      "steady above her head, her left hand relaxed at her side."
             % (PLUMBER, MOM, STREET_PHOTO, spk(1, "plumber"))),
        shot(2, 1.667, "Close view of the woman, tired confession, %s, her left hand making a "
                       "small weary gesture; the plumber nods at frame edge." % spk(2, "woman")),
        shot(3, 3.333, "Close view of the woman, impatient challenge, %s, her left hand opening "
                       "in a questioning gesture while her right hand keeps the umbrella steady; "
                       "the plumber leans in to answer." % spk(3, "woman")),
    ]
    us.append(dict(unit_id="P5-U01", duration=5.0, refs=["R1", "R2", "R4"],
                   ref_files={"R1": mom_name, "R2": plumber_name, "R4": scene_name},
                   spoken=[L[i] for i in (1, 2, 3)],
                   prompt=unit_prompt(s, ["(S1) plumber male warm assured", "(S2) woman tired",
                                          "(S3) woman impatient"],
                                      "the plumber says (S1) \"%s\", the woman says (S2) \"%s\", "
                                      "(S3) \"%s\"" % (L[1], L[2], L[3]))))
    # U2 镜4-6 无产品（方案口头命名）
    s = [
        shot(4, None, "Medium two-shot %s; the plumber raises one index finger, gentle "
                      "recommendation, %s; the woman half-raises her left hand, doubtful."
             % (STREET_TEXT, spk(4, "plumber"))),
        shot(5, 1.667, "Close view of the woman, skeptical question, %s; the plumber opens a "
                       "palm at frame edge." % spk(5, "woman")),
        shot(6, 3.333, "Close view of the plumber, assured selling point, %s; the woman tilts "
                       "her ear at frame edge." % spk(6, "plumber")),
    ]
    us.append(dict(unit_id="P5-U02", duration=5.0, refs=["R1", "R2", "R4"],
                   ref_files={"R1": mom_name, "R2": plumber_name, "R4": scene_name},
                   spoken=[L[i] for i in (4, 5, 6)],
                   prompt=unit_prompt(s, ["(S4) plumber male gentle", "(S5) woman skeptical",
                                          "(S6) plumber male assured"],
                                      "the plumber says (S4) \"%s\", the woman asks (S5) \"%s\", "
                                      "the plumber says (S6) \"%s\"" % (L[4], L[5], L[6]))))
    # U3 镜7-9 无产品（质疑升级→邀请验证）
    s = [
        shot(7, None, "Close view of the woman, escalating doubt, %s; the plumber stays calm "
                      "at frame edge." % spk(7, "woman")),
        shot(8, 1.667, "Close view of the plumber, inviting proof, palm pressing down gently, "
                       "%s; the woman stares." % spk(8, "plumber")),
        shot(9, 3.333, "Close view of the woman, urging the demo, leaning forward, %s; the "
                       "plumber steps aside, leaving the lane side open." % spk(9, "woman")),
    ]
    us.append(dict(unit_id="P5-U03", duration=5.0, refs=["R1", "R2", "R4"],
                   ref_files={"R1": mom_name, "R2": plumber_name, "R4": scene_name},
                   spoken=[L[i] for i in (7, 8, 9)],
                   prompt=unit_prompt(s, ["(S7) woman doubtful", "(S8) plumber male inviting",
                                          "(S9) woman urging"],
                                      "the woman says (S7) \"%s\", the plumber says (S8) \"%s\", "
                                      "the woman says (S9) \"%s\"" % (L[7], L[8], L[9]),
                                      frame=FRAME + U03_EMPTY)))
    # U4 镜12-14 产品登场；不喂街景照（v5：无角标，左上不留空）
    s = [
        shot(12, None, "Close-up of %s alone on a small pale wood table, the after-rain lane "
                       "wall softly blurred behind, its head lifting slightly toward the woman "
                       "off-frame through small smooth servo motion; the white plush toy answers "
                       "in its soft childlike synthetic voice from a body speaker, its plush face "
                       "staying soft and closed without any mouth movement: Mandarin line (S12) "
                       "\"%s\"."
             % (CAT, L[12])),
        shot(13, 1.667, "Medium two-shot %s; the plumber opens both palms enumerating, his lips "
                        "moving clearly in sync with the Mandarin line (S13a) \"%s\", then "
                        "raises one finger for the boundary, (S13b) \"%s\"; the woman's left "
                        "hand rests on the cat's back at the lower right, her right hand "
                        "keeping the open transparent umbrella steady."
             % (STREET_TEXT, L["13a"], L["13b"])),
        shot(14, 3.333, "Close view of the woman, delighted then decided, %s, reaching "
                        "slightly forward as if to go search, her right hand keeping the open "
                        "transparent umbrella steady." % spk(14, "woman")),
    ]
    us.append(dict(unit_id="P5-U04", duration=5.0, refs=["R1", "R2", "R3"],
                   ref_files={"R1": mom_name, "R2": plumber_name},
                   spoken=[L[12], L["13a"], L["13b"], L[14]],
                   prompt=unit_prompt(s, ["(S12) plush toy soft childlike synthetic",
                                          "(S13a) plumber male enumerating",
                                          "(S13b) plumber male honest boundary",
                                          "(S14) woman delighted decided"],
                                      "the plush toy says (S12) \"%s\", the plumber says (S13a) "
                                      "\"%s\" and (S13b) \"%s\", the woman says (S14) \"%s\""
                                      % (L[12], L["13a"], L["13b"], L[14]))))
    # U05 音频-only：S10/S11 画外音（画面丢弃，音轨铺实拍插入）
    # v6 不重跑：submit2 合并保留 v4 旧条目；此处 prompt 仅为当前设计记录与未来全量 submit 用。
    s = [
        shot(1, None, "Static empty view of %s, no people in frame; %s."
             % (STREET_TEXT, spk(10, "plumber", off=True))),
        shot(2, 1.4, "Static empty view of the same lane, no people in frame; %s."
             % spk(11, "woman", off=True)),
    ]
    us.append(dict(unit_id="P5-U05", duration=2.8, refs=["R1", "R2"],
                   ref_files={"R1": mom_name, "R2": plumber_name}, audio_only=True,
                   spoken=[L[10], L[11]],
                   prompt=unit_prompt(s, ["(S10) plumber male off-screen assured",
                                          "(S11) woman off-screen delighted"],
                                      "the plumber says off-screen (S10) \"%s\", the woman says "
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
        shots.append("镜%d｜%ss｜%s｜画面：%s｜运镜：%s｜口播：%s｜音效：%s｜转场：硬切" % (
            s["no"], s["duration_sec"], s["shot_size"], s["visual"], s["camera"],
            "、".join(s["voiceover_ids"]), s["sfx"]))
    return "\n".join([
        "【任务】生成一条 23.75 秒竖屏 9:16 带货短视频，投放抖音千川，目标模型 MiniMax H3。",
        "【场景/背景】雨后居民巷：两层白瓷砖民居、湿反光沥青浅水洼、左墙腰高铬水龙头与明管、墙脚盆栽、右墙绿藤、巷道纵深虚化；阴天柔和漫射光。",
        "【人物角色】C1 水管工叔＝白安全帽蓝牛仔背带工装藏青长袖工衫白手套、管钳入胸袋双手自由；C2 妈妈＝鹅蛋脸低松马尾碎发、粉连衣裙浅粉开襟外套、右手撑开透明伞（伞面后倾不遮脸）、手机入袋左手手势；C3 瓦露露＝白绒灰眼斑灰尾粉鼻黑纽扣眼、面部闭合、头尾小幅舵机。",
        "【口播文案】共 %d 句标签，只有引号内的字要念" % len(LINES),
        *lines,
        "【分镜拆解】", *shots,
        "【节奏】语速 %s 字/秒（%d 字/23.75s）；单元字数 %s；句间留半拍。" % (
            st["speed"], st["chars"], st["unit_chars"]),
        "【表演】问答乒乓球：叔笃定温和、妈妈从疲惫质疑到盯着验证再到决定行动；克制对话能量、真实皮肤纹理。",
        "【口齿与发声】字头字尾发全、唇形完整入画不被伞/手遮挡；句尾不收小；标点真停。",
        "【一致性锁定】同一雨后巷：同一妈妈同一水管工同一巷；产品形态锁R3＝唯一延用资产（火娃12-14 15:00裁定）；角色/场景按对标新生R11/R12/SCENE_RAINLANE。",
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
        scene=FILM_P5["scene"],
        asset_reuse=ASSET_REUSE,
        grade="none（v5全局裁定不调色）",
        ui_overlay=False,
        v6_scope="仅U01–U04视频重生成；U05音频/15句口播/时间轴/SRT/实拍插入/不调色/无UI不变",
        voiceover=[dict(id=l["id"], speaker=l["speaker"], address=l["address"],
                        text=l["text"], mood=l["mood"]) for l in LINES],
        shots=[dict(no=s["no"], duration_sec=s["duration_sec"], shot_size=s["shot_size"],
                    visual=s["visual"], camera=s["camera"],
                    voiceover_ids=s["voiceover_ids"], sfx=s["sfx"],
                    transition="cut", gaze=s["gaze"])
               for s in SHOTS],
        inserts=[dict(shot=10, sid="11（补充3）", window=[0.10, 1.50],
                      audio="U05画外音＋环境", note="逆摸f1–f5掌尾根→颈、黄格桌布、1080×1920"),
                 dict(shot=11, sid="带背景音_20260512-104936", window=[10.2, 11.6],
                      audio="真同期声仅降噪", note="滑音窗10.2–10.6/11.0–11.6、红沙发、慢放1.194")],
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
    us = build_units("R12_mom_umbrella_turnaround.png", "R11_plumber_turnaround.png",
                     "SCENE_RAINLANE_wide.png")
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
    mom = D.upload_image(MOM_LOCAL).get("name")
    plumber = D.upload_image(PLUMBER_LOCAL).get("name")
    scene = D.upload_image(SCENE_LOCAL).get("name")
    print("uploaded mom=%s plumber=%s scene=%s" % (mom, plumber, scene))
    us = build_units(mom, plumber, scene)
    (P5 / "units.json").write_text(json.dumps(us, ensure_ascii=False, indent=1), encoding="utf-8")
    for u in us:
        r = D.run_unit(u["unit_id"], u["prompt"], u["duration"], uuid.uuid4().hex,
                       refs=u["refs"], ref_files=u["ref_files"])
        if not (r or {}).get("ok"):
            raise SystemExit("单元 %s 失败：%s" % (u["unit_id"], (r or {}).get("reason")))
        if r.get("record"):
            D.collect_outputs(r["record"], u["unit_id"])
    print("SUBMIT DONE")


def cmd_submit2(only=("P5-U01", "P5-U02", "P5-U03", "P5-U04")):
    """v6：只重跑 only 单元；其余（U05 音频-only）保留 units.json 旧条目＝旧音轨沿用的关键。"""
    mom = D.upload_image(MOM_LOCAL).get("name")
    plumber = D.upload_image(PLUMBER_LOCAL).get("name")
    scene = D.upload_image(SCENE_LOCAL).get("name")
    print("uploaded mom=%s plumber=%s scene=%s" % (mom, plumber, scene))
    fresh = {u["unit_id"]: u for u in build_units(mom, plumber, scene)}
    old = json.loads((P5 / "units.json").read_text(encoding="utf-8"))
    merged = [fresh[o["unit_id"]] if o["unit_id"] in only else o for o in old]
    (P5 / "units.json").write_text(json.dumps(merged, ensure_ascii=False, indent=1),
                                   encoding="utf-8")
    kept = [o["unit_id"] for o in old if o["unit_id"] not in only]
    print("保留旧条目（不重跑）:", ",".join(kept))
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
    """基线concat＝U01–U04（U05音频-only不入时间轴）；插入/声线替换在 p5_mix 完成（v5：无角标、不调色）。"""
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
        only = tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 else (
            "P5-U01", "P5-U02", "P5-U03", "P5-U04")
        cmd_submit2(only)
    if cmd in ("assemble", "all"):
        cmd_assemble()
