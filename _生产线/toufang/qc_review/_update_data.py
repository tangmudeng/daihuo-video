# -*- coding: utf-8 -*-
"""一次性回填：把 12-15 12:31 实时抽屉读到的 CTR/CVR/展示/点击/修正消耗 写回正本。"""
import json
from pathlib import Path

D = Path(__file__).parent / ".data_qc"
p = D / "materials_1208_1214.json"
snap = json.loads(p.read_text(encoding="utf-8"))

# 按素材ID索引的实测补丁（窗 12-08~12-14，快照 12-15 12:31）
# cost, roi_1h, roi_24h, net_1h, orders, net_24h, refund_1h, refund_24h, ctr, cvr, imp, clk, pay
PATCH = {
 "7628177630613766182": dict(cost=140.25, roi_1h=3.99, roi_24h=0.0, net_1h=559.0, orders=1, net_24h=0.0, refund_1h=0.0, refund_24h=1.0, ctr=0.0469, cvr=0.0204, imp=1044, clk=49, pay=519.0),
 "7717978270846746634": dict(cost=103.01, roi_1h=0.0, roi_24h=0.0, net_1h=0.0, orders=0, net_24h=0.0, refund_1h=0.0, refund_24h=0.0, ctr=0.0460, cvr=0.0, imp=783, clk=36, pay=0.0),
 "7717207128650711076": dict(cost=12.01, roi_1h=46.54, roi_24h=46.54, net_1h=559.0, orders=1, net_24h=559.0, refund_1h=0.0, refund_24h=0.0, ctr=0.0403, cvr=0.20, imp=124, clk=5, pay=509.0),
 "7719037962025713727": dict(cost=10.23, roi_1h=54.64, roi_24h=54.64, net_1h=559.0, orders=1, net_24h=559.0, refund_1h=0.0, refund_24h=0.0, ctr=0.1136, cvr=0.20, imp=44, clk=5, pay=559.0),
 "7719038028220481587": dict(cost=4.32, roi_1h=0.0, roi_24h=0.0, net_1h=0.0, orders=0, net_24h=0.0, refund_1h=0.0, refund_24h=0.0, ctr=0.0250, cvr=0.0, imp=40, clk=1, pay=0.0),
 "7719037431756111913": dict(cost=3.74, roi_1h=0.0, roi_24h=0.0, net_1h=0.0, orders=0, net_24h=0.0, refund_1h=0.0, refund_24h=0.0, ctr=0.0333, cvr=0.0, imp=30, clk=1, pay=0.0),
 "7719147273913876489": dict(cost=0.0, roi_1h=None, roi_24h=0.0, net_1h=0.0, orders=0, net_24h=0.0, refund_1h=0.0, refund_24h=0.0, ctr=0.0, cvr=0.0, imp=0, clk=0, pay=0.0),
 "7710100841675440179": dict(cost=0.22, roi_1h=0.0, roi_24h=0.0, net_1h=0.0, orders=0, net_24h=0.0, refund_1h=0.0, refund_24h=0.0, ctr=0.0, cvr=0.0, imp=10, clk=0, pay=0.0),
 "7707485270002139190": dict(cost=0.01, roi_1h=0.0, roi_24h=0.0, net_1h=0.0, orders=0, net_24h=0.0, refund_1h=0.0, refund_24h=0.0, ctr=0.0, cvr=0.0, imp=7, clk=0, pay=0.0),
 "7710098062366097450": dict(cost=0.0, roi_1h=None, roi_24h=0.0, net_1h=0.0, orders=0, net_24h=0.0, refund_1h=0.0, refund_24h=0.0, ctr=0.0, cvr=0.0, imp=2, clk=0, pay=0.0),
}

LINK362 = "https://qianchuan.jinritemai.com/overall-prom?aavid=1848390232182019&campaignType=1&dateRange=2026-12-08%2C2026-12-14&uniTab=ad&adId=1881478817498362#?marGoal=1&uniVideoTab=1&overallPromViewTab=plan&adDrawerDetailTab=creative&adDrawerDateRange=2026-12-08%2C2026-12-14"

for m in snap["materials"]:
    pt = PATCH.get(m["material_id"])
    if not pt:
        continue
    m["cost"] = pt["cost"]; m["roi_1h"] = pt["roi_1h"]; m["roi_24h"] = pt["roi_24h"]
    m["net_1h"] = pt["net_1h"]; m["net_orders_1h"] = pt["orders"]; m["net_24h"] = pt["net_24h"]
    m["refund_rate_1h"] = pt["refund_1h"]; m["refund_rate_24h"] = pt["refund_24h"]
    m["ctr"] = pt["ctr"]; m["cvr"] = pt["cvr"]
    m["impressions"] = pt["imp"]; m["clicks"] = pt["clk"]; m["actual_pay_1h"] = pt["pay"]

# 新增两条智选零消耗素材（ad362，本周仅2/3次展示）
for mid, name, imp in [("7706193958716850176", "35.mp4", 2), ("7706193919008800783", "25.mp4", 3)]:
    if any(m["material_id"] == mid for m in snap["materials"]):
        continue
    snap["materials"].append({
        "name": name, "material_id": mid, "eval_tag": "-", "duration_sec": None,
        "created_at": None, "source": "智选投放素材", "plan_id": "1881478817498362",
        "cost": 0.0, "net_1h": 0.0, "net_orders_1h": 0, "roi_1h": None, "net_24h": 0.0, "roi_24h": 0.0,
        "refund_rate_1h": 0.0, "refund_rate_24h": 0.0, "ctr": 0.0, "cvr": 0.0,
        "impressions": imp, "clicks": 0, "actual_pay_1h": 0.0,
        "verdict": "未起量", "priority": "观察", "action": "智选素材，本周仅个位数展示，保持观察",
        "link": LINK362,
    })

snap["collected_at"] = "2026-12-15T12:36:00+08:00"
snap["snapshot_at"] = "2026-12-15 12:31"
snap["caliber"] = ("乘方期间·商品自选短视频素材·实时抽屉(窗12-08~12-14,快照12-15 12:31)；1h净ROI判好坏；24h单列看退款；"
                   "CTR/CVR/展示/点击已由自定义列补全(整体点击率/整体转化率)；时长实时抽屉不提供=None；"
                   "信息流60/61/62本窗0单无退款分母,退款率记0；全店托管/直播明细未取到")
snap["scope_note"] = ("本表=商品自选计划短视频(ad362共9条含智选35/25,ad891信息流60/61/62)；"
                      "乘方大盘(含全店托管/直播)见context chengfang，禁止相加")
p.write_text(json.dumps(snap, ensure_ascii=False, indent=1), encoding="utf-8")
print("materials updated:", len(snap["materials"]), "条")

# context：补同窗大盘行(12-08~12-14)
cp = D / "context_cf_compass.json"
ctx = json.loads(cp.read_text(encoding="utf-8"))
ctx["chengfang_same_window"] = {
    "window": "2026-12-08~2026-12-14",
    "snapshot_at": "2026-12-15 12:31",
    "roi_1h": 5.34, "roi_1h_dod": "-4.64%",
    "net_1h": 7776.00, "net_1h_dod": "+16.09%",
    "orders_1h": 14, "orders_dod": "+16.67%",
    "actual_pay_1h": 7042.74, "actual_pay_dod": "+9.87%",
    "refund_rate_1h": 0.0671, "refund_dod": "-77.21%",
    "roi_24h": 4.95, "roi_24h_dod": "-11.61%",
    "note": "与素材级同窗(12-08~12-14)的大盘口径,含全店托管/直播;素材级9+3条消耗273.79为商品自选短视频子集,禁止互推",
}
cp.write_text(json.dumps(ctx, ensure_ascii=False, indent=2), encoding="utf-8")
print("context updated: chengfang_same_window added")