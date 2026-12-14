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
- handedness（v7 按对标修正，prompt 层收敛、不重生成 ref）：R12 伞右手（同对标）、
  手机左手持握于胸前贯穿街剧镜（对标妈持手机 beat），仅 S13 入袋扶猫背；R11 管钳入
  背带裤胸袋、reveal 前蹲姿双手白手套修管节（同对标 A 镜）。
- v7 范围（火娃 12-14 16:06 四条指控整改）：仅 U01–U04 视频重生成（submit2 only）；
  U05 音频/15 句口播/时间轴/SRT/不调色/无UI 不变；实拍插入轮换为新源
  （S10=105115[2.6,4.0167]原片静音 / S11=104932去背景音[16.2,17.8667]原速）。
- v7 对标开头密集重核（验收/v7_bench/，0–6s 4fps＋全分辨率单帧）：对标 A 镜 0–6.167s
  ＝**固定全景·水管工蹲姿双手修左墙管节**边修边说，妈妈站立先低头看手机再抬头看他；
  B 6.167–7.833 叔近景＋妈持手机手右入画；C 7.833–12 全景；D 12–13.9 妈反应近景；
  E 13.9–15.833 全景；F 15.833–21.233 叔近景；G 21.233–22.9 反应全景。v6「站着说话开场＋
  手机入袋」作废；v7 蹲姿修理贯穿reveal前全景、手机左手持握贯穿街剧镜（S13 入袋扶猫背）。
- v7 硬缺陷零自批：U03 v6c 右缘复制女人侧脸＋领夹麦＝硬缺陷（火娃推翻 v6「非硬否决」自批）；
  FRAME 全局加「仅两人/无路人/无复制人/无领夹麦无可见麦克风」；自查见缺陷即再重生成。
- v7r4 根因轮：FRAME「leave the bottom fifth clear」＋EMPTY_GROUND 显式要求空地带→流浪猫
  先验填空生态位（U01 跨 r1/r2/r3 三种子稳定；r3 工具箱占左生态位、猫迁右生态位，且工具箱
  与 U02/U03 全景空地构成连续性硬缺陷）。r4 删空需求句、改共享 GROUND_PROPS 正向全覆盖
  占位（叔脚边工具箱＋妈脚边红桶＋中央生态位盘管＋ spare 管节靠墙），U01–U03 同步重生成
  保道具连续；S5 强化双手拧管节静默（对标 C「仍蹲修」）；U04 保留 r2 件（无地面镜）。
- v7r5：r4 自查＝U03✓保留；U01✗猫坐盘管上（占位无效,先验锁定单元开场 establishing 全景,
  U02/U03 中段全景跨轮无猫）→U01 改**膝上中全景地面出画**（U01_ABOVE_KNEES,动作链/时长/
  固定机位不变,景别偏差登记报火娃）；U02✗全镜丢白安全帽＋S5 蹲位漂巷心→单元级 HELMET_KEEP
  正向锁＋S5 拉回左墙双手拧墙上管节。U03 保留 r4、U04 保留 r2。r4 U01/U02 备份＝单元/v7r4_backup/。
- v7r6：r5 U02✓保留（helmet全镜/S5左墙双手/道具连续）；r5 U01✗地面仍入画猫仍在＝根因**铁律②再犯**
  （U01_ABOVE_KNEES 旧版 "no pavement or ground is visible" 负向点名地面反召唤）。r6＝纯正向
  取景句（只写画内:膝上/墙面/龙头/窗/天空）＋**同源裁切墙面构图ref** SCENE_RAINLANE_wallcrop
  （crop=640:640:0:0,地面全出框,继承场景裁定lineage登记派生）双保险,仅重生成 U01。
  r5 U01 备份＝单元/v7r5_backup/。
- v5 裁定仍有效：全局不调色；UI 四路 overlay 整层移除（无 app 玩法口播＝无叠画动机）。
- 4 叙事单元×(2–3镜)=12镜 ＋ 2 实拍插入(S10≈1.4167s / S11≈1.6667s原速) = 14镜13切；
  切点数与 v6 同因「一句一说话人/同镜双声部必拆」铁律（对标 6 切含同镜换说话人，不可照搬）；
  景别/时长/动作按对标 A–G 链重映射（开场全景 2.5s 修理 breath）。总≈23.75s。
  实物产品 65.3% 介入（S10 @15.5s）作反转手段。
- P5-U05 = 2.8s **音频-only 单元**：S10/S11 两句画外音音轨铺实拍插入，画面丢弃
  （v4 生成件沿用，v6 不重跑；submit2 合并 units.json 时保留旧 U05 条目）。
- C3 台词（S12）H3 原声仅作兜底，后期替换为**固定合成声线**（声线锚 hibernation_10，
  voice_id 首次合成锁定登记），跨视频统一（裁定 v3）。
用法: python p5_run.py emit | submit | submit2 [P5-U01,P5-U02,...] | assemble | all
"""
import json
import os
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
# v7r6 同源裁切构图ref（仅U01）：墙面＋龙头＋窗＋盆栽顶、地面全出框（crop=640:640:0:0，
# MD5 68e962843149c0efe796179961e63e9d）；继承火娃12-14 15:00场景裁定 lineage，登记派生非新生。
SCENE_WALL_LOCAL = ASSETS / "SCENE_RAINLANE_wallcrop.png"
# R3 产品锁＝comfy_driver 默认 REF_WALULU，唯一延用资产（火娃 12-14 15:00 裁定）

STYLE = ("Handheld smartphone-style live-action vertical 9:16 street drama, "
         "overcast soft diffuse daylight just after rain, wet reflective pavement, "
         "shallow depth of field, subtle natural camera drift. ")
MOM = ("a Chinese mother around 32 (Use R1 to preserve her face and look: oval face, "
       "gentle tired warmth, long black hair in a low loose ponytail with face-framing "
       "strands, soft pink midi dress under a light pink open coat); her right hand "
       "holds an OPEN transparent vinyl umbrella (clear canopy, visible metal ribs, "
       "black handle) above her head tilted slightly back so her face and mouth stay "
       "fully visible; her left hand holds her smartphone at chest height like the "
       "benchmark street drama, she glances down at it only in the opening beat and "
       "then keeps her eyes on the plumber; small gestures stay around the phone-holding "
       "left hand; only in the final street shot the phone is put away in her coat "
       "pocket so her left hand is free")
# v9：MOM/PLUMBER 共享常量删猫名词（旧「rest on the cat's back」「stands up only after the cat
# appears」注入 U01–U03＝猫先验召唤源，且与 U03_EMPTY 禁毛绒直接矛盾）；U04 s-list 已显式
# 写 STANDING＋phone put away＋hand on cat's back＋CAT 形态，不依赖共享句。
PLUMBER = ("a Chinese male plumber around 45 (Use R2 to preserve his face and look: "
           "weathered friendly round face, short black hair with slight gray at the "
           "temples, white safety helmet, blue denim work overalls with shoulder straps "
           "over a navy long-sleeve work shirt, white cotton work gloves); his steel "
           "pipe wrench is tucked into the bib chest pocket; before the product reveal "
           "he SQUATS on his heels at the left-wall chrome faucet and exposed pipe, "
           "both gloved hands gripping and turning the pipe joint, repairing it while "
           "he talks, head turned toward the woman; he stands up only in the final "
           "street shot after the repair is finished")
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
       "button eyes, small pink nose; the plush surface below the nose is smooth unbroken "
       "white fur with soft closed cheeks, the eyes stay open and static, nothing on the "
       "body glows; head and tail may move with small smooth servo motion)")
# v9：CAT 旧「no mouth」负向点名反召唤口型孔（S12说话帧实证）→改纯正向平滑fur描述（铁律②）。
# v9：U03 妈裙胸领夹麦再现（v7硬缺陷类）→纯正向整衣干净句（不点名mic/clip，铁律②）。
U03_CLEAN = (" Her pink dress bodice shows only plain smooth fabric and a clean round "
             "neckline; her coat front and lapels show only plain smooth pink fabric. ")
FRAME = (" Keep the same people, same clothes and same lane across all shots. Frame "
         "faces in the upper two thirds. "
         "The umbrella canopy stays above and behind her head, never covering her face "
         "or mouth. Exactly two adults appear in every shot: the plumber and the mother, "
         "each appearing once; no passers-by, no bystanders, no duplicated or cloned "
         "people, no extra faces at frame edges. Her coat collar and lapels are plain "
         "smooth pink fabric with nothing attached; his overall bib and shoulder straps "
         "are plain denim with nothing clipped on; the umbrella shaft is a single plain "
         "black rod with only her hand gripping it and a smooth hook handle at its bottom "
         "end. Render no text, captions, watermarks. ")
# v7r2 教训：负向句点名 microphone 反召唤领夹麦/伞杆夹麦（铁律②实证：U01妈领口/U02叔背带/U03伞杆/U04妈胸口）；
# 改纯正向状态描述（ bare lapels / plain denim / plain rod），麦克风名词全删。
# v7r4 根因：FRAME 旧句 "leave the bottom fifth clear"＋EMPTY_GROUND 显式要求空地带，
# 模型先验用流浪猫填空生态位（U01 跨 r1/r2/r3 三种子稳定）；r3 工具箱只占左生态位，猫迁右生态位。
# r4：删空需求句，改共享正向全覆盖占位；同时修 r3 工具箱与 U02/U03 全景空地的连续性硬缺陷
# （同巷同蹲姿全景必须道具一致）。U04 无地面镜不受影响（保留 r2 件）：
GROUND_PROPS = (" On the wet pavement below and between them sit his open black metal toolbox "
                "with wrenches visible inside beside his heel, a red plastic bucket standing "
                "right beside the woman's shoes, and a coiled black rubber hose lying on the "
                "pavement between the toolbox and the bucket; two spare silver pipe sections "
                "lean against the left wall below the faucet. These tools and props fully "
                "occupy the pavement strip between their feet. ")
# v7r5：r4 实证猫先验锁定「单元开场 establishing 全景」（U02/U03 中段全景跨轮无猫），
# 占位道具无效（r4 猫坐盘管上）→唯一剩余杠杆＝地面出画：U01 改膝上中全景（动作链/时长/固定机位不变）。
# v7r6：r5 失败根因＝本句旧版 "no pavement or ground is visible" 负向点名地面反召唤（铁律②再犯）；
# 改纯正向＝只写画内有什么（膝上/墙面/龙头/窗/天空），地面名词全删：
U01_ABOVE_KNEES = (" Every shot of this unit is a thigh-up two-shot against the white-tiled lane "
                   "wall; the bottom frame edge cuts across their thighs; the background shows "
                   "only the white-tiled wall, the chrome faucet and pipe, the window and the "
                   "overcast sky. ")
# r4 U02 全镜丢白安全帽（角色标识硬缺陷,种子漂移）→单元级正向 helmet 锁定句：
HELMET_KEEP = " The plumber wears his white safety helmet on his head in every shot of this unit. "
# v6 U03 教训链：v6a 台词「毛绒」＋「桌面方向」语境具现化非品牌毛绒熊（右下角桌上）；
# v6b「空桌」指令点名 table 反而召唤回桌子（S9 熊仍在且位置更高 0.62–0.80H）、手机被赶入手。
# v6c：完全不提桌子/手机，只声明巷侧空景＋禁毛绒（场景状态指令，非 ref 吸引，文本可压）。
U03_EMPTY = (" The lane side behind them is only empty wet pavement and house "
             "walls: no table, no furniture, no plush toys, no stuffed animals. No plush "
             "toys or stuffed animals appear anywhere in this unit. ")
GUARD = (" No children, no child figures. Ordinary plush toys are treated with respect. "
         "The adults' skin shows real texture and natural pores, restrained conversational "
         "energy. ")
# v9（火娃12-14 19:52「节奏依然很快」根因整改）：v8 只砍字数未砍切点/未加停顿＝观感仍快。
# 对标慢感＝长固定镜头(A6.2/C4.2/F5.4s,全片6切)＋句间呼吸。v9 每单元＝ONE 连续固定长镜、
# 句间半秒 breath、单元内无切→全片6长镜5切≈对标6切；GUARD 追加 relaxed unhurried 节奏句。
LONG_TAKE = (" This unit is ONE continuous fixed take with NO internal camera cut; leave a "
             "natural half-second breath between spoken lines; relaxed, unhurried "
             "conversational rhythm, never rushed. ")

# ---------------------------------------------------------------- 台词（15 句标签 / 14 镜）
# v8（火娃12-14请求51三条整改）：①降节奏至对标口径≈5.9字/s（v7=9.77过快）→总字数232→145、
#   总时长23.75s不变→6.11字/s，单元内字速放宽（旧≥10铁律废止，句尾留breath）；②口播引入APP
#   对应玩法＝L6小程序喂食出游＋L13a亲密度解锁（P10高级指令随亲密度/P15亲密度10级，官方UI录屏
#   首页亲密度卡「提升亲密度解锁更多剧情和奖励喵/Lv.1浅语相安0/50」作实证）；③恢复角落UI叠画
#   证据层（v5一刀切移除＝误判，对标§4角标窗+火娃角落硬约束；解释在窗/反应隐藏乒乓）。
L = {
    1: "陪娃，不用时刻守着。",
    2: "下班陪过家家，累。",
    3: "那怎么办？别又买玩具。",
    4: "换只AI毛绒猫，瓦露露。",
    5: "毛绒能陪娃？不信。",
    6: "小程序里喂食出游，它都懂。",
    7: "毛绒怎么会懂？骗我。",
    8: "仔细看，别眨眼。",
    9: "快演示，我盯着。",
    10: "摸它，它就动。",
    11: "真出声了，好可爱。",
    12: "你说想吃蛋糕，我记得。",
    "13a": "亲密度养高，新动作解锁。",
    "13b": "抚摸不用联网。",
    14: "我这就去搜瓦露露。",
}
SPK = {1: "C1", 2: "C2", 3: "C2", 4: "C1", 5: "C2", 6: "C1", 7: "C2", 8: "C1",
       9: "C2", 10: "C1", 11: "C2", 12: "C3", "13a": "C1", "13b": "C1", 14: "C2"}
MOOD = {1: "过来人的笃定", 2: "疲惫的坦白", 3: "不耐将信将疑", 4: "温和推荐命名", 5: "怀疑反问",
        6: "抛小程序玩法卖点", 7: "升级质疑", 8: "邀请验证", 9: "催促盯着", 10: "画外笃定",
        11: "画外惊喜", 12: "固定合成声线的柔软记忆", "13a": "亲密度解锁枚举", "13b": "清楚边界",
        14: "决定行动"}


def SH(no, dur, size, visual, camera, ids, sfx, gaze):
    return dict(no=no, duration_sec=dur, shot_size=size, visual=visual, camera=camera,
                voiceover_ids=["L%s" % i for i in ids], sfx=sfx, transition="硬切", gaze=gaze)


SHOTS = [
    # v7 对标 A–G 链重映射（验收/v7_bench/）：A 开场固定全景蹲姿修理→B 叔近景＋妈手机手入画→
    # C 全景→D 妈反应近景→E 全景→F 叔近景→G 反应收束。切点数13＝一句一说话人铁律所迫（对标6切含同镜换声部）。
    SH(1, 2.5, "全景双人·固定", "对标A开场：水管工蹲姿在左墙铬龙头明管处、双手白手套握转管节正在修理，边修边转头朝妈妈开口；妈妈站立右手撑开透明伞、左手持手机于胸前，先低头看手机约0.8s再抬头看他倾听", "固定", [1], "巷景环境声、远车流、管节金属轻响", "C2"),
    SH(2, 1.4, "中近景", "妈妈从手机抬头坦白疲惫、眉头微皱，持手机左手小幅度疲摆；叔画缘蹲姿修管不停", "固定", [2], "巷景环境声", "C1"),
    SH(3, 1.2667, "近景", "妈妈不耐质问、持手机左手摊掌；叔画缘前倾接话", "固定", [3], "巷景环境声", "C1"),
    SH(4, 1.625, "近景·蹲高", "对标B：叔蹲高近景抬右手食指温和推荐；妈妈持手机的左手从右画缘入画于胸高", "固定", [4], "巷景环境声", "C2"),
    SH(5, 1.6667, "全景双人·固定", "对标C：回全景，叔蹲姿一手扶管节、妈妈持手机左手半抬挑眉反问不信", "固定", [5], "巷景环境声", "C1"),
    SH(6, 1.875, "近景·蹲高", "叔抛出小程序玩法卖点（喂食/出游口头命名，角标窗segB出游页同屏作证）、眼神笃定；妈妈画缘侧耳", "固定", [6], "巷景环境声", "C2"),
    SH(7, 1.6667, "近景", "对标D反应镜：妈妈升级质疑、嘴角下压；手机仍在左手胸前", "固定", [7], "巷景环境声", "C1"),
    SH(8, 1.7083, "全景双人·固定", "对标E：回全景，叔蹲姿掌心朝下轻压邀请验证、另手扶管节；妈妈手机放低盯住", "固定", [8], "巷景环境声", "C2"),
    SH(9, 1.7917, "近景", "妈妈催促演示、身体前倾盯着；叔画缘侧身让出巷侧空间（空景指令：无毛绒无物）", "固定", [9], "巷景环境声", "C1"),
    SH(10, 1.4167, "实拍近景", "实拍插入：掌压头顶→猫头舵机抬起同镜因果（源带背景音_20260512-105115原片[2.6,4.0167]静音，裁定v4 servo成立；木纹隔断＋金属横杆新场景）", "固定", [10], "巷景环境声＋画外音", "none"),
    SH(11, 1.6667, "实拍中景", "实拍插入：白裙成人抱猫膝上、白猫机身喇叭真同期声（源带背景音_20260512-104932去背景音[16.2,17.8667]原速，产品音16.3–17.9离散短带频谱自证；红沙发仅边缘、白裙主导新构图）", "固定", [11], "产品真同期声（104932去背景音源音）", "none"),
    SH(12, 1.7083, "产品特写", "AI产品特写：白猫独在浅木桌、猫头舵机小幅抬向画外妈妈、面部闭合无口型；Walulu固定合成声线演绎记忆（裁定v3 P14：标演绎非实证；角标窗segD相册明信片同屏作证）", "固定", [12], "固定合成声线（后期替换H3兜底原声）", "none"),
    SH(13, 1.6667, "中景双人", "对标F→揭示后：叔已站起摊双掌枚举亲密度解锁（角标窗segA首页亲密度卡同屏作证）、再竖一指说边界（窗隐藏）；妈妈手机入袋、左手扶猫背、右手撑开透明伞、白猫在桌右下", "固定", ["13a", "13b"], "巷景环境声", "C2"),
    SH(14, 1.7917, "中近景", "对标G反应收束：妈妈决定行动、嘴角上扬前倾如要去搜；叔画缘站姿点头", "固定", [14], "巷景环境声、钢琴收束", "camera"),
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
    scene="雨后居民巷（SCENE_RAINLANE_wide.png：白瓷砖房/湿反光路面/左墙龙头明管/盆栽/右墙藤）；"
          "U01 构图ref＝同源裁切 SCENE_RAINLANE_wallcrop.png（crop=640:640:0:0 墙面+龙头无地面，"
          "MD5 68e962843149c0efe796179961e63e9d，继承12-14 15:00场景裁定lineage派生非新生）",
    asset_reuse=ASSET_REUSE,
    bench=["番茄小说·不用一集一集往下滑·街头问答录屏(20261214115452)"],
    formula="否定默认动作钩子 → 麻烦具象 → 问答乒乓球 → 65.9%实物介入反转(双实拍实证) → 记忆演绎 → 边界 → 行动CTA",
    hook=L[1], cta=L[14],
    notes=[
        "Ⅱ类非同行对标：迁移骨架＝否定钩子＋问答乒乓球＋行动CTA＋角标UI作证（拆解报告§7）。v8恢复角落UI叠画证据层：v5「无玩法口播＝无动机」一刀切移除＝误判（对标§4角标窗＋火娃角落硬约束早已登记）；v8口播引入玩法后动机随迁恢复，解释在窗/反应隐藏乒乓。",
        "v5四整改（火娃12-14）：全局不调色；U03等比crop；实拍轮换S10=11补充3[0.10,1.50]/S11=104936[10.2,11.6]仅降噪；UI四路overlay整层移除。",
        "v6对标重核纠正（bench_recheck_8f.jpg）：男＝水管工、女＝撑开透明伞＋粉裙＋手机、场景＝雨后居民巷；旧「安全帽叔→骑手R10」误识与「收拢粉折叠伞」自批偏离作废。",
        "v6资产复用裁定（火娃12-14 15:00答复）：仅延用产品锁R3；C1/C2/场景按对标新生R11/R12/SCENE_RAINLANE（gpt-image-2.6-sunburst）；handedness适配见asset_reuse。",
        "v6范围：仅U01–U04视频重生成；U05音频/15句口播/时间轴/SRT/实拍插入/不调色/无UI全部不变。",
        "v6 U03教训链：v6a烧字幕带消失但语境具现化非品牌毛绒熊(右下桌上)；v6b空桌指令点名table反召唤回桌(S9熊仍在0.62–0.80H)；v6c不提桌/手机只声明巷侧空景＋禁毛绒＝熊/桌全消、无烧字幕→U03_CROP=False全帧。v6c右缘复制女人侧脸＋领夹麦＝**硬缺陷**（火娃12-14 16:06推翻v6「非硬否决」自批）→v7 FRAME全局仅两人/无路人/无复制人/无领夹麦，重生成自查见缺陷即再重生成。",
        "v7对标开头密集重核（火娃12-14 16:06指控①②整改）：0–6s 4fps＋全分辨率单帧转录＝A镜固定全景蹲姿双手修管节边修边说、妈先低头看手机再抬头；v6站着说话开场/手机入袋/13切快切结构作废；v7景别时长按A–G链重映射（开场全景2.5s修理breath、B叔近景＋妈手机手入画、C/E全景、D/G反应镜），切点13＝一句一说话人铁律所迫非对标6切照搬。",
        "v7实拍主动轮换（火娃12-14 16:06 standing指令：不等指定、不复用同批）：S10=105115[2.6,4.0167]原片静音（掌压头顶→猫头抬同镜因果,裁定v4,木纹隔断新场景）；S11=104932去背景音[16.2,17.8667]原速（产品音16.3–17.9频谱自证,白裙抱猫中景新构图）；旧11补充3/104936/15/094843全部排除。",
        "v7资产继承登记：延用v6已裁定ref集合R11/R12/SCENE_RAINLANE＋R3（出处火娃12-14 15:00答复），本轮不重复反问；handedness按对标修正＝手机左手持握贯穿街剧镜（S13入袋扶猫背）、伞右手不变。",
        "v8降节奏（火娃12-14请求51）：145字/23.75s＝6.11字/s＝对标口径≈5.9（v7=9.77过快）；单元字数30/34/26/39＋音频16，均≤62且≥T×5（旧单元内≥10铁律废止，句尾留breath）；最长句13。",
        "v8玩法引入（请求51③）：L6＝小程序喂食出游（P16）、L13a＝亲密度养高解锁新动作（P10高级指令随亲密度/P15亲密度10级）；实证＝官方UI录屏首页亲密度卡「提升亲密度解锁更多剧情和奖励喵/Lv.1浅语相安0/50」＋出游/相册页，角落叠画同屏作证（不冒充实机、不补拍）。",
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
                "(S%s) \"%s\"" % (who, i, L[i])) if who == "plumber" else \
               ("the %s speaks off-screen as voiceover, her lips not visible, Mandarin line "
                "(S%s) \"%s\"" % (who, i, L[i]))
    return ("the %s speaks, %s lips moving clearly in sync with the Mandarin line (S%s) "
            "\"%s\"" % (who, "his" if who == "plumber" else "her", i, L[i]))


def build_units(mom_name, plumber_name, scene_name):
    us = []
    # U1 镜1-3 无产品（v7：对标A开场蹲姿修理全景2.5s＋妈手机低头→抬头 beat）
    # v9：单一固定长镜（对标A镜6.2s式），句间breath，单元内无切
    s = [
        shot(1, None, "ONE continuous static medium-wide two-shot framed from the thighs up at "
                      "the squatting plumber's chest height, the white-tiled lane wall and "
                      "chrome faucet filling the background, %s and %s %s; the plumber SQUATS "
                      "on his heels at the left-wall chrome faucet and exposed pipe, both "
                      "white-gloved hands gripping and turning the pipe joint, actively "
                      "repairing; he turns his head toward the woman and speaks, %s; after a "
                      "natural half-second breath the woman lifts her eyes from the phone in "
                      "her left hand and speaks, %s, tired; after another half-second breath "
                      "she speaks again, %s, impatient, her phone-holding left hand opening "
                      "palm-up; between her lines the plumber keeps repairing silently; her "
                      "right hand keeps the open transparent umbrella steady above her head "
                      "throughout; she glances down at the phone for the first beat then looks "
                      "up; unhurried pacing, NO camera cut inside this unit."
             % (PLUMBER, MOM, STREET_PHOTO, spk(1, "plumber"), spk(2, "woman"), spk(3, "woman"))),
    ]
    us.append(dict(unit_id="P5-U01", duration=5.0, refs=["R1", "R2", "R4"],
                   ref_files={"R1": mom_name, "R2": plumber_name,
                              "R4": SCENE_WALL_LOCAL.name},  # v7r6 墙面裁切构图ref
                   spoken=[L[i] for i in (1, 2, 3)],
                   prompt=unit_prompt(s, ["(S1) plumber male warm assured", "(S2) woman tired",
                                          "(S3) woman impatient"],
                                      "the plumber says (S1) \"%s\", the woman says (S2) \"%s\", "
                                      "(S3) \"%s\"" % (L[1], L[2], L[3]),
                                      frame=FRAME + U01_ABOVE_KNEES + HELMET_KEEP + LONG_TAKE)))
    # U2 镜4-6 无产品（v7：对标B叔近景＋妈手机手右入画→C全景→叔近景）
    # v9：单一固定长镜（对标C镜4.2s式），句间breath，单元内无切
    s = [
        shot(1, None, "ONE continuous wide static two-shot %s; the plumber keeps squatting "
                      "close against the left wall, both white-gloved hands gripping and "
                      "turning the chrome pipe joint mounted on the left wall, actively "
                      "repairing; he raises one index finger and speaks, %s, gentle "
                      "recommendation naming the product; after a natural half-second breath "
                      "the woman, standing with the open transparent umbrella, her "
                      "phone-holding left hand half-raised, speaks, %s, skeptical; after "
                      "another half-second breath the plumber speaks again, %s, assured, "
                      "naming the mini-program gameplay; the woman tilts her ear and listens "
                      "silently between his lines; unhurried pacing, NO camera cut inside "
                      "this unit."
             % (STREET_TEXT, spk(4, "plumber"), spk(5, "woman"), spk(6, "plumber"))),
    ]
    us.append(dict(unit_id="P5-U02", duration=5.0, refs=["R1", "R2", "R4"],
                   ref_files={"R1": mom_name, "R2": plumber_name, "R4": scene_name},
                   spoken=[L[i] for i in (4, 5, 6)],
                   prompt=unit_prompt(s, ["(S4) plumber male gentle", "(S5) woman skeptical",
                                          "(S6) plumber male assured"],
                                      "the plumber says (S4) \"%s\", the woman asks (S5) \"%s\", "
                                      "the plumber says (S6) \"%s\"" % (L[4], L[5], L[6]),
                                      frame=FRAME + GROUND_PROPS + HELMET_KEEP + LONG_TAKE)))
    # U3 镜7-9 无产品（v9：单一固定长镜，对标D+E合并；仅两人无路人无领夹麦）
    s = [
        shot(1, None, "ONE continuous static medium two-shot %s; the woman stands with the "
                      "open transparent umbrella, smartphone in her left hand at chest "
                      "height; she speaks, %s, escalating doubt; after a natural half-second "
                      "breath the plumber, squatting at the left-wall pipe, his free palm "
                      "pressing down gently inviting proof while the other gloved hand rests "
                      "on the pipe joint, speaks, %s; after another half-second breath the "
                      "woman leans forward and speaks, %s, urging the demo; the plumber stays "
                      "calm and silent between her lines; the lane side behind them is only "
                      "empty wet pavement and house walls; unhurried pacing, NO camera cut "
                      "inside this unit."
             % (STREET_TEXT, spk(7, "woman"), spk(8, "plumber"), spk(9, "woman"))),
    ]
    us.append(dict(unit_id="P5-U03", duration=5.0, refs=["R1", "R2", "R4"],
                   ref_files={"R1": mom_name, "R2": plumber_name, "R4": scene_name},
                   spoken=[L[i] for i in (7, 8, 9)],
                   prompt=unit_prompt(s, ["(S7) woman doubtful", "(S8) plumber male inviting",
                                          "(S9) woman urging"],
                                      "the woman says (S7) \"%s\", the plumber says (S8) \"%s\", "
                                      "the woman says (S9) \"%s\"" % (L[7], L[8], L[9]),
                                      frame=FRAME + U03_EMPTY + GROUND_PROPS + LONG_TAKE
                                      + U03_CLEAN)))
    # U4 镜12-14 产品登场（v9：单一固定长镜，对标F+G合并；猫在桌右下贯穿）
    s = [
        shot(1, None, "ONE continuous static medium two-shot %s; the white plush cat %s sits "
                      "on a small pale wood table at the lower right; first the cat's head "
                      "lifts slightly toward the woman through small smooth servo motion "
                      "while a soft childlike synthetic voice plays from a body speaker inside "
                      "the plush; the cat's face stays completely static and closed like a "
                      "plush photograph, the fur below the nose smooth and unbroken, only the "
                      "head tilts: "
                      "Mandarin line (S12) \"%s\"; after a natural half-second breath the "
                      "plumber, now STANDING beside the table with his repair finished, opens "
                      "both palms and speaks, %s, enumerating; after another half-second "
                      "breath he raises one finger and speaks, %s, honest boundary; after "
                      "another half-second breath the woman, her smartphone put away in her "
                      "coat pocket, her left hand resting on the cat's back, her right hand "
                      "keeping the open transparent umbrella steady, speaks, %s, delighted "
                      "and decided, reaching slightly forward as if to go search; unhurried "
                      "pacing, NO camera cut inside this unit."
             % (STREET_TEXT, CAT, L[12], spk("13a", "plumber"), spk("13b", "plumber"),
                spk(14, "woman"))),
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
                                      % (L[12], L["13a"], L["13b"], L[14]),
                                      frame=FRAME + LONG_TAKE + U03_CLEAN + HELMET_KEEP)))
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
        "【人物角色】C1 水管工叔＝白安全帽蓝牛仔背带工装藏青长袖工衫白手套、管钳入胸袋、reveal前蹲姿双手修左墙管节边修边说、揭示后站起；C2 妈妈＝鹅蛋脸低松马尾碎发、粉连衣裙浅粉开襟外套、右手撑开透明伞（伞面后倾不遮脸）、左手持手机于胸前（开场先低头看手机再抬头）、仅末段街剧镜手机入袋扶猫背；C3 瓦露露＝白绒灰眼斑灰尾粉鼻黑纽扣眼、面部闭合、头尾小幅舵机。每镜仅两人、无路人无复制人、无领夹麦无可见麦克风。",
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
        ui_overlay=True,
        ui_overlay_spec=dict(
            ruling="火娃12-14请求51恢复角落UI叠画（v5一刀切移除＝误判）；对标§4角标窗＋火娃12-14角落硬约束；"
                   "解释在窗/反应隐藏乒乓；UI从不占全屏独立镜头",
            geometry="portrait736x1280角落bottom-left：窗(27,702,226,516)白描边2px等比contain不裁字(w/h偶数)；icon(29,1098,118,118)",
            source="_实拍素材/原始/UI录屏.mp4(官方1080x1920/30fps)cleaned crop+stack去旧烧字幕；等比缩放禁竖切片裁字",
            windows=[dict(phase="icon", line="L4", seg="icon_wordmark"),
                     dict(phase="window", line="L6", seg="segB_trip"),
                     dict(phase="window", line="L8", seg="segA_home"),
                     dict(phase="window", line="L12", seg="segD_album"),
                     dict(phase="window", line="L13a", seg="segA_home"),
                     dict(phase="off", lines=["L5", "L7", "L9", "L10", "L11", "L13b", "L14"])],
            intimacy_evidence="首页亲密度卡「提升亲密度解锁更多剧情和奖励喵/Lv.1浅语相安0/50」(UI录屏t0.3底部,crop去烧字幕带)",
        ),
        v8_scope="口播重写145字降节奏至6.11字/s＋玩法引入(L6小程序/L13a亲密度)＋角落UI叠画恢复；U01–U05全重生成(含U05新音轨)；时间轴/实拍插入/不调色不变",
        voiceover=[dict(id=l["id"], speaker=l["speaker"], address=l["address"],
                        text=l["text"], mood=l["mood"]) for l in LINES],
        shots=[dict(no=s["no"], duration_sec=s["duration_sec"], shot_size=s["shot_size"],
                    visual=s["visual"], camera=s["camera"],
                    voiceover_ids=s["voiceover_ids"], sfx=s["sfx"],
                    transition="cut", gaze=s["gaze"])
               for s in SHOTS],
        inserts=[dict(shot=10, sid="带背景音_20260512-105115", window=[2.6, 4.0167],
                      audio="U05画外音＋环境（源音静音）",
                      note="v7轮换：掌压头顶f2–f4→猫头抬起f1→f3同镜因果(裁定v4)、木纹隔断新场景、720×1280无闸门"),
                 dict(shot=11, sid="带背景音_20260512-104932", window=[16.2, 17.8667],
                      audio="真同期声去背景音版原速",
                      note="v7轮换：产品音16.3–17.9离散短带频谱自证、白裙抱猫膝上中景新构图、slow≈1.0")],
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
    # v8：全片字速对标口径≈5.9（火娃请求51降节奏）；6.11∈[5.5,8]；单元内≥10旧铁律废止→≥T×5
    assert 5.5 <= st["speed"] <= 8, "语速越界(v8对标口径)"
    assert st["max_line"] <= 20, "单句超20字"
    for (uid, ids, d), c in zip(UNIT_MAP, st["unit_chars"]):
        assert c <= 62, "%s 超62字" % uid
        assert c >= d * 5, "%s 低于T×5(v8稀疏)" % uid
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
                       seed=(int(os.environ["P5_SEED"]) if os.environ.get("P5_SEED") else None),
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
