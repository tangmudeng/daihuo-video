# -*- coding: utf-8 -*-
"""
千川爆款素材 · 多平台内容筛选 + 15天发布排期（v3）
====================================================
在 store.py 素材库之上加一层「任务专用筛选排序」，复用 filters/lexicon 口径。

v3 相对 v2 的变化（火娃指定四平台为重点、要求重采一次后）：
  素材库 160 → 259 条真实素材，来源从 5 个扩到 7 个：
    即创·创意灵感(70) / 蝉妈妈·带货视频搜索(63) / 巨量云图·创意锦囊(53) /
    抖音热门榜AE(40) / 巨量千川·爆款内容榜(28) / 抖音罗盘·商品榜(13) / 已拆解基准(2)
  → 排序器必须处理**六套互不可混算的口径**，这是 v3 的核心改造。
  → 新增**策略通道**：云图卖点公式(聚合级)与罗盘商品级记录不是「单条爆款视频」，
    不进五高清单，单独出表；罗盘**单视频级**成交归因才进五高。
  → 新增**五高入选门槛**：可得项≥4/5 且转化项可得且>0，才算「整体满足五高」。

口径治理（硬规则，不可混算）：
  ① 即创：**卡片层** ctr/cvr 是真百分比、消耗是区间字符串、无生态互动；
     **抽屉层「互动时序分布」有点击/赞/评/转累计真值**（v3 实测修正：
     AI飞飞兔升级款 JC-V2-01 点击3350/赞128/评6）。抽屉打开瞬间四项显示 0，
     数秒后才加载真值 → **v2 把 0 当真实值的判定已撤回，0 一律按待复核处理**。
     抽屉层还给逐镜画面＋台词＋说话人标注＋镜头时长区间＝可直接喂 storyboard 的产能资产。
  ② 千川爆款内容榜：播放/点赞/评论/转发是**真值**；点击率/成交订单金额/热度飙升是
     **归一化分数「分」**(25/50/75/90/99)，不是百分比也不是金额，只能在本源内做序数比较。
     成交额口径＝「**由广告带来的**」投流归因；热度飙升＝周期内播放环比提升率排名。
  ③ 蝉妈妈：销售额/销量是**区间字符串**("5w~10w"/"100w+")，另有连续的
     销售额指数/销量指数可用于排序；互动是累计真值；play_cnt 实为**预估曝光**。
     「转发数」字段恒 0，真实传播在「分享数」。
  ④ 抖音热门榜AE：play_cnt/like_cnt 对老视频是**陈旧入榜快照**非当前累计，
     整源可信度降权；关键词无匹配时会回落通用热榜（total=1000 是判别信号）。
  ⑤ 巨量云图：**卖点黄金公式＝卖点组合的聚合级**，不是单条视频。
     单素材平均消耗(元)与 CTR 是**真值**，另给八大人群；**无生态四项**。
     下挂「参考视频」只给**曝光量区间字符串**(200~300w/1~5w/<1w)，
     无赞评转、无视频级 CTR，**不折算精确 play_cnt**。时间窗近一周(11-30~12-06)。
  ⑥ 抖音罗盘：商品维度＋**单视频级成交归因**（全平台唯一）。金额/件数全为区间字符串；
     「商品点击率(人数)」是**人数口径**非素材 ctr；另有投放贡献成交金额/点击次数单列。
     **无生态四项**。时间窗近7天(12/01~12/07)，且为行业竞对视角（非自家账号）。

五高统一评分（0-100，缺失分量按可得项重新归一权重）：
  高转化 30 / 高播放 20 / 高点赞 20 / 高评论 15 / 高转发 15
  计数类(播放/点赞/评论/转发)跨源可比 → 全库 log 归一。
  转化类不可跨源混算 → **各源内部先归一到 0-1，再进同一权重**。
  最终分 × 来源可信度系数（见 SOURCE_META），并在报表中显式列出系数与理由。

品类优先级是排序首键（不混入分数）：AI玩具=1 牙膏=2 母婴=3 其他=4；
同档再按五高分，已拆解爆款类型同分优先。

用法:
  python select_schedule.py            # 生成 xlsx + md 到 exports/
  python select_schedule.py --top 60
"""
import json
import math
import statistics
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
from store import Store, _num, _log_norm   # noqa: E402
import filters as F                        # noqa: E402
import links as LK                         # noqa: E402  原始链接补全与可确认性分级

EXPORTS = BASE / "exports"


def safe_save(wb, dest):
    """目标 xlsx 被 Excel/WPS 打开时（存在 ~$ 锁文件）不强行覆盖、不删锁文件，
    改写到带时间戳的副本并明确提示，避免 PermissionError 中断整轮产出。"""
    dest = Path(dest)
    try:
        wb.save(dest)
        return dest
    except PermissionError:
        alt = dest.with_name("%s_副本%s.xlsx" % (dest.stem, time.strftime("%H%M%S")))
        wb.save(alt)
        print("⚠ %s 正被 Excel/WPS 占用（有 ~$ 锁文件），未强行覆盖；"
              "本轮完整结果已写到 %s。关闭已打开的工作簿后重跑即可刷新『最新』。"
              % (dest.name, alt.name))
        return alt

# ---------------------------------------------------------------------------
# 来源可信度与口径说明
# ---------------------------------------------------------------------------
SOURCE_META = {
    "chanmama_commerce": {
        "name": "蝉妈妈·带货视频搜索", "factor": 1.00,
        "caliber": "真实成交额/销量区间＋指数；互动累计真值；play_cnt=预估曝光",
        "why": "唯一给真实成交的通道，互动为累计真值，可信度最高",
        "five": "转化✓(GMV指数) 播放✓(预估曝光) 点赞✓ 评论✓ 转发✓(分享数)",
    },
    "jichuang_inspiration": {
        "name": "即创·创意灵感热门素材", "factor": 0.95,
        "caliber": "卡片层 ctr/cvr 真百分比＋消耗区间；抽屉层给3s完播率、"
                   "互动时序累计真值(点击/赞/评/转)与逐镜画面＋台词＋说话人解析",
        "why": "投放侧真百分比可信。v3修正：抽屉层**有**生态互动，但多数卡片未展开抽屉→缺失；"
               "抽屉刚打开时四项显示0是加载态，0一律按待复核处理，不当真实值",
        "five": "转化✓(cvr) 播放△(消耗区间代理) 点赞△(需展开抽屉) 评论△(需展开抽屉) 转发△(需展开抽屉)",
    },
    "qianchuan_backend": {
        "name": "巨量千川·爆款内容榜", "factor": 0.90,
        "caliber": "播放/点赞/评论/转发真值；点击率·成交金额·热度飙升是归一化「分」(25~99)；"
                   "成交额口径＝由广告带来的投流归因；热度飙升＝播放环比提升率排名",
        "why": "五高计数齐全且为投放侧真值，但转化项是分数非金额，只能序数比较",
        "five": "转化△(成交分/100) 播放✓ 点赞✓ 评论✓ 转发✓",
    },
    "yuntu_idea": {
        "name": "巨量云图·行业内容创意锦囊", "factor": 0.85,
        "caliber": "卖点黄金公式＝**卖点组合聚合级**(非单素材)；单素材平均消耗(元)与CTR真值＋八大人群；"
                   "下挂参考视频只给曝光量区间字符串，无赞评转、无视频级CTR；时间窗近一周",
        "why": "聚合级公式不是单条爆款视频，**整体划入策略通道不参与五高排序**；"
               "可信度0.85＝官方投放侧真值但聚合口径＋时间窗与他源不同",
        "five": "转化✗(无成交) 播放✗(公式级无曝光/参考视频仅区间) 点赞✗ 评论✗ 转发✗",
    },
    "compass_rank": {
        "name": "抖音电商罗盘·商品榜单", "factor": 0.90,
        "caliber": "商品维度＋**单视频级成交归因**(全平台唯一)；金额/件数全区间字符串；"
                   "『商品点击率(人数)』是人数口径非素材ctr；有投放贡献成交金额单列；"
                   "无生态四项；时间窗近7天；行业竞对视角",
        "why": "官方后台成交归因可信度高(0.90)，但商品级记录不是单条视频→划入策略通道；"
               "单视频级(record_kind=video)进五高，转化用支付金额下限在罗盘源内log归一",
        "five": "转化✓(单视频支付金额区间) 播放✗ 点赞✗ 评论✗ 转发✗",
    },
    "douyin_billboard_ae": {
        "name": "抖音热门视频榜(AE)", "factor": 0.70,
        "caliber": "入榜时点快照；play_cnt/like_cnt 对老视频非当前累计",
        "why": "陈旧快照不可当累计值用，整源降权×0.70；无转化数据",
        "five": "转化✗ 播放△(陈旧快照) 点赞△(陈旧快照) 评论✓ 转发✓",
    },
    "local_benchmark": {
        "name": "MinimaxH3 已拆解基准", "factor": 1.00,
        "caliber": "本地原片切镜＋ASR 实测，人工核实", "why": "已逐镜核实，最高可信",
        "five": "转化✗ 播放✗ 点赞✗ 评论✗ 转发✗（节奏指标另列）",
    },
    "douyin_manual_backfill": {
        "name": "抖音人工回填(慕狮王)", "factor": 1.00,
        "caliber": "MoliData 提取的累计互动真值", "why": "已人工核实",
        "five": "转化✗ 播放✗ 点赞✓ 评论✓ 转发✓",
    },
}
FIVE_WEIGHTS = [("高转化", 30), ("高播放", 20), ("高点赞", 20), ("高评论", 15), ("高转发", 15)]
CAT_TIER = {"AI玩具": 1, "牙膏": 2, "母婴": 3}
SPEND_ORD = {"<500": 0.30, "500+": 0.50, "1000+": 0.70,
             "2000+": 0.85, "3000+": 0.90, "4000+": 0.95, "1w+": 1.0}
CVR_CAP = 0.08          # 即创组件转化率量级封顶
CTR_CAP = 0.06
BENCH_SOURCES = ("local_benchmark", "douyin_manual_backfill")

# --- v3 策略通道 -----------------------------------------------------------
# 「爆款视频清单」只能收**单条视频**。云图卖点公式是卖点组合的聚合级统计，
# 罗盘商品级记录是一个商品(含上百条视频)的汇总，二者都不是单条素材，
# 若混进五高清单会凭聚合口径压过真实单片。故整体划入策略通道，单独出表。
STRATEGY_SOURCES = ("yuntu_idea",)
STRATEGY_KINDS = ("goods", "goods_detail")     # compass_rank 内的商品级记录
GATE_MIN_AVAIL = 4                             # 五高入选门槛：可得项≥4/5
GATE_MIN_CONV = 0.25                           # 转化项源内归一值下限（排除零成交/极低尾部）


def is_strategy(r):
    """True = 策略通道（聚合级/商品级），不参与五高排序。"""
    if r.get("source") in STRATEGY_SOURCES:
        return True
    if r.get("source") == "compass_rank":
        return parse_extra(r).get("record_kind") in STRATEGY_KINDS
    return False


def gate_of(r):
    """五高入选门槛判定。火娃要求：入选内容需**整体**满足高转化/播放/点赞/评论/转发。
    单平台无法五项全给时，以「可得项≥4/5 且 转化项源内归一值≥0.25」为达标线。
    0.25 这条线把**零成交与极低成交尾部**挡在外面：蝉妈妈 GMV『0』→0.000、
    『0~250』→0.161 均不达标，『250~500』→0.288 起达标。
    注意：达标≠转化顶尖。转化是否处于源内上半区另由 conv_level 标注，
    避免 log 归一的量级压缩掩盖低转化。"""
    if is_strategy(r):
        return "策略通道(聚合级/商品级，不参与五高)"
    d = r.get("_detail") or {}
    av = d.get("可得项") or "0/5"
    n = int(av.split("/")[0])
    cv = (r.get("_avail") or {}).get("高转化")     # 原始0-1值，非加权后的分
    if cv is None:
        return "不达标：转化项缺失(%s)" % av
    if cv == 0.0:
        return "不达标：平台确认零成交(%s)" % av
    if cv < GATE_MIN_CONV:
        return "不达标：转化%.2f<门槛%.2f(极低成交尾部,%s)" % (cv, GATE_MIN_CONV, av)
    if n >= GATE_MIN_AVAIL:
        return "达标(%s)" % av
    return "证据不足(%s)：仅作结构参照" % av


def conv_level(r, ctx):
    """转化水平：源内中位以上才算『高转化』。log归一压缩量级差异
    （蝉妈妈GMV 1w~2.5w→0.54、100w+→0.86~1.00），单看归一值判断不了是否真的高，
    故再用**源内中位**做一道显式标注，供排期选片与取舍说明使用。"""
    cv = (r.get("_avail") or {}).get("高转化")
    if cv is None:
        return "转化缺失"
    if cv == 0.0:
        return "零成交"
    med = (ctx.get("conv_median") or {}).get(r.get("source"))
    if med is None:
        return "转化%.2f(源内样本不足)" % cv
    if cv >= med:
        return "高转化(%.2f≥源内中位%.2f)" % (cv, med)
    return "合格非高(%.2f<源内中位%.2f)" % (cv, med)

# 已拆解爆款类型（火娃 MinimaxH3 项目已拆解，优先呈现）
BROKEN_TYPES = {
    "外星人科普快切对话型": "usmile A/B片（口腔护理·快切对话，均镜2.18s/语速5.32字/s/问答乒乓球）",
    "二次配音整活剧情型": "慕狮王板材（建材·整活剧情，老炮腔对快嘴/B-A-B-A-B抢接/报官急眼/亮底牌）",
    "AI视觉/数字人型": "AI商业视觉/数字人样片",
}
CHILD_WORDS = ["小女孩", "孩子", "儿童", "宝宝", "小朋友", "娃", "男孩", "女孩", "幼崽", "父女", "亲子"]


def parse_extra(r):
    try:
        return json.loads(r.get("extra_json") or "{}")
    except (ValueError, TypeError):
        return {}


def ex_norm(ex):
    """字段别名归一：扩采批次用了 spend_band/completion_3s/audience_persona。"""
    out = dict(ex)
    if out.get("spend_bin") is None and out.get("spend_band") is not None:
        out["spend_bin"] = out["spend_band"]
    if out.get("three_s_completion") is None and out.get("completion_3s") is not None:
        out["three_s_completion"] = out["completion_3s"]
    if out.get("persona") is None and out.get("audience_persona") is not None:
        out["persona"] = out["audience_persona"]
    return out


def tier_of(cat):
    if cat in CAT_TIER:
        return CAT_TIER[cat]
    if cat and ("口腔" in cat or "个护" in cat):
        return 2
    return 4


def broken_match(content_type):
    ct = content_type or ""
    for key in BROKEN_TYPES:
        if key in ct:
            return key
        if key == "外星人科普快切对话型" and ("外星人科普" in ct or "快切对话" in ct):
            return key
        if key == "二次配音整活剧情型" and ("整活" in ct or "轻剧情" in ct):
            return key
    return None


# ---------------------------------------------------------------------------
# 五高评分
# ---------------------------------------------------------------------------
def conv_value(r, ex, ctx):
    """高转化 0-1：**分源归一，绝不混算**。返回 (value, basis, warn)。"""
    src = r.get("source")
    warn = []
    if src == "jichuang_inspiration":
        cvr = _num(r.get("cvr"))
        if cvr is None:
            return None, "cvr缺失", warn
        spend = ex.get("spend_bin")
        v = min(cvr / CVR_CAP, 1.0)
        if cvr > 0.20 and spend in ("<500", None):
            v *= 0.4
            warn.append("小样本高转化(cvr>20%%且消耗%s)，转化分×0.4" % (spend or "未显示"))
        return v, "即创cvr %.2f%%／8%%封顶" % (cvr * 100), warn
    if src == "chanmama_commerce":
        gi, vi = _num(ex.get("gmv_index")), _num(ex.get("volume_index"))
        band_raw = ex.get("gmv_band")
        # 平台确认零成交：'0' 是**真实值**不是缺失，必须计 0 分进转化维度，
        # 否则该条会靠权重归一只凭互动拿高分（与「转化分按真实GMV计」的取舍逻辑矛盾）
        if ex.get("gmv_zero") or (band_raw is not None and str(band_raw).strip() == "0"):
            warn.append("蝉妈妈确认零成交(GMV=0)：转化维度计0分，不因高互动豁免")
            return 0.0, "蝉妈妈确认零成交 GMV=0（真实值非缺失）", warn
        if gi is None and vi is None:
            return None, "无成交数据", warn
        parts = []
        if gi is not None:
            parts.append((0.6, _log_norm(gi, ctx.get("gmv_index_max"))))
        if vi is not None:
            parts.append((0.4, _log_norm(vi, ctx.get("volume_index_max"))))
        tw = sum(w for w, _ in parts)
        v = sum(w * x for w, x in parts) / tw
        band = ex.get("gmv_band") or "无"
        if ex.get("gmv_band") in (None, "0~250") and (_num(r.get("likes")) or 0) > 30000:
            warn.append("高互动低成交(赞%s但GMV%s)，转化分按真实GMV计不随互动抬高"
                        % (r.get("likes"), band))
        return v, "蝉妈妈GMV%s／指数%s" % (band, gi), warn
    if src == "qianchuan_backend":
        gs = _num(ex.get("gmv_score"))
        if gs is None:
            return None, "成交分未显示(–)", warn
        return min(gs / 100.0, 1.0), "千川成交归一化分%s/100（非金额）" % gs, warn
    if src == "compass_rank":
        # 只有**单视频级**成交归因进五高；商品级(goods/goods_detail)是聚合，走策略通道
        if ex.get("record_kind") != "video":
            return None, "罗盘商品级聚合(策略通道，不作单片转化)", warn
        gl = _num(ex.get("gmv_low"))
        if gl is None:
            return None, "罗盘支付金额区间缺失", warn
        if gl <= 0:
            warn.append("罗盘确认零成交：转化维度计0分")
            return 0.0, "罗盘确认零成交(真实值非缺失)", warn
        v = _log_norm(gl, ctx.get("cp_gmv_max"))
        basis = "罗盘单视频支付金额%s／下限%s在罗盘源内log归一" % (ex.get("gmv_band"), int(gl))
        hi = _num(ex.get("gmv_high"))
        if hi and gl and hi / gl >= 2:
            basis += "（区间跨度%.0f倍，取下限保守计）" % (hi / gl)
        if ex.get("ad_gmv_band"):
            basis += "；投放贡献%s" % ex["ad_gmv_band"]
        return v, basis, warn
    if src == "yuntu_idea":
        return None, "云图无成交数据(公式级只给消耗与CTR)", warn
    return None, "本源无转化数据", warn


def reach_value(r, ex, ctx):
    """高播放 0-1。即创无播放量 → 消耗区间作投放规模代理（打折并标注）。"""
    play = _num(r.get("play_cnt"))
    if play is not None and play > 0:
        basis = "预估曝光" if r.get("source") == "chanmama_commerce" else "播放量"
        if r.get("source") == "douyin_billboard_ae":
            basis = "播放量(陈旧入榜快照)"
        return _log_norm(play, ctx.get("play_max")), "%s %s" % (basis, int(play))
    spend = ex.get("spend_bin")
    if spend in SPEND_ORD:
        return SPEND_ORD[spend] * 0.8, "消耗区间%s代理(×0.8)" % spend
    return None, "无播放量且无消耗区间"


def five_high(r, ex, ctx):
    """返回 (score0-100, detail, warn, avail)"""
    warn = []
    cv, cbasis, cw = conv_value(r, ex, ctx)
    warn += cw
    rv, rbasis = reach_value(r, ex, ctx)
    likes, comments, shares = (_num(r.get(k)) for k in ("likes", "comments", "shares"))
    vals = {
        "高转化": cv,
        "高播放": rv,
        "高点赞": _log_norm(likes, ctx.get("likes_max")) if likes is not None else None,
        "高评论": _log_norm(comments, ctx.get("comments_max")) if comments is not None else None,
        "高转发": _log_norm(shares, ctx.get("shares_max")) if shares is not None else None,
    }
    # v3 修正：即创**卡片层**无生态互动，**抽屉层「互动时序分布」有累计真值**
    # （本轮实测 JC-V2-01 点击3350/赞128/评6）。抽屉刚打开时四项显示0、数秒后才加载，
    # 故 v2「0是低消耗纯投流真实值」的判定撤回：0 一律按**待复核**处理，退出权重归一。
    if r.get("source") == "jichuang_inspiration" and likes in (0, None):
        warn.append("即创卡片层无生态互动；抽屉层有真值但0疑为加载态→按待复核处理，"
                    "生态三项不计分（需展开抽屉复核，参照JC-V2-01赞128/评6）")
        for k in ("高点赞", "高评论", "高转发"):
            vals[k] = None
    avail = [(w, vals[k]) for k, w in FIVE_WEIGHTS if vals[k] is not None]
    tw = sum(w for w, _ in avail)
    raw = round(100 * sum(w * v for w, v in avail) / tw, 2) if tw else None
    meta = SOURCE_META.get(r.get("source"), {"factor": 0.8, "name": r.get("source")})

    # ① 覆盖率降权：权重归一会让「只可得1-2项」的记录凭单项高分虚高，
    #    压过五高齐全的真实成交片。用 0.70+0.30×可得项/5 把证据完整度计入总分。
    cover = round(0.70 + 0.30 * len(avail) / 5.0, 4)
    # ② 指标冲突降权：转化可得且极低、而生态互动极高 → 高互动低转化，
    #    这类只能作反面证据/取舍样本，不能占据主推位。
    eco = [vals[k] for k in ("高点赞", "高评论", "高转发") if vals[k] is not None]
    eco_mean = sum(eco) / len(eco) if eco else None
    conflict = 1.0
    if cv is not None and cv < 0.25 and eco_mean is not None and eco_mean > 0.65:
        conflict = 0.75
        warn.append("高互动低成交冲突(转化%.2f／生态均值%.2f)：总分×0.75，只作取舍样本不作主推"
                    % (cv, eco_mean))
    score = round(raw * meta["factor"] * cover * conflict, 2) if raw is not None else None

    detail = {k: (round(vals[k] * w, 1) if vals[k] is not None else None)
              for k, w in FIVE_WEIGHTS}
    detail["转化口径"] = cbasis
    detail["播放口径"] = rbasis
    detail["可得项"] = "%d/5" % len(avail)
    detail["原始分"] = raw
    detail["可信度系数"] = meta["factor"]
    detail["覆盖率系数"] = cover
    detail["冲突系数"] = conflict
    detail["生态均值"] = round(eco_mean, 3) if eco_mean is not None else None
    return score, detail, warn, {k: vals[k] for k, _ in FIVE_WEIGHTS}


def build_ctx(rows):
    def mx(k, f=None):
        vals = [(f(r) if f else _num(r.get(k))) or 0 for r in rows]
        return max(vals, default=0)
    # ctr 离群判定只在**同源内**做（即创真百分比），绝不跨源比
    jc = sorted(_num(r.get("ctr")) for r in rows
                if r.get("source") == "jichuang_inspiration" and _num(r.get("ctr")) is not None)
    med = statistics.median(jc) if jc else None
    return {
        "likes_max": mx("likes"), "comments_max": mx("comments"),
        "shares_max": mx("shares"), "play_max": mx("play_cnt"),
        # 指数口径只在蝉妈妈源内取max：罗盘也有「支付金额指数」但量纲不同，
        # 若混入会污染蝉妈妈的归一基准（v3 口径隔离修复）
        "gmv_index_max": mx(None, lambda r: (
            _num(parse_extra(r).get("gmv_index"))
            if r.get("source") == "chanmama_commerce" else None)),
        "volume_index_max": mx(None, lambda r: (
            _num(parse_extra(r).get("volume_index"))
            if r.get("source") == "chanmama_commerce" else None)),
        "jc_ctr_median": med, "jc_ctr_n": len(jc),
        # 罗盘转化归一只在**单视频级**内做（商品级是聚合，量级不可比）
        "cp_gmv_max": mx(None, lambda r: (
            _num(parse_extra(r).get("gmv_low"))
            if r.get("source") == "compass_rank"
            and parse_extra(r).get("record_kind") == "video" else None)),
    }


def ctr_note(r, ex, ctx):
    """点击率解读：离群值必须标小样本风险，不能当『钩子冠军』直接照搬。
    ctr 不进五高分数（五高是转化/播放/赞/评/转），只作钩子线索，故单列警示。"""
    if r.get("source") == "compass_rank":
        return "罗盘『商品点击率(人数)』%s＝**人数口径非素材ctr**，不进五高" % (
            ex.get("person_ctr_band") or "—")
    ctr = _num(r.get("ctr"))
    if ctr is None:
        return None
    if r.get("source") == "yuntu_idea":
        return ("点击率%.2f%%（云图**卖点组合聚合级**真值，非单片CTR；"
                "时间窗近一周，不与即创近3天混比）" % (ctr * 100))
    med = ctx.get("jc_ctr_median")
    if r.get("source") != "jichuang_inspiration" or not med:
        return "点击率%.2f%%" % (ctr * 100)
    ratio = ctr / med
    if ratio >= 3.0:
        spend = ex.get("spend_bin")
        thin = spend in ("<500", "500+", None) or _num(r.get("cvr")) is None
        return ("点击率%.2f%%＝源内中位%.2f%%的%.1f倍，**离群值**%s：只作钩子线索，"
                "不可当已验证冠军照搬" % (ctr * 100, med * 100, ratio,
                "（消耗%s且cvr缺失，疑小样本/统计口径异常）" % (spend or "未显示") if thin
                else "（投放规模已验证，可参照）"))
    return "点击率%.2f%%(源内中位%.2f%%)" % (ctr * 100, med * 100)


def shots_text(ex):
    """逐镜解析可能是字符串列表(旧批次)或字典列表(v3即创抽屉层)。
    字典形态要把台词/画面/镜头类型/说话人都纳入红线扫描，否则会漏检孩子出镜与功效承诺。"""
    out = []
    for s in ex.get("shots") or []:
        if isinstance(s, dict):
            out.append(" ".join(str(s.get(k) or "") for k in
                                ("type", "speaker", "line", "visual")))
        else:
            out.append(str(s))
    return " ".join(out)


def redline_scan(r, ex):
    text = " ".join([r.get("title") or "", ex.get("note") or "",
                     shots_text(ex), ex.get("commerce_signal") or "",
                     ex.get("hook_line") or ""])
    hits = F.redline_check(text)
    keys = {h["key"] for h in hits}
    if any(w in text for w in CHILD_WORDS) and "child_on_screen" not in keys:
        hits.append({"key": "child_on_screen",
                     "words": [w for w in CHILD_WORDS if w in text],
                     "reason": "孩子出镜/童声",
                     "rewrite": "孩子只存在于大人口述；妈妈是被科普者＋亲手试用者"})
        keys.add("child_on_screen")
    return hits, keys


def load_rows():
    store = Store()
    rows = [dict(r) for r in store.conn.execute("SELECT * FROM materials")]
    store.close()
    rows = [r for r in rows if r.get("source") != "sample_mock"]   # 虚构演示排除
    ctx = build_ctx(rows)
    pid_map = LK.build_pid_map(rows)      # 罗盘商品标题→product_id（精确匹配传递）
    out = []
    for r in rows:
        ex = ex_norm(parse_extra(r))
        r["_ex"] = ex
        r["_tier"] = tier_of(r.get("category"))
        r["_broken"] = broken_match(ex.get("content_type"))
        r["_score"], r["_detail"], r["_warn"], r["_avail"] = five_high(r, ex, ctx)
        r["_ctrnote"] = ctr_note(r, ex, ctx)
        if r["_ctrnote"] and "离群值" in r["_ctrnote"]:
            r["_warn"].append(r["_ctrnote"])
        r["_redlines"], r["_rlkeys"] = redline_scan(r, ex)
        r["_strategy"] = is_strategy(r)
        r["_gate"] = gate_of(r)
        # 原始链接：分级标注（permalink/backend_permalink/parent_page/entry_only/
        # local_file/unverified），绝不把后台入口冒充单条永久链接
        r["_link"] = LK.resolve(r, pid_map)
        out.append(r)
    # 二次遍历：转化项的**源内中位**必须在所有 _avail 算完后才能求（避免循环依赖）
    med = {}
    for src in {r.get("source") for r in out}:
        vals = [r["_avail"]["高转化"] for r in out
                if r.get("source") == src and r["_avail"].get("高转化") is not None]
        if len(vals) >= 4:                      # 样本<4不设中位门槛，避免噪声
            med[src] = round(statistics.median(vals), 4)
    ctx["conv_median"] = med
    for r in out:
        r["_convlevel"] = conv_level(r, ctx)
    return out, ctx


def rank_rows(rows):
    """返回 (基准, 五高清单, 策略通道)。策略通道＝聚合级/商品级，不参与五高排序。"""
    bench = [r for r in rows if r.get("source") in BENCH_SOURCES]
    strategy = [r for r in rows
                if r.get("source") not in BENCH_SOURCES and r.get("_strategy")]
    fresh = [r for r in rows
             if r.get("source") not in BENCH_SOURCES and not r.get("_strategy")]
    # v3：同品类档内**门槛达标者优先**，再按五高分。
    # 火娃要求「入选内容需整体满足五高」，故1/5可得的记录即便单项分高也不得压在
    # 五高齐全的真实成交片之前（覆盖率系数已降权，此处再做显式分层，避免误读）。
    fresh.sort(key=lambda r: (r["_tier"],
                              0 if str(r["_gate"]).startswith("达标") else 1,
                              -(r["_score"] or 0),
                              0 if r["_broken"] else 1,
                              -(_num(r.get("likes")) or 0)))
    # 策略通道内部按「赛道优先级 → 源内排名/CTR」排，便于人工取用
    strategy.sort(key=lambda r: (r["_tier"], r.get("source") or "",
                                 _num(r.get("rank_pos")) or 999,
                                 -(_num(r.get("ctr")) or 0)))
    return bench, fresh, strategy


def link_text(r):
    """链接可确认性的一行说明（供 Excel/HTML/MD 共用）。"""
    lk = r.get("_link") or {}
    st = lk.get("link_status", "unverified")
    label, scope, login, one = LK.LINK_META[st]
    return "%s｜%s｜%s｜一一对应:%s" % (
        label, scope, "需登录" if login else "免登录", "是" if one else "否")


def md_link(r):
    """Markdown 可点击链接；非单条永久链接的加 ⚠ 前缀，绝不冒充一一对应。"""
    lk = r.get("_link") or {}
    url = lk.get("url") or ""
    if not url:
        return "⚠无法确认"
    tag = "" if lk.get("link_one2one") else "⚠"
    return "%s[打开](%s)" % (tag, url)


def reason_of(r):
    ex = r["_ex"]
    out = []
    if r["_broken"]:
        out.append("★已拆解类型优先")
    out.append({1: "AI玩具核心", 2: "牙膏次级", 3: "母婴择优"}.get(r["_tier"], "跨品类参照"))
    out.append("五高门槛：%s" % r.get("_gate", ""))
    out.append("转化水平：%s" % r.get("_convlevel", ""))
    if ex.get("gmv_band"):
        out.append("真实成交%s" % ex["gmv_band"])
    if r.get("source") == "compass_rank" and ex.get("record_kind") == "video":
        out.append("罗盘单视频成交归因(全平台唯一单片级成交证据)")
    if ex.get("narrative_ref"):
        out.append("省妈/毛绒陪伴叙事参照")
    if ex.get("spend_bin") in ("1000+", "2000+", "3000+", "4000+", "1w+"):
        out.append("消耗%s投放验证充分" % ex["spend_bin"])
    comp = ex.get("three_s_completion")
    if comp is not None and comp >= 0.5:
        out.append("3s完播%.0f%%钩子优" % (comp * 100))
    if r.get("_ctrnote") and "离群值" not in r["_ctrnote"] and (_num(r.get("ctr")) or 0) >= 0.06:
        out.append(r["_ctrnote"])          # 离群值已在 _warn 里，避免重复
    if ex.get("persona") == "精致妈妈":
        out.append("精致妈妈画像契合Walulu")
    if ex.get("is_ai_video") == 1:
        out.append("AI生成已跑通成交")
    if ex.get("low_fans_hit") or (ex.get("fans_cnt") is not None and ex["fans_cnt"] < 30000):
        out.append("低粉爆款(粉%s)新号可参照" % ex.get("fans_cnt"))
    if r["_warn"]:
        out.append("；".join(r["_warn"]))
    return "；".join(out)


# ---------------------------------------------------------------------------
# 云图卖点公式：边际分析（v3 新增）
# 公式是「卖点组合」的聚合级统计，不是单片。要判断哪一段卖点真正承重，
# 不能只看单条 CTR 高低，必须做两件事：
#   ① 边际均值：某段「出现 vs 未出现」的 CTR 均值差（样本量一并给出）
#   ② 天然对照对：两条公式**只差一个段**时的 CTR 比值（最接近因果的证据）
# 只有②里比值悬殊的段，才够格被称为「承重墙」；①只作方向参考。
# ---------------------------------------------------------------------------
def formula_analysis(rows):
    fs = []
    for r in rows:
        ex = r["_ex"]
        if r.get("source") != "yuntu_idea" or ex.get("record_kind") != "formula":
            continue
        ctr = _num(r.get("ctr"))
        if ctr is None:
            continue
        fs.append({"id": r.get("material_id"), "segs": (ex.get("formula") or "").split("+"),
                   "ctr": ctr, "cost": _num(r.get("cost")),
                   "personas": ex.get("personas") or "", "formula": ex.get("formula") or "",
                   "track": "口腔" if "ORAL" in (r.get("material_id") or "") else "玩具"})
    out = {"n": len(fs), "segments": [], "pairs": [], "mama": [], "formulas": fs}
    for track in ("玩具", "口腔"):
        sub = [f for f in fs if f["track"] == track]
        segs = sorted({s for f in sub for s in f["segs"]})
        for s in segs:
            a = [f["ctr"] for f in sub if s in f["segs"]]
            b = [f["ctr"] for f in sub if s not in f["segs"]]
            if not a or not b:
                continue
            ma, mb = statistics.mean(a), statistics.mean(b)
            out["segments"].append({
                "赛道": track, "卖点段": s, "出现条数": len(a),
                "出现CTR均值": round(ma * 100, 2), "未出现条数": len(b),
                "未出现CTR均值": round(mb * 100, 2),
                "边际差(pp)": round((ma - mb) * 100, 2)})
        for i, x in enumerate(sub):
            for y in sub[i + 1:]:
                sx, sy = set(x["segs"]), set(y["segs"])
                if len(sx ^ sy) != 1 or not (sx < sy or sy < sx):
                    continue
                add = list(sx ^ sy)[0]
                has, hasnt = (x, y) if add in sx else (y, x)
                ratio = has["ctr"] / hasnt["ctr"] if hasnt["ctr"] else None
                out["pairs"].append({
                    "赛道": track, "差异段": add,
                    "无该段": hasnt["id"], "无段CTR": round(hasnt["ctr"] * 100, 2),
                    "有该段": has["id"], "有段CTR": round(has["ctr"] * 100, 2),
                    "CTR倍数": round(ratio, 2) if ratio else None,
                    "证据强度": ("强(≥3倍)" if ratio and ratio >= 3 else
                                 "弱(<1.5倍，不足以称承重墙)" if ratio and ratio < 1.5 else
                                 "中(1.5~3倍)")})
    out["segments"].sort(key=lambda d: (d["赛道"] != "玩具", -d["边际差(pp)"]))
    out["pairs"].sort(key=lambda d: -(d["CTR倍数"] or 0))
    out["mama"] = sorted([f for f in fs if "精致妈妈" in f["personas"]],
                         key=lambda f: -f["ctr"])
    return out


# ---------------------------------------------------------------------------
# 15天发布排期 v3（绑定 Walulu H3 产能，对标全部换成多平台实测头部）
# 产能假设：完整模仿片(≥100s/≥10单元)≈1条/天；轻量快切(25-45s/3-5单元)≈2条/天；
#           爆款裂变(复用已生成单元换钩子/卖点)≈3条/天。
# 时长依据（本轮实测）：牙膏头部成交片集中 110-180s 且大量 is_ai=1，
#           v07 的 141.75s 落在该区间中位，时长选择已被市场验证。
# v3 口径澄清：元组第3位「品类」＝**对标素材所属赛道**（不是产出片品类）。
#           15天全部产出 **Walulu AI玩具投放片**；牙膏/母婴对标只迁移叙事结构。
#           故 Day15 水猴子(bop修护牙膏)的对标赛道是牙膏，v2 误标为AI玩具已修正。
# v3 新增 SIDE_REFS：每天可挂**副对标/证据补充**（策略通道的聚合级材料），
#           不占主对标位、不参与五高排序，只用于结构与投放节奏参照。
#           依据＝罗盘实测「1条主爆款扛商品7天全部成交，111条陪跑」→
#           资源集中在主对标，副材料只做证据与裂变素材，不平均分配产能。
# ---------------------------------------------------------------------------
CAPACITY_N = {"完整": 1, "轻量": 2, "裂变": 3}      # 当日产出条数（H3产能假设）
SIDE_REFS = {
    1: [("CP-V-01", "罗盘单视频成交归因：1条扛该商品7天全部成交(¥25万~¥50万)，其余111条每条仅¥2,500~¥1万"),
        ("YT-FM-TOY-14", "云图公式CTR5.96%(玩具第2高·含精致妈妈)：适用人群+适用场景+使用过程+使用效果+人设背书")],
    2: [("QC-NT-07", "千川『希望你可以像毛绒玩偶一样陪在我的身边』点击90分(成交分未显示)、播放仅7489＝毛绒陪伴叙事在投流侧有点击验证但**规模未跑通**，只作叙事参照不作量产依据"),
        ("YT-FM-TOY-03", "云图公式CTR6.01%(玩具最高·含精致妈妈)：生产工艺+使用过程+使用效果，**不含价格/打折/赠品**")],
    3: [("QC-NT-01", "千川『我家宝宝昨天下午踢了几小时』点击75分/成交75分＝省妈叙事的妈妈可观察结果写法")],
    4: [("YT-FM-ORAL-02", "云图口腔CTR最高6.47%：服务卖点全是零风险承诺(不好用包退/30天试用/全额退款/运费险)，**需商务确认后才可写入**")],
    5: [("QC-NT-09", "千川兔娃挂件：播放59.7万/赞2574/转1932，毛绒挂件送礼入口的投流侧参照")],
    6: [("YT-FM-TOY-03", "云图玩具CTR最高公式含『使用过程』段→实物制作展示必须演示过程，不能只给成品")],
    7: [("JC-EX-23", "即创同品旧款(ctr4.01%/cvr3.07%)：生态三项为0属加载态待复核，仅作对照不作主对标"),
        ("YT-FM-TOY-14", "云图『人设背书』段边际+0.30pp(4条样本)：可替代价格信息作末段承重，证据强度中等")],
    8: [("QC-NT-06", "千川『谁说娃不好带啊，这娃也太好带了吧』播放76.8万/转642＝省妈叙事第3个跨平台证据")],
    9: [("CP-V-08", "罗盘反证：与冠军CP-V-01**同标题**却只跑¥2,500~¥5,000(1/50~1/100)→照搬标题不等于复制爆款")],
    10: [("QC-NT-15", "千川usmile同品牌『别让牙黄嘴臭跑枕边人了』点击90分/成交90分/热度75分＝已拆解类型在投流侧独立验证(结构未逐镜核实，故不计★)")],
    11: [("CP-G-03", "罗盘商品榜rank3：首次上榜、视频0-25条、点击仅2.5万~5万却跑¥25万~¥50万→点击-成交效率＞大曝光")],
    12: [("QC-NT-21", "千川『早教机构经常玩的百变插珠，没想到女儿能安安静静的玩好久』播放72.7万/赞2101＝省妈叙事第4个证据")],
    13: [("YT-FM-TOY-01", "云图天然对照：TOY-05缺『适用场景』CTR0.69% vs TOY-01含该段5.52%＝**8.00倍**，场景段是玩具唯一强证据承重墙")],
    14: [("CP-V-01", "罗盘冠军标题『能语音，能手势，能遥控』＝能力三连排比，与三重否定排除同属免门槛叙事家族"),
         ("YT-RV-10", "云图参考视频『跳舞毯无网也能玩…超省心』＝免门槛＋省妈双叙事(曝光<1w，只作句式参照不作规模依据)")],
    15: [("CP-G-01", "罗盘商品榜rank1：视频仅50-75条跑¥50万~¥75万，少于rank2的100-250条→**视频少而精＞多而散**")],
}
SCHEDULE = [
    (1, "启动期", "AI玩具", "dy:7706368654794837929", "妈妈自主决策·省妈痛点型", "完整", "替换",
     "★★★**AI玩具品类真实成交冠军**｜乐妈和两个女儿『瞒着老公给女儿买了一个AI口语陪练机…"
     "真的是太省妈了』｜**GMV100w+/指数205785(全库第二)**/销量5000~1w/88.5s/赞20255/分享11950/"
     "收藏10701/曝光860万。启动期首发用真实成交冠军而非投放侧低分素材。"
     "钩子两段式：『瞒着老公给女儿买』＝妈妈自主决策＋家庭张力 →『太省妈了』＝妈妈收益落点，"
     "与Walulu妈妈被科普者＋亲手试用者口径高度契合。『天天陪着孩子练口语』＝陪伴＋语音对话，"
     "与Walulu语音对话同构。小蓝词全是价格/功能/适用年龄/怎么用＝**决策点是功能可验证**→"
     "用真实对话演示回应。孩子出镜→妈妈口述＋亲手试用；**不承诺看定位/实时关注孩子动态等监护功效**"),
    (2, "启动期", "AI玩具", "dy:7712730226115708992", "拟人内心独白型", "完整", "照搬",
     "霉豆腐猫『你依靠我的时候有没有想过我会被压扁』｜GMV1w~2.5w/赞12757/分享5038。"
     "**与Walulu无嘴S3内心独白完全同构**，是本轮最直接可照搬的叙事。"
     "结构：毛绒第一人称委屈独白→主人反应→情感落点；把『被压扁』换成Walulu真实能力边界"),
    (3, "启动期", "母婴", "dy:7707334823253350312", "妈妈视角功能惊喜型", "完整", "替换",
     "儿童猫咪毛绒帽『捏一捏还会叫，孩子太喜欢啦』｜**GMV25w~50w/销量1w~2.5w，母婴最高成交**。"
     "触摸发声与Walulu触摸回应同构。母婴择优纳入的唯一硬依据＝真实成交额。"
     "孩子出镜→妈妈亲手捏＋口述孩子反应；不写『孩子太喜欢』这类代言式断言"),
    (4, "启动期", "牙膏", "dy:7708668339043749147", "外星人科普快切对话型", "完整", "需改写",
     "★已拆解类型｜**全库GMV冠军(指数511713/100w+)＋AI生成＋142.9s≈v07的141.75s**。"
     "『为什么鞋都刷白了，牙还是这么黄』＝跨物类比反差钩子，比直问更有画面。"
     "收藏109174/曝光7400万＝科普长视频收藏沉淀极强。跨品类专业内容只迁移结构给Walulu方向，"
     "不自动编口腔专业台词"),
    (5, "启动期", "AI玩具", "dy:7708230831269549248", "闺蜜送礼·会动耳朵型", "轻量", "替换",
     "暹罗猫毛绒帽『谁还没有闺蜜送的小猫帽子哇』｜GMV5w~10w/10.3s。"
     "看后搜小蓝词直接是「耳朵会动的帽子」「帽子耳朵会动」＝**用户决策点就是机械动作**，"
     "与Walulu触摸回应同构。送礼入口对齐Walulu×usmile送礼科普片口径"),
    (6, "放量期", "AI玩具", "dy:7712420878373571234", "实物制作展示型", "完整", "照搬",
     "铭创优趣团子『实物拍摄 不是ai，可捏可飞可录音』｜GMV5w~10w/赞38089/评论1322/收藏8983。"
     "小蓝词集中在录音功能/玩法/价格＝**决策点是功能可验证**。"
     "『不是ai』正好回应AI玩具信任顾虑→Walulu用真实对话演示回应，不回避AI身份"),
    (7, "放量期", "AI玩具", "JC-V2-01", "悬念反问钩子→卖点验证→轻剧情互动型", "轻量", "替换",
     "★★★**本轮即创最有价值条目·AI飞飞兔升级款**｜精致妈妈×母婴宠物×玩具｜消耗1000+｜"
     "ctr4.41%/cvr2.31%/3s完播37.33%（均在即创源内正常区间）｜"
     "**抽屉层实测生态真值：点击3350/赞128/评6** → 五高可得4/5，门槛达标（转发未加载）。"
     "⚠**转化水平如实标注：cvr2.31%低于即创源内中位6.35%（归一0.289 vs 中位0.556），"
     "属『合格非高』**。本条是**产能资产型选片**——唯一带平台原生5镜台词的同品类对标，"
     "选它是为了拿可直落分镜表的结构，不是因为它转化最高；"
     "本轮的高转化依据由Day1(GMV100w+)与Day14(GMV50w~100w)两条真实成交冠军承担。"
     "**平台原生5镜头分镜脚本**（镜头1 0~2s悬念反问／镜头2 2~16s卖点验证／镜头3 16~24s轻剧情互动／"
     "镜头4未读取／镜头5尾段效果验证）＝可直接喂 storyboard.py 的产能资产，**不必先跑whisper**。"
     "结构『质疑→验证→互动→效果』与已拆解usmile B片同构。"
     "镜头1『能实时关注孩子动态的AI玩具长啥样』→改写为『能记住娃说过什么的毛绒长啥样』；"
     "镜头3『飞飞兔我们共创一个故事吧』→Walulu共创故事是真实能力，可照搬句式。"
     "**画面层必须改写**：原片有孩子出镜＋玩具眼部发光，Walulu无孩子出镜/无嘴/不发光/不动肢体；"
     "**不承诺实时关注孩子动态、手机管控、实时查看对话记录等监护功效**（原片尾段台词含此承诺，不可迁移）。"
     "注：本条替换原Day7的JC-EX-23（同品旧款，ctr4.01%/cvr3.07%但生态三项为0＝加载态待复核，仅2/5可得）；"
     "雷鸟Amby(JC-EX-08)仍移出排期——ctr37.56%是源内中位8.9倍离群值且cvr缺失，只作形态参照"),
    (8, "放量期", "AI玩具", "dy:7708573785465620730", "宠物真实反应型", "完整", "替换",
     "怪叫鸭｜**赞1701535/分享1366342/评论36816/曝光4800万，全库传播冠军级，粉丝仅6784**。"
     "机制＝发声引发真实对象的意外反应。宠物→妈妈：Walulu回应引发妈妈意外反应。"
     "极低粉超高传播证明内容本身能跑，不依赖达人量级"),
    (9, "放量期", "AI玩具", "dy:7715091576708638629", "大人玩具·解压宣言型", "裂变", "照搬",
     "毛绒捏捏苹果『其他事情都先往后让让』#大人也要玩玩具｜GMV1w~2.5w/赞24180/分享26176。"
     "**与7715508744340249279同商品同文案不同达人**，本条各项指标更高＝"
     "同文案多版本裂变在真实生态跑通，是裂变档的直接依据。复用Day2独白单元换钩子"),
    (10, "放量期", "牙膏", "dy:7710885182814955643", "外星人科普快切对话型", "完整", "需改写",
     "★已拆解类型｜兔叔科普『为什么天天刷牙，还是牙黄口臭？！』｜GMV50w~100w/AI生成/158.8s。"
     "**与千川后台QC-BK-05同型同品牌，投放侧与生态侧双向验证**。"
     "『为什么天天X还是Y』＝努力无效式反问，同句式被神话研究所/一探究竟/兔叔反复跑通＝模板级钩子。"
     "Walulu对应：『为什么天天陪娃，娃还是不跟你说话？』"),
    (11, "优化期", "牙膏", "dy:7709913607043761098", "极低粉复购背书型", "轻量", "替换",
     "芝士火鸡面『一丢丢都不辣，真的反复回购』｜**粉丝仅3720却跑GMV25w~50w/销量1w~2.5w**，"
     "全库最低粉高成交样本，对Walulu新号最有参考价值。64.6s短时长。"
     "体感细节＋复购背书→Walulu用妈妈亲手试用的体感细节＋跨次记忆的真实复访"),
    (12, "优化期", "母婴", "dy:7709739557755460838", "妈妈视角吐槽反差型", "完整", "替换",
     "软fufu洢宝『孩子她奶给娃买了件衣服…还以为养了只宠物呢』｜**粉丝仅2187**跑GMV10w~25w/"
     "曝光300万/分享26074。母婴择优第二条。妈妈吐槽视角与Walulu妈妈被科普者口径契合；"
     "孩子出镜→妈妈口述＋亲手试用。对照7707865053412682856(同商品曝光700万但GMV仅5000~1w)"
     "＝曝光量不等于成交量"),
    (13, "优化期", "牙膏", "dy:7714963276203688522", "外星人科普快切对话型", "完整", "需改写",
     "★已拆解类型｜波哥说万物『牙黄口臭，要用什么牙膏才管用』｜153.5s/AI生成/分享9980。"
     "**原片已下载(media/7714963276203688522.mp4, 27.9MB)**，可直接做切镜+ASR节奏复核，"
     "与usmile B片(均镜2.18s/语速5.32字/s)对照。『要用什么X才管用』＝选择疑问式，直指购买决策"),
    (14, "优化期", "AI玩具", "dy:7714198661614633146", "三重否定排除·门槛消除型", "裂变", "替换",
     "★★★**同商品裂变正证**｜叶子一家『终于找到不用插卡，不用联网还不用连手机的AI口语陪练机了』｜"
     "GMV50w~100w/指数93887/64.8s。**与Day1同商品(名校堂随学宝)不同达人**，两条都跑大额成交＝"
     "同一商品换切入角度可并行跑量，这是比『同文案复制』更可靠的裂变依据。"
     "复用Day1产物换钩子：Day1走情感入口(瞒着老公/省妈)，本条走**门槛消除入口(三重否定排除)**。"
     "Walulu迁移『不用连手机、不用订阅、不用教它说话』须以真实能力为据，不虚构免订阅承诺。"
     "**裂变边界(本轮反证)**：电子宠物机同文案两条，达人木头喵(粉38837)GMV5w~10w，"
     "专卖店账号(粉4040)GMV=0 → 裂变前提是账号有信任资产，不能无脑复制文案"),
    (15, "优化期", "牙膏", "dy:7706748834306698470", "二次配音整活剧情型", "裂变", "替换",
     "★已拆解类型｜水猴子『烂泥里讨生活不丢人，问心无愧腰杆自然直』｜GMV25w~50w/100.9s。"
     "与慕狮王同型，但**把商品嵌进了剧情价值观**所以整活也能成交；"
     "对照一二布布『老婆重生成了一头猪』(分享115414但GMV=0)＝纯段子不转化。"
     "阶段复盘：按前14天数据选Top1结构裂变3条钩子变体，商品必须成为剧情冲突的解法"),
]


def sched_summary():
    """排期总量动态统计，避免硬编码与 SCHEDULE 脱节。"""
    from collections import Counter
    c = Counter(x[2] for x in SCHEDULE)
    p = Counter(x[5] for x in SCHEDULE)
    star = sum(1 for x in SCHEDULE if broken_match(x[4]))
    n_out = sum(CAPACITY_N.get(x[5], 1) for x in SCHEDULE)
    return ("对标赛道：AI玩具%d天／牙膏%d天／母婴%d天(择优)；"
            "完整%d＋轻量%d＋裂变%d；已拆解类型覆盖%d天；"
            "**15天共产出Walulu片%d条**(完整1/轻量2/裂变3)"
            % (c.get("AI玩具", 0), c.get("牙膏", 0), c.get("母婴", 0),
               p.get("完整", 0), p.get("轻量", 0), p.get("裂变", 0), star, n_out))


def build_schedule(rows):
    by_id = {}
    for r in rows:
        by_id[r.get("material_id")] = r
        by_id[r.get("dedup_key")] = r
    sched = []
    for day, phase, cat, mid, ct, cap, gear, note in SCHEDULE:
        r = by_id.get(mid, {})
        ex = r.get("_ex", {})
        sides = []
        for sid, role in SIDE_REFS.get(day, []):
            sr = by_id.get(sid)
            sides.append("%s%s：%s" % (sid, "" if sr else "⚠未命中素材库", role))
        sched.append({
            "天": day, "阶段": phase, "品类": cat, "对标素材ID": mid,
            "对标标题": (r.get("title") or "")[:44], "对标作者": r.get("author"),
            "来源": SOURCE_META.get(r.get("source"), {}).get("name", r.get("source")),
            "内容类型": ct, "产能类型": cap, "模仿档位": gear,
            "产出方向": "Walulu AI玩具投放片", "当日产出": CAPACITY_N.get(cap, 1),
            "时长(s)": r.get("duration_sec"),
            "真实成交额": ex.get("gmv_band"), "GMV指数": ex.get("gmv_index"),
            "转化率": r.get("cvr"), "点击率": r.get("ctr"), "消耗区间": ex.get("spend_bin"),
            "点赞": r.get("likes"), "评论": r.get("comments"), "分享": r.get("shares"),
            "播放/曝光": r.get("play_cnt"),
            "五高分": r.get("_score"),
            "五高可得": (r.get("_detail") or {}).get("可得项"),
            "门槛判定": r.get("_gate") or "⚠未命中素材库",
            "转化水平": r.get("_convlevel") or "—",
            "已拆解类型": r.get("_broken") or "",
            "AI生成": "是" if ex.get("is_ai_video") == 1 else "",
            "红线": "、".join(sorted(r.get("_rlkeys", []))) or "无",
            "副对标/证据补充": "｜".join(sides),
            "排期备注": note,
            "原始链接": (r.get("_link") or {}).get("url") or "",
            "链接状态": link_text(r) if r else "⚠未命中素材库",
            "_r": r,
        })
    return sched


def gap_analysis(rows):
    by_src = {}
    for r in rows:
        by_src.setdefault(r.get("source"), []).append(r)

    def cat_n(src, cat):
        return len([r for r in by_src.get(src, []) if r.get("category") == cat])

    ai = [r for r in rows if r.get("category") == "AI玩具"]
    tp = [r for r in rows if r.get("category") == "牙膏"]
    mb = [r for r in rows if r.get("category") == "母婴"]
    mb_good = [r for r in mb if parse_extra(r).get("gmv_band")
               and parse_extra(r)["gmv_band"] not in ("0~250", "250~500", "500~1000")]
    ai_gmv = [r for r in ai if parse_extra(r).get("gmv_band")]
    tp_gmv = [r for r in tp if parse_extra(r).get("gmv_band")]
    # 五高齐全（5/5可得）的条数
    full5 = [r for r in rows if r["_detail"]["可得项"] == "5/5"]
    ranked = [r for r in rows if r.get("source") not in BENCH_SOURCES and not r["_strategy"]]
    gated = [r for r in ranked if str(r["_gate"]).startswith("达标")]
    strategy = [r for r in rows if r["_strategy"]]
    # 千川关键词覆盖审计：AI玩具在投流侧爆款榜的缺席证据
    qc = [r for r in rows if r.get("source") == "qianchuan_backend"]
    qc_ai = [r for r in qc if r.get("category") == "AI玩具"]
    qc_kw = {}
    for r in qc:
        qc_kw.setdefault(r["_ex"].get("search_keyword") or "未标注", []).append(r)

    gaps = [
        {"缺口": "AI玩具缺口进一步收窄为『毛绒形态的AI玩具』——本轮四平台交叉确认这是空白窗口",
         "现状": "AI玩具%d条中%d条带真实成交额。GMV100w+(名校堂AI口语陪练机/指数205785)与"
                 "50w~100w(同商品另一达人)两条头部均为**硬质学习机形态**；"
                 "毛绒形态最高仍只到5w~10w(团子/雪人挂件)。**本轮新增三重独立证据**："
                 "①千川爆款内容榜5个关键词(玩具/机器人/毛绒/牙膏/早教)共%d条，"
                 "AI玩具品类仅%d条(且是变形机甲，非对话毛绒)；『毛绒』词下成交集中在"
                 "毛绒包包(成交90分/热度99分)、棉拖鞋(成交90分)、兔娃挂件，**无一条AI对话毛绒**；"
                 "②罗盘玩具短视频榜前4名全是拳击机/遥控机器人/投影灯等**硬质电动玩具**；"
                 "③云图玩具30条卖点公式的参考视频里，高曝光条目是智力解扣/积木/跳舞毯。"
                 "对照牙膏%d条带成交、最高100w+" % (len(ai), len(ai_gmv), len(qc), len(qc_ai), len(tp_gmv)),
         "原因": "①AI口语陪练机有**可量化的学业收益**(1~9年级同步单词/口语陪练)，"
                 "妈妈付费理由明确；Walulu的情感陪伴收益难量化，决策周期更长。"
                 "②Walulu客单价599高于毛绒挂件(低客单冲动购买)，短视频直接成交天然更难。"
                 "③蝉妈妈近30天『毛绒』词下无AI对话毛绒进入50w+，说明**该细分尚未被验证跑通**，"
                 "既是缺口也是机会窗口",
         "建议": "①**直接迁移AI口语陪练机的妈妈叙事**：『瞒着老公买』自主决策＋『太省妈了』收益落点，"
                 "把学业收益换成Walulu可验证的陪伴收益(记得娃说过的话/主动接话)，已排入Day1/Day14。"
                 "②毛绒形态仍用低客单挂件成交头部(团子/猫咪帽/捏捏苹果)验证钩子，再迁移到Walulu高客单叙事。"
                 "③剩余补采方向：蝉妈妈 keyword=故事机/儿童礼物/陪伴机器人/AI毛绒 按product_amount排序；"
                 "即创行业筛选器选『母婴宠物』按消耗高排序。**注意AE余额已降至391credits(约14次调用)**"},
        {"缺口": "母婴纯品类优质素材仍不足（本轮已从0补到2条可排）",
         "现状": "母婴%d条，其中带真实成交且非极低档的%d条；可排入15天的2条"
                 "(猫咪毛绒帽GMV25w~50w、小浣熊童装GMV10w~25w)，均为毛绒造型童装/配饰，"
                 "不是母婴刚需品(奶粉/纸尿裤/安全座椅)" % (len(mb), len(mb_good)),
         "原因": "母婴刚需品高成交片多为达人信誉背书型(需粉丝资产)，Walulu新号不可复制；"
                 "而毛绒造型童装/配饰与Walulu形态同构，是可迁移的母婴切口",
         "建议": "母婴不强行扩量；维持『毛绒造型×妈妈视角』交叉切口，"
                 "用母婴×AI玩具(精致妈妈画像)与母婴×牙膏(兔头妈妈/儿童牙膏)覆盖妈妈人群。"
                 "如需纯母婴刚需爆款，改用蝉妈妈 category_id 母婴类目＋product_amount 排序补采"},
        {"缺口": "即创生态互动：**v2判定已撤回**——抽屉层有真值，0是加载态不是真实值",
         "现状": "即创%d条中仅2条有点赞数(JC-TP-23赞2920/评107/转912；JC-V2-01赞128/评6)，"
                 "1条为0(JC-EX-23)，67条为空。**本轮实测修正**：打开素材抽屉→「互动时序分布」"
                 "会给点击/赞/评/转累计真值(AI飞飞兔升级款点击3350/赞128/评6)；"
                 "但抽屉刚打开瞬间四项均显示0，数秒后才加载 → "
                 "**v2『低消耗纯投流互动累计0是真实值』的结论证据不足，已撤回**，"
                 "0一律按待复核处理并退出权重归一" % len([r for r in rows if r.get('source') == 'jichuang_inspiration']),
         "原因": "即创卡片层是投放侧榜单(消耗/ctr/cvr/完播)，生态数藏在抽屉层且异步加载；"
                 "素材标注『仅供浏览请勿盗用』，不暴露原抖音链接。"
                 "另：抽屉内滚动失效、镜头下拉切换不生效，导致镜头1/4正文未完整读取",
         "建议": "①**逐条展开抽屉并等待加载完成**再读互动数，可对15天排期里的即创对标补齐生态三项；"
                 "②本轮已把Day7主对标从JC-EX-23(2/5可得)换成JC-V2-01(4/5可得·达标)，"
                 "依据就是抽屉层真值＋平台原生5镜台词；"
                 "③继续用**跨平台同名对标**双向验证：JC-TP-23↔usmile神话研究所/一探究竟、"
                 "QC-BK-05/QC-NT-15↔兔叔科普片；"
                 "④即创抽屉的逐镜画面＋台词＋说话人标注是**产能资产**，可直接喂storyboard.py，不必先跑whisper"},
        {"缺口": "千川爆款内容榜转化项是归一化「分」，无法与即创/蝉妈妈混算",
         "现状": "千川后台%d条(本轮从5条扩到28条，覆盖玩具/机器人/毛绒/牙膏/早教5个关键词)："
                 "点击率/成交订单金额/热度飙升均为25/50/75/90/99分，非百分比非金额；"
                 "多条成交分显示为–(未显示)。生态四项(播放/赞/评/转)是真值，"
                 "故千川是**除蝉妈妈外唯一能凑齐五高的通道**" % len(qc),
         "原因": "千川榜单对外只给归一化分数，原始CTR/GMV不暴露；"
                 "成交额口径是『由广告带来的』投流归因，与蝉妈妈的全域成交口径不同；"
                 "热度飙升＝周期内播放环比提升率排名，不是绝对热度。"
                 "另：标题搜索会把时间窗重置为『昨天』，搜索后必须再点近30天，否则数据不可比",
         "建议": "排序时千川转化项按 gmv_score/100 归一，**只在千川源内做序数比较**，"
                 "报表显式标注口径；绝对成交判断一律以蝉妈妈GMV指数为准。"
                 "本轮已用千川做**投流侧独立验证**：QC-NT-15(usmile否定式痛点，点击90/成交90/热度75)"
                 "印证已拆解B片钩子家族；QC-NT-06/21/01印证『省妈』叙事。"
                 "补采方向：千川榜按『成交订单金额』排序取Top，再按标题到蝉妈妈反查真实GMV"},
        {"缺口": "云图卖点公式是**聚合级**，不能当单条爆款视频用（v3新增·已隔离）",
         "现状": "云图53条＝35条卖点黄金公式(聚合级)＋18条公式参考视频。"
                 "公式级只给单素材平均消耗(元)与CTR真值＋八大人群，**无成交/播放/赞/评/转**；"
                 "参考视频只给曝光量区间字符串(200~300w/5~10w/<1w)，无赞评转、无视频级CTR。"
                 "时间窗近一周(11-30~12-06)，与千川近30天/即创近3天/罗盘近7天均不同",
         "原因": "云图『行业内容创意锦囊』的产品定位是**卖点组合策略**，不是素材榜；"
                 "它回答『哪几段卖点搭在一起点击率高』，不回答『哪条视频卖得好』",
         "建议": "①已整体划入**策略通道**，不参与五高排序，单独出『云图卖点公式(策略)』表；"
                 "②曝光区间**不折算精确play_cnt**，避免用区间中值冒充真值；"
                 "③正确用法＝拿公式段组合去**约束分镜脚本的卖点顺序**，"
                 "再用蝉妈妈/千川的单片数据验证成交；"
                 "④『下载』按钮走异步导出任务中心，本轮未取到文件，改用翻页截图读全30条玩具公式"},
        {"缺口": "罗盘是唯一给**单视频级成交归因**的通道，但生态四项全缺（v3新增）",
         "现状": "罗盘13条＝4条商品榜＋1条商品详情＋8条单视频。"
                 "单视频级给支付金额区间(¥25万~¥50万 / ¥2,500~¥5,000)、成交件数、"
                 "人数口径点击率、投放贡献成交金额；**无播放/赞/评/转** → 五高仅1/5可得，"
                 "按门槛判定属『证据不足，仅作结构参照』。"
                 "且数据是**行业竞对视角**(登录Walulu毛绒旗舰店看竞品)，非自家账号",
         "原因": "罗盘是经营分析工具，口径是商品/成交，不是内容生态；"
                 "金额与件数全部区间化(平台脱敏)，无法取精确值",
         "建议": "①单视频级进五高清单但**门槛不达标**，只作成交归因证据，不作主对标；"
                 "②商品级(goods/goods_detail)划入策略通道；"
                 "③转化归一**只在罗盘单视频级内**做log归一，绝不与蝉妈妈GMV指数混算"
                 "(罗盘也有『支付金额指数』但量纲不同，v3已把它排除出蝉妈妈归一基准)；"
                 "④补采方向：罗盘牙膏类目未采；冠军视频标题存在第二读数(悬停浮层显示纯标签串)，"
                 "已标title_alt待复核"},
        {"缺口": "**五高门槛**：全平台没有任何一条能同时给齐五项真值＋真实成交金额",
         "现状": "参与五高排序%d条，其中门槛达标(可得项≥4/5且转化可得且>0)%d条，"
                 "五高齐全(5/5)%d条。蝉妈妈是唯一5/5通道(转化为GMV指数)；"
                 "千川5/5但转化是归一化分；即创抽屉层最多4/5；罗盘单视频1/5；云图0/5"
                 % (len(ranked), len(gated), len(full5)),
         "原因": "投放侧(即创/千川/云图/罗盘)与生态侧(蝉妈妈/AE)是两套数据体系，"
                 "平台出于脱敏与产品定位都不给全量。这是**结构性限制，扩采无法消除**",
         "建议": "取舍逻辑已固化：①门槛达标才占15天主对标位；"
                 "②不足者作副对标/证据补充(挂在SIDE_REFS，不占产能)；"
                 "③**跨平台同名/同商品交叉验证**替代单平台全量——"
                 "本轮已做到：usmile(即创JC-TP-23↔千川QC-NT-15↔蝉妈妈兔叔)、"
                 "AI口语陪练机(蝉妈妈两条↔罗盘同类目)、省妈叙事(蝉妈妈↔千川3条↔云图YT-RV-01)；"
                 "④报表逐条列出可得项与门槛判定，绝不把1/5可得的记录包装成『五高爆款』"},
        {"缺口": "**撤回v2结论**：『使用效果段是玩具CTR另一道承重墙』证据不足",
         "现状": "本轮对云图30条玩具公式做边际分析＋天然对照对检验："
                 "①『适用场景』是唯一强证据承重墙——TOY-05(无该段)CTR0.69% vs "
                 "TOY-01(有该段)5.52%，**只差这一段，8.00倍**；"
                 "②『使用效果』的唯一干净对照对是TOY-08(无)3.55% vs TOY-27(有)4.02%，"
                 "**仅1.13倍**，边际均值+0.74pp → **不足以称承重墙，v2该结论撤回**；"
                 "③边际最强段其实是『使用过程』(+1.00pp，8条均值4.55% vs 22条3.55%)，"
                 "且玩具CTR前两名TOY-03(6.01%)/TOY-14(5.96%)都含该段",
         "原因": "v2只看了单条CTR高低(TOY-29缺使用效果CTR2.36%)就下因果结论，"
                 "没有找『只差一个段』的对照对，把相关当成了因果",
         "建议": "①脚本卖点顺序硬约束：**适用场景段不可省**（唯一8倍级证据）；"
                 "②**必须演示使用过程**（边际最强＋前两名共有），Walulu要拍妈妈亲手触摸/对话的过程，"
                 "不能只给『孩子玩得开心』的结果断言；"
                 "③玩具类『价格信息/服务卖点/身体痛点』是**负边际**(-0.88/-0.88/-0.76pp)，"
                 "与Walulu不报价/不打价格战口径天然一致；"
                 "④口腔类ORAL-02含服务卖点+打折活动却CTR6.47%最高 → **品类差异，不可跨品类套用**；"
                 "⑤『人设背书』边际+0.30pp但仅4条样本，证据强度中等，可试不可当定论"},
        {"缺口": "抖音热门榜AE数据陈旧，已整源降权",
         "现状": "AE40条的play_cnt/like_cnt是入榜时点快照，对老视频非当前累计；"
                 "关键词无匹配时回落通用热榜(total=1000是判别信号，本轮已剔除)",
         "原因": "AE榜单接口给的是榜单快照而非视频累计；page_size参数被忽略(实际返回≈10)",
         "建议": "整源可信度×0.70并在报表标注；AE只用于**发现话题与达人线索**，"
                 "选定后一律经蝉妈妈/MoliData复核真实累计值。"
                 "MoliData余额已降至1积分，需充值后才能继续用它补原片互动"},
        {"缺口": "高互动与高成交冲突（本轮取得双向实证样本）",
         "现状": "高互动低成交：宝宝尿床(991粉/赞129880/评论8713/分享118095，GMV仅1000~2500)、"
                 "TheGreenParty小羊(赞73806，GMV=0)、MINISO小猪(赞35304，GMV0~250)、"
                 "一二布布(分享115414，GMV=0)。"
                 "低互动高成交：希希说车(赞5170，GMV10w~25w/销量2500~5000)、"
                 "我叫肖哈哈(曝光仅270万，GMV100w+)",
         "原因": "互动来自话题/情绪/段子，成交来自商品决策点被讲清。"
                 "毛绒品类尤其明显：拟人独白能拉互动，但若不落到可验证能力就不转化",
         "建议": "取舍逻辑：**转化分按真实GMV计，绝不随互动抬高**；"
                 "五高里转化权重30为单项最高，且高互动低成交条目显式打警示。"
                 "Walulu独白必须落到触摸回应/语音对话/跨次记忆的可验证演示，不能只卖萌"},
        {"缺口": "原片本地化不足，节奏复核只覆盖5条（火娃本轮明确『先不急跑whisper』）",
         "现状": "media/已下载5条原片(合计约52MB)，其中7714963276203688522本轮补齐了"
                 "真实成交与互动；其余%d条只有元数据无原片" % (len(rows) - 5),
         "原因": "蝉妈妈给的是抖音播放地址非直链；MoliData可给代理直链但余额仅1积分；"
                 "即创不暴露链接",
         "建议": "优先对15天排期里的15条对标取原片：蝉妈妈播放地址→抖音解析直链→"
                 "复用breakdown.py切镜(scene>0.36)+whisper ASR+rhythm-align对齐。"
                 "MoliData需充值；或按标题在抖音检索定位后人工下载"},
    ]
    return {
        "总真实条数": len(rows), "AI玩具": len(ai), "牙膏": len(tp), "母婴": len(mb),
        "母婴明显优质": len(mb_good), "AI玩具带成交": len(ai_gmv), "牙膏带成交": len(tp_gmv),
        "五高齐全条数": len(full5),
        "参与五高排序": len(ranked), "门槛达标": len(gated), "策略通道": len(strategy),
        "千川条数": len(qc), "千川AI玩具": len(qc_ai),
        "转化中位": {src: round(statistics.median(v), 4) for src, v in {
            s: [r["_avail"]["高转化"] for r in ranked
                if r.get("source") == s and r["_avail"].get("高转化") is not None]
            for s in {r.get("source") for r in ranked}}.items() if len(v) >= 4},
        "千川关键词覆盖": {k: len(v) for k, v in qc_kw.items()},
        "来源分布": {SOURCE_META.get(k, {}).get("name", k): len(v) for k, v in by_src.items()},
        "gaps": gaps,
    }


# ---------------------------------------------------------------------------
# 导出
# ---------------------------------------------------------------------------
def write_xlsx(bench, fresh, strategy, sched, gaps, ctx, fa, dest):
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter
    wb = openpyxl.Workbook()
    thin = Border(*[Side(style="thin", color="BBBBBB")] * 4)
    wrap = Alignment(wrap_text=True, vertical="top")
    hfill = PatternFill("solid", fgColor="1F4E5F")
    hfont = Font(color="FFFFFF", bold=True, size=11)
    star = PatternFill("solid", fgColor="FFF2CC")
    warnfill = PatternFill("solid", fgColor="FCE4D6")
    gmfill = PatternFill("solid", fgColor="E2EFDA")

    def head(ws, n):
        for c in range(1, n + 1):
            cell = ws.cell(row=1, column=c)
            cell.fill, cell.font, cell.alignment, cell.border = hfill, hfont, wrap, thin
        ws.freeze_panes = "A2"

    def body(ws):
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment, cell.border = wrap, thin

    def widths(ws, ws_widths):
        for i, w in enumerate(ws_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w

    linkfont = Font(color="0563C1", underline="single", size=10)

    def put_link(ws, row_i, col_i, r):
        """写入可点击超链接；无法确认的明确标注，绝不填无效地址。"""
        lk = r.get("_link") or {}
        url = lk.get("url") or ""
        c = ws.cell(row=row_i, column=col_i)
        if url:
            c.value, c.hyperlink, c.font = url, url, linkfont
        else:
            c.value, c.fill = "⚠无法确认（未填无效地址）", warnfill

    def put_linkmeta(ws, row_i, col_i, r):
        ws.cell(row=row_i, column=col_i).value = link_text(r)
        if not (r.get("_link") or {}).get("link_one2one"):
            ws.cell(row=row_i, column=col_i).fill = warnfill

    # Sheet1 已拆解基准
    ws = wb.active
    ws.title = "已拆解基准(优先)"
    H = ["基准", "内容类型", "品类", "时长(s)", "点赞", "评论", "分享", "播放",
         "来源", "节奏实测", "可复用爆款要素", "原始链接", "链接状态"]
    ws.append(H)
    bench_meta = {
        "qc:LOCAL-USMILE-B": ("usmile B片", "外星人科普快切对话型", "口腔护理/个护",
                              "均镜2.18s／语速5.32字/s／每句跨刀≥2／每刀10-13字／呼吸口2处4-5s",
                              "快切对话＋外星人科普反差；问答乒乓球节奏；"
                              "本轮蝉妈妈牙膏头部110-180s高成交片与之同型，时长与结构已被市场验证"),
        "dy:7694576561013476671": ("慕狮王板材", "二次配音整活剧情型", "建材/板材",
                                  "老炮腔对快嘴／B-A-B-A-B抢接／报官急眼／亮底牌",
                                  "二次配音整活剧情；点赞10778/评论1262/分享5143验证生态；"
                                  "本轮对照水猴子(整活+商品嵌入价值观→GMV25w~50w)与"
                                  "一二布布(纯段子→GMV=0)，确认整活型带货关键是商品成为剧情冲突的解法"),
    }
    for r in bench:
        name, ct, cat, rhythm, reuse = bench_meta.get(
            r["dedup_key"], (r.get("title"), "", "", "", ""))
        ws.append([name, ct, cat, r.get("duration_sec"), r.get("likes"), r.get("comments"),
                   r.get("shares"), r.get("play_cnt"), r.get("source"), rhythm, reuse])
    head(ws, len(H)); body(ws)
    widths(ws, [16, 24, 16, 9, 9, 8, 8, 9, 22, 46, 66, 46, 40])
    for i, r in enumerate(bench, 2):
        put_link(ws, i, H.index("原始链接") + 1, r)
        put_linkmeta(ws, i, H.index("链接状态") + 1, r)

    # Sheet2 已拆解类型对标（优先呈现）——火娃 MinimaxH3 已拆解过的爆款类型全量前置
    ws = wb.create_sheet("已拆解类型对标(优先)")
    H = ["已拆解类型", "本地基准依据", "品类", "素材ID", "标题", "作者", "来源",
         "时长(s)", "真实成交额", "GMV指数", "点赞", "评论", "分享", "五高分",
         "模仿档位", "占用排期日", "可复用要素 / 迁移说明", "原始链接", "链接状态"]
    ws.append(H)
    day_of = {}
    for s in sched:
        day_of.setdefault(s["对标素材ID"], []).append(str(s["天"]))
    broken_rows = sorted([r for r in fresh if r["_broken"]],
                         key=lambda r: (r["_tier"], -(r["_score"] or 0)))
    for r in broken_rows:
        ex = r["_ex"]
        ws.append([r["_broken"], BROKEN_TYPES.get(r["_broken"], ""), r.get("category"),
                   r.get("material_id"), r.get("title"), r.get("author"),
                   SOURCE_META.get(r.get("source"), {}).get("name"),
                   r.get("duration_sec"), ex.get("gmv_band"), ex.get("gmv_index"),
                   r.get("likes"), r.get("comments"), r.get("shares"), r["_score"],
                   ex.get("gear_hint"),
                   "Day" + "/".join(day_of.get(r["dedup_key"], [])) if day_of.get(r["dedup_key"]) else "未排入(备选)",
                   ex.get("note") or reason_of(r)])
    head(ws, len(H)); body(ws)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.fill = star
        if row[8].value and str(row[8].value).strip() != "0":
            row[8].fill = gmfill
    widths(ws, [22, 46, 9, 20, 40, 16, 22, 8, 11, 11, 9, 8, 9, 8, 9, 14, 90, 46, 40])
    for i, r in enumerate(broken_rows, 2):
        put_link(ws, i, H.index("原始链接") + 1, r)
        put_linkmeta(ws, i, H.index("链接状态") + 1, r)

    # Sheet3 内容清单（排序）
    ws = wb.create_sheet("内容清单(排序)")
    H = ["排序", "品类优先级", "素材ID", "标题", "作者", "品类", "内容类型", "已拆解类型",
         "来源平台", "可信度", "时长(s)", "真实成交额", "GMV指数", "销量区间",
         "转化率", "点击率", "3s完播率", "消耗区间", "播放/曝光", "点赞", "评论", "分享",
         "收藏", "粉丝数", "AI生成", "五高分", "五高可得", "五高门槛", "转化水平",
         "数据缺失项", "红线/需改写", "警示", "入选理由",
         "原始链接", "链接状态", "链接定位路径"]
    ws.append(H)
    for i, r in enumerate(fresh, 1):
        ex = r["_ex"]
        meta = SOURCE_META.get(r.get("source"), {})
        ws.append([i, r["_tier"], r.get("material_id"), r.get("title"), r.get("author"),
                   r.get("category"), ex.get("content_type"), r["_broken"] or "",
                   meta.get("name", r.get("source")), meta.get("factor"),
                   r.get("duration_sec"), ex.get("gmv_band"), ex.get("gmv_index"),
                   ex.get("volume_band"), r.get("cvr"), r.get("ctr"),
                   ex.get("three_s_completion"), ex.get("spend_bin"),
                   r.get("play_cnt"), r.get("likes"), r.get("comments"), r.get("shares"),
                   ex.get("favorites"), ex.get("fans_cnt"),
                   "是" if ex.get("is_ai_video") == 1 else "",
                   r["_score"], r["_detail"]["可得项"], r["_gate"], r["_convlevel"],
                   r.get("data_quality"),
                   "、".join(sorted(r["_rlkeys"])) or "无",
                   "；".join(r["_warn"]), reason_of(r)])
    head(ws, len(H)); body(ws)
    i_broken, i_gmv = H.index("已拆解类型"), H.index("真实成交额")
    i_warn, i_gate = H.index("警示"), H.index("五高门槛")
    for row in ws.iter_rows(min_row=2):
        if row[i_broken].value:
            for cell in row:
                cell.fill = star
        if row[i_gmv].value:
            # '0' = 平台确认零成交 → 橙色警示，绝不可与真实成交同涂绿色
            row[i_gmv].fill = warnfill if str(row[i_gmv].value).strip() == "0" else gmfill
        if row[i_warn].value:
            row[i_warn].fill = warnfill
        g = str(row[i_gate].value or "")
        row[i_gate].fill = gmfill if g.startswith("达标") else warnfill
    widths(ws, [5, 8, 20, 44, 16, 9, 22, 20, 22, 7, 8, 11, 11, 11, 8, 8, 9, 9,
                11, 10, 9, 10, 9, 10, 7, 8, 8, 26, 26, 22, 22, 34, 60, 46, 40, 60])
    i_cl = H.index("转化水平")
    for row in ws.iter_rows(min_row=2):
        if str(row[i_cl].value or "").startswith("合格非高"):
            row[i_cl].fill = warnfill
    for i, r in enumerate(fresh, 2):
        put_link(ws, i, H.index("原始链接") + 1, r)
        put_linkmeta(ws, i, H.index("链接状态") + 1, r)
        ws.cell(row=i, column=H.index("链接定位路径") + 1).value = \
            (r.get("_link") or {}).get("link_locate") or "—"

    # Sheet3 五高明细（透明加权）
    ws = wb.create_sheet("五高评分明细")
    H = ["素材ID", "标题", "来源", "高转化(30)", "高播放(20)", "高点赞(20)",
         "高评论(15)", "高转发(15)", "可得项", "原始分", "可信度系数",
         "覆盖率系数", "冲突系数", "生态均值", "五高分", "转化口径", "播放口径"]
    ws.append(H)
    for r in fresh:
        d = r["_detail"]
        ws.append([r.get("material_id"), (r.get("title") or "")[:36],
                   SOURCE_META.get(r.get("source"), {}).get("name"),
                   d["高转化"], d["高播放"], d["高点赞"], d["高评论"], d["高转发"],
                   d["可得项"], d["原始分"], d["可信度系数"],
                   d["覆盖率系数"], d["冲突系数"], d["生态均值"], r["_score"],
                   d["转化口径"], d["播放口径"]])
    head(ws, len(H)); body(ws)
    widths(ws, [20, 38, 22, 11, 11, 11, 11, 11, 8, 9, 11, 11, 9, 9, 9, 44, 34])
    zerofill = PatternFill("solid", fgColor="FCE4D6")
    for row in ws.iter_rows(min_row=2):
        if row[12].value == 0.75:            # 冲突降权行
            row[12].fill = zerofill
        if row[8].value in ("1/5", "2/5"):   # 证据不足行
            row[8].fill = warnfill

    # Sheet4 15天排期
    ws = wb.create_sheet("15天发布排期")
    H = ["天", "阶段", "品类", "对标素材ID", "对标标题", "对标作者", "来源",
         "内容类型", "产能类型", "当日产出", "产出方向", "模仿档位",
         "时长(s)", "真实成交额", "GMV指数", "转化率", "点击率", "消耗区间",
         "播放/曝光", "点赞", "评论", "分享", "五高分", "五高可得", "门槛判定", "转化水平",
         "已拆解类型", "AI生成", "红线", "副对标/证据补充", "排期备注",
         "原始链接", "链接状态"]
    ws.append(H)
    for s in sched:
        ws.append([s[k] for k in H])
    head(ws, len(H)); body(ws)
    phase_fill = {"启动期": "E2EFDA", "放量期": "DDEBF7", "优化期": "FFF2CC"}
    i_phase, i_gate, i_broken = H.index("阶段"), H.index("门槛判定"), H.index("已拆解类型")
    for row in ws.iter_rows(min_row=2):
        f = phase_fill.get(row[i_phase].value)
        if f:
            row[i_phase].fill = PatternFill("solid", fgColor=f)
        if row[i_broken].value:
            row[i_broken].fill = star
        g = str(row[i_gate].value or "")
        row[i_gate].fill = gmfill if g.startswith("达标") else warnfill
        if str(row[H.index("转化水平")].value or "").startswith("合格非高"):
            row[H.index("转化水平")].fill = warnfill
    widths(ws, [5, 9, 9, 22, 40, 16, 22, 26, 9, 9, 20, 9, 8, 11, 11, 8, 8, 9,
                11, 10, 9, 10, 8, 8, 26, 26, 20, 7, 22, 90, 100, 46, 40])
    for i, s in enumerate(sched, 2):
        r = s.get("_r") or {}
        if r:
            put_link(ws, i, H.index("原始链接") + 1, r)
            put_linkmeta(ws, i, H.index("链接状态") + 1, r)

    # Sheet5 云图卖点黄金公式（策略通道·聚合级，不参与五高排序）
    ws = wb.create_sheet("云图卖点公式(策略)")
    H = ["公式ID", "赛道", "源内排名", "卖点组合公式", "CTR(真值)", "单素材平均消耗(元)",
         "八大人群命中", "含精致妈妈", "含使用过程", "含适用场景", "含价格信息",
         "时间窗", "口径", "可迁移结论"]
    ws.append(H)
    for f in sorted(fa["formulas"], key=lambda x: (x["track"] != "玩具", -x["ctr"])):
        r = next((z for z in strategy if z.get("material_id") == f["id"]), {})
        ex = r.get("_ex", {})
        ws.append([f["id"], f["track"], r.get("rank_pos"), f["formula"],
                   f["ctr"], f["cost"], f["personas"],
                   "是" if "精致妈妈" in f["personas"] else "",
                   "是" if "使用过程" in f["segs"] else "",
                   "是" if "适用场景" in f["segs"] else "",
                   "是" if "价格信息" in f["segs"] else "",
                   ex.get("time_window"), "聚合级(非单片)；无成交/播放/赞/评/转",
                   ex.get("note")])
    head(ws, len(H)); body(ws)
    for row in ws.iter_rows(min_row=2):
        if row[7].value:
            row[7].fill = star
        if row[10].value:
            row[10].fill = warnfill      # 玩具类含价格信息＝负边际，警示
    widths(ws, [18, 7, 9, 52, 10, 16, 26, 11, 11, 11, 11, 24, 34, 96])

    # Sheet6 卖点段边际分析（判断哪一段真正承重）
    ws = wb.create_sheet("卖点段边际分析")
    H = ["赛道", "卖点段", "出现条数", "出现CTR均值(%)", "未出现条数", "未出现CTR均值(%)",
         "边际差(pp)", "解读"]
    ws.append(H)
    for s in fa["segments"]:
        d = s["边际差(pp)"]
        if s["赛道"] == "玩具":
            note = ("正边际：该段出现时CTR更高" if d > 0 else
                    "负边际：该段出现时CTR反而更低（玩具类不宜强调）")
            if s["卖点段"] in ("价格信息", "服务卖点", "身体痛点") and d < 0:
                note += "；与Walulu『不报价/不打价格战』口径天然一致"
            if s["卖点段"] == "适用人群" and d < 0:
                note += "；与蝉妈妈『人群标签假设不如可观察结果』结论同向"
        else:
            note = "口腔类样本仅5条，边际只作方向参考，不可跨品类套用到玩具"
        ws.append([s["赛道"], s["卖点段"], s["出现条数"], s["出现CTR均值"],
                   s["未出现条数"], s["未出现CTR均值"], d, note])
    ws.append([])
    ws.append(["天然对照对（两条公式只差一个段＝最接近因果的证据）"])
    ws.append(["赛道", "差异段", "无该段ID", "无段CTR(%)", "有该段ID", "有段CTR(%)",
               "CTR倍数", "证据强度"])
    for p in fa["pairs"]:
        ws.append([p["赛道"], p["差异段"], p["无该段"], p["无段CTR"],
                   p["有该段"], p["有段CTR"], p["CTR倍数"], p["证据强度"]])
    head(ws, 8); body(ws)
    for row in ws.iter_rows(min_row=2):
        if isinstance(row[6].value, (int, float)) and row[6].value >= 3:
            for cell in row:
                cell.fill = gmfill
    widths(ws, [8, 14, 11, 16, 12, 18, 12, 80])

    # Sheet7 罗盘成交归因（策略通道：商品级；单视频级已进五高清单）
    ws = wb.create_sheet("罗盘成交归因(策略)")
    H = ["记录ID", "层级", "是否进五高", "商品/视频标题", "店铺/作者", "支付金额区间",
         "投放贡献成交", "成交件数", "点击(人数/次数)", "点击率(人数)", "带货视频数", "达人数",
         "价格带", "五高可得", "时间窗", "口径", "结论"]
    ws.append(H)
    cp_all = ([r for r in strategy if r.get("source") == "compass_rank"]
              + [r for r in fresh if r.get("source") == "compass_rank"])
    cp_all.sort(key=lambda r: ({"goods": 0, "goods_detail": 1}.get(r["_ex"].get("record_kind"), 2),
                               -(_num(r["_ex"].get("gmv_low")) or 0)))
    for r in cp_all:
        ex = r["_ex"]
        va = ex.get("video_analysis") or {}
        kind = ex.get("record_kind")
        ws.append([r.get("material_id"),
                   {"goods": "商品级聚合", "goods_detail": "商品级详情",
                    "video": "单视频级"}.get(kind, kind),
                   "否(策略通道)" if kind in STRATEGY_KINDS else "是(转化1项)",
                   r.get("title"), ex.get("shop") or r.get("author"), ex.get("gmv_band"),
                   ex.get("ad_gmv_band"), ex.get("volume_band") or ex.get("items_band"),
                   ex.get("click_band") or ex.get("ad_click_band"),
                   ex.get("person_ctr_band"),
                   ex.get("video_cnt_band") or va.get("带货视频数"),
                   va.get("视频带货达人数"), ex.get("price_band") or ex.get("lowest_price"),
                   r["_detail"]["可得项"], ex.get("time_window"),
                   "商品维度＋区间字符串；无播放/赞/评/转；行业竞对视角",
                   ex.get("note")])
    head(ws, len(H)); body(ws)
    for row in ws.iter_rows(min_row=2):
        if row[2].value and str(row[2].value).startswith("是"):
            row[2].fill = gmfill
        if row[5].value:
            row[5].fill = gmfill
    widths(ws, [12, 13, 14, 46, 22, 15, 15, 13, 15, 13, 12, 9, 13, 9, 26, 40, 96])

    # Sheet8 即创逐镜台词（产能资产：可直接喂 storyboard.py，不必先跑 whisper）
    ws = wb.create_sheet("即创逐镜台词(产能)")
    H = ["素材ID", "标题", "品类", "人群", "消耗", "ctr", "cvr", "3s完播",
         "镜号", "时长区间", "镜头类型", "说话人", "台词", "画面描述", "读取状态",
         "Walulu迁移说明"]
    ws.append(H)
    shot_rows = [r for r in fresh if r["_ex"].get("shots")]
    shot_rows.sort(key=lambda r: (0 if isinstance(r["_ex"]["shots"][0], dict) else 1,
                                  r.get("material_id") or ""))
    for r in shot_rows:
        ex = r["_ex"]
        shots = ex.get("shots") or []
        for i, s in enumerate(shots, 1):
            if isinstance(s, dict):
                no, span, typ = s.get("no", i), s.get("span"), s.get("type")
                line, spk = s.get("line"), s.get("speaker")
                vis, rs = s.get("visual"), s.get("read_status")
            else:
                no, span, typ, line, spk, vis, rs = i, None, None, str(s), None, None, "字符串片段"
            ws.append([r.get("material_id"), r.get("title"), r.get("category"),
                       ex.get("persona"), ex.get("spend_bin"), r.get("ctr"), r.get("cvr"),
                       ex.get("three_s_completion"), no, span, typ, spk, line, vis, rs,
                       ex.get("note") if i == 1 else ""])
    head(ws, len(H)); body(ws)
    for row in ws.iter_rows(min_row=2):
        if row[14].value and "未读取" in str(row[14].value):
            row[14].fill = warnfill
    widths(ws, [12, 34, 9, 12, 9, 8, 8, 9, 6, 11, 20, 10, 60, 80, 26, 90])

    # Sheet9 缺口
    ws = wb.create_sheet("缺口与补充建议")
    H = ["缺口", "现状", "原因", "补充建议"]
    ws.append(H)
    for g in gaps["gaps"]:
        ws.append([g["缺口"], g["现状"], g["原因"], g["建议"]])
    head(ws, len(H)); body(ws); widths(ws, [34, 70, 56, 80])

    # Sheet6 平台采集台账与口径
    ws = wb.create_sheet("平台台账与口径")
    H = ["来源平台", "条数", "可信度系数", "口径说明", "五高可得性", "降权/取舍理由"]
    ws.append(H)
    for k, v in gaps["来源分布"].items():
        meta = next((m for m in SOURCE_META.values() if m["name"] == k), {})
        ws.append([k, v, meta.get("factor"), meta.get("caliber"),
                   meta.get("five"), meta.get("why")])
    head(ws, len(H)); body(ws); widths(ws, [26, 7, 11, 60, 52, 56])

    # Sheet7 数据标准与取舍
    ws = wb.create_sheet("数据标准与取舍")
    rows = [
        ["项", "说明"],
        ["样本规模", "真实素材%d条（另有3条sample_mock虚构演示已排除）；来源7个平台通道。"
         "其中**参与五高排序%d条**、**策略通道%d条**(云图公式/罗盘商品级，聚合级非单片)、"
         "已拆解基准2条" % (gaps["总真实条数"], gaps["参与五高排序"], gaps["策略通道"])],
        ["五高入选门槛(v3新增)", "火娃要求『入选内容需**整体**满足高转化/高播放/高点赞/高评论/高转发』。"
         "全平台没有任何一条能同时给齐五项真值＋真实成交金额（结构性限制），故固化门槛："
         "**可得项≥4/5 且 转化项源内归一值≥0.25** 才算达标，才占15天主对标位。"
         "0.25线专门挡零成交与极低成交尾部：蝉妈妈GMV『0』→0.000、『0~250』→0.161均不达标，"
         "『250~500』→0.288起达标。本轮参与排序%d条中达标%d条、五高齐全(5/5)%d条。"
         "不足者作副对标/证据补充(SIDE_REFS)，不占产能，报表逐条标注门槛判定"
         % (gaps["参与五高排序"], gaps["门槛达标"], gaps["五高齐全条数"])],
        ["转化水平二次标注(v3新增)", "**达标≠转化顶尖**。log归一压缩量级差异(蝉妈妈GMV 1w~2.5w→0.54、"
         "100w+→0.86~1.00)，单看归一值判断不了是否真『高转化』。故另以**源内中位**为界二次标注："
         "≥中位＝高转化；<中位＝合格非高(橙色警示)。源内中位：%s。"
         "15天排期中Day7 JC-V2-01属合格非高(cvr2.31%%<即创中位6.35%%)，"
         "是**产能资产型选片**(唯一带平台原生5镜台词的同品类对标)，"
         "高转化依据由Day1(GMV100w+)与Day14(GMV50w~100w)承担，如实标注不包装"
         % "／".join("%s %.3f" % (SOURCE_META.get(k, {}).get("name", k), v)
                     for k, v in sorted((gaps.get("转化中位") or {}).items()))],
        ["策略通道(v3新增)", "云图卖点公式是**卖点组合聚合级**、罗盘商品级是**一个商品(含上百条视频)的汇总**，"
         "二者都不是单条爆款视频，若混进五高清单会凭聚合口径压过真实单片。"
         "故整体隔离，单独出『云图卖点公式(策略)』『罗盘成交归因(策略)』两表。"
         "罗盘**单视频级**(record_kind=video)才进五高，转化用支付金额下限在罗盘源内log归一"],
        ["筛选范围与优先级", "AI玩具(核心)>牙膏(次级)>母婴(仅明显优质纳入)；"
         "已拆解爆款类型(外星人科普快切对话/二次配音整活剧情/AI视觉数字人)一并纳入并优先呈现"],
        ["数据标准(五高)", "高转化30／高播放20／高点赞20／高评论15／高转发15，"
         "缺失分量按可得项重新归一权重；最终分 = 原始分 × 来源可信度系数 × 覆盖率系数 × 冲突系数"],
        ["覆盖率降权(新增)", "权重归一会让「只可得1-2项」的记录凭单项高分虚高、压过五高齐全的真实成交片。"
         "故乘 0.70+0.30×可得项/5：5/5→×1.00，2/5→×0.82，1/5→×0.76。"
         "证据完整度本身计入总分，投放侧封闭库(即创)不再因缺生态数而占便宜"],
        ["零成交≠缺失(新增)", "蝉妈妈销售额『0』是**平台确认零成交的真实值**，『-』/空才是缺失。"
         "零成交进转化维度计0分(权重30照常参与)，缺失才退出权重归一。"
         "修复前 TheGreenParty小羊(赞73806/GMV=0)、一二布布(分享115414/GMV=0) "
         "被当缺失逃逸转化维度、仅凭互动排到第9名，与既定取舍逻辑自相矛盾"],
        ["口径①即创(v3修正)", "卡片层ctr/cvr是真百分比(8%/6%封顶归一)；消耗区间作播放代理(×0.8)。"
         "**抽屉层「互动时序分布」有点击/赞/评/转累计真值**(本轮实测JC-V2-01点击3350/赞128/评6)，"
         "但抽屉刚打开瞬间四项显示0、数秒后才加载 → "
         "**v2『0是低消耗纯投流真实值』的判定已撤回**，0一律按待复核处理并退出权重归一。"
         "抽屉层另给逐镜画面＋台词＋说话人标注＋镜头时长区间＝产能资产"],
        ["口径②千川榜", "点击率/成交订单金额/热度飙升是归一化「分」(25/50/90)，"
         "按gmv_score/100归一，**只在千川源内序数比较，绝不与即创ctr/cvr混算**"],
        ["口径③蝉妈妈", "销售额/销量是区间字符串；排序用连续的销售额指数(0.6)＋销量指数(0.4)；"
         "play_cnt实为预估曝光；转发数字段恒0，真实传播取分享数；收藏数为独有维度"],
        ["口径④抖音AE", "play_cnt/like_cnt是陈旧入榜快照非累计，整源×0.70；"
         "关键词无匹配会回落通用热榜(total=1000为判别信号，已剔除)"],
        ["口径⑤巨量云图(v3新增)", "卖点黄金公式＝**卖点组合聚合级**(非单素材)；单素材平均消耗(元)与CTR是真值"
         "＋八大人群；**无成交/播放/赞/评/转**。下挂参考视频只给曝光量区间字符串"
         "(200~300w/5~10w/<1w)，**不折算精确play_cnt**。时间窗近一周(11-30~12-06)。"
         "可信度×0.85(官方投放侧真值但聚合口径＋时间窗与他源不同)"],
        ["口径⑥抖音罗盘(v3新增)", "商品维度＋**单视频级成交归因**(全平台唯一)；金额/件数全区间字符串；"
         "『商品点击率(人数)』是**人数口径非素材ctr**，不进五高；另有投放贡献成交金额/点击次数单列。"
         "**无生态四项**；时间窗近7天(12/01~12/07)；行业竞对视角(非自家账号)。"
         "可信度×0.90。⚠罗盘也有『支付金额指数』但量纲与蝉妈妈不同，"
         "v3已把它排除出蝉妈妈归一基准，避免污染"],
        ["计数类跨源可比", "播放/点赞/评论/转发均为累计计数(除AE快照)，用全库log归一，可横向比较"],
        ["转化类不可混算", "即创真百分比／千川归一化分／蝉妈妈GMV指数／罗盘单视频支付金额下限**四套口径**，"
         "**各源内部先归一到0-1再进同一权重**，报表逐条列出转化口径。"
         "云图无成交数据，转化项直接缺失(不用CTR冒充转化)"],
        ["时间窗不可混算(v3新增)", "即创近3天／千川近30天／蝉妈妈近30天／云图近一周(11-30~12-06)／"
         "罗盘近7天(12/01~12/07)／AE入榜快照。**不同时间窗的绝对值不可直接比大小**，"
         "故转化类一律源内归一；计数类虽跨源log归一，报表仍逐条标注来源与时间窗"],
        ["指标冲突取舍①", "高转化vs低消耗：cvr>20%且消耗<500(或未显示)判小样本，转化分×0.4并警示"],
        ["指标冲突取舍②", "高互动vs低成交：转化分按真实GMV计，**绝不随互动抬高**。"
         "实证：宝宝尿床赞129880但GMV1000~2500；TheGreenParty小羊赞73806但GMV=0；"
         "反向：希希说车赞5170却GMV10w~25w"],
        ["冲突降权(新增)", "转化可得且<0.25、而点赞/评论/转发均值>0.65 → 总分×0.75并打警示，"
         "定位为『取舍样本/反面证据』不占主推位。这样高赞零成交片既不会被误当缺失抬高，"
         "也不会被一刀切埋没——仍留在清单里供拆解钩子，只是排不到前面"],
        ["指标冲突取舍③", "高曝光vs低成交：同商品小浣熊童装，曝光700万条GMV仅5000~1w，"
         "曝光300万条GMV10w~25w → 以GMV指数为主、曝光为辅"],
        ["指标冲突取舍④", "品类优先级是排序首键不混入分数；同档按五高分，已拆解类型同分优先"],
        ["ctr离群判定(新增)", "ctr只在即创源内比（真百分比）。≥源内中位3倍判离群：JC-EX-08 ctr37.56%"
         "＝中位4.22%的8.9倍，且消耗仅500+、cvr缺失 → 疑小样本/口径异常，"
         "只作钩子线索不作已验证冠军，Day7档位由照搬降为替换。"
         "ctr不进五高分数（五高＝转化/播放/赞/评/转），单列警示避免误导钩子设计"],
        ["清单排序≠排期选片", "内容清单按『品类优先级×五高分』排；15天排期另按**可拆解资产**选片："
         "Day1选JC-EX-23(25.41分/2项可得)因它是唯一带完整逐镜台词解析的同品类对标；"
         "Day7选JC-EX-08(28.88分/1项可得)因AI毛绒情绪反应与Walulu形态最接近。"
         "低分≠不选，但必须写明选片理由与证据局限，不与高分真实成交片混为一谈"],
        ["指标冲突取舍⑤", "跨品类(牙膏→Walulu)专业内容不可照搬，标需改写，"
         "只迁移叙事结构给Walulu方向，不自动编专业台词"],
        ["指标冲突取舍⑥(v3新增)", "**门槛达标者优先呈现**：同品类档内先按『达标/不足』分层再按五高分。"
         "罗盘CP-V-01转化项满分(¥25万~¥50万＝该商品7天总额)但仅1/5可得 → "
         "覆盖率已降0.76，且显式后置到达标条目之后，避免把单项满分误读成五高爆款；"
         "它仍挂Day1/Day14副对标位发挥证据价值"],
        ["指标冲突取舍⑦(v3新增)", "高点击vs低成交的罗盘实证：CP-V-05『这AI机器人也太懂孩子的』"
         "点击率↑30%-35%但成交↓60%-65% → 与蝉妈妈高互动低成交同构，转化分绝不随点击/互动抬高"],
        ["相关≠因果(v3自我撤回)", "v2由『TOY-29缺使用效果段CTR2.36%』推出『效果段是承重墙』。"
         "本轮用天然对照对检验：该段唯一干净对照TOY-08(无)3.55% vs TOY-27(有)4.02%仅1.13倍 → **撤回**。"
         "真正有8.00倍级证据的是『适用场景』段(TOY-05无0.69% vs TOY-01有5.52%)。"
         "方法论固化：判断承重墙必须找**只差一个段**的对照对，不能只看单条CTR高低"],
        ["红线扫描", "price_war价格战/belittle贬损/efficacy功效承诺/child_on_screen孩子出镜/"
         "fake_stock虚假库存；命中即标需改写并给Walulu口径替代方向"],
        ["时长市场验证", "蝉妈妈牙膏头部成交片集中110-180s且大量is_ai=1；"
         "v07的141.75s落在该区间中位，时长选择已被市场验证。"
         "**但长时长不保证成交**：早教卡片机119.7s只跑1w~2.5w、国学机279.8s跑GMV=0、"
         "三丽鸥挂件149.6s只跑500~1000；对照祎祎子298.2s跑50w~100w(强销售角色剧情)。"
         "决定成交的是内容密度与痛点强度，不是秒数"],
        ["AI生成路线验证", "chikoku棉拖鞋(is_ai=1)GMV50w~100w；牙膏GMV冠军深空信号站(is_ai=1)"
         "100w+；『AI哟不错哦』账号带#ai创作浪潮计划话题 → AI生成带货已跑通大额成交"],
        ["裂变策略验证(本轮修正)", "正证：捏捏苹果同商品同文案两条不同达人皆跑GMV1w~2.5w；"
         "AI口语陪练机同商品不同达人分别跑100w+与50w~100w；兔叔科普同账号3条上榜。"
         "**反证：电子宠物机同商品同文案几乎一字不差、同为36.5s，达人木头喵(粉38837)GMV5w~10w，"
         "专卖店账号(粉4040)GMV=0**（互动不低：赞2376/分享1051/收藏1732）。"
         "结论：裂变前提是账号有信任资产/人设承载，不是无脑复制文案。"
         "Walulu新号裂变须先建立妈妈人设与真实试用证据"],
        ["省妈＝核心转化词(新增)", "AI口语陪练机『太省妈了』、磁力积木『省妈又益智』『电视不要，妈也不喊了』、"
         "便携磁力片『全程都不会吵闹的哄娃神器』——多条高成交片共用同一妈妈收益落点。"
         "Walulu应把能力写成妈妈可观察的行为结果，不写『孩子太喜欢』式代言断言"],
        ["粉丝量≠成交(新增)", "三组天然对照：①同商品磁力积木，粉12356跑25w~50w vs 粉438501(35倍)跑5w~10w；"
         "②同商品便携磁力片，粉18456跑5w~10w vs 粉17599跑2.5w~5w；"
         "③高粉反例：粉242万跑1000~2500、粉311万跑GMV=0。"
         "差异在钩子角度(可观察结果 > 人群标签假设)，对Walulu新号意味着不必等粉丝量"],
        ["矩阵裂变真相(v3新增·罗盘)", "罗盘竞品详情：某AI遥控机器人近7天带货视频**112条、达人只有1个**，"
         "其中**1条视频支付金额¥25万~¥50万＝该商品7天总额**，其余111条每条仅¥2,500~¥1万。"
         "且CP-V-08与冠军**同标题**却只跑¥2,500~¥5,000(1/50~1/100)。"
         "→ **裂变不是平均主义：1条主爆款扛几乎全部成交，111条陪跑；照搬标题不等于复制爆款**，"
         "必须同时复制结构与投放节奏。排期据此把资源集中在主对标，副材料只挂SIDE_REFS不占产能"],
        ["视频少而精＞多而散(v3新增)", "罗盘商品榜rank1：视频50-75条跑¥50万~¥75万；"
         "rank2：视频100-250条只跑¥25万~¥50万；rank3：**首次上榜、视频0-25条、"
         "点击仅2.5万~5万**(rank1/2的1/4~1/5)却跑¥25万~¥50万。"
         "→ 点击-成交效率＞大曝光，精准人群比泛流量值钱"],
        ["免门槛＝跨平台转化词(v3新增)", "四重独立验证：①蝉妈妈『不用插卡不用联网不用连手机』GMV50w~100w；"
         "②云图TOY-03(CTR6.01%玩具最高)关键词全是『无需…/免…/简单…』、TOY-14含『无需插电联网』；"
         "③罗盘冠军标题『能语音，能手势，能遥控』＝能力三连排比；"
         "④云图参考视频『跳舞毯无网也能玩…超省心』。"
         "→ Walulu迁移『不用连手机/不用订阅/不用教它说话』**须以真实能力为据，不虚构免订阅承诺**"],
        ["省妈＝四平台验证(v3强化)", "①蝉妈妈『电视不要，妈也不喊了』『太省妈了』；"
         "②千川『谁说娃不好带啊，这娃也太好带了吧』(播放76.8万)、"
         "『没想到女儿能安安静静的玩好久』(播放72.7万/赞2101)、『我家宝宝昨天下午踢了几小时』；"
         "③云图『孩子最近不玩手机了…一玩就是一下午』(曝光200~300w，玩具类唯一高曝光)；"
         "④即创AI飞飞兔尾段『早教都省了不少心』。"
         "→ 必须写成**妈妈可观察的行为结果**，不写『孩子太喜欢』式代言断言"],
        ["卖点承重墙(v3新增·含撤回)", "对云图30条玩具公式做边际分析＋天然对照对检验："
         "**『适用场景』是唯一强证据承重墙**(TOY-05无该段0.69% vs TOY-01有该段5.52%，只差这一段，8.00倍)；"
         "**边际最强段是『使用过程』**(+1.00pp，且CTR前两名TOY-03/TOY-14都含该段)；"
         "**撤回v2『使用效果是另一道承重墙』**——其唯一干净对照对TOY-08(无)3.55% vs TOY-27(有)4.02%仅1.13倍，"
         "证据不足。玩具类『价格信息/服务卖点/身体痛点』是负边际(-0.88/-0.88/-0.76pp)，"
         "与Walulu不报价口径一致；但口腔ORAL-02含服务卖点+打折却CTR6.47%最高＝**品类差异不可跨套**"],
        ["人设背书可替代价格(v3新增)", "云图TOY-14(适用人群+适用场景+使用过程+使用效果+**人设背书**)"
         "CTR5.96%＝玩具第2高，人群含精致妈妈，消耗仅692元(低成本高点击)；"
         "『人设背书』段边际+0.30pp但仅4条样本＝**证据强度中等，可试不可当定论**。"
         "与蝉妈妈裂变反证(同文案达人GMV5w~10w vs 专卖店GMV=0)同向：信任资产是成交前提"],
        ["纯标签型四平台一致证伪(v3新增)", "千川QC-NT-08毛绒包包(纯标签穿搭)播放402万/赞27541但品类是服饰；"
         "云图YT-RV-06、罗盘CP-V-02/03/04/07均为纯标签或弱叙事，成交落在¥2,500~¥1万低档。"
         "→ 标签堆砌能拿曝光，拿不到成交；与蝉妈妈一二布布(分享115414/GMV=0)同结论"],
        ["产能假设", "H3完整模仿片(≥100s/≥10单元)≈1条/天；轻量快切(25-45s/3-5单元)≈2条/天；"
         "爆款裂变(复用单元)≈3条/天。**15天合计产出见下行**"],
        ["15天排期总量", sched_summary()],
        ["排期口径澄清(v3修正)", "排期表『品类』列＝**对标素材所属赛道**，不是产出片品类。"
         "15天全部产出**Walulu AI玩具投放片**；牙膏/母婴对标只迁移叙事结构(标需改写)。"
         "v2把Day15水猴子(bop修护牙膏)误标为AI玩具，v3已修正为牙膏"],
        ["排除项", "source=sample_mock的3条虚构演示；策略通道(云图公式/罗盘商品级)不进五高清单；"
         "跨品类参照只作钩子/取舍参照不排入主对标"],
    ]
    for r in rows:
        ws.append(r)
    head(ws, 2); body(ws)
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 116

    # Sheet13 链接台账（全量269条）——火娃要求：每条都要有可点击原始链接，
    # 无法一一对应的明确标注，不留空、不填无效地址
    ws = wb.create_sheet("链接台账(全量)")
    H = ["素材ID", "标题", "品类", "来源平台", "原始链接(可点击)", "链接状态",
         "对应层级", "需登录", "一一对应到单条", "定位路径", "说明/局限", "本地原片"]
    ws.append(H)
    allrows = bench + fresh + strategy
    order = {"permalink": 0, "backend_permalink": 1, "local_file": 2,
             "parent_page": 3, "entry_only": 4, "unverified": 5}
    allrows = sorted(allrows, key=lambda r: (
        order.get((r.get("_link") or {}).get("link_status"), 9),
        r["_tier"], -(r["_score"] or 0)))
    for r in allrows:
        lk = r.get("_link") or {}
        ws.append([r.get("material_id"), r.get("title"), r.get("category"),
                   SOURCE_META.get(r.get("source"), {}).get("name", r.get("source")),
                   lk.get("url") or "", lk.get("link_label") or "无法确认",
                   lk.get("link_scope") or "—",
                   "是" if lk.get("link_login") else "否",
                   "是" if lk.get("link_one2one") else "否",
                   lk.get("link_locate") or "—", lk.get("link_note") or "",
                   lk.get("link_local") or ""])
    head(ws, len(H)); body(ws)
    for i, r in enumerate(allrows, 2):
        put_link(ws, i, H.index("原始链接(可点击)") + 1, r)
        if not (r.get("_link") or {}).get("link_one2one"):
            ws.cell(row=i, column=H.index("一一对应到单条") + 1).fill = warnfill
        if (r.get("_link") or {}).get("link_status") == "permalink":
            ws.cell(row=i, column=H.index("链接状态") + 1).fill = gmfill
    widths(ws, [20, 44, 9, 24, 52, 16, 34, 8, 14, 70, 80, 50])

    Path(dest).parent.mkdir(parents=True, exist_ok=True)
    safe_save(wb, dest)


def write_md(bench, fresh, strategy, sched, gaps, fa, dest):
    L = ["# 千川爆款素材筛选与15天发布排期（2026-12-08 · 四平台重点重采版 v3）", "",
         "> 样本：**%d 条真实素材**，7 个平台通道。本轮按火娃指定的四个重点平台重采一次："
         "**巨量千川·爆款内容榜(nature) / 巨量云图·行业内容创意锦囊 / 即创·创意灵感 / 抖音电商罗盘·商品榜**，"
         "并与既有蝉妈妈·带货视频搜索、抖音热门榜AE、MinimaxH3已拆解基准合并。" % gaps["总真实条数"],
         "> 其中**参与五高排序 %d 条**、**策略通道 %d 条**（云图卖点公式＝聚合级、罗盘商品级＝商品汇总，"
         "都不是单条视频，已隔离不参与排序）、已拆解基准 2 条。"
         % (gaps["参与五高排序"], gaps["策略通道"]),
         "> 数据规则：缺失留空不填0；虚构演示(sample_mock)已排除；**六套口径分别归一，绝不混算**；"
         "不同时间窗（即创近3天／千川近30天／云图近一周／罗盘近7天／AE入榜快照）的绝对值不可直接比大小。", "",
         "## 一、平台台账与五高可得性", "",
         "| 来源平台 | 条数 | 可信度 | 五高可得性 | 口径 |",
         "|---|---|---|---|---|"]
    for k, v in gaps["来源分布"].items():
        meta = next((m for m in SOURCE_META.values() if m["name"] == k), {})
        L.append("| %s | %d | ×%.2f | %s | %s |" % (
            k, v, meta.get("factor", 0), meta.get("five", ""), meta.get("caliber", "")))
    L += ["", "**口径不可混算（硬规则·六套）**：",
          "① **即创**：卡片层 ctr/cvr 真百分比；**抽屉层「互动时序分布」有点击/赞/评/转累计真值**"
          "（本轮实测 JC-V2-01 点击3350/赞128/评6）。抽屉刚打开瞬间四项显示0、数秒后才加载 → "
          "**v2『0是低消耗纯投流真实值』的判定已撤回**，0一律按待复核处理。",
          "② **千川榜**：播放/赞/评/转是真值；点击率/成交金额/热度飙升是归一化「分」(25~99)，"
          "成交额口径＝『由广告带来的』投流归因，热度飙升＝播放环比提升率排名。",
          "③ **蝉妈妈**：销售额/销量区间字符串＋连续指数；play_cnt 实为预估曝光；转发数恒0，真实传播取分享数。",
          "④ **抖音AE**：陈旧入榜快照，整源×0.70。",
          "⑤ **巨量云图**：卖点公式＝**聚合级**，只给单素材平均消耗(元)与CTR真值＋八大人群，无生态四项；"
          "参考视频只给曝光量区间字符串，**不折算精确 play_cnt**。",
          "⑥ **抖音罗盘**：商品维度＋**单视频级成交归因**（全平台唯一），金额/件数全区间；"
          "『商品点击率(人数)』是人数口径非素材ctr；无生态四项；行业竞对视角。",
          "",
          "计数类(播放/点赞/评论/转发)跨源 log 归一可比；转化类**各源内部先归一再进同一权重**。"
          "罗盘也有『支付金额指数』但量纲与蝉妈妈不同，v3 已把它排除出蝉妈妈归一基准。", "",
          "## 一之二、五高入选门槛（本轮新增·直接回应『整体满足五高』要求）", "",
          "**全平台没有任何一条素材能同时给齐五项真值＋真实成交金额**——投放侧(即创/千川/云图/罗盘)"
          "与生态侧(蝉妈妈/AE)是两套数据体系，这是结构性限制，扩采无法消除。故固化门槛：",
          "",
          "> **达标 = 可得项 ≥ 4/5 且 转化项源内归一值 ≥ 0.25**。达标才占15天主对标位；"
          "不足者作副对标/证据补充（挂在排期表『副对标/证据补充』列），不占产能。",
          "> 0.25 这条线专门挡**零成交与极低成交尾部**：蝉妈妈 GMV『0』→0.000、『0~250』→0.161 均不达标，"
          "『250~500』→0.288 起达标。",
          "",
          "**但达标 ≠ 转化顶尖**。log 归一会压缩量级差异（蝉妈妈 GMV 1w~2.5w→0.54、100w+→0.86~1.00），"
          "单看归一值判断不了是否真的『高转化』。故另设**转化水平**标注，以**源内中位**为界：",
          "",
          "| 来源 | 转化项中位（归一值） | 对应量级 |",
          "|---|---|---|"]
    for src, m in sorted((gaps.get("转化中位") or {}).items()):
        L.append("| %s | %.3f | %s |" % (
            SOURCE_META.get(src, {}).get("name", src), m,
            {"chanmama_commerce": "GMV约10w~25w档", "jichuang_inspiration": "cvr约6.35%",
             "qianchuan_backend": "成交分50分", "compass_rank": "支付金额下限约¥5,000~¥7,500"}.get(src, "—")))
    L += ["",
          "≥中位＝**高转化**；<中位＝**合格非高**（仍达标，但报表橙色标注，排期选片须写明理由）。",
          "",
          "| 通道 | 五高可得性 | 门槛上限 |",
          "|---|---|---|",
          "| 蝉妈妈 | 转化✓(GMV指数) 播放✓(预估曝光) 赞✓ 评✓ 转✓(分享数) | **5/5 唯一全齐通道** |",
          "| 千川榜 | 转化△(归一化分) 播放✓ 赞✓ 评✓ 转✓ | 5/5（转化是分数非金额） |",
          "| 即创抽屉层 | 转化✓(cvr) 播放△(消耗代理) 赞✓ 评✓ 转△ | 4/5（需逐条展开抽屉） |",
          "| 罗盘单视频级 | 转化✓(支付金额区间) 播放✗ 赞✗ 评✗ 转✗ | 1/5 → 只作成交归因证据 |",
          "| 云图公式级 | 全缺（只有消耗与CTR） | 0/5 → 策略通道 |",
          "",
          "本轮参与排序 **%d 条**，门槛达标 **%d 条**，五高齐全(5/5) **%d 条**。"
          % (gaps["参与五高排序"], gaps["门槛达标"], gaps["五高齐全条数"]),
          "替代方案＝**跨平台同名/同商品交叉验证**：usmile（即创JC-TP-23 ↔ 千川QC-NT-15 ↔ 蝉妈妈兔叔）、"
          "省妈叙事（蝉妈妈 ↔ 千川3条 ↔ 云图YT-RV-01）、免门槛（蝉妈妈 ↔ 云图TOY-03/14 ↔ 罗盘冠军）。", "",
          "## 一之三、原始链接可确认性台账（本轮新增·直接回应『每条都要有可点击原始链接』）", "",
          "> 原则：**url 列永远有可点击地址，绝不留空、绝不填无效地址**；但「有地址」≠「一一对应到那条素材」。"
          "只有抖音公开视频存在单条永久链接；即创/千川/云图/罗盘是登录态后台榜单，页面不暴露公开视频ID，"
          "给它们编一个 douyin.com/video/xxx 是数据造假。故按**可确认性分级**标注，并给出可执行的定位路径。", "",
          "| 链接状态 | 条数 | 对应层级 | 需登录 | 一一对应到单条 | 说明 |",
          "|---|---|---|---|---|---|"]
    _all = bench + fresh + strategy
    _cnt = {}
    for r in _all:
        st = (r.get("_link") or {}).get("link_status", "unverified")
        _cnt[st] = _cnt.get(st, 0) + 1
    _desc = {
        "permalink": "抖音公开单视频永久链接，ID 与去重键一致，免登录点开即是该条",
        "backend_permalink": "罗盘商品详情 product_id 永久链接，一一对应到商品级（非单视频）",
        "parent_page": "罗盘单视频只给所属商品详情页；需在页内视频列表按标题＋发布时间定位",
        "entry_only": "即创工作台/千川爆款内容榜/云图锦囊入口；需登录＋按关键词→时间窗→标题定位",
        "local_file": "已拆解基准原片，仅本地文件，无公开平台链接",
        "unverified": "无法确认，明确标注，未填无效地址",
    }
    for st in ("permalink", "backend_permalink", "parent_page", "entry_only",
               "local_file", "unverified"):
        if st not in _cnt:
            continue
        label, scope, login, one = LK.LINK_META[st]
        L.append("| %s | %d | %s | %s | %s | %s |" % (
            label, _cnt[st], scope, "是" if login else "否",
            "✓" if one else "✗", _desc[st]))
    L += ["",
          "**合计 %d 条真实素材，0 条空链接。** 其中一一对应到单条素材的 %d 条"
          "（公开永久链接%d＋后台商品级%d＋本地原片%d）；其余 %d 条为后台入口/父页面链接，"
          "已在 Excel『链接台账(全量)』逐条给出定位路径与局限说明。"
          % (len(_all),
             sum(_cnt.get(k, 0) for k in ("permalink", "backend_permalink", "local_file")),
             _cnt.get("permalink", 0), _cnt.get("backend_permalink", 0),
             _cnt.get("local_file", 0),
             sum(_cnt.get(k, 0) for k in ("parent_page", "entry_only", "unverified"))),
          "",
          "**本轮复核尝试（如实记录）**：曾打开即创工作台试图取单条素材的永久链接，"
          "页面已跳转登录页（登录态失效），故后台条目本轮无法升级到单条永久链接；"
          "未伪造任何地址。火娃重新登录后跑 `python links.py` 可重判，"
          "若后台暴露视频ID则自动升级为 permalink。",
          "",
          "**千川定位特别注意**：标题搜索会把时间窗重置为「昨天」，搜完须手动改回原时间窗（近30天）。",
          "",
          "## 二、已拆解基准（优先呈现）", ""]
    for r in bench:
        L.append("- **%s**（%s，%ss）：点赞%s／评论%s／分享%s" % (
            (r.get("title") or "")[:34], r.get("category"), r.get("duration_sec"),
            r.get("likes"), r.get("comments"), r.get("shares")))
    day_of = {}
    for s in sched:
        day_of.setdefault(s["对标素材ID"], []).append(str(s["天"]))
    broken_rows = sorted([r for r in fresh if r["_broken"]],
                         key=lambda r: (r["_tier"], -(r["_score"] or 0)))
    L += ["", "## 二之二、已拆解爆款类型对标（%d 条全量前置呈现）" % len(broken_rows), "",
          "> 火娃要求：已通过 MinimaxH3 拆解过的爆款内容类型须一并纳入筛选并**优先呈现**。"
          "下表把命中已拆解类型的全部素材前置，并标注各自占用的排期日。", "",
          "| 已拆解类型 | 品类 | 素材ID | 标题 | 成交额 | 五高分 | 档位 | 排期日 |",
          "|---|---|---|---|---|---|---|---|"]
    for r in broken_rows:
        ex = r["_ex"]
        dk = day_of.get(r["dedup_key"])
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["_broken"], r.get("category"), r.get("material_id"),
            (r.get("title") or "")[:22], ex.get("gmv_band") or "—", r["_score"],
            ex.get("gear_hint") or "—", "Day" + "/".join(dk) if dk else "备选"))
    L += ["", "> 类型分布：外星人科普快切对话型（usmile A/B片基准）／二次配音整活剧情型（慕狮王基准）／"
          "AI视觉·数字人型。完整可复用要素见 xlsx『已拆解类型对标(优先)』。", "",
          "## 三、内容清单（品类优先级 × 五高表现排序，Top 40）", "",
          "| # | 品类 | 素材ID | 标题 | 来源 | 成交额 | 转化率 | 点赞 | 分享 | 五高分 | 可得 | 门槛 | 转化水平 | 已拆解 | 原始链接 |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(fresh[:40], 1):
        ex = r["_ex"]
        L.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            i, r.get("category"), r.get("material_id"), (r.get("title") or "")[:26],
            SOURCE_META.get(r.get("source"), {}).get("name", "")[:8],
            ex.get("gmv_band") or "—",
            ("%.2f%%" % (r["cvr"] * 100)) if r.get("cvr") is not None else "—",
            r.get("likes") if r.get("likes") is not None else "—",
            r.get("shares") if r.get("shares") is not None else "—",
            r["_score"], r["_detail"]["可得项"],
            "达标" if str(r["_gate"]).startswith("达标") else "不足",
            "高" if str(r["_convlevel"]).startswith("高转化") else
            ("合格非高" if str(r["_convlevel"]).startswith("合格非高") else "—"),
            "★" if r["_broken"] else "", md_link(r)))
    L += ["", "> 完整 %d 条见 xlsx『内容清单(排序)』，逐条五高加权明细见『五高评分明细』，"
          "门槛判定逐条标注在『五高门槛』列。" % len(fresh), "",
          "## 四、15天发布排期（%s）" % sched_summary(), "",
          "> **口径澄清**：下表『对标赛道』＝对标素材所属品类，**不是产出片品类**。"
          "15天全部产出 **Walulu AI玩具投放片**；牙膏/母婴对标只迁移叙事结构（标需改写）。"
          "v2 把 Day15 水猴子(bop修护牙膏)误标为AI玩具，v3 已修正。", "",
          "| 天 | 阶段 | 对标赛道 | 主对标 | 产能 | 当日产出 | 档位 | 成交额 | 可得 | 门槛 | 转化水平 | 原始链接 | 备注 |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in sched:
        L.append("| %d | %s | %s | %s | %s | %d | %s | %s | %s | %s | %s | %s | %s |" % (
            s["天"], s["阶段"], s["品类"], s["对标素材ID"], s["产能类型"], s["当日产出"],
            s["模仿档位"], s["真实成交额"] or "—", s["五高可得"] or "—",
            "达标" if str(s["门槛判定"]).startswith("达标") else "不足",
            "高" if str(s["转化水平"]).startswith("高转化") else "合格非高",
            md_link(s.get("_r") or {}), s["排期备注"][:56]))
    n_hi = sum(1 for s in sched if str(s["转化水平"]).startswith("高转化"))
    L += ["", "**门槛核对**：15天主对标**全部达标**（可得项≥4/5且转化≥0.25）；"
          "其中转化处于源内中位以上（真·高转化）**%d天**，合格非高**%d天**。"
          % (n_hi, len(sched) - n_hi),
          "合格非高的那天是 **Day7 JC-V2-01（AI飞飞兔升级款）**：cvr2.31%低于即创源内中位6.35%。"
          "选它是**产能资产型选片**——它是唯一带平台原生5镜台词（画面＋台词＋说话人＋时长区间）的同品类对标，"
          "可直接落到分镜表；本轮的高转化依据由 Day1(GMV100w+) 与 Day14(GMV50w~100w) 承担。"
          "此处如实标注，不把产能价值包装成转化表现。", "",
          "### 四之二、每日副对标 / 证据补充（策略通道材料，不占产能）", "",
          "> 依据＝罗盘实测「1条主爆款扛商品7天全部成交，111条陪跑」→ 资源集中在主对标，"
          "副材料只做结构与投放节奏参照，不平均分配产能。", ""]
    for s in sched:
        if s["副对标/证据补充"]:
            L.append("- **Day%d**：%s" % (s["天"], s["副对标/证据补充"]))
    L += ["", "## 五、品类缺口与补充建议", ""]
    for g in gaps["gaps"]:
        L += ["### %s" % g["缺口"], "- 现状：%s" % g["现状"],
              "- 原因：%s" % g["原因"], "- 建议：%s" % g["建议"], ""]
    # --- v3 新增：三个策略/产能专章 ---
    toy_seg = [s for s in fa["segments"] if s["赛道"] == "玩具"]
    L += ["", "## 五之二、巨量云图·卖点黄金公式（策略通道·聚合级，不参与五高排序）", "",
          "> 云图『行业内容创意锦囊』回答的是**哪几段卖点搭在一起点击率高**，不是哪条视频卖得好。"
          "35条公式（玩具30＋口腔5）只给单素材平均消耗(元)与CTR真值＋八大人群，**无成交/播放/赞/评/转**，"
          "故整体隔离出五高清单。时间窗近一周(11-30~12-06)。", "",
          "### 玩具类 CTR Top 8 公式", "",
          "| 公式ID | 卖点组合 | CTR | 平均消耗(元) | 人群 | 含精致妈妈 |",
          "|---|---|---|---|---|---|"]
    for f in sorted([x for x in fa["formulas"] if x["track"] == "玩具"],
                    key=lambda x: -x["ctr"])[:8]:
        L.append("| %s | %s | %.2f%% | %.0f | %s | %s |" % (
            f["id"], f["formula"], f["ctr"] * 100, f["cost"] or 0, f["personas"],
            "★" if "精致妈妈" in f["personas"] else ""))
    L += ["", "### 卖点段边际分析（出现 vs 未出现的 CTR 均值差）", "",
          "| 卖点段 | 出现n | 出现CTR均值 | 未出现n | 未出现CTR均值 | 边际差(pp) |",
          "|---|---|---|---|---|---|"]
    for s in toy_seg:
        L.append("| %s | %d | %.2f%% | %d | %.2f%% | %+.2f |" % (
            s["卖点段"], s["出现条数"], s["出现CTR均值"], s["未出现条数"],
            s["未出现CTR均值"], s["边际差(pp)"]))
    L += ["", "### 天然对照对（两条公式只差一个段＝最接近因果的证据）", "",
          "| 差异段 | 无该段 | CTR | 有该段 | CTR | 倍数 | 证据强度 |",
          "|---|---|---|---|---|---|---|"]
    for p in [x for x in fa["pairs"] if x["赛道"] == "玩具"]:
        L.append("| %s | %s | %.2f%% | %s | %.2f%% | %s | %s |" % (
            p["差异段"], p["无该段"], p["无段CTR"], p["有该段"], p["有段CTR"],
            ("%.2f×" % p["CTR倍数"]) if p["CTR倍数"] else "—", p["证据强度"]))
    L += ["", "**结论（含对 v2 的撤回）**：",
          "1. **『适用场景』是玩具类唯一强证据承重墙**：TOY-05(无该段)CTR 0.69% vs TOY-01(有该段)5.52%，"
          "**只差这一段，8.00倍**。脚本里场景段不可省。",
          "2. **边际最强段是『使用过程』**(+1.00pp，8条均值4.55% vs 22条3.55%)，"
          "且玩具CTR前两名 TOY-03(6.01%)/TOY-14(5.96%) **都含该段** → "
          "Walulu 必须拍**妈妈亲手触摸/对话的过程**，不能只给『孩子玩得开心』的结果断言。",
          "3. **撤回 v2『使用效果段是另一道承重墙』**：其唯一干净对照对 TOY-08(无)3.55% vs TOY-27(有)4.02% "
          "**仅1.13倍**，边际+0.74pp，证据不足。v2 只看单条CTR高低(TOY-29缺效果段2.36%)就下因果结论，"
          "把相关当成了因果，本轮已修正。",
          "4. **玩具类『价格信息/服务卖点/身体痛点』是负边际**(-0.88/-0.88/-0.76pp) → "
          "与 Walulu『不报价、不打价格战』口径**天然一致**，云图数据支持玩具类不讲价格。",
          "5. **但口腔类相反**：ORAL-02(适用人群+生产工艺+**服务卖点**+**打折活动**+使用效果)CTR 6.47%＝口腔最高，"
          "服务卖点关键词全是零风险承诺(不好用包退/30天试用/全额退款/运费险)。"
          "**品类差异，不可跨品类套用**；且此类承诺**需商务确认后才可写入脚本**。",
          "6. **『人设背书』可替代价格信息作末段**：TOY-14 含人设背书 CTR5.96%(第2高)、人群含精致妈妈、"
          "消耗仅692元。但该段仅4条样本、边际+0.30pp → **证据强度中等，可试不可当定论**。",
          "7. **『适用人群』段是负边际**(-0.34pp) → 与蝉妈妈『人群标签假设不如可观察结果』结论同向。", "",
          "### 精致妈妈命中的7条玩具公式（Walulu目标人群）", ""]
    for f in fa["mama"]:
        if f["track"] == "玩具":
            L.append("- **%s** CTR%.2f%%／消耗%.0f元：%s" % (
                f["id"], f["ctr"] * 100, f["cost"] or 0, f["formula"]))
    cp = ([r for r in strategy if r.get("source") == "compass_rank"]
          + [r for r in fresh if r.get("source") == "compass_rank"])
    cp.sort(key=lambda r: ({"goods": 0, "goods_detail": 1}.get(r["_ex"].get("record_kind"), 2),
                           -(_num(r["_ex"].get("gmv_low")) or 0)))
    L += ["", "## 五之三、抖音电商罗盘·成交归因（全平台唯一单视频级成交证据）", "",
          "> 罗盘是经营分析工具，口径是商品/成交，**无播放/赞/评/转**；金额与件数全部区间化(平台脱敏)；"
          "时间窗近7天(12/01~12/07)；数据为**行业竞对视角**(登录Walulu毛绒旗舰店看竞品)，非自家账号。"
          "商品级记录划入策略通道；单视频级进五高但仅1/5可得，门槛不达标，只作成交归因证据。", "",
          "| 记录ID | 层级 | 进五高 | 标题 | 支付金额 | 点击 | 视频数 | 达人数 | 可得 |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in cp:
        ex = r["_ex"]
        va = ex.get("video_analysis") or {}
        kind = ex.get("record_kind")
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r.get("material_id"),
            {"goods": "商品级", "goods_detail": "商品详情", "video": "单视频级"}.get(kind, kind),
            "否" if kind in STRATEGY_KINDS else "是",
            (r.get("title") or "")[:26], ex.get("gmv_band") or "—",
            ex.get("click_band") or ex.get("ad_click_band") or "—",
            ex.get("video_cnt_band") or va.get("带货视频数") or "—",
            va.get("视频带货达人数") or "—", r["_detail"]["可得项"]))
    L += ["", "**三条硬结论**：",
          "1. **矩阵裂变不是平均主义**：某AI遥控机器人近7天带货视频 **112条、达人只有1个**，"
          "其中 **CP-V-01 一条支付金额¥25万~¥50万＝该商品7天总额**，其余111条每条仅¥2,500~¥1万。"
          "→ 资源必须集中在1条主爆款，其余做陪跑与钩子测试。",
          "2. **照搬标题不等于复制爆款**：CP-V-08 与冠军 CP-V-01 **同标题**『能语音，能手势，能遥控』，"
          "却只跑¥2,500~¥5,000（冠军的1/50~1/100）。发布时间/投放预算/初始流量池决定命运 → "
          "Walulu 模仿期必须**同时复制结构与投放节奏**，不是复制文案。",
          "3. **视频少而精＞多而散**：商品榜 rank1 视频50-75条跑¥50万~¥75万；rank2 视频100-250条只跑¥25万~¥50万；"
          "rank3 **首次上榜、视频0-25条、点击仅2.5万~5万**(头部的1/4~1/5)却跑¥25万~¥50万 → "
          "**点击-成交效率＞大曝光**。另 CP-V-05『这AI机器人也太懂孩子的』点击率↑30%-35% 但成交↓60%-65%，"
          "是『高点击低成交』的罗盘侧实证。",
          "4. **投放贡献几乎等于全部成交**：CP-P-01 投放贡献成交金额¥25万~¥50万＝总额同区间，"
          "投放贡献点击7.5万~10万 → 该竞品是**纯投流驱动**，自然流占比极低。", "",
          "## 五之四、即创逐镜台词（产能资产·可直接喂 storyboard.py，不必先跑 whisper）", "",
          "> 即创抽屉层给**平台原生逐镜画面描述＋台词＋说话人标注＋镜头时长区间**，"
          "这是本轮最有产能价值的发现：结构化分镜可直接落到脚本表，省掉切镜+ASR环节。", ""]
    shot_rows = [r for r in fresh if r["_ex"].get("shots")]
    shot_rows.sort(key=lambda r: (0 if isinstance(r["_ex"]["shots"][0], dict) else 1,
                                  r.get("material_id") or ""))
    for r in shot_rows:
        ex = r["_ex"]
        L += ["### %s ｜ %s" % (r.get("material_id"), (r.get("title") or "")[:40]), "",
              "- 品类%s／人群%s／消耗%s／ctr %s／cvr %s／3s完播 %s" % (
                  r.get("category"), ex.get("persona"), ex.get("spend_bin"),
                  ("%.2f%%" % (r["ctr"] * 100)) if r.get("ctr") is not None else "—",
                  ("%.2f%%" % (r["cvr"] * 100)) if r.get("cvr") is not None else "—",
                  ("%.2f%%" % (ex["three_s_completion"] * 100))
                  if ex.get("three_s_completion") is not None else "—"), ""]
        if isinstance(ex["shots"][0], dict):
            L += ["| 镜号 | 时长 | 类型 | 说话人 | 台词 | 读取状态 |", "|---|---|---|---|---|---|"]
            for s in ex["shots"]:
                L.append("| %s | %s | %s | %s | %s | %s |" % (
                    s.get("no"), s.get("span") or "—", s.get("type") or "—",
                    s.get("speaker") or "—", (s.get("line") or "—")[:80],
                    s.get("read_status") or "—"))
        else:
            for i, s in enumerate(ex["shots"], 1):
                L.append("%d. %s" % (i, str(s)[:160]))
        L += ["", "> Walulu 迁移红线：%s" % (ex.get("note") or "")[:300], ""]
    L += ["## 六、指标冲突取舍逻辑（本轮取得双向实证）", "",
          "**总分公式**：`原始分(五高加权，缺失分量权重归一) × 来源可信度系数 × 覆盖率系数 × 冲突系数`",
          "",
          "0a. **零成交 ≠ 缺失（本轮修复）**：蝉妈妈销售额『0』是平台确认零成交的**真实值**，"
          "『-』/空才是缺失。零成交照常进转化维度计 0 分（权重30不退出），缺失才退出权重归一。"
          "修复前 TheGreenParty小羊(赞73806/GMV=0)、一二布布(分享115414/GMV=0) 被当缺失，"
          "逃逸转化维度仅凭互动排到第9名，直接违反『入选需整体满足五高』的要求。",
          "0b. **覆盖率降权（本轮修复）**：`覆盖率系数 = 0.70 + 0.30 × 可得项/5`"
          "（5/5→1.00，2/5→0.82，1/5→0.76）。权重归一原本会让只可得1-2项的记录凭单项高分虚高，"
          "压过五高齐全的真实成交片（JC-AI-15/JC-AI-18 仅2/5可得却78.28分排第2/3，"
          "JC-EX-15 仅1/5可得68.4分排第7）。证据完整度本身计入总分。",
          "0c. **冲突降权（本轮修复）**：转化可得且<0.25、而点赞/评论/转发均值>0.65 → 总分×0.75并警示，"
          "定位为取舍样本/反面证据，不占主推位；仍留在清单里供拆解钩子，不一刀切埋没。",
          "1. **高转化 vs 低消耗**：cvr>20%且消耗<500(或未显示)判小样本，转化分×0.4降权并警示。",
          "2. **高互动 vs 低成交**：转化分按真实GMV计，绝不随互动抬高。"
          "宝宝尿床(991粉/赞129880/分享118095)GMV仅1000~2500；TheGreenParty小羊赞73806但GMV=0；"
          "MINISO小猪赞35304但GMV0~250。反向：希希说车赞5170却GMV10w~25w；"
          "我叫肖哈哈曝光仅270万却GMV100w+。",
          "3. **高曝光 vs 低成交**：同商品小浣熊童装，曝光700万条GMV仅5000~1w，"
          "曝光300万条GMV10w~25w → 以GMV指数为主、曝光为辅。",
          "4. **品类优先级**为排序首键(AI玩具>牙膏>母婴)，不混入分数；同档按五高分，已拆解类型同分优先。",
          "5. **跨品类专业内容**(牙膏→Walulu)只迁移叙事结构，标需改写，不自动编专业台词。",
          "6. **口径冲突（v3修正）**：千川归一化分只在源内序数比较；AE陈旧快照整源×0.70；"
          "**即创互动0已撤回『真实值』判定**——抽屉层有真值但异步加载，0按待复核处理并退出权重归一；"
          "云图聚合级与罗盘商品级整体隔离出五高清单；罗盘『支付金额指数』不参与蝉妈妈归一基准。",
          "7. **ctr 离群（本轮修复）**：ctr 只在即创源内比。JC-EX-08 ctr37.56%＝源内中位4.22%的"
          "**8.9倍**，且消耗仅500+、cvr缺失 → 疑小样本/统计口径异常，只作钩子线索，"
          "**不作已验证点击冠军照搬**，Day7 档位由照搬降为替换。ctr 不进五高分数，单列警示。",
          "8. **清单排序 ≠ 排期选片**：内容清单按『品类优先级 × 五高分』排；15天排期另按"
          "**可拆解资产**选片——Day1 选 JC-EX-23（25.41分/2项可得）因它是唯一带完整逐镜台词解析的"
          "同品类对标；Day7 选 JC-EX-08（28.88分/1项可得）因 AI 毛绒情绪反应与 Walulu 形态最接近。"
          "低分不等于不选，但必须写明选片理由与证据局限。",
          "9. **五高门槛（v3新增）**：可得项≥4/5 且转化可得且>0 才达标、才占主对标位。"
          "罗盘单视频级虽握有全平台唯一的单片成交证据(¥25万~¥50万)，但仅1/5可得 → "
          "**不包装成『五高爆款』**，只作成交归因证据挂副对标。云图公式0/5 → 策略通道。",
          "10. **聚合级 vs 单片级（v3新增）**：云图卖点公式是卖点组合的聚合统计、"
          "罗盘商品级是一个商品(含112条视频)的汇总，二者若混进五高清单会凭聚合口径压过真实单片。"
          "已整体隔离；罗盘单视频级才进五高，转化用支付金额**下限**在罗盘源内log归一(区间跨度2倍时取下限保守计)。",
          "11. **相关≠因果（v3新增·自我撤回）**：v2 由『TOY-29缺使用效果段CTR2.36%』推出"
          "『效果段是承重墙』，本轮用天然对照对检验发现该段唯一干净对照仅1.13倍 → **结论撤回**。"
          "真正有8倍级证据的是『适用场景』段。方法论固化：判断承重墙必须找**只差一个段**的对照对，"
          "不能只看单条CTR高低。",
          "12. **高点击 vs 低成交（v3新增·罗盘实证）**：CP-V-05『这AI机器人也太懂孩子的』"
          "点击率↑30%-35% 但成交↓60%-65% → 与蝉妈妈『高互动低成交』同构，"
          "再次确认**转化分绝不随点击/互动抬高**。",
          "13. **门槛达标者优先呈现（v3新增）**：同品类档内先按『门槛达标/不足』分层，再按五高分。"
          "罗盘 CP-V-01 握有全平台唯一单片成交证据(¥25万~¥50万)、转化项满分，"
          "但仅1/5可得 → 覆盖率系数已降至0.76，且**显式后置到达标条目之后**，"
          "避免读者把『单项满分』误读成『五高爆款』。它仍挂在 Day1/Day14 副对标位发挥证据价值。", "",
          "### 本轮降权命中条目（可审计）", "",
          "| 素材ID | 标题 | 品类 | 五高分 | 可得 | 覆盖系数 | 冲突系数 | 触发原因 |",
          "|---|---|---|---|---|---|---|---|"]
    demoted = [r for r in fresh
               if r["_detail"]["冲突系数"] < 1 or r["_detail"]["高转化"] == 0.0
               or (r["_ctrnote"] and "离群值" in r["_ctrnote"])]
    for r in demoted[:14]:
        d = r["_detail"]
        why = "；".join(w for w in r["_warn"]
                        if "零成交" in w or "冲突" in w or "离群值" in w)
        if not why:
            why = ("转化维度计0分（%s）" % d["转化口径"]) if d["高转化"] == 0.0 else "证据不足"
        L.append("| %s | %s | %s | %s | %s | %.2f | %.2f | %s |" % (
            r.get("material_id"), (r.get("title") or "")[:20], r.get("category"),
            r["_score"], d["可得项"], d["覆盖率系数"], d["冲突系数"], why[:70]))
    L += ["", "> 另有 %d 条因可得项≤2/5 被覆盖率降权（明细见 xlsx『五高评分明细』橙色行）。"
          % len([r for r in fresh if r["_detail"]["可得项"] in ("1/5", "2/5")]), "",
          "## 七、本轮扩采得到的生产线结论", "",
          "1. **时长已被市场验证**：蝉妈妈牙膏头部成交片集中 110-180s 且大量 is_ai=1，"
          "v07 的 141.75s 落在区间中位。但**长时长不保证成交**：卡片机119.7s只跑1w~2.5w、"
          "国学机279.8s跑GMV=0，差异在内容密度与痛点强度，不在秒数。",
          "2. **AI生成路线已跑通大额成交**：chikoku棉拖鞋(is_ai=1)GMV50w~100w；"
          "牙膏GMV冠军深空信号站(is_ai=1)100w+；『AI哟不错哦』带#ai创作浪潮计划话题。",
          "3. **AI玩具品类拿到真实成交冠军（本轮新增）**：名校堂AI口语陪练机 GMV100w+/指数205785"
          "（全库第二），88.5s，妈妈视角。钩子两段式＝『瞒着老公给女儿买』(自主决策＋家庭张力)→"
          "『太省妈了』(妈妈收益落点)。小蓝词全是价格/功能/适用年龄/怎么用＝**决策点是功能可验证**。"
          "已排入 Day1 首发。",
          "4. **「省妈」是玩具品类的核心转化词（本轮新增）**：AI口语陪练机『太省妈了』、"
          "磁力积木『省妈又益智』『电视不要，妈也不喊了』、便携磁力片『全程都不会吵闹的哄娃神器』"
          "——多条高成交片共用同一妈妈收益落点。Walulu 应把能力写成**妈妈可观察的行为结果**，"
          "不写『孩子太喜欢』式代言断言。",
          "5. **粉丝量不决定成交，切入角度决定（本轮新增·三组天然对照）**："
          "①同商品磁力积木：一只小小辰粉12356跑GMV25w~50w，吃了可爱多粉438501(35倍)只跑5w~10w(1/5)"
          "——差异在『一玩一个不吱声』(可观察结果) vs 『如果你家也有坐不住的宝宝』(人群标签假设)；"
          "②同商品便携磁力片：粉18456跑5w~10w vs 粉17599跑2.5w~5w，同量级账号钩子角度仍差2倍；"
          "③高粉反例：小烦玩具吖粉242万跑1000~2500、小小米乐呀粉311万跑GMV=0。"
          "**对Walulu新号的意义：不必等粉丝量，内容角度即可跑量。**",
          "6. **裂变策略有依据，但有硬边界（本轮修正）**：正证＝捏捏苹果同商品同文案两条不同达人"
          "均跑GMV1w~2.5w；AI口语陪练机同商品不同达人两条分别跑100w+与50w~100w；兔叔科普同账号3条上榜。"
          "**反证＝电子宠物机同商品、同文案几乎一字不差、同为36.5s：达人木头喵(粉38837)跑GMV5w~10w，"
          "专卖店账号(粉4040)跑GMV=0**（互动并不低：赞2376/分享1051/收藏1732）。"
          "结论：**裂变的前提是账号有信任资产/人设承载，不是无脑复制爆款文案**。"
          "Walulu新号做裂变必须先建立妈妈人设与真实试用证据。",
          "7. **整活型带货的关键是商品成为剧情冲突的解法**：水猴子(商品嵌入价值观)GMV25w~50w "
          "vs 一二布布(纯段子)GMV=0。",
          "8. **成人陪伴定位有市场佐证**：电子宠物机『偷偷给女朋友买了，她小时候最喜欢的宠物机』"
          "＋毛绒捏捏苹果，两条都带 **#大人也要玩玩具** 话题；『陪着小家伙一点点长大』＝养成系陪伴，"
          "与Walulu跨次AI记忆的情感落点同构。", "",
          "### v3 四平台重采新增结论", "",
          "9. **「省妈」已四平台交叉验证**：蝉妈妈『电视不要，妈也不喊了』『太省妈了』＋"
          "千川『这娃也太好带了吧』(播放76.8万)『没想到女儿能安安静静的玩好久』(播放72.7万/赞2101)"
          "『我家宝宝昨天下午踢了几小时』＋云图『孩子最近不玩手机了…一玩就是一下午』(曝光200~300w)"
          "＋即创AI飞飞兔『早教都省了不少心』。→ 玩具品类通用转化词，"
          "**必须写成妈妈可观察的行为结果**，不写『孩子太喜欢』式代言断言。",
          "10. **「免门槛」已四平台交叉验证**：蝉妈妈『不用插卡不用联网不用连手机』(GMV50w~100w)＋"
          "云图TOY-03(CTR6.01%玩具最高)关键词全是『无需…/免…/简单…』、TOY-14『无需插电联网』＋"
          "罗盘冠军『能语音，能手势，能遥控』(能力三连排比)＋云图『跳舞毯无网也能玩…超省心』。"
          "→ Walulu迁移须以真实能力为据，**不虚构免订阅承诺**。",
          "11. **毛绒形态AI玩具是空白窗口（缺口进一步收窄）**：千川5个关键词28条里AI玩具仅1条(变形机甲)，"
          "『毛绒』词下成交集中在包包(成交90分/热度99分)、棉拖鞋、兔娃挂件，**无一条AI对话毛绒**；"
          "罗盘玩具榜前4全是拳击机/遥控机器人/投影灯等硬质电动玩具；"
          "云图玩具高曝光参考视频是智力解扣/积木/跳舞毯。三平台独立指向同一结论。",
          "12. **矩阵裂变真相＝1条主爆款＋111条陪跑**：罗盘112条视频/1达人，"
          "1条扛¥25万~¥50万(＝商品7天总额)，其余每条仅¥2,500~¥1万；"
          "且同标题的CP-V-08只跑冠军的1/50~1/100。→ **照搬标题不等于复制爆款**，"
          "必须同时复制结构与投放节奏；排期据此集中资源在主对标。",
          "13. **卖点顺序有了数据约束**：『适用场景』段不可省(唯一8.00倍级证据)；"
          "必须演示『使用过程』(边际最强+1.00pp，CTR前两名共有)；"
          "玩具类不讲价格/服务/身体痛点(负边际)，与Walulu口径天然一致；"
          "口腔类相反(ORAL-02服务卖点+打折CTR6.47%最高)＝**品类差异不可跨套**。",
          "14. **即创抽屉层是产能资产**：平台原生逐镜画面＋台词＋说话人标注＋镜头时长区间，"
          "可直接喂 storyboard.py，**不必先跑 whisper**。本轮 Day7 主对标据此从 JC-EX-23(2/5可得)"
          "换成 JC-V2-01(4/5可得·达标，AI飞飞兔升级款，精致妈妈，消耗1000+，5镜脚本)。"
          "⚠原片有孩子出镜＋玩具眼部发光＋尾段承诺『手机管控/实时查看对话记录』，"
          "**画面层与功效承诺均不可迁移**，只取叙事结构与台词句式。",
          "15. **纯标签型四平台一致证伪**：千川毛绒包包(纯标签穿搭)播放402万但品类是服饰；"
          "云图YT-RV-06、罗盘CP-V-02/03/04/07成交落在¥2,500~¥1万低档；"
          "蝉妈妈一二布布分享115414但GMV=0。→ 标签堆砌能拿曝光，拿不到成交。", "",
          "### 本轮待复核 / 未取到的数据（如实标注）", "",
          "- 罗盘冠军视频标题存在**第二读数**（卡片『能语音，能手势，能遥控…』vs 悬停浮层纯标签串），"
          "已标 title_alt / title_caveat 待复核；截图管道对该标签页卡死，未强行重试。",
          "- 即创 JC-V2-01 **镜头1画面描述、镜头4正文未完整读取**（抽屉内滚动失效、镜头下拉切换不生效），"
          "已逐镜标 read_status，未用猜测填充。",
          "- 即创其余67条生态互动为空、1条为0，**需逐条展开抽屉并等待加载完成**才能补齐。",
          "- 云图『下载』按钮走异步导出任务中心，本轮未取到文件，改用翻页截图读全30条玩具公式。",
          "- 罗盘**牙膏类目未采**；云图口腔类仅5条公式，样本偏小。",
          "- 火娃本轮明确『先不急跑whisper』，故**未启动任何ASR节奏复核**；"
          "media/ 已下载5条原片保持原状，节奏实测仍只覆盖 usmile B片与慕狮王两条基准。", ""]
    Path(dest).parent.mkdir(parents=True, exist_ok=True)
    try:
        Path(dest).write_text("\n".join(L), encoding="utf-8")
    except PermissionError:
        alt = Path(dest).with_name("%s_副本%s.md" % (Path(dest).stem, time.strftime("%H%M%S")))
        alt.write_text("\n".join(L), encoding="utf-8")
        print("⚠ %s 被占用，md 已写到 %s" % (Path(dest).name, alt.name))


def main():
    args = sys.argv[1:]
    top = None
    if "--top" in args:
        top = int(args[args.index("--top") + 1])
    rows, ctx = load_rows()
    bench, fresh, strategy = rank_rows(rows)
    shown = fresh[:top] if top else fresh
    sched = build_schedule(rows)
    gaps = gap_analysis(rows)
    fa = formula_analysis(rows)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    xp = EXPORTS / ("筛选排期_%s.xlsx" % stamp)
    mp = EXPORTS / ("筛选排期_%s.md" % stamp)
    write_xlsx(bench, shown, strategy, sched, gaps, ctx, fa, xp)
    write_md(bench, shown, strategy, sched, gaps, fa, mp)
    write_xlsx(bench, shown, strategy, sched, gaps, ctx, fa, EXPORTS / "筛选排期_最新.xlsx")
    write_md(bench, shown, strategy, sched, gaps, fa, EXPORTS / "筛选排期_最新.md")
    print("真实素材 %d 条｜基准 %d｜参与五高排序 %d｜策略通道 %d｜五高齐全 %d｜门槛达标 %d｜排期 %d 天" % (
        gaps["总真实条数"], len(bench), len(fresh), len(strategy),
        gaps["五高齐全条数"], gaps["门槛达标"], len(sched)))
    print("品类：AI玩具%d(带成交%d)／牙膏%d(带成交%d)／母婴%d(明显优质%d)" % (
        gaps["AI玩具"], gaps["AI玩具带成交"], gaps["牙膏"], gaps["牙膏带成交"],
        gaps["母婴"], gaps["母婴明显优质"]))
    print("来源：%s" % gaps["来源分布"])
    print("千川关键词覆盖：%s（AI玩具仅%d条）" % (gaps["千川关键词覆盖"], gaps["千川AI玩具"]))
    print("云图公式边际分析：%d段／%d组天然对照对" % (len(fa["segments"]), len(fa["pairs"])))
    miss = [s["对标素材ID"] for s in sched if not s["对标标题"]]
    if miss:
        print("⚠ 排期主对标未命中素材库：%s" % miss)
    side_miss = [x for s in sched for x in s["副对标/证据补充"].split("｜") if "⚠未命中" in x]
    if side_miss:
        print("⚠ 副对标未命中素材库：%s" % side_miss)
    bad_gate = [(s["天"], s["对标素材ID"], s["门槛判定"]) for s in sched
                if not str(s["门槛判定"]).startswith("达标")]
    if bad_gate:
        print("⚠ 排期主对标五高门槛不达标：%s" % bad_gate)
    print("排期总量：%s" % sched_summary())
    lk_cnt = {}
    for r in rows:
        st = (r.get("_link") or {}).get("link_status", "unverified")
        lk_cnt[st] = lk_cnt.get(st, 0) + 1
    print("链接台账：%s｜空链接 %d 条" % (
        lk_cnt, sum(1 for r in rows if not (r.get("_link") or {}).get("url"))))
    print("导出 -> %s" % xp)
    print("导出 -> %s" % mp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
