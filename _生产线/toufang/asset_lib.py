# -*- coding: utf-8 -*-
"""角色 / 产品 / 场景资产库（体系化维护，替代直接挪用 H3 项目资产）。

问题背景：P1 直接复用了「带货内容设计-MinimaxH3」的 R1 妈妈 / R2 外星人参考图。
那套资产是为「外星人科普喜剧」设计的，人物年龄感、表演强度、打光风格都不匹配
千川真实妈妈口播片。资产必须按**对标视频的人物配置**选取，而不是固定套用。

每个资产 = 参考图组（多姿态）＋ 一致性提示词锁 ＋ 适用条件 ＋ 版本记录。
调用方每次生成必须同时拿到「参考图清单」与「一致性锁文本」，两者缺一不可。

用法：
  python asset_lib.py                 # 打印资产清单与缺口
  python asset_lib.py --check         # 校验参考图文件是否齐备
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
import paths as P  # noqa: E402  目录重排后的路径分派
ASSETS = P.ASSETS

# ---------------------------------------------------------------- 产品形态锁
# P1 实测变异（2026-12-09 抽帧比对）：
#   第 1s / 27s  抱在怀里 → 长出前爪与腿，身体从趴卧圆面包变成竖立坐姿
#   第 18s 特写  → 眼睛放大成反光玻璃球，绒毛变长，灰斑面积扩大
#   第 22s 桌面  → 接近参考图（唯一合格镜）
# 根因：原 PROPS 只写 "a soft round white plush body"，没有锁
#   ①有无四肢 ②眼睛直径与材质 ③灰斑面积 ④绒毛长度。
#   模型在「被抱起」语境下按真实猫的先验补出了肢体。
PRODUCT_LOCK = (
    "Use R3 to preserve the exact product identity of the white plush AI companion: "
    "a single seamless loaf-shaped plush body resting on its rounded belly, "
    "the body is one continuous soft oval with a flat underside, "
    "the silhouette has exactly two small pointed ears and one gray tail, "
    "the belly sits flush against the surface it rests on. "
    "The face carries exactly two matte black button eyes, each eye about one sixth "
    "of the face width, flat and non-reflective with no glossy highlight; "
    "one soft-edged gray patch surrounds the eye on the viewer's left, "
    "covering about one fifth of the face; a tiny pink triangular nose sits centered "
    "below the eyes; the face is smooth plush with a closed mouth line. "
    "The fur is short dense plush about three millimeters long, evenly trimmed. "
    "The tail is gray, fluffy, about one third of the body length. "
    "Keep this exact silhouette, eye size, patch area and fur length in every shot, "
    "at every distance, whether the toy rests on a table or is held in arms."
)

# 交互形态锁：只允许产品真实具备的动作，且幅度受限
MOTION_LOCK = (
    "The toy expresses itself only through two small smooth servo motions: "
    "the head tilts up or turns aside by a small angle, and the gray tail sways "
    "slowly from side to side. The plush body itself stays settled and keeps its "
    "loaf shape; the face stays soft and closed at all times. "
    "Its voice comes from a speaker inside the body as a soft childlike synthetic tone. "
    "The toy stays in place on the surface or in the hands that hold it."
)

# ---------------------------------------------------------------- 真实感锁
# P1 实测 AI 感来源（逐项对应提示词出处）：
#   ① STYLE 写了 "Cinematic" → 电影级完美打光＋浅景深＋样板间构图
#   ② EMOTE 要求 "exaggerated sketch-comedy energy, raised brows, widened eyes,
#      open-mouthed gasps" → 表情夸张失真（该模块本为外星人喜剧设计）
#   ③ 参考图本身是灰底棚拍渲染图 → 模型继承渲染质感
#   ④ 没有写皮肤纹理、年龄下限、背景生活痕迹
REALISM_STYLE = (
    "Handheld smartphone footage shot by a family member at home, vertical 9:16, "
    "natural available window light mixed with a warm ceiling lamp, "
    "ordinary domestic interior with lived-in clutter, "
    "the image has mild sensor grain, slightly imperfect focus and natural "
    "handheld micro-movement, colors are ordinary and slightly muted, "
    "the framing is casual and off-center the way a real person holds a phone."
)

REALISM_SKIN = (
    "The woman's skin shows real texture: visible pores on the cheeks and nose, "
    "fine lines at the outer eyes, natural uneven skin tone with slight redness "
    "around the nose, a little shine on the forehead, no smoothing and no beauty filter. "
    "Her expression stays conversational and restrained, the way a person talks "
    "to a friend across a table: small natural mouth movements, relaxed brows, "
    "occasional blink, subtle asymmetry between the two sides of the face."
)

# 2026-12-09 火娃裁定：场景参考图里的插座充电线／茶几杯子／拖鞋／洗衣篮不合理。
# 参考图已换 SCENE-LIVING_wide_v2.jpg，但**文本层还在点名要这些物件**，等于白换。
# 按 H3 硬规则②「否定句名词会被画出」，这里一律改成纯正向计数清单，
# 不写 no mug / no cable / no slippers，而是把台面、墙面、地面各自占满。
REALISM_SCENE = (
    "The room looks genuinely lived in, and the surfaces are inventoried exactly: "
    "the coffee table top holds exactly one black remote control and one small stack "
    "of white mail envelopes, and the rest of the table top is bare light wood; "
    "a folded blanket lies over the sofa arm and the cushions are slightly dented "
    "from use; the wall behind the sofa is plain painted cream plaster; "
    "the floor is bare wood planks; a child's drawing is taped to the wall above the "
    "low wood TV cabinet, which carries exactly one trailing potted plant. "
    "Daylight from the window is uneven and slightly overexposed on one side, "
    "the ceiling lamp adds a warmer patch on the other side, "
    "shadows have soft but visible direction."
)

# ---------------------------------------------------------------- 资产表
# refs 里 pose 用途：turnaround=形态基准；held=被抱姿态；table=桌面姿态；
#                   touch=触摸特写。缺 pose 图是 P1 形态变异的第二个原因。
ASSETS_DEF = {
    # ---- 角色 ----
    "ROLE-MOM-30": dict(
        kind="role", name="妈妈·30岁上下·真实口播型",
        refs=["ROLE-MOM-30_front.jpg", "ROLE-MOM-30_side.jpg"],
        need_refs=["ROLE-MOM-30_front.jpg", "ROLE-MOM-30_side.jpg"],
        lock=(
            "Use R1 to preserve the same woman's face in every shot, and use R2 to "
            "preserve the same woman's three-quarter side profile, jawline and the "
            "nape where her ponytail is tied: a Chinese woman aged thirty to "
            "thirty-two, oval face, inner-double eyelids, slightly rounded cheeks, "
            "fair skin with visible pores and fine lines, no makeup beyond light lip "
            "balm, dark hair in a loose low ponytail with two face-framing strands, "
            "wearing a cream ribbed knit sweater with slightly stretched cuffs, "
            "taupe trousers and brown flat shoes. "
            "Her age reads clearly as early thirties. "
            "Same face, same hair, same clothes from the first shot to the last."
        ),
        # 2026-12-10 火娃复核：B 版产品形态仍变异，A 版全对。
        # 根因＝参考图权重稀释：A/首轮只喂 2 路（妈妈＋产品），产品占 50%；
        # B 喂 4 路（妈妈正面＋妈妈侧面＋产品＋场景照片），产品只占 25%。
        # H3 Ref2VA 逐路做主体保留，非产品主体越多产品注意力越弱，
        # 灰尾这种可分离部件就被重画成独立灰球或垂下的长腿。
        # 故 B 改用「单图人物锁」，参考图配置对齐 A 已验证的 2 路模式。
        lock_solo=(
            "Use R1 to preserve the same woman's face in every shot: a Chinese woman "
            "aged thirty to thirty-two, oval face, inner-double eyelids, slightly "
            "rounded cheeks, fair skin with visible pores and fine lines, no makeup "
            "beyond light lip balm, dark hair in a loose low ponytail with two "
            "face-framing strands, wearing a cream ribbed knit sweater with slightly "
            "stretched cuffs, taupe trousers and brown flat shoes. "
            "Her age reads clearly as early thirties. "
            "Same face, same hair, same clothes from the first shot to the last."
        ),
        fit="单人口播／妈妈自主决策／省妈痛点；对标视频为成年女性单人出镜时选此角",
        status="可用",
        note="2026-12-09 用 sunburst 重出：真实毛孔细纹、读作30出头、低马尾、住家杂物背景；"
             "已弃用 H3 的 R1_mom_turnaround.jpg（棚拍渲染质感、年龄偏大）",
    ),
    "ROLE-MOM-40": dict(
        kind="role", name="妈妈·40岁上下·祖辈同框型",
        refs=[], need_refs=["ROLE-MOM-40_front.jpg", "ROLE-MOM-40_side.jpg"],
        lock="", fit="代际对比／送礼决策；对标视频出现祖辈时选此角",
        status="未建", note="JC-EX-28 代际对比类对标需要",
    ),
    "ROLE-ALIEN": dict(
        kind="role", name="外星人·科普者",
        refs=["R2_alien_turnaround.jpg"], need_refs=[],
        lock=(
            "Use R2 to preserve the silver-gray alien: tall and slender, "
            "a fin-like crest, large dark eyes, smooth matte skin. "
            "Same figure in every shot."
        ),
        fit="仅限「外星人科普」叙事线（H3 项目 v05–v07）；千川换皮线默认不使用",
        status="可用", note="P1 已正确删除该资产接线，此资产保留给原叙事线",
    ),
    "ROLE-KID": dict(
        kind="role", name="孩子·使用者",
        refs=[], need_refs=["ROLE-KID_front.jpg", "ROLE-KID_side.jpg"],
        lock="", fit="仅实拍线可用，且需监护人授权；AI 生成线一律不出儿童形象",
        status="禁用于AI线", note="AI 线孩子只存在于大人口中",
    ),
    # ---- 产品 ----
    "PROD-WALULU": dict(
        kind="product", name="Walulu 白猫·标准形态",
        refs=["R3_walulu_turnaround.jpg", "PROD-WALULU_table.jpg",
              "PROD-WALULU_held.jpg", "PROD-WALULU_touch.jpg"],
        need_refs=["R3_walulu_turnaround.jpg", "PROD-WALULU_table.jpg",
                   "PROD-WALULU_held.jpg", "PROD-WALULU_touch.jpg"],
        lock=PRODUCT_LOCK, motion=MOTION_LOCK,
        fit="全部 Walulu 片；必须按镜头姿态额外喂对应 pose 图",
        status="可用",
        note="2026-12-09 四姿态补齐并逐张核查：loaf 无四肢、哑光布面小黑眼无高光、"
             "灰斑在观看者左侧、闭合嘴缝、短绒。微距图专治『特写眼睛变玻璃球』；"
             "抱姿图专治『一被抱起就长前爪和腿』。原 turnaround 为灰底棚拍图，不再喂",
    ),
    "PROD-WALULU-TOFU": dict(
        kind="product", name="Walulu 黑猫 Tofu", refs=[], need_refs=[],
        lock="", fit="情绪树洞／内向治愈人群", status="未建", note="5个灵魂1个大脑，按人群选角色",
    ),
    # ---- 场景 ----
    "SCENE-LIVING": dict(
        kind="scene", name="客厅·真实住家",
        refs=["SCENE-LIVING_wide_v2.jpg"], need_refs=["SCENE-LIVING_wide_v2.jpg"],
        lock=REALISM_SCENE,
        fit="妈妈口播／亲子陪伴；默认场景",
        status="可用",
        note="2026-12-09 重出：无人空镜，含叠毯/遥控器/信件/半杯茶/充电线/儿童画/拖鞋/洗衣篮，"
             "窗光一侧过曝＋吸顶灯暖斑，与人物图同一间屋",
    ),
    "SCENE-DESK": dict(
        kind="scene", name="工位·上班族", refs=[], need_refs=[],
        lock="", fit="打工人减压（Mochi 灰猫）", status="未建", note="",
    ),
}


# ---------------------------------------------------------------- 槽位装配
# H3 conditioning 只接受 ref_image_1..8 八路。comfy_driver 的槽位节点是固定的
# （364=R1 / 365=R2 / 366=R3 / GEN1=R4 / GEN2=R5），本表把「资产文件名」装进槽位，
# 让 R2 这个原本给外星人的槽位改喂妈妈侧面图 —— 千川换皮线外星人不登场。
POSE = {
    "mom_front": "ROLE-MOM-30_front.jpg",
    "mom_side": "ROLE-MOM-30_side.jpg",
    "table": "PROD-WALULU_table.jpg",
    "held": "PROD-WALULU_held.jpg",
    "touch": "PROD-WALULU_touch.jpg",
    # macro 已作废：火娃 2026-12-09 明令不得拿去垫图，文件移入 assets/_rejected/
    "living": "SCENE-LIVING_wide.jpg",
    "living_v2": "SCENE-LIVING_wide_v2.jpg",
}

# 每个分镜按「产品实际姿态」选主参考图 —— 这是形态变异的直接解法：
# 抱姿镜喂 held（而不是只喂桌面 turnaround 让模型自己脑补被抱的样子）。
P1_POSE = {1: "held", 2: "held", 3: "touch", 4: "table", 5: "table", 6: "held"}


def unit_refs(key, shot_no, variant=None):
    """返回 (ref_keys, ref_files)。槽位键不必连续，build_graph 按键名接节点。

    ⚠ 2026-12-09 21:11 火娃裁定（勿回退）：
      **PROD-WALULU_face_macro.jpg 不得再作垫图**，已从两个版本的链路里彻底移除。
      上一轮把它恒喂 R4，叠加过度形态锁，把猫压成了无脸白团。
      产品基准回到 R3_walulu_turnaround.jpg —— 首轮产品形态本来是好的。

    A 版（首轮基线，只修抱姿镜）：R1=首轮妈妈  R3=产品基准 turnaround
                                  U01/U06 额外加 R4=抱姿实拍图
    B 版（真实感基线）：R1=妈妈正面  R3=产品基准 turnaround
                        U01/U02/U06 额外加 R4=抱姿实拍图

    ⚠ 2026-12-10 火娃复核（勿回退）：B 版原配 4 路（妈妈正面＋妈妈侧面＋产品＋场景照片），
      产品只占 25%，实测灰尾被重画成独立灰球／垂下长腿、身体变圆球、头顶多灰球。
      A 版与首轮只喂 2 路、产品占 50%，六镜全对。
      **参考图路数与非产品主体数量直接决定产品保真度**，故 B 对齐 A 的 2 路模式：
      撤掉妈妈侧面与场景照片（场景靠正向计数文字描述，A 版无场景图也成立），
      抱姿镜补喂抱姿实拍图。真实感由 STYLE/SKIN/SCENE 文字承担，不靠喂照片。
    """
    if key != "P1" or variant is None:
        return None, None
    if variant == "A":
        m = {"R1": "R1_mom_turnaround.jpg", "R3": "R3_walulu_turnaround.jpg"}
        if shot_no in (1, 6):
            m["R4"] = POSE["held"]
        return list(m), m
    m = {"R1": POSE["mom_front"], "R3": "R3_walulu_turnaround.jpg"}
    if shot_no in (1, 2, 6):
        m["R4"] = POSE["held"]
    return list(m), m


def get(aid):
    a = ASSETS_DEF[aid]
    return dict(id=aid, **a)


def bundle(ids):
    """返回一次生成所需的完整资产包：参考图清单 ＋ 拼接好的一致性锁。

    调用方必须把 refs 传给 comfy_driver，把 lock 拼进提示词，两者缺一不可。
    """
    refs, locks, motions, missing = [], [], [], []
    for aid in ids:
        a = ASSETS_DEF[aid]
        for r in a["refs"]:
            if r not in refs:
                refs.append(r)
        if a.get("lock"):
            locks.append(a["lock"])
        if a.get("motion"):
            motions.append(a["motion"])
        for n in a.get("need_refs", []):
            if not (ASSETS / n).exists():
                missing.append("%s:%s" % (aid, n))
    return dict(refs=refs, lock=" ".join(locks), motion=" ".join(motions),
                missing=missing)


def audit():
    rows = []
    for aid, a in ASSETS_DEF.items():
        have = [r for r in a["refs"] if (ASSETS / r).exists()]
        need = [n for n in a.get("need_refs", []) if not (ASSETS / n).exists()]
        rows.append(dict(id=aid, kind=a["kind"], name=a["name"],
                         status=a["status"], have=have, missing=need,
                         fit=a["fit"], note=a.get("note", "")))
    return rows


def main():
    import sys
    rows = audit()
    print("=" * 74)
    print("资产库审计（参考图目录 %s）" % ASSETS)
    for r in rows:
        print("\n[%s] %s  —  %s" % (r["kind"], r["id"], r["name"]))
        print("   状态：%s" % r["status"])
        print("   现有：%s" % (", ".join(r["have"]) or "无"))
        if r["missing"]:
            print("   缺失：%s" % ", ".join(r["missing"]))
        print("   适用：%s" % r["fit"])
        if r["note"]:
            print("   备注：%s" % r["note"])
    if "--check" in sys.argv:
        b = bundle(["ROLE-MOM-30", "PROD-WALULU", "SCENE-LIVING"])
        print("\n" + "=" * 74)
        print("P1 类片资产包：refs=%s" % b["refs"])
        print("缺图 %d 张：%s" % (len(b["missing"]), b["missing"]))
        print("一致性锁长度 %d 字符" % len(b["lock"]))
    (P.REPORT / "资产库审计.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n-> _交付报告/资产库审计.json")


if __name__ == "__main__":
    main()