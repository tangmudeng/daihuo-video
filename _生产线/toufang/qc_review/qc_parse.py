# -*- coding: utf-8 -*-
"""qc_parse.py — 千川素材分析导出表 → 规范化 JSON + 素材级诊断。
适配本项目：Walulu 毛绒旗舰店 千川账户 1848390232182019。
口径（douyin-qianchuan skill 铁律）：
  * 判断一律 1h 净成交/净ROI（导出列「净成交金额/净成交ROI」即 1h 口径，
    用 净成交金额/综合成本 复核）；24h 单列看长尾与退款侵蚀。
  * 缺口 '-' 记 None，不补零。
  * 退款率高先核对订单集中度，不单看率砍素材。
用法：python qc_parse.py <raw.xlsx> <out.json> [--begin YYYY-MM-DD --end YYYY-MM-DD]
"""
import sys, json, re
from pathlib import Path
import openpyxl

NUM_COLS = ["综合成本", "综合营销ROI", "24小时净成交综合营销ROI", "净成交ROI", "净成交金额",
            "净成交订单数", "净成交订单成本", "用户实际支付净成交金额", "1小时内退款订单数",
            "1小时内退款金额", "24小时净成交金额", "整体展示次数", "整体点击次数",
            "整体消耗", "整体成交金额", "整体成交订单数", "整体点击单价", "整体千次展现费用"]
PCT_COLS = ["1小时内退款率", "24小时内退款率", "整体点击率", "整体转化率", "净成交金额结算率", "净成交订单结算率"]


def num(v):
    if v is None:
        return None
    s = str(v).strip().replace(",", "")
    if s in ("-", "", "None"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def pct(v):
    if v is None:
        return None
    s = str(v).strip()
    if s in ("-", "", "None"):
        return None
    if s.endswith("%"):
        return round(float(s[:-1]) / 100.0, 6)
    return num(s)


def dur_sec(v):
    if not v:
        return None
    p = str(v).split(":")
    try:
        if len(p) == 2:
            return int(p[0]) * 60 + int(p[1])
        if len(p) == 3:
            return int(p[0]) * 3600 + int(p[1]) * 60 + int(p[2])
    except ValueError:
        return None
    return None


def verdict(m):
    """playbook 默认阈值（毛利不同可调）；样本不足单独标注。"""
    cost, roi, ref1 = m["cost"], m["roi_1h"], m["refund_rate_1h"]
    orders = m["net_orders_1h"] or 0
    if cost is None or cost < 1:
        return "未起量", "观察", "消耗≈0，保持观察不急着判断"
    if (m["net_1h"] or 0) == 0:
        return "烧钱零成交", "紧急", "暂停该素材，先小范围验证"
    if ref1 is not None and ref1 >= 0.30:
        return "退款偏高", "重要", "核对退款订单是否集中，必要时换卖点"
    if roi is not None and roi >= 3:
        if orders < 3:
            return "优质素材(小样本)", "重要", f"净ROI {roi:.2f} 但仅 {orders} 单，小幅加预算观察3天是否稳住"
        return "优质素材", "重要", "小幅加预算，观察 3 天是否稳住"
    if roi is not None and 1 <= roi < 1.5:
        return "低效", "观察", "降出价/观察，暂不加预算"
    if roi is not None and roi < 1:
        return "亏损", "紧急", "净ROI<1，暂停或重做素材"
    return "中等", "观察", "净ROI 1.5~3，维持观察"


def parse(xlsx: Path):
    wb = openpyxl.load_workbook(xlsx)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(h) for h in rows[0]]
    idx = {n: i for i, n in enumerate(hdr)}
    out = []
    for r in rows[1:]:
        if not r or not r[idx["素材ID"]]:
            continue
        g = lambda n: r[idx[n]] if n in idx else None
        m = {
            "name": str(g("素材名称")).strip(),
            "material_id": str(g("素材ID")),
            "eval_tag": g("素材评估"),
            "duration_sec": dur_sec(g("素材时长")),
            "created_at": str(g("素材创建时间")),
            "source": g("素材来源"),
            "cost": num(g("综合成本")),
            "net_1h": num(g("净成交金额")),
            "net_orders_1h": num(g("净成交订单数")),
            "roi_1h": num(g("净成交ROI")),
            "roi_overall_1h": num(g("综合营销ROI")),
            "net_24h": num(g("24小时净成交金额")),
            "roi_24h": num(g("24小时净成交综合营销ROI")),
            "refund_rate_1h": pct(g("1小时内退款率")),
            "refund_cnt_1h": num(g("1小时内退款订单数")),
            "refund_rate_24h": pct(g("24小时内退款率")),
            "impressions": num(g("整体展示次数")),
            "clicks": num(g("整体点击次数")),
            "ctr": pct(g("整体点击率")),
            "cvr": pct(g("整体转化率")),
            "cpm": num(g("整体千次展现费用")),
            "cpc": num(g("整体点击单价")),
            "plan_cnt": num(g("素材关联的计划数量")),
            "product_cnt": num(g("素材关联的商品数量")),
        }
        # 复核：净ROI 应等于 1h净成交/消耗
        if m["cost"] and m["net_1h"] is not None:
            calc = m["net_1h"] / m["cost"]
            if m["roi_1h"] is not None and abs(calc - m["roi_1h"]) > 0.05:
                m["roi_check_warn"] = f"表内{m['roi_1h']} vs 复算{calc:.2f}"
            m["roi_1h_calc"] = round(calc, 4)
        v, pri, act = verdict(m)
        m["verdict"], m["priority"], m["action"] = v, pri, act
        out.append(m)
    out.sort(key=lambda m: -(m["cost"] or 0))
    return out


def main():
    xlsx = Path(sys.argv[1])
    outp = Path(sys.argv[2])
    begin = end = None
    if "--begin" in sys.argv:
        begin = sys.argv[sys.argv.index("--begin") + 1]
    if "--end" in sys.argv:
        end = sys.argv[sys.argv.index("--end") + 1]
    mats = parse(xlsx)
    snap = {
        "source": "千川-数据-素材数据-视频素材-导出",
        "account_aavid": "1848390232182019",
        "shop": "Walulu毛绒旗舰店",
        "period": {"begin": begin, "end": end},
        "collected_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "caliber": "1h净成交/净ROI 判好坏；24h单列；'-'=None不补零",
        "materials": mats,
    }
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(snap, ensure_ascii=False, indent=1), encoding="utf-8")
    tot_cost = sum(m["cost"] or 0 for m in mats)
    tot_net = sum(m["net_1h"] or 0 for m in mats)
    tot_ord = sum(m["net_orders_1h"] or 0 for m in mats)
    print(f"materials={len(mats)} cost={tot_cost:.2f} net1h={tot_net:.2f} orders={tot_ord:.0f} "
          f"roi={tot_net / tot_cost if tot_cost else 0:.2f}")
    from collections import Counter
    print(Counter(m["verdict"] for m in mats))


if __name__ == "__main__":
    main()
