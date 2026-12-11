# -*- coding: utf-8 -*-
"""两轴筛选（重做版）：D轴＝投放数据表现，C轴＝内容本身质量。

火娃 2026-12-08 裁定：
  * 判据只有两个——投放数据表现 + 内容本身质量；**不看制作方式**。
  * 时长缺失只标注待补，**不作排除条件**（旧 <=30s 过滤曾静默削掉 62% 候选池）。
  * 不以「设备能力未知」作阻塞；产品事实以 walulu-product-play skills 原文为准。

与旧 select_schedule 的关系：复用其 SOURCE_META / SPEND_ORD / CAT_TIER / parse_extra
等口径常量，**不沿用**其五高混算总分与硬门槛（那套把估算 GMV 与真值互动混算）。
本模块 D 轴严格按源内口径归一，C 轴独立打分，两轴等权合成。
"""
import json
import math
import re
import sqlite3
import statistics
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
import paths as P  # noqa: E402  目录重排后的路径分派
QC = P.LIB
sys.path.insert(0, str(QC))
import select_schedule as SS  # noqa: E402  复用口径常量，不重写

OUT = P.SEL
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- D 轴口径
# 每个来源只用它自己有的字段，源内归一，绝不跨口径混算。
D_SPEC = {
    "jichuang_inspiration": {
        "label": "即创·真投流百分比",
        "conf": 0.95,
        "fields": "ctr / cvr / 3s完播 / 消耗档位",
        "note": "唯一同时给点击率与转化率真百分比的通道；消耗<500 为小样本，×0.75 折扣",
    },
    "compass_rank": {
        "label": "罗盘·单视频成交归因",
        "conf": 0.90,
        "fields": "单视频支付金额区间 / 成交人数 / 人数口径点击率",
        "note": "全平台唯一单视频级成交归因；金额是区间非精确值；无生态四项",
    },
    "chanmama_commerce": {
        "label": "蝉妈妈·估算成交＋真值互动",
        "conf": 0.70,
        "fields": "GMV区间与指数 / 赞 / 分享 / 评论 / 预估曝光",
        "note": "GMV 是第三方估算区间，play_cnt 是预估曝光，转发恒0须取分享数；整源×0.70",
    },
    "qianchuan_backend": {
        "label": "千川·自然流量榜归一化分",
        "conf": 0.60,
        "fields": "点击率分 / 成交分 / 热度飙升分 ＋ 播放赞评转真值",
        "note": "榜单原文是「爆款内容榜(自然流量)」，分数是归一化「分」不是百分比或金额；×0.60",
    },
    "douyin_billboard_ae": {
        "label": "AE·陈旧入榜快照",
        "conf": 0.50,
        "fields": "入榜时点播放 / 赞 / 分享 / 评论",
        "note": "快照非当前累计，无任何转化数据；×0.50，只作内容样本不作爆款证据",
    },
    "yuntu_idea": {
        "label": "云图·卖点公式聚合级",
        "conf": 0.0,
        "fields": "公式级 CTR / 平均消耗 / 八大人群",
        "note": "聚合级不是单条素材，D轴记0并隔离到策略参照，不参与素材排序",
    },
}


def _g(row, key, default=None):
    v = row.get(key)
    return default if v in (None, "") else v


def _num(v):
    try:
        f = float(v)
        return f if f == f else None
    except (TypeError, ValueError):
        return None


def _norm(vals):
    """源内 min-max（log 压缩长尾），返回 dict id->0..1。"""
    xs = [v for v in vals if v is not None and v > 0]
    if not xs:
        return {}
    lo, hi = min(xs), max(xs)
    if hi <= lo:
        return {i: 0.6 for i, v in enumerate(vals) if v}
    out = {}
    for i, v in enumerate(vals):
        if v is None or v <= 0:
            continue
        out[i] = (math.log(v) - math.log(lo)) / (math.log(hi) - math.log(lo))
    return out


GMV_BAND = {
    "0": 0.0, "0~250": 125.0, "250~500": 375.0, "500~1000": 750.0,
    "1000~2500": 1750.0, "2500~5000": 3750.0, "5000~1w": 7500.0,
    "1w~2.5w": 17500.0, "2.5w~5w": 37500.0, "5w~10w": 75000.0,
    "10w~25w": 175000.0, "25w~50w": 375000.0, "50w~100w": 750000.0,
    "100w+": 1500000.0,
}


def gmv_mid(band):
    if not band:
        return None
    b = str(band).strip()
    if b in GMV_BAND:
        return GMV_BAND[b]
    m = re.findall(r"[\d.]+", b.replace(",", ""))
    if not m:
        return None
    nums = [float(x) for x in m]
    if "万" in b:
        nums = [n * 10000 for n in nums]
    return sum(nums) / len(nums)


def d_axis(rows):
    """返回 {material_id: (score0-100, evidence[list], caveat[str])}。"""
    by_src = {}
    for r in rows:
        by_src.setdefault(r["source"], []).append(r)
    res = {}
    for src, group in by_src.items():
        spec = D_SPEC.get(src)
        if spec is None:
            for r in group:
                res[r["material_id"]] = (
                    0.0, ["本地基准/人工补录条目：无平台投放数据，D轴记0，只按内容质量轴评判"],
                    "非平台采集通道，不参与投放数据排序")
            continue
        if spec["conf"] == 0:
            for r in group:
                res[r["material_id"]] = (
                    0.0, ["策略参照通道：公式聚合级，不是单条素材"], spec["note"])
            continue
        ex = [SS.parse_extra(r) for r in group]
        # 各源自己的转化代理
        conv, reach, eco = [], [], []
        for r, e in zip(group, ex):
            if src == "jichuang_inspiration":
                cv = _num(r.get("cvr"))
                # cvr>20% 远超电商合理区间（源内中位6.35%），判口径存疑，不作强证据
                conv.append(cv if (cv is not None and cv <= 0.20) else None)
                reach.append(_num(e.get("completion_3s")))
                eco.append(None)
            elif src == "compass_rank":
                conv.append(_num(e.get("gmv_low")) or gmv_mid(e.get("gmv_band")))
                reach.append(None)
                eco.append(None)
            elif src == "chanmama_commerce":
                conv.append(gmv_mid(e.get("gmv_band")))
                reach.append(_num(r.get("play_cnt")))
                eco.append((_num(r.get("likes")) or 0) + (_num(r.get("shares")) or 0)
                           + (_num(r.get("comments")) or 0))
            elif src == "qianchuan_backend":
                conv.append(_num(e.get("gmv_score")))
                reach.append(_num(r.get("play_cnt")))
                eco.append((_num(r.get("likes")) or 0) + (_num(r.get("shares")) or 0)
                           + (_num(r.get("comments")) or 0))
            else:  # AE
                conv.append(None)
                reach.append(_num(r.get("play_cnt")))
                eco.append((_num(r.get("likes")) or 0) + (_num(r.get("shares")) or 0)
                           + (_num(r.get("comments")) or 0))
        nc, nr, ne = _norm(conv), _norm(reach), _norm(eco)
        ctrs = [_num(r.get("ctr")) for r in group]
        nctr = _norm(ctrs)
        for i, (r, e) in enumerate(zip(group, ex)):
            ev, parts, wts = [], [], []
            if src == "jichuang_inspiration":
                if nc.get(i) is not None:
                    parts.append(nc[i]); wts.append(0.45)
                    ev.append("cvr %.2f%%（源内序数 %.2f）" % (r["cvr"] * 100, nc[i]))
                if nctr.get(i) is not None:
                    cv0 = _num(r.get("ctr"))
                    med = statistics.median([x for x in ctrs if x]) if any(ctrs) else 0
                    if med and cv0 >= 3 * med:
                        parts.append(min(nctr[i], 0.6)); wts.append(0.25)
                        ev.append("⚠ctr %.2f%% ＝源内中位 %.2f%% 的 %.1f 倍，判离群，序数封顶0.60" % (
                            cv0 * 100, med * 100, cv0 / med))
                    else:
                        parts.append(nctr[i]); wts.append(0.25)
                        ev.append("ctr %.2f%%" % (cv0 * 100))
                cvr0 = _num(r.get("cvr"))
                if cvr0 is not None and cvr0 > 0.20:
                    ev.append("⚠cvr 原始读数 %.2f%% 远超电商合理区间（源内中位6.35%%），判口径存疑，不计入转化项" % (cvr0 * 100))
                if nr.get(i) is not None:
                    parts.append(nr[i]); wts.append(0.15)
                    ev.append("3s完播 %.2f%%" % (e["completion_3s"] * 100))
                sb = e.get("spend_band") or e.get("spend_bin") or ""
                so = SS.SPEND_ORD.get(sb)
                if so is not None:
                    parts.append(so); wts.append(0.15)
                    ev.append("消耗档位 %s" % sb)
                small = sb == "<500"
            elif src == "compass_rank":
                if nc.get(i) is not None:
                    parts.append(nc[i]); wts.append(0.80)
                    ev.append("单视频支付金额 %s（源内序数 %.2f）" % (e.get("gmv_band"), nc[i]))
                pb = e.get("person_ctr_band")
                if pb:
                    parts.append(0.6); wts.append(0.20)
                    ev.append("人数口径点击率 %s（非素材ctr）" % pb)
                small = False
            elif src == "chanmama_commerce":
                if conv[i] is not None:
                    parts.append(nc.get(i, 0.0)); wts.append(0.55)
                    ev.append("GMV估算 %s" % e.get("gmv_band"))
                if nr.get(i) is not None:
                    parts.append(nr[i]); wts.append(0.20)
                    ev.append("预估曝光 %s" % format(int(r["play_cnt"]), ","))
                if ne.get(i) is not None:
                    parts.append(ne[i]); wts.append(0.25)
                    ev.append("赞%s/分享%s/评%s（真值）" % (
                        format(int(r.get("likes") or 0), ","),
                        format(int(r.get("shares") or 0), ","),
                        format(int(r.get("comments") or 0), ",")))
                small = False
            elif src == "qianchuan_backend":
                if nc.get(i) is not None:
                    parts.append(nc[i]); wts.append(0.40)
                    ev.append("成交分 %s（归一化分，非金额）" % e.get("gmv_score"))
                cs = _num(e.get("ctr_score"))
                if cs is not None:
                    parts.append(cs / 100.0); wts.append(0.25)
                    ev.append("点击率分 %s" % e.get("ctr_score"))
                hs = _num(e.get("heat_surge_score"))
                if hs is not None:
                    parts.append(hs / 100.0); wts.append(0.10)
                    ev.append("热度飙升分 %s" % e.get("heat_surge_score"))
                if nr.get(i) is not None:
                    parts.append(nr[i]); wts.append(0.15)
                    ev.append("播放 %s" % format(int(r["play_cnt"]), ","))
                if ne.get(i) is not None:
                    parts.append(ne[i]); wts.append(0.10)
                    ev.append("赞%s/转%s/评%s（真值）" % (
                        format(int(r.get("likes") or 0), ","),
                        format(int(r.get("shares") or 0), ","),
                        format(int(r.get("comments") or 0), ",")))
                small = False
            else:
                if nr.get(i) is not None:
                    parts.append(nr[i]); wts.append(0.55)
                    ev.append("入榜快照播放 %s" % format(int(r["play_cnt"]), ","))
                if ne.get(i) is not None:
                    parts.append(ne[i]); wts.append(0.45)
                    ev.append("赞%s/分享%s/评%s（快照）" % (
                        format(int(r.get("likes") or 0), ","),
                        format(int(r.get("shares") or 0), ","),
                        format(int(r.get("comments") or 0), ",")))
                small = False
            if not parts:
                res[r["material_id"]] = (0.0, ["该源可得指标全缺，无法给出数据维度判断"], spec["note"])
                continue
            raw = sum(p * w for p, w in zip(parts, wts)) / sum(wts)
            # 覆盖率折扣：该源自己应有的字段里拿到了几项（缺失只降权，不排除）
            avail = {
                "jichuang_inspiration": [_num(r.get("ctr")), _num(r.get("cvr")),
                                         _num(e.get("completion_3s")),
                                         SS.SPEND_ORD.get(e.get("spend_band") or e.get("spend_bin") or "")],
                "compass_rank": [e.get("gmv_band"), e.get("person_ctr_band"),
                                 e.get("buyers_band"), e.get("orders_band")],
                "chanmama_commerce": [e.get("gmv_band"), _num(r.get("play_cnt")),
                                      _num(r.get("likes")), _num(r.get("shares")),
                                      _num(r.get("comments"))],
                "qianchuan_backend": [_num(e.get("ctr_score")), _num(e.get("gmv_score")),
                                      _num(e.get("heat_surge_score")), _num(r.get("play_cnt")),
                                      _num(r.get("likes"))],
                "douyin_billboard_ae": [_num(r.get("play_cnt")), _num(r.get("likes")),
                                        _num(r.get("shares")), _num(r.get("comments"))],
            }.get(src, [])
            have = sum(1 for x in avail if x not in (None, "", 0))
            cov = 0.70 + 0.30 * (have / len(avail)) if avail else 0.70
            score = raw * 100 * spec["conf"] * cov
            ev.append("字段覆盖 %d/%d → 覆盖率系数 %.2f" % (have, len(avail), cov))
            if small:
                score *= 0.75
                ev.append("⚠消耗<500 小样本，×0.75 置信折扣")
            res[r["material_id"]] = (round(score, 2), ev, spec["note"])
    return res


# ---------------------------------------------------------------- C 轴规则
HOOK_STRONG = ["反问", "悬念", "痛点", "冲突", "反差", "情绪", "独白", "吵架", "委屈",
               "质疑", "瞒着", "谁说", "为什么", "怎么办", "不信", "惊", "哭", "笑"]
HOOK_WEAK = ["产品展示", "功能罗列", "卖点卡片", "新品展示", "促销", "逼单", "催单",
             "礼盒开箱", "B2B", "招商", "品牌定位", "图文"]
EVIDENCE_POS = ["可观察", "实测", "亲测", "验证", "演示", "使用过程", "使用效果",
                "安静", "省妈", "好带", "玩好久", "不吱声", "自己", "没想到"]
EVIDENCE_NEG = ["太喜欢", "超爱", "必备", "神器", "智商税", "yyds", "绝了"]
AUDIENCE_POS = ["妈妈", "省妈", "带娃", "送礼", "礼物", "精致妈妈", "家长", "女儿", "孩子"]
TRANSFER_POS = ["对话", "聊天", "语音", "陪伴", "触摸", "感应", "会动", "摇", "记忆",
                "故事", "口语", "回应", "互动", "情绪"]
REDLINE = {
    "贬损同类": ["智商税", "不行", "坏了", "垃圾", "别买", "不要给孩子买"],
    "监护功效": ["看定位", "实时关注孩子动态", "监控", "防走失", "管控"],
    "功效夸大": ["治愈", "改掉", "提高成绩", "变聪明", "包会", "7天"],
    "代言断言": ["太喜欢", "超爱", "孩子爱不释手"],
    "不可生成依赖": ["真狗", "宠物真实", "实拍猫", "实拍狗"],
}


def c_axis(r, e, asset):
    """内容质量六项，规则打分；finalists 由 MANUAL 覆盖。"""
    t = (r.get("title") or "")
    ct = e.get("content_type") or ""
    sig = e.get("commerce_signal") or ""
    note = e.get("note") or ""
    blob = t + " " + ct + " " + sig
    sub = {}
    why = []

    # 1 钩子 0-20
    h = 8
    if any(k in blob for k in HOOK_STRONG):
        h = 16
        why.append("钩子含悬念/痛点/冲突/情绪要素")
    if any(k in ct for k in HOOK_WEAK):
        h = min(h, 6)
        why.append("开场偏产品平铺/功能罗列/促销，钩子弱")
    if e.get("hook_line"):
        h = max(h, 17)
        why.append("平台原生钩子句已核实：%s" % e["hook_line"])
    sub["hook"] = h

    # 2 结构 0-20
    s = 8
    if e.get("shots"):
        s = 19
        why.append("平台原生逐镜脚本 %d 镜，结构可直接复刻" % len(e["shots"]))
    elif asset.get("breakdown"):
        s = 18
        why.append("本地原片已跑真实切镜＋ASR，结构有音画证据")
    elif "→" in ct:
        s = 15
        why.append("采集已标注多段结构链路：%s" % ct)
    elif any(k in ct for k in ["型"]) and not any(k in ct for k in HOOK_WEAK):
        s = 11
    sub["structure"] = s

    # 3 实证 0-20
    v = 8
    if any(k in blob + note for k in EVIDENCE_POS):
        v = 16
        why.append("落点是可观察的行为结果/实测演示，不是形容式夸赞")
    if any(k in blob for k in EVIDENCE_NEG):
        v = max(4, v - 6)
        why.append("含代言断言/形容式夸赞，实证密度打折")
    if e.get("shots") or asset.get("breakdown"):
        v = min(20, v + 3)
    sub["evidence"] = v

    # 4 人群 0-15
    a = 6
    persona = e.get("audience_persona") or e.get("persona") or ""
    if "精致妈妈" in persona:
        a = 15
        why.append("平台人群画像＝精致妈妈，与 Walulu 付款人完全一致")
    elif any(k in blob for k in AUDIENCE_POS):
        a = 12
        why.append("妈妈/家长/送礼视角，决策人对齐")
    elif "银发" in persona or "都市" in persona:
        a = 9
        why.append("人群画像＝%s，送礼入口可用但非核心妈妈盘" % persona)
    sub["audience"] = a

    # 5 可迁移 0-15
    m = 6
    hits = [k for k in TRANSFER_POS if k in blob + note]
    if hits:
        m = min(15, 6 + 2 * len(hits))
        why.append("可承载 Walulu 官方卖点：%s" % "/".join(hits[:5]))
    if any(k in blob for k in ["遥控", "编程", "摄像头", "手势", "变形", "机甲"]):
        m = max(3, m - 5)
        why.append("原片核心玩法是遥控/编程/摄像头/形态变形，Walulu 无此能力，须改写")
    sub["transfer"] = m

    # 6 红线 0 ~ -20
    pen = 0
    rl = []
    for name, kws in REDLINE.items():
        hit = [k for k in kws if k in blob + note]
        if hit:
            pen -= 4
            rl.append("%s(%s)" % (name, "/".join(hit[:2])))
    sub["redline"] = pen
    if rl:
        why.append("红线须改写：" + "；".join(rl))

    bonus = 0
    if asset.get("local_video"):
        bonus += 5
        why.append("原片已本地化，可逐帧核对")
    if asset.get("native_shots"):
        bonus += 5
        why.append("有平台原生逐镜台词＋画面描述")
    sub["asset_bonus"] = bonus

    total = max(0, min(100, sum(sub.values())))
    return total, sub, why


# ------------------------------------------------- 人工判读覆盖（finalists）
# 只对我实际读过标题/采集note/原生分镜/本地拆解的条目做覆盖，写明依据。
MANUAL = {
    "JC-V2-01": dict(
        c=92,
        sub=dict(hook=19, structure=20, evidence=18, audience=15, transfer=14, redline=-4, asset_bonus=10),
        why=[
            "钩子＝悬念反问「能实时关注孩子动态的AI玩具长啥样？」，平台卡片字幕已核实，0~2s 完成提问",
            "结构＝悬念反问(0~2s)→卖点验证(2~16s)→轻剧情共创故事(16~24s)→效果验证(24~29s)→转化引导(29~36s)，5镜原生脚本，时长36s由同创意 JC-AI-03 补齐",
            "实证＝镜3 孩子说「我们共创一个故事吧」→玩具完整接话「你想让故事发生在哪里呢？」，是真实对话往返不是形容式夸赞",
            "人群画像＝精致妈妈，与 Walulu 付款人一致",
            "可迁移＝语音对话/故事共创/陪伴，全部是 Walulu 官方能力",
            "红线＝原片「实时关注孩子动态」属监护功效，Walulu 无摄像头，此句必须改写为「孩子说的每一句它都接得住」",
            "资产＝原生5镜台词＋画面描述齐全，是本轮唯一可直接复刻的分镜资产",
        ]),
    "7706368654794837929": dict(
        c=88,
        sub=dict(hook=19, structure=16, evidence=17, audience=15, transfer=13, redline=-4, asset_bonus=2),
        why=[
            "钩子＝「瞒着老公给女儿买了一个AI口语陪练机」＝妈妈自主决策＋家庭张力，紧接「真的是太省妈了」直击痛点",
            "结构＝自主决策钩子→省妈结果→免门槛能力（不用连手机）→功能罗列→同步教材背书，88.5s 长镜型",
            "实证＝「天天陪着孩子练口语」是可观察行为；小蓝词全是价格/功能/适用年龄/怎么用＝决策点是功能可验证",
            "人群＝妈妈本人出镜口述，付款人与决策人合一",
            "可迁移＝语音对话/陪伴/免门槛，Walulu 离线基础互动＋联网语音聊天同构",
            "红线＝原片含「打电话/开视频/看定位」监护与通讯功能，Walulu 无此能力，必须整段删除",
            "数据＝AI玩具品类真实成交冠军 GMV100w+，但为蝉妈妈估算区间",
        ]),
    "CP-V-01": dict(
        c=74,
        sub=dict(hook=14, structure=12, evidence=13, audience=9, transfer=12, redline=-2, asset_bonus=6),
        why=[
            "钩子＝「能语音，能手势，能遥控」能力三连排比，免门槛叙事家族",
            "结构＝能力排比开场，后续段落未读取（罗盘不暴露逐镜），结构完整度只能给中档",
            "实证＝排比本身是能力宣称，未拿到演示画面证据",
            "人群＝玩具送礼/亲子，未拿到画像字段",
            "可迁移＝「能语音」对 Walulu 语音聊天；「能手势/能遥控」Walulu 无此能力，须替换为「能摸头回应、能摇尾巴、能记住你说过的话」",
            "数据＝全平台最强单视频成交证据：这一条视频支付金额区间＝该商品7天总额，其余111条每条仅¥2500~1万",
            "⚠标题存在第二读数（悬停浮层为纯标签串），已标 title_alt 待复核",
        ]),
    "7714198661614633146": dict(
        c=80,
        sub=dict(hook=16, structure=14, evidence=15, audience=13, transfer=13, redline=-3, asset_bonus=2),
        why=[
            "钩子＝「终于找到不用插卡，不用联网还不用连手机的」三重否定免门槛，与云图「无需插电联网」同家族",
            "结构＝免门槛钩子→随时随地使用→同步1~9年级教材背书，64.8s",
            "实证＝「走到哪里用到哪里」是场景可验证；教材同步属功能宣称",
            "人群＝家长视角",
            "可迁移＝Walulu 离线可用基础物理互动（触摸/舵机动作）真实成立，「不用连手机」可照搬；但「不用联网」对 Walulu 只适用于基础互动，语音聊天需联网，必须限定表述",
            "红线＝离线边界须按 SKU 核实，不能整片承诺全功能离线",
        ]),
    "QC-NT-06": dict(
        c=78,
        sub=dict(hook=18, structure=12, evidence=16, audience=14, transfer=10, redline=0, asset_bonus=8),
        why=[
            "钩子＝反问式「谁说娃不好带啊，这娃也太好带了吧」，直接对上妈妈痛点",
            "落点＝「娃好带」＝省妈，是妈妈可观察的行为结果",
            "跨平台同构＝与蝉妈妈「孩子一玩一个不吱声，电视不要，妈也不喊了」(GMV25w~50w) 同句式 → 「省妈」是玩具品类跨平台通用转化词",
            "可迁移＝句式可照搬，但原品是汉堡叠叠乐忙碌板（纯物理益智），Walulu 须用「孩子跟它聊了半小时没来找我」承接",
            "取舍＝成交仅25分是弱项，叙事可照搬但成交承接须补强（妈妈亲手试用）",
            "品类＝母婴/益智，非 AI玩具，按用户优先级属第三档",
        ]),
    "QC-NT-01": dict(
        c=72,
        sub=dict(hook=15, structure=11, evidence=15, audience=14, transfer=9, redline=0, asset_bonus=8),
        why=[
            "钩子＝「给你们分享一个我的带娃小妙招」妈妈视角妙招分享",
            "实证＝「宝宝昨天下午踢了几小时」＝妈妈可观察的行为结果，不是「孩子太喜欢」",
            "数据＝点击率75分＋成交75分双高档，转发2969为本批玩具类最高",
            "可迁移＝结果句式可照搬；原品是脚踏健身架（纯物理），Walulu 须换成互动时长证据",
        ]),
    "QC-NT-21": dict(
        c=70,
        sub=dict(hook=14, structure=11, evidence=15, audience=13, transfer=9, redline=-2, asset_bonus=8),
        why=[
            "钩子＝「早教机构经常玩的」专业机构背书＋「没想到女儿能安安静静的玩好久」省妈结果",
            "实证＝安静玩好久是可观察结果",
            "红线＝机构背书不可虚构，Walulu 无机构合作证据，只能保留「没想到能安静这么久」的结果句式",
        ]),
    "JC-AI-15": dict(
        c=68,
        sub=dict(hook=14, structure=10, evidence=12, audience=15, transfer=11, redline=-2, asset_bonus=8),
        why=[
            "钩子＝「妈妈真的是太会买玩具了」妈妈视角夸赞型",
            "人群＝精致妈妈，消耗1000+ 投放量较可信",
            "可迁移＝人体感应陪伴 → Walulu 触摸感应（头/脸/背）同构",
            "缺口＝cvr11.95% 但 ctr 缺失、时长缺失、无逐镜，结构只能给中档",
        ]),
    "JC-AI-18": dict(
        c=66,
        sub=dict(hook=13, structure=10, evidence=11, audience=12, transfer=11, redline=-1, asset_bonus=8),
        why=[
            "钩子＝「给孩子的生日礼物，就选…」送礼场景型",
            "人群画像＝都市银发（祖辈送礼），与 Walulu 送礼入口契合但非核心妈妈盘",
            "cvr39.62% 极高但消耗1000+、ctr缺失，且无逐镜无时长，数据可信度受限",
        ]),
    "7713425740121772795": dict(
        c=62,
        sub=dict(hook=15, structure=13, evidence=14, audience=12, transfer=10, redline=-2, asset_bonus=10),
        why=[
            "本地原片已跑真实拆解：40.82s／9刀／均镜4.08s／19句／语速3.36字/s／口播覆盖0.671",
            "钩子＝孩子向机器人求救「妈妈救救我」的角色扮演冲突，情绪钩子强",
            "实证＝真实对话往返（孩子说一句、机器接一句），是 Walulu 语音聊天最直接的同构演示",
            "缺口＝ASR 对童声识别质量差（逐字稿多处错字），台词只能作结构参考不能逐字照搬",
            "数据＝AE 陈旧快照，赞93075/分享19916/曝光93万，无任何转化数据",
            "红线＝「跟闺女在我身边没啥区别」属情感替代宣称，须改为陪伴补充而非替代",
        ]),
    "7653088023194260713": dict(
        c=58,
        sub=dict(hook=17, structure=8, evidence=12, audience=6, transfer=11, redline=0, asset_bonus=10),
        why=[
            "本地原片已跑真实拆解：104.21s／仅1刀／均镜52.11s／43句／语速4.43字/s",
            "钩子＝「看机器人吵架，可太有意思了」＝双机对话冲突，娱乐性极强",
            "结构＝单长镜到底，无切镜节奏可学，这是它最大的内容缺陷",
            "人群＝泛娱乐成人，不是妈妈决策盘",
            "可迁移＝Walulu 语音对话/情绪回应可承载「对话有来有回」，但「两台吵架」需两个角色，生成成本与一致性风险高",
            "数据＝赞369667/分享478203 传播极强，但无转化数据 → 传播≠成交的又一例证",
        ]),
    "7713897842876945728": dict(
        c=44,
        sub=dict(hook=10, structure=8, evidence=8, audience=5, transfer=6, redline=0, asset_bonus=10),
        why=[
            "本地原片已跑真实拆解：16.10s／4刀／均镜3.22s／仅3句／语速2.39字/s／口播覆盖0.286",
            "内容主体是 4.67~14.37s 的 9.7s 无台词长镜（捏/揉毛绒手感展示），台词只有「叭叭 要个能洗的 等我一下」",
            "卖点是「可洗／手感／超大号」，与 Walulu 的电子互动能力无关",
            "数据＝赞125771/分享85546/曝光216万，传播强但无转化数据",
            "结论＝内容质量轴不达标，仅作「毛绒手感视觉」参考，不作对标主片",
        ]),
    "7708668339043749147": dict(
        c=86,
        sub=dict(hook=18, structure=20, evidence=18, audience=12, transfer=12, redline=-4, asset_bonus=10),
        why=[
            "本地原片 142.85s，已有真实逐句对齐缓存：34刀／均镜4.08s／37句／语速5.4字/s／口播覆盖0.967",
            "★问答乒乓球＝说话人交替33次、短质疑14句，是全库张力最强的对话结构",
            "结构＝强痛点提问(0~3.6s)→痛点场景→一代/二代产品对照→类比转折(毛孔黑头→泥膜)→产品介入(93.9s)→成分与实证→信任状(125.5s认证/报告)→显性CTA(138.7s)",
            "产品首次入画在 93.9s／142.85s＝65.7%，正好落在短剧公式「产品65%~75%处介入且是反转手段」区间",
            "实证＝用「毛孔黑头/泥膜」类比把抽象机理变成可视画面，是可直接迁移的可视化手法",
            "红线＝「智商税/不行/坏了」贬损同类，Walulu 口径须改为只讲客观差异不贬损普通毛绒",
            "品类＝牙膏（用户第二优先级），且是已拆解类型，按用户要求优先呈现",
        ]),
    "7706186190520601891": dict(
        c=82,
        sub=dict(hook=19, structure=19, evidence=17, audience=11, transfer=11, redline=-5, asset_bonus=10),
        why=[
            "本地原片 161.195s，已跑真实切镜＋ASR：73刀／均镜2.18s／每句跨2.19刀／语速5.32字/s／口播覆盖0.952",
            "钩子＝「住手干嘛？我正刷牙呢」强冲突打断＋「换了七八支牙膏，睡醒嘴还是臭，牙还是黄？是牙膏的问题还是你的问题？」归因反问",
            "★问答乒乓球＝说话人交替23次、短质疑11句（「甘氨酸锌是什么？」「生物酶听着又像新概念」「那牙黄呢？」「会辣嘴吗？」「能撑多久」）＝怀疑者情绪弧线",
            "结构＝冲突钩子→归因科普→成分逐条质疑→边界澄清(106.6s「不是把你天生偏黄的牙本质漂成白纸」)→体验答疑→转化(158.4s「明白了今晚就换上」)",
            "实证＝主动说边界与限制，是全库唯一「自曝局限」的信任手法，可直接迁移到 Walulu 离线/联网边界",
            "红线＝「一天美白/7天见效」属功效时效承诺，Walulu 不可套用；贬损廉价发泡剂须改为客观差异",
            "数据＝GMV100w+／收藏111750（本批最高）／AI生成，与即创 JC-TP-23 同钩子句式跨平台互证",
        ]),
    "JC-EX-08": dict(
        c=58,
        sub=dict(hook=17, structure=9, evidence=14, audience=7, transfer=13, redline=-2, asset_bonus=0),
        why=[
            "钩子＝「雷鸟Amby你真是让我又哭又笑」＝真实情绪反应，产品形态（AI毛绒宠物）与 Walulu 最接近",
            "可迁移＝情绪回应/触摸反馈是 Walulu 官方能力，形态同构度高",
            "⚠数据口径＝ctr37.56% 是即创源内中位4.05%的9.3倍，判离群；cvr 缺失、时长缺失、无逐镜 → 不能当「已验证爆款」",
            "人群画像＝Z世代，不是妈妈决策盘",
            "结论＝形态参考价值高，但数据证据不完整，列为第二梯队观察样本",
        ]),
    "7712730226115708992": dict(
        c=40,
        sub=dict(hook=14, structure=8, evidence=4, audience=6, transfer=4, redline=0, asset_bonus=4),
        why=[
            "钩子＝拟人内心独白「你依靠我的时候有没有想过我会被压扁」，情绪钩子成立",
            "但全片 0 项 Walulu 官方卖点被演示：无触摸反馈、无舵机动作、无语音对话、无记忆",
            "卖点是抱枕形态与手感，属普通毛绒赛道；且委屈独白人格属 Tofu 黑猫不属 Walulu 白猫",
            "数据＝GMV1w~2.5w（估算）/赞12757/分享5038，转化源内序数0.54低于蝉妈妈中位0.711＝合格非高",
            "结论＝内容质量轴不达标，从对标主片剔除（推翻此前 mono22 开局包选定）",
        ]),
    "7712420878373571234": dict(
        c=38,
        sub=dict(hook=10, structure=8, evidence=8, audience=5, transfer=3, redline=-2, asset_bonus=4),
        why=[
            "原片自述「实物拍摄 不是ai，可捏可飞可录音」——「不是ai」与 Walulu 定位相反，「可飞」Walulu 无此能力",
            "内容是手工制作过程展示，卖点在实物工艺不在互动",
            "数据＝GMV5w~10w/赞38089/分享23811，成交不错但玩法不可迁移",
        ]),
    "7708573785465620730": dict(
        c=36,
        sub=dict(hook=16, structure=8, evidence=10, audience=4, transfer=2, redline=-6, asset_bonus=4),
        why=[
            "钩子＝宠物真实反应「米狗把旧鸭子pia叽就扔地上了」，戏剧性强",
            "但依赖真狗实拍，AI 生成无法复刻；且「扔旧玩具」触尊重普通毛绒红线",
            "数据＝赞170万/分享136万/曝光4800万但 GMV 仅1w~2.5w → 传播≠成交的强反证",
        ]),
    "7711125864675385829": dict(
        c=30,
        sub=dict(hook=12, structure=6, evidence=4, audience=4, transfer=2, redline=0, asset_bonus=4),
        why=[
            "标题「永远的大姐」流量来自社会话题情绪，不是商品卖点",
            "数据＝赞48233/评论5536 但 GMV 仅5000~1w，话题热度无法迁移到 Walulu",
        ]),
    "7709854817287863551": dict(
        c=28,
        sub=dict(hook=12, structure=6, evidence=4, audience=4, transfer=2, redline=0, asset_bonus=4),
        why=[
            "情感钩子「贴贴就不冷了呀」成立，但 GMV 0~250 是平台确认的极低成交",
            "反面样本：情感独白型点击高成交低，与 CP-V-05 同构",
        ]),
}


def load_rows():
    con = sqlite3.connect(str(QC / "materials.db"))
    con.row_factory = sqlite3.Row
    rows = []
    for r in con.execute("select * from materials"):
        d = dict(r)
        if d.get("source") == "sample_mock" or str(d.get("material_id", "")).startswith("MOCK"):
            continue
        if "sample" in str(d.get("data_quality") or "").lower() and d.get("source") == "local_benchmark":
            pass
        d["_ex"] = SS.parse_extra(d)
        rows.append(d)
    con.close()
    return rows


# 本地原片与已跑完的真实拆解（音画证据，非推断）
LOCAL_MAP = {
    "7708668339043749147": ("带货内容设计-投流素材/_对标素材/usmile-a.mp4", "LOCAL-USMILE-A"),
    "7706186190520601891": ("带货内容设计-投流素材/_对标素材/usmile-b.mp4", "qc_LOCAL-USMILE-B"),
    "7713425740121772795": ("media/7713425740121772795.mp4", "dy_7713425740121772795"),
    "7713897842876945728": ("media/7713897842876945728.mp4", "dy_7713897842876945728"),
    "7653088023194260713": ("media/7653088023194260713.mp4", "dy_7653088023194260713"),
    "7713616749245507731": ("media/7713616749245507731.mp4", None),
    "7714963276203688522": ("media/7714963276203688522.mp4", None),
}


def asset_of(r, e):
    mid = r["material_id"]
    lv = r.get("local_video")
    bd = QC / "breakdowns"
    key = (r.get("dedup_key") or "").replace(":", "_")
    lm = LOCAL_MAP.get(mid)
    has_bd = (bd / (key + ".json")).exists()
    if lm and lm[1]:
        has_bd = has_bd or (bd / (lm[1] + ".json")).exists()
    local = bool(lv) or (QC / "media" / (str(mid) + ".mp4")).exists()
    if lm:
        local = local or (QC.parent / lm[0]).exists() or (QC / lm[0]).exists()
    return {
        "local_video": local,
        "local_file": lm[0] if lm else None,
        "breakdown_key": lm[1] if lm and lm[1] else (key if has_bd else None),
        "native_shots": bool(e.get("shots")),
        "breakdown": has_bd,
    }


def main():
    rows = load_rows()
    # 排除 mock：source 或 dedup_key 带 sample
    rows = [r for r in rows if "sample" not in str(r.get("dedup_key", "")).lower()
            and "mock" not in str(r.get("material_id", "")).lower()]
    D = d_axis(rows)
    out = []
    for r in rows:
        e = r["_ex"]
        mid = r["material_id"]
        if SS.is_strategy(r):
            continue
        a = asset_of(r, e)
        dscore, dev, dnote = D.get(mid, (0.0, [], ""))
        if mid in MANUAL:
            m = MANUAL[mid]
            cscore, csub, cwhy = m["c"], m["sub"], m["why"]
            judged = "人工判读"
        else:
            cscore, csub, cwhy = c_axis(r, e, a)
            judged = "规则打分"
        total = round(0.5 * dscore + 0.5 * cscore, 2)
        out.append(dict(
            material_id=mid, title=r.get("title"), source=r.get("source"),
            source_name=SS.SOURCE_META.get(r.get("source"), {}).get("name", r.get("source")),
            category=r.get("category"), duration_sec=r.get("duration_sec"),
            url=r.get("url"), link_status=e.get("link_status"),
            link_locate=e.get("link_locate"), link_label=e.get("link_label"),
            d_score=dscore, d_evidence=dev, d_caliber=dnote,
            c_score=cscore, c_sub=csub, c_why=cwhy, c_judged=judged,
            total=total, asset=a, extra=e,
            content_type=e.get("content_type"), persona=e.get("audience_persona") or e.get("persona"),
            tier=SS.CAT_TIER.get(r.get("category"), 9),
        ))
    out.sort(key=lambda x: (-x["total"], x["tier"], -x["d_score"]))
    for i, o in enumerate(out, 1):
        o["rank"] = i
    (OUT / "筛选清单.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("素材总数(非策略通道) %d" % len(out))
    print("%-4s %-22s %-6s %-6s %-6s %-5s %s" % ("排名", "ID", "D轴", "C轴", "合成", "品类", "标题"))
    for o in out[:30]:
        print("%-4d %-22s %-6.1f %-6.1f %-6.1f %-5s %s" % (
            o["rank"], o["material_id"], o["d_score"], o["c_score"], o["total"],
            o["category"], str(o["title"])[:44]))
    return out


if __name__ == "__main__":
    main()
