# -*- coding: utf-8 -*-
"""
抖音电商罗盘·商品榜单（短视频榜）＋竞品详情 适配器
====================================================
入口 URL（火娃 2026-12-08 指定）:
  https://compass.jinritemai.com/shop/chance/product-rank

**这是第 6 套口径，也是本轮唯一打通「商品 → 单条视频 → 成交金额」的通道**：

  层级 A｜商品榜单（短视频榜）
    列：排名 / 商品 / 带货短视频缩略图 / 店铺 / 短视频用户支付金额 /
        短视频点击次数 / 短视频成交件数 / 带货视频数
    全部金额与件数都是**区间字符串**（"¥50万~¥75万" / "7,500-1万" / "50-75"）。
    行业类目可筛（本轮＝玩具乐器/玩具/电动发声玩具），时间窗近7天。

  层级 B｜竞品详情（点「查看详情」新开标签页，URL 带 product_id）
    商品概览：用户支付金额 / 商品曝光人数 / 商品点击人数 / 商品成交人数 /
              商品点击率(人数) / 商品点击-成交率(人数) / 商品曝光-成交率(人数) /
              成交订单数 / 成交件数 / **投放贡献成交金额** / **投放贡献商品点击次数**
    → 罗盘把「投放贡献」单列，可区分投流成交与自然成交，这是千川/蝉妈妈都没有的。
    视频分析：带货视频数 / 视频带货达人数 / 用户支付金额 / 成交件数 / 成交订单数
    **短视频列表**：逐条视频给 用户支付金额 / 商品成交人数 / 商品点击率(人数) /
                  成交订单数 / 成交件数 ＋ 环比涨跌 ＋ 发布时间 ＋ 作者
    → **单条视频级成交金额区间**，全平台唯一。

  口径边界（必须写进报表）：
    1. 罗盘**没有播放量/点赞/评论/转发** → 生态四项全缺失，五高只可得转化 1 项。
       因此罗盘**不进五高主推排序**，而是作为**成交归因与裂变结构验证通道**。
    2. 「商品点击率(人数)」是**人数口径**（点击人数/曝光人数），不是素材级 ctr，
       绝不可与即创/千川的素材 ctr 混算。
    3. 金额/件数全是区间 → 原样存字符串，另存 low/high 供序数比较，不折算精确值。
    4. 时间窗近7天(2026/12/01~12/07)，与千川近30天/即创近3天/云图近一周都不同。
    5. 罗盘是**店铺视角的行业竞对数据**（当前登录 Walulu毛绒旗舰店），
       不是自家素材数据，不可与 weekly-workbench 的自家账号口径混算。

用法:
  python compass.py
  python collector.py import samples/compass_rank_20261208.json --source compass_rank
"""
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
SAMPLES = BASE / "samples"
SOURCE = "compass_rank"
PLATFORM = "抖音电商罗盘·商品榜单/竞品详情"
WINDOW = "2026-12-01~2026-12-07(近7天)"
URL = "https://compass.jinritemai.com/shop/chance/product-rank"

CAVEAT = ("罗盘为商品维度＋单视频成交归因，无播放/赞/评/转（生态四项全缺失）；"
          "金额与件数均为区间字符串；『商品点击率(人数)』是人数口径非素材ctr；"
          "时间窗近7天，与千川近30天/即创近3天/云图近一周不可混算；"
          "数据为行业竞对视角(登录Walulu毛绒旗舰店)，非自家账号数据")


def _money_band(s):
    """'¥25万~¥50万' / '¥7,500~¥1万' → (low, high) 元；缺失 → (None, None)"""
    if not s:
        return None, None
    parts = re.findall(r"¥?([\d,\.]+)\s*(万)?", str(s))
    vals = []
    for num, unit in parts:
        if not num:
            continue
        v = float(num.replace(",", ""))
        vals.append(v * 10000 if unit else v)
    if not vals:
        return None, None
    return vals[0], (vals[1] if len(vals) > 1 else None)


def _cnt_band(s):
    """'1,000-5,000' / '0-250' / '7,500-1万' → (low, high)"""
    if not s:
        return None, None
    parts = re.findall(r"([\d,\.]+)\s*(万)?", str(s))
    vals = []
    for num, unit in parts:
        if not num:
            continue
        v = float(num.replace(",", ""))
        vals.append(v * 10000 if unit else v)
    if not vals:
        return None, None
    return vals[0], (vals[1] if len(vals) > 1 else None)


# ---------------- 层级 A：短视频榜 玩具类目 Top4（近7天） ----------------
# 列: rank, goods, price_band, shop, gmv_band, click_band, volume_band, video_band, note
RANK_ROWS = [
    (1, "【官方正品】儿童智能音乐拳击机家用靶电…", "¥59~¥89", "Termi糖米官方旗舰店",
     "¥50万~¥75万", "10万~25万", "7,500-1万", "50-75",
     "★玩具短视频榜冠军：支付金额¥50万~¥75万、成交7,500-1万件，"
     "但**带货视频数只有50-75条**（少于rank2的100-250条）→ "
     "**视频少而精 > 视频多而散**，与罗盘竞品详情的『1条扛全部成交』互为印证"),
    (2, "2026新款ai遥控机器人智能电动儿童早教玩具编程女孩男孩生日礼物",
     "¥78~¥88", "过家家优品玩具",
     "¥25万~¥50万", "10万~25万", "2,500-5,000", "100-250",
     "★★**本轮唯一可深挖到单视频成交的AI玩具**（product_id=3853677705128182180）。"
     "首次上架2026-11-13，30天差评率0.06%，最低到手价¥78，"
     "类目玩具>电动发声玩具>智能互动玩具，适用年龄3-14岁。"
     "近7天带货视频数112(↑128.57%)但**视频带货达人数只有1** → 单账号矩阵裂变"),
    (3, "地面互动瓢虫投影灯亲子互动儿童玩具 Kids…", "¥89~¥169", "佳佳实力供应链",
     "¥25万~¥50万", "2.5万~5万", "1,000-2,500", "0-25",
     "★**首次上榜**且带货视频数0-25条 → **极少视频也能跑¥25万~¥50万**。"
     "点击次数仅2.5万~5万（rank1/2的1/4~1/5）但成交金额同档 → "
     "**点击-成交效率远高于头部**，说明精准人群比大曝光更值钱"),
    (4, "2026爆款儿童智能音乐拳击机家用墙靶电子…", "¥59~¥89", "Termi糖米班贝格母婴玩具…",
     "¥25万~¥50万", "5万~7.5万", "2,500-5,000", "25-50",
     "与rank1同品牌同品类不同店铺（糖米矩阵店）→ **同商品多店铺分发**是另一条裂变路径，"
     "与蝉妈妈『同商品不同达人』裂变互补"),
]

# ---------------- 层级 B：竞品详情（AI遥控机器人） ----------------
PRODUCT_DETAIL = {
    "product_id": "3853677705128182180",
    "product_shop_id": "308490809",
    "goods_title": "2026新款ai遥控机器人智能电动儿童早教玩具编程女孩男孩生日礼物",
    "shop": "过家家优品玩具",
    "category_path": "玩具>电动发声玩具>智能互动玩具",
    "first_listed": "2026-11-13",
    "lowest_price": 78.0,
    "bad_review_rate_30d": 0.0006,
    "age_range": "3周岁-6周岁 / 6周岁-8周岁 / 8周岁-14周岁 / 3周岁以上 / 通用",
    "toy_type": "电玩具",
    "has_remote": True,
    "service": ["配置7天无理由退货", "配置发货前极速退款", "配置发货后极速退款"],
    "marketing_tool": ["配置评价有礼"],
    "overview": {
        "用户支付金额": "¥25万~¥50万", "用户支付金额指数": 339712,
        "商品曝光人数": "100万~250万", "商品点击人数": "10万~25万",
        "商品成交人数": "1,000-5,000", "商品点击率(人数)": "5%~7.5%",
        "商品点击-成交率(人数)": "2.5%~5%", "商品曝光-成交率(人数)": "0%~1%",
        "商品成交订单数": "1,000-5,000", "商品成交件数": "1,000-5,000",
        "商品成交件数指数": 2325,
        "投放贡献成交金额": "¥25万~¥50万", "投放贡献商品点击次数": "7.5万~10万",
    },
    "video_analysis": {
        "带货视频数": 112, "带货视频数环比": "↑128.57%",
        "视频带货达人数": 1, "视频带货达人数环比": "持平",
        "用户支付金额": "¥25万~¥50万", "用户支付金额指数": 333246,
        "商品成交件数": "1,000-5,000", "商品成交件数指数": 2297,
        "商品成交订单数": "1,000-5,000",
    },
}

# ---------------- 层级 B2：短视频列表（逐条视频成交，近7天） ----------------
# 列: mid, title, author, publish, gmv_band, buyers_band, ctr_band, orders_band, items_band, trend, note
VIDEO_ROWS = [
    ("CP-V-01", "能语音，能手势，能遥控…", "过家家优品玩具", "11/27 03:41",
     "¥25万~¥50万", "1,000-5,000", "5%-7.5%", "1,000-5,000", "1,000-5,000",
     "支付金额↑999+% / 成交人数↑999+% / 点击率↑20%-25%",
     "★★★**本轮全平台最强单视频成交证据**：这一条视频的支付金额区间(¥25万~¥50万)"
     "**等于该商品7天总支付金额区间**，而其余111条视频每条只有¥2,500~¥1万。"
     "→ **矩阵裂变的真相不是平均主义：1条主爆款扛几乎全部成交，111条陪跑**。"
     "标题『能语音，能手势，能遥控』＝**能力三连排比**（多模态交互免门槛），"
     "与云图『无需插电联网』、蝉妈妈『不用插卡不用联网不用连手机』同属免门槛叙事家族。"
     "⚠标题存在第二读数（悬停浮层显示纯标签串），已标 title_alt 待复核"),
    ("CP-V-02", "#益智ai玩具 #益智机器…", "过家家优品玩具", "11/27 04:59",
     "¥7,500~¥1万", "0-250", "5%-7.5%", "0-250", "0-250",
     "支付金额↑200%-500% / 点击率↓10%-15%",
     "纯标签型，成交¥7,500~¥1万＝冠军的1/30~1/50。"
     "**与冠军同账号同商品同一天发布（相差1小时18分），成交差30倍以上** → "
     "裂变不是复制粘贴，钩子质量决定一切"),
    ("CP-V-03", "#益智ai玩具 #益智机器人…", "过家家优品玩具", "11/26 01:07",
     "¥7,500~¥1万", "0-250", "2.5%-5%", "0-250", "0-250",
     "支付金额↑200%-500% / 点击率↑25%-30%",
     "纯标签型，点击率2.5%-5%低于冠军的5%-7.5% → 标签型点击率也更低"),
    ("CP-V-04", "#益智ai玩具 #益智机器人…", "过家家优品玩具", "12/01 05:54",
     "¥5,000~¥7,500", "0-250", "5%-7.5%", "0-250", "0-250", "持平",
     "纯标签型，12/01新发仍只跑¥5,000~¥7,500 → 新发不自动继承爆款势能"),
    ("CP-V-05", "这AI机器人也太懂孩子的…", "过家家优品玩具", "11/24 08:30",
     "¥5,000~¥7,500", "0-250", "5%-7.5%", "0-250", "0-250",
     "支付金额↓60%-65% / 成交人数↓55%-60% / 点击率↑30%-35%",
     "★**情感理解型钩子**（太懂孩子）：点击率反而↑30%-35%但成交↓60%-65% → "
     "**高点击低成交的取舍样本**：情感共鸣能拉点击，不直接拉成交。"
     "与Walulu『陪伴』叙事相关：陪伴感拉互动，成交要靠可观察结果承接"),
    ("CP-V-06", "本来只是买来凑单的，结…", "过家家优品玩具", "11/26 01:07",
     "¥5,000~¥7,500", "0-250", "2.5%-5%", "0-250", "0-250",
     "支付金额↑100%-200% / 点击率↑35%-40%",
     "★**意外惊喜型钩子**（本来只是买来凑单的，结果…）＝低预期→超预期反转。"
     "点击率↑35%-40%为本批最高涨幅。句式可迁移为『本来只当个毛绒摆件，结果…』，"
     "但**Walulu不报价、不做价格战**，『凑单』语义需替换为非价格动机"),
    ("CP-V-07", "#益智ai玩具 #益智机器人…", "过家家优品玩具", "11/27 00:42",
     "¥2,500~¥5,000", "0-250", "5%-7.5%", "0-250", "0-250",
     "支付金额↑200%-500% / 点击率↑5%-10%",
     "纯标签型最低档。四条评论区可见的纯标签视频成交全在¥2,500~¥1万 → "
     "**罗盘侧第四次证伪纯标签型**（千川/蝉妈妈/云图/罗盘一致）"),
    ("CP-V-08", "能语音，能手势，能遥控…", "过家家优品玩具", None,
     "¥2,500~¥5,000", "0-250", "5%-7.5%", "0-250", "0-250",
     "支付金额↑40%-45%",
     "★**与冠军CP-V-01同标题**但成交只有¥2,500~¥5,000（冠军的1/50~1/100）→ "
     "**同标题不等于同成交**：发布时间/投放预算/初始流量池决定命运。"
     "这是对『照搬标题就能复制爆款』的直接证伪，Walulu模仿期必须同时复制结构与投放节奏"),
]

# 冠军视频标题的第二读数（悬停浮层），与卡片截断读数不一致 → 保留待复核
TITLE_ALT = {
    "CP-V-01": "#益智ai玩具 #益智机器人玩具智能对话 #机器人亲子互动 #ai仿生机器人 #玩具",
}


def build():
    out = []
    for rank, goods, price, shop, gmv, click, vol, vids, note in RANK_ROWS:
        gl, gh = _money_band(gmv)
        out.append({
            "material_id": "CP-G-%02d" % rank,
            "title": "[商品榜] %s" % goods,
            "source": SOURCE, "platform": PLATFORM,
            "search_keyword": "玩具乐器/玩具/电动发声玩具",
            "time_window": WINDOW, "rank_pos": rank,
            "category": "AI玩具" if rank == 2 else "跨品类参照",
            "sub_track": "商品级·短视频榜",
            "record_kind": "goods",
            "goods_title": goods, "shop": shop, "price_band": price,
            "gmv_band": gmv, "gmv_low": gl, "gmv_high": gh,
            "click_band": click, "volume_band": vol, "video_cnt_band": vids,
            "has_goods": 1, "content_type": "商品级聚合",
            "gear_hint": "需改写", "note": note,
            "metric_basis": "罗盘商品级：金额/件数/视频数均为区间字符串；无生态四项",
            "metric_caveat": CAVEAT, "url": URL,
        })
    pd = PRODUCT_DETAIL
    ov = pd["overview"]
    gl, gh = _money_band(ov["用户支付金额"])
    out.append({
        "material_id": "CP-P-01",
        "title": "[竞品详情] %s" % pd["goods_title"],
        "source": SOURCE, "platform": PLATFORM,
        "search_keyword": "玩具乐器/玩具/电动发声玩具",
        "time_window": WINDOW, "rank_pos": 2,
        "category": "AI玩具", "sub_track": "商品级·竞品详情",
        "record_kind": "goods_detail",
        "product_id": pd["product_id"], "goods_title": pd["goods_title"],
        "shop": pd["shop"], "category_path": pd["category_path"],
        "first_listed": pd["first_listed"], "lowest_price": pd["lowest_price"],
        "bad_review_rate_30d": pd["bad_review_rate_30d"],
        "age_range": pd["age_range"], "service": pd["service"],
        "gmv_band": ov["用户支付金额"], "gmv_low": gl, "gmv_high": gh,
        "gmv_index": ov["用户支付金额指数"],
        "ad_gmv_band": ov["投放贡献成交金额"],
        "ad_click_band": ov["投放贡献商品点击次数"],
        "person_ctr_band": ov["商品点击率(人数)"],
        "person_cvr_band": ov["商品点击-成交率(人数)"],
        "overview": ov, "video_analysis": pd["video_analysis"],
        "has_goods": 1, "content_type": "商品级详情",
        "gear_hint": "需改写",
        "note": "★★**投放贡献成交金额¥25万~¥50万＝总支付金额同区间** → "
                "该商品近7天成交**几乎全部由投流贡献**，自然流成交占比极低。"
                "这是千川/蝉妈妈/云图都给不出的归因拆分。"
                "对Walulu的意义：新号冷启动期投流是成交主引擎，"
                "但**素材质量决定投流效率**（112条里1条扛全部）。"
                "另：服务保障三件套（7天无理由＋发货前/后极速退款）＋评价有礼，"
                "与云图口腔护理CTR最高公式的『零风险服务承诺』同构 → "
                "**服务承诺是跨品类通用的转化承重墙**（需商务确认后再写入脚本）",
        "metric_basis": "罗盘竞品详情：人数口径点击率/成交率，非素材ctr；金额区间",
        "metric_caveat": CAVEAT,
        "url": URL + "/detail?product_id=" + pd["product_id"],
    })
    for (mid, title, author, pub, gmv, buyers, ctr, orders, items,
         trend, note) in VIDEO_ROWS:
        gl, gh = _money_band(gmv)
        rec = {
            "material_id": mid, "title": title, "author": author,
            "source": SOURCE, "platform": PLATFORM,
            "search_keyword": "玩具乐器/玩具/电动发声玩具",
            "time_window": WINDOW,
            "category": "AI玩具", "sub_track": "单视频级·成交归因",
            "record_kind": "video",
            "product_id": pd["product_id"],
            "publish_time": pub,
            "gmv_band": gmv, "gmv_low": gl, "gmv_high": gh,
            "buyers_band": buyers, "person_ctr_band": ctr,
            "orders_band": orders, "items_band": items,
            "trend": trend, "has_goods": 1,
            "content_type": "单视频成交归因",
            "gear_hint": "照搬" if mid == "CP-V-01" else "替换",
            "note": note,
            "metric_basis": "罗盘短视频列表：单视频支付金额区间＋人数口径点击率；无播放/赞/评/转",
            "metric_caveat": CAVEAT,
            "url": URL + "/detail?product_id=" + pd["product_id"],
        }
        if mid in TITLE_ALT:
            rec["title_alt"] = TITLE_ALT[mid]
            rec["title_caveat"] = ("卡片截断读数与悬停浮层读数不一致，两个标题都保留，"
                                   "以卡片读数为主、浮层读数待复核")
        out.append(rec)
    dest = SAMPLES / "compass_rank_20261208.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    nv = sum(1 for r in out if r["record_kind"] == "video")
    print("抖音罗盘：%d 条（商品级 %d / 单视频级 %d）-> %s"
          % (len(out), len(out) - nv, nv, dest))
    return out


if __name__ == "__main__":
    sys.exit(0 if build() else 1)
