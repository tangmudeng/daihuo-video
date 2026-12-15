# -*- coding: utf-8 -*-
"""qc_report.py — 本项目专用千川投流复盘报告渲染（浅色自包含HTML）v3·会议精简版。
v3 按火娃 12-15 请求6重构：
  02 消耗排行→转化效率排行（答"消耗少≠转化多，看每块钱换回多少净成交"）；
  03 乘方/全域白话"怎么读"（1h净=扣秒退真实成交；红字=环比涨跌；看净ROI≥目标4.35＋24h退款）；
  04 罗盘榜＋一个实际视频素材举例（镜头/钩子级）；
  05/06 我们重点素材(12-11后5条)逐字 vs 对标视频脚本对照拆解（12.10 vs usmile-B 全逐字；12-14 钩子级）；
  08 制作反推精简重写（一句结论＋一句做法＋一个自家vs对标实例）；全文会议化精简。
保留：01逐条(CTR/CVR已补全)／07译法表／09处理建议／素材深链／优质劣质分级／大字号结论。
输入：.data_qc/materials_*.json + content_*.json + context_cf_compass.json
口径：1h净ROI判好坏；乘方≠全域不相加；窗口分开标注；缺口不补零；涨红跌绿。
用法：python qc_report.py --dir .data_qc --out <report.html>
"""
import json, argparse, html
from pathlib import Path
from datetime import datetime

E = html.escape
QC_LIST_URL = "https://qianchuan.jinritemai.com/dataV2/material-analysis?aavid=1848390232182019"


def fmt_money(v):
    return "未取到" if v is None else f"¥{v:,.2f}"


def fmt_pct(v):
    return "未取到" if v is None else f"{v * 100:.2f}%"


def fmt_roi(v):
    return "—" if v is None else f"{v:.2f}"


def grade(m):
    v = m["verdict"]
    if v.startswith("优质"):
        return "优质", "t-green"
    if v in ("烧钱零成交", "亏损"):
        return "劣质", "t-red"
    if v in ("退款偏高", "低效"):
        return "待优化", "t-amber"
    return "观察", "t-gray"


def rec(m):
    v = m["verdict"]
    if v == "烧钱零成交":
        return "建议暂停", "t-red"
    if v == "亏损":
        return "建议暂停重做", "t-red"
    if v == "退款偏高":
        return "建议先核退款订单", "t-amber"
    if v.startswith("优质"):
        if (m.get("refund_rate_24h") or 0) >= 0.30:
            return "建议核退款后小幅加预算", "t-amber"
        return "建议小幅加预算", "t-green"
    if v == "低效":
        return "建议降出价观察", "t-amber"
    return "建议保持观察", "t-gray"


def load(dirp: Path):
    mats = sorted(dirp.glob("materials_*.json"))
    snap = json.loads(mats[-1].read_text(encoding="utf-8"))
    contents = {json.loads(p.read_text(encoding="utf-8"))["material_id"]:
                json.loads(p.read_text(encoding="utf-8")) for p in sorted(dirp.glob("content_*.json"))}
    ctx = json.loads((dirp / "context_cf_compass.json").read_text(encoding="utf-8"))
    return snap, contents, ctx


def find(ms, frag):
    return next((m for m in ms if frag in m["name"]), None)


def mlink(m):
    return m.get("link") or QC_LIST_URL


def mname(m):
    return f'<a class="mat" href="{E(mlink(m))}" target="_blank" rel="noopener" title="点击跳转千川查看该素材视频与数据">{E(m["name"])}</a>'


def dod_span(s):
    """环比红涨绿跌。s 形如 '+16.09%' / '-4.64%'。"""
    if not s:
        return ""
    up = s.strip().startswith("+")
    col = "var(--red)" if up else "var(--green)"
    return f'<span style="color:{col};font-size:11px;font-weight:700">{E(s)}</span>'


# ---- 对标原片实测拆解（本地原片＋ffmpeg切镜＋ASR，证据等级=强；来源_交付报告/对标拆解结论.md）----
USMILE_B = {
    "title": "usmile 焕白清新牙膏（外星人科普·快切）", "dur": "161.2s",
    "cuts": "73刀／均镜2.18s／31句／语速5.32字/s", "hook": "住手干嘛？我正刷牙呢。",
    "pain": "有没有想过你换了七八支牙膏，睡醒嘴还是臭，牙还是黄？",
    "attr": "是牙膏的问题还是你的问题？", "boundary": "106.6s 主动交代能力边界",
    "cta": "159.3s「明白了今晚就换上。」", "note": "打断式冲突开场＋归因权交给观众＋主动说边界提升可信",
}
USMILE_A = {
    "title": "usmile 泥膜美白牙膏（外星人科普·中速切）", "dur": "142.85s",
    "cuts": "34刀／均镜4.08s／37句／说话人交替33次／短质疑14句",
    "hook": "美白牙膏真的有用吗？我的鞋都刷白了，牙齿还这么黄。",
    "product": "产品首次介入 93.9s／142.85s＝65.7%（落在65~75%反转位）",
    "cta": "138.68s「想得美。左下角新品活动价买三送二，赶紧囤。」",
    "note": "张力来自问答乒乓球（质疑→证据→再质疑），不是快切",
}

# 12.10-内容带货 vs usmile-B 逐节拍对照（我们脚本=平台ASR逐字；对标=本地原片实测）
COMPARE_1210 = [
    ("开场钩子 0-3s", "「住手干嘛？我正刷牙呢」打断式冲突", "「等等干嘛？我正在挑玩具呢」", "ok", "同构打断式冲突，钩子方向对"),
    ("痛点质问", "「换了七八支牙膏，睡醒嘴还是臭牙还是黄」", "「买了那么多毛绒，孩子就几天新鲜」", "ok", "同构痛点，把焦虑说具体"),
    ("归因反问", "「是牙膏的问题还是你的问题？」", "「是玩偶的问题还是你的问题？」", "ok", "归因权交给观众，照搬到位"),
    ("分类对照", "一代/二代客观差异叙述", "「一代看外观，二代看语音，第三代智能AI」", "warn", "结构对，但『第三代智能AI』滑向功能词"),
    ("产品介入", "65~75%处介入且充当反转手段", "中段科普「这是第三代智能AI玩偶瓦噜噜」", "bad", "我们变科普介绍，不是反转，张力断"),
    ("实证＋边界", "可观察实证（刷牙/鞋刷白）＋106.6s主动说边界", "「智能AI芯片／云端AI大模型」功能词堆砌，无清晰边界", "bad", "缺可观察实证、缺边界＝不可信"),
    ("时长语境", "161s 投自然流/种草（问答乒乓养GPM）", "123s 投千川冷流量", "bad", "长剧错配冷流量，好奇点击不闭环"),
    ("结果", "自然流爆款（73刀31句）", "CTR 4.60% 但 CVR 0%、净成交 0", "bad", "钩子对、闭环错：点击进来留不住"),
]

# 12-14 四条重点素材钩子级对照（逐字脚本未取到：本机无原片、内容分析T+1未出数；按命名主题＋实测CTR/CVR对照对标钩子路线）
HOOK_1214 = [
    ("2026.12.14-AI自产对标", "实测/认知冲突", "罗盘TOP5「爆火的AI表白机器人，实测来了！」（赞73但支付¥10-25万＝直效钩子）",
     "CTR 11.36%（账户均值2.4倍）＋CVR 20%＋净ROI 54.64", "ok", "钩子＋闭环都对：冲突问句开场＋产品原声当场答，短钩子直接带成交"),
    ("2026.12.14-AI自产送礼A", "礼物/社交货币", "罗盘TOP1「没关系我的好朋友刷到也会给我安排的」（转发11.13万>赞8.47万）",
     "CTR 3.33%＋CVR 0%＋消耗¥3.74", "bad", "礼物钩子弱：缺『替我安排』转发句＋收礼人惊喜反应镜，点击低于均值"),
    ("2026.12.14-AI自产送礼B", "礼物/社交货币", "同上（罗盘TOP1 礼物社交货币）",
     "CTR 2.50%＋CVR 0%＋消耗¥4.32", "bad", "同送礼A：礼物≠社交货币，没有转给朋友『替我安排』的句式"),
    ("2026.12.14-GPT6.3Astra", "未分发", "—（本窗0展示，未起量）",
     "展示0／点击0／消耗0", "warn", "尚未分发，先观察；起量后再判钩子"),
]

# 06 同类/非同类对标 → 我们重点素材映射
BENCH_MAP = [
    ("同类·AI玩具", "JC-V2-01 飞飞兔升级款（即创真投流）", "CTR 4.41%／CVR 2.31%（同类投放基准线）",
     "卖点验证式乒乓对话＋妈妈视角；悬念反问钩子「能实时关注孩子动态的AI玩具长啥样？」",
     "我们 AI自产对标 CTR 11.36%／CVR 20% 已远超同类基准＝钩子路线验证成功，值得裂变"),
    ("同类·AI机器人", "罗盘TOP5 爆火的AI表白机器人「实测来了！」", "赞73／转发10 但支付¥10-25万（直效型）",
     "认知冲突钩子不靠互动靠成交：『实测来了』直接给结果",
     "我们 AI自产对标 同路线，本周净成交559／ROI 54.64＝方向对，前3秒冲突问句＋原声答继续前置"),
    ("非同类·牙膏", "usmile-A/B 外星人科普（本地原片实测）", "问答乒乓球结构母版（A 34刀交替33次／B 73刀）",
     "质疑→证据→再质疑的台词结构＋产品65~75%反转介入＋先边界再CTA",
     "我们 12.10-内容带货 学了开场/归因/分类，却丢了实证/边界/时长语境＝CVR 0%（详见05逐字对照）"),
    ("非同类·磁力积木", "「在家多亏了这套磁力积木，孩子一玩一个不吱声」", "470万播放（蝉妈妈12-08快照）",
     "省妈＝可观察行为结果：『电视不要，妈也不喊了』妈妈能亲眼验证",
     "我们 信息流33『不用喂粮不用铲屎』同范式（15天窗CVR 3.85%）＝已踩对，每条千川片固定一栏省妈镜"),
    ("非同类·礼物榜", "罗盘TOP1 瑾伊礼物铺「没关系我的好朋友刷到也会给我安排的」", "转发11.13万>赞8.47万（社交货币）",
     "礼物=社交货币：用户转给朋友『替我安排』，钩子是替我安排不是产品好",
     "我们 送礼A/B 缺转发句＋惊喜反应镜＝CTR 2.5-3.33%低于均值；加闺蜜安排句＋收礼人表情同镜"),
]

TRANS = [
    ("语音对话/会聊天", "「这只猫竟然会说话？」＋原声「喵~我在呢」", "实机问答同镜：孩子提问→产品原声答", "禁『会聊天的小猫』功能直述"),
    ("英语陪学/早教", "「陪聊又陪学，开口说英语」", "实机英语原声＋孩子跟读同镜", "禁『支持英语启蒙』厂商词"),
    ("长记忆", "「上周她说怕黑，今晚它自己提起」", "跨天记忆召回实机镜", "未验证前标演绎或删（R4）"),
    ("触摸+金属舵机", "「摸头就抬头摆尾，逆着摸它扭头看你」", "触摸+舵机反馈同镜", "禁『金属舵机/14自由度』参数词"),
    ("情绪感知", "「孩子被说哭了，它凑过来蹭手撒娇哄」", "实机情绪反馈镜", "禁剪辑前后对比暗示治愈（R5）"),
    ("不掉毛/安全", "「塞被窝抱着睡，也不担心鼻子进毛」＋3C证书", "抱睡镜＋证书插页", "禁医疗/绝对安全断言"),
    ("省妈", "「不用喂粮不用铲屎，电视不要妈也不喊」", "孩子自主玩长镜＋妈妈同框做自己的事", "写妈妈可观察行为结果"),
    ("礼物场景", "「没关系我的好朋友刷到也会给我安排的」", "开箱惊喜反应镜（收礼人表情同镜）", "礼物=社交货币，加转发句"),
]


def build_adjust(ms):
    """08 制作反推·精简版：每条=一句结论＋一句做法＋一个自家vs对标实例。"""
    m413 = find(ms, "4.13"); m1210 = find(ms, "2026.12.10"); mnew = find(ms, "AI自产对标")
    m33 = find(ms, "信息流33")
    def d(m):
        if not m:
            return "（本窗无此素材）"
        return f"{m['name']}：消耗{fmt_money(m['cost'])}、净ROI {fmt_roi(m['roi_1h'])}、{m['net_orders_1h'] or 0:.0f}单"
    n_pay = sum(1 for m in ms if (m["net_1h"] or 0) > 0)
    return [
        ("钩子前置：前3秒就要冲突/实测＋产品原声",
         "结论：钩子决定点击、实证决定转化，两者都要在前3秒兑现，科普设问开场一律打回。",
         "做法：新片立项先写『前3秒画面＋声音』两栏，写不出不立项；开局模板A礼物/B实测冲突/C宝妈痛点。",
         f"实例：{d(mnew)}＝实测冲突钩子CTR 11.36%；对照{d(m1210)}＝科普开场CVR 0%。对标罗盘TOP5『实测来了』赞73却支付10-25万。"),
        ("卖点说人话：功能词→场景句→可观察实证",
         "结论：用户为『看得懂的场景收益』买单，不为参数买单；功能直述句评审一票否决。",
         "做法：每句卖点按译法表v1改写，标注[场景]＋[可观察行为]，配实证镜。",
         f"实例：{d(m1210)}脚本『第三代智能AI玩偶／云端AI大模型』＝功能堆砌CVR 0%；对照信息流33『不用喂粮不用铲屎』＝场景句（15天窗CVR 3.85%）。"),
        ("千川只投20-35s：长剧转自然流",
         "结论：时长本身无罪，错配流量语境才有罪；千川冷流量>35s一律打回。",
         "做法：排期表加『流量语境』列（千川冷/自然流）；问答乒乓长剧留自然流养GPM。",
         f"实例：{d(m1210)}＝123s千川冷流量零成交；{d(m413)}＝24s同账户有净成交。反证usmile 161s自然流爆款＝长片去自然流。"),
        ("先说边界再CTA＋省妈可观察结果",
         "结论：主动说边界=预期管理=降退款；省妈是结果不是形容词。",
         "做法：分镜表固定『省妈镜』＋『边界句』两栏，CTA前必有一句边界，验收必勾。",
         f"实例：对标usmile-B 106.6s主动说边界提升可信；我们{d(m413)}但24h退款100%＝礼物预期管理更要靠边界句前置。"),
        ("退款侵蚀入决策：1h好看≠真赚钱",
         "结论：1h净ROI判好坏，但加预算前必过24h退款复核；退款集中先核订单再砍。",
         "做法：加预算审批加『24h退款复核』前置；核退款是否同批/同承诺，详情页开箱承诺与实物对齐。",
         f"实例：{d(m413)}但24h退款100%→1h净559掉到24h净0、ROI 3.99→0。先核这1单退款再决定加不加预算。"),
        ("少而精：产量转钩子A/B质量",
         "结论：产量已过剩（新建数领先同行+552%）、钩子质量欠账（CTR落后-9.73%）。",
         "做法：周产能改报『钩子实验数/胜出率』不报新建条数；每条优质结构裂变≤3版；连续7天零成交且消耗≥10的淘汰。",
         f"实例：本窗{len(ms)}条素材仅{n_pay}条有净成交，其余消耗＝无效产能；把制作工时转给AI自产对标这类优质片裂变。"),
    ]


def build(snap, contents, ctx, out: Path):
    ms = snap["materials"]
    per = snap["period"]; win = f"{per['begin']} ~ {per['end']}"
    cost = sum(m["cost"] or 0 for m in ms)
    net = sum(m["net_1h"] or 0 for m in ms)
    orders = sum(m["net_orders_1h"] or 0 for m in ms)
    roi = net / cost if cost else 0
    burn = [m for m in ms if m["verdict"] == "烧钱零成交"]
    good = [m for m in ms if m["verdict"].startswith("优质")]
    idle = [m for m in ms if m["verdict"] == "未起量"]
    burn_cost = sum(m["cost"] or 0 for m in burn)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cf = ctx["chengfang"]; cfs = ctx.get("chengfang_same_window", cf); qy = ctx["quanyu"]
    cp = ctx["compass_video_rank"]; peer = ctx["peer_benchmark_qianchuan"]
    adjust = build_adjust(ms)
    c1210 = contents.get("7717978270846746634", {})

    L = []; A = L.append
    A("""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Walulu毛绒旗舰店 · 千川投流复盘与制作反推（最近1周·会议版）</title><style>
:root{--bg:#f4f7fb;--card:#fff;--ink:#17233b;--muted:#6b7a90;--line:#e5ebf4;--blue:#3f6fb5;--blue-soft:#eaf1fb;--red:#d94a4a;--amber:#c98a12;--green:#2e8b57}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,"PingFang SC","Microsoft YaHei",Arial,sans-serif;padding:28px 18px}
.wrap{max-width:1180px;margin:0 auto}.hero{background:linear-gradient(135deg,#fff,#eef4fd);border:1px solid var(--line);border-radius:18px;padding:24px 28px}
.eyebrow{font-size:12px;letter-spacing:.12em;color:var(--blue);font-weight:700}h1{margin:8px 0 6px;font-size:25px}
.sub{color:var(--muted);font-size:13px;line-height:1.7}.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.chip{background:#fff;border:1px solid var(--line);border-radius:999px;padding:5px 12px;font-size:12px;color:#40506a}
.lights{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px;margin-top:16px}
.light{display:flex;gap:10px;background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 14px}
.lamp{width:12px;height:12px;border-radius:50%;margin-top:4px;flex:0 0 12px}.light b{display:block;font-size:13px;margin-bottom:2px}.light span{font-size:12px;color:var(--muted);line-height:1.55}
.kpis{display:grid;grid-template-columns:repeat(5,1fr);gap:14px;margin:16px 0}.kpi{background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.kpi .k{font-size:12px;color:var(--muted)}.kpi .v{font-size:23px;font-weight:800;margin:6px 0 2px}.kpi .n{font-size:11px;color:var(--muted)}
section{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:22px 24px;margin-top:16px}
.sec-title{font-size:19px;font-weight:800;display:flex;align-items:center;gap:10px}.num{width:26px;height:26px;border-radius:8px;background:var(--blue-soft);color:var(--blue);display:inline-flex;align-items:center;justify-content:center;font-size:13px;font-weight:800}
.sec-note{font-size:12.5px;color:var(--muted);line-height:1.7;margin-top:6px}
table{width:100%;border-collapse:collapse;margin-top:12px;font-size:12.5px}th,td{padding:7px 8px;text-align:right;border-bottom:1px solid var(--line)}
th{background:#f7fafe;font-size:12px;color:#55657e;font-weight:700}td{color:#33435c}td.l,th.l{text-align:left}
tbody tr:hover{background:#fafcff}.tag{display:inline-block;border-radius:6px;padding:2px 8px;font-size:11px;font-weight:700}
.t-red{background:#fbe9e9;color:var(--red)}.t-amber{background:#fbf2df;color:var(--amber)}.t-green{background:#e8f4ed;color:var(--green)}.t-gray{background:#eef1f6;color:var(--muted)}
a.mat{color:var(--blue);font-weight:700;text-decoration:none;border-bottom:1px dashed var(--blue)}a.mat:hover{background:var(--blue-soft)}
.bigcon{margin-top:10px;background:#fff8e8;border:1px solid #f0dfae;border-left:5px solid var(--amber);border-radius:10px;padding:10px 14px;font-size:15px;font-weight:800;line-height:1.7;color:#5c4a12}
.bigcon.green{background:#eef7f1;border-color:#cfe6d8;border-left-color:var(--green);color:#1d5c38}
.bigcon.red{background:#fbeeec;border-color:#f0d2cd;border-left-color:var(--red);color:#8c2f26}
.bigcon .lab{display:inline-block;border-radius:6px;padding:1px 8px;margin-right:8px;font-size:12px;font-weight:800;background:rgba(255,255,255,.75)}
.ex{margin-top:8px;background:var(--blue-soft);border-radius:10px;padding:8px 12px;font-size:13px;font-weight:600;line-height:1.65;color:#2c4a7c}
.card{background:#fcfdff;border:1px solid var(--line);border-radius:12px;padding:12px 16px;margin-top:12px}
.card .row{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:12.5px;color:#33435c}.card .row b{color:var(--ink)}.card h4{margin:0 0 6px;font-size:14px}
.adj{background:#fcfdff;border:1px solid var(--line);border-left:4px solid var(--green);border-radius:12px;padding:12px 16px;margin-top:12px}
.adj b{font-size:14px}.adj .do{font-size:12.5px;color:#33435c;line-height:1.65;margin-top:6px}
.cmp td.l{font-size:12.5px;line-height:1.6}.cmp .ok{color:var(--green);font-weight:700}.cmp .warn{color:var(--amber);font-weight:700}.cmp .bad{color:var(--red);font-weight:700}
.read{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px;margin-top:12px}
.read .r{background:#fcfdff;border:1px solid var(--line);border-radius:12px;padding:12px 14px}.read .r b{font-size:13.5px;display:block;margin-bottom:4px}.read .r span{font-size:12.5px;color:#33435c;line-height:1.65}
.foot{margin-top:16px;background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 18px;font-size:12px;color:var(--muted);line-height:1.75}
@media(max-width:900px){.kpis{grid-template-columns:1fr 1fr}}
</style></head><body><div class="wrap">""")
    A(f"""<div class="hero"><div class="eyebrow">抖音 · 千川投流 × 素材制作反推 · 最近1周 · 会议版</div>
<h1>Walulu毛绒旗舰店 · 投流素材复盘与制作调整</h1>
<div class="sub">主窗口 <b>{win}</b>（素材级实时抽屉，快照 {snap.get('snapshot_at', now)}）；乘方大盘另列两窗（含今日上午 / 同窗）；罗盘 {cp['window']}。三窗口分开标注不相加。
分级：<b>优质</b>=有净成交且净ROI≥3；<b>劣质</b>=消耗≥¥10零净成交；<b>待优化</b>=退款高/ROI低；<b>观察</b>=未起量。素材名可点击直达千川看视频与数据。</div>
<div class="chips"><span class="chip">账户 aavid 1848390232182019</span><span class="chip">素材 {len(ms)} 条</span><span class="chip">口径 1h净成交/净ROI</span><span class="chip">涨=红 跌=绿</span><span class="chip">生成 {now}</span></div>
<div class="lights">
<div class="light"><span class="lamp" style="background:var(--green)"></span><div><b>本周最强钩子：AI自产对标</b><span>CTR 11.36%（账户均值2.4倍）＋CVR 20%＋净ROI 54.64，实测冲突路线验证成功</span></div></div>
<div class="light"><span class="lamp" style="background:var(--red)"></span><div><b>劣质 {len(burn)} 条：12.10内容带货</b><span>消耗¥{burn_cost:,.2f}零成交，123s科普长剧错配千川冷流量，建议暂停</span></div></div>
<div class="light"><span class="lamp" style="background:var(--amber)"></span><div><b>4.13 头部素材24h退款100%</b><span>1h净¥559→24h净¥0，加预算前先核退款订单</span></div></div>
<div class="light"><span class="lamp" style="background:var(--amber)"></span><div><b>CTR落后同行 {peer['ctr_vs_peers']}</b><span>新建素材数却领先+552%：瓶颈是钩子质量不是产量</span></div></div>
</div></div>""")
    A(f"""<div class="kpis">
<div class="kpi"><div class="k">素材总消耗</div><div class="v">¥{cost:,.2f}</div><div class="n">{win} 商品自选短视频</div></div>
<div class="kpi"><div class="k">1h净成交</div><div class="v" style="color:var(--red)">¥{net:,.2f}</div><div class="n">扣1h退款</div></div>
<div class="kpi"><div class="k">净ROI</div><div class="v" style="color:var(--red)">{roi:.2f}</div><div class="n">净成交÷消耗</div></div>
<div class="kpi"><div class="k">净成交订单</div><div class="v">{orders:.0f}</div><div class="n">集中在 {len(good)} 条优质素材</div></div>
<div class="kpi"><div class="k">优质/劣质/观察</div><div class="v">{len(good)} / {len(burn)} / {len(idle)}</div><div class="n">{len(ms)}条结构</div></div>
</div>""")
    # 01 逐条
    A(f"""<section><div class="sec-title"><span class="num">01</span>投放素材逐条（{len(ms)}条·CTR/CVR已补全）</div>
<div class="sec-note">1h净成交=支付后1小时未退款结算额；净ROI=1h净成交÷消耗；24h单列看退款侵蚀。按消耗降序。素材名点击跳转千川。12-14四条时长实时抽屉不提供＝未取到；信息流60/61/62本窗0单无退款分母。</div>
<table><thead><tr><th class="l">素材（点击跳转）</th><th class="l">时长</th><th>消耗</th><th>1h净成交</th><th>单数</th><th>CTR</th><th>CVR</th><th>1h退款</th><th>24h退款</th><th>净ROI</th><th class="l">分级</th></tr></thead><tbody>""")
    for m in ms:
        g, cls = grade(m)
        dur = f"{m['duration_sec']}s" if m['duration_sec'] is not None else "未取到"
        A(f"""<tr><td class="l">{mname(m)}</td><td class="l">{dur}</td><td>{fmt_money(m['cost'])}</td><td>{fmt_money(m['net_1h'])}</td>
<td>{m['net_orders_1h'] if m['net_orders_1h'] is not None else '—'}</td><td>{fmt_pct(m['ctr'])}</td><td>{fmt_pct(m['cvr'])}</td>
<td>{fmt_pct(m['refund_rate_1h'])}</td><td>{fmt_pct(m['refund_rate_24h'])}</td><td>{fmt_roi(m['roi_1h'])}</td>
<td class="l"><span class="tag {cls}">{g}</span></td></tr>""")
    A("</tbody></table></section>")
    # 02 转化效率排行
    A("""<section><div class="sec-title"><span class="num">02</span>转化效率排行（替代消耗排行）</div>
<div class="sec-note"><b>为什么改看这个：</b>消耗排行只说明钱花在哪，不代表效果好。也不是"消耗越少转化越多"——而是看<b>每块钱换回多少净成交（净ROI）</b>。4.13消耗最多(¥140)但24h退款100%实际白烧；AI自产对标消耗仅¥10.23却净ROI 54.64。下表按净ROI排（有成交优先），消耗作对照。</div>
<table><thead><tr><th class="l">素材</th><th>净ROI</th><th>1h净成交</th><th>单数</th><th>单成本</th><th>消耗(对照)</th><th>CTR</th><th>CVR</th><th class="l">分级</th></tr></thead><tbody>""")
    eff = sorted(ms, key=lambda m: (-(m["roi_1h"] or 0), -(m["net_1h"] or 0)))
    eff = [m for m in eff if (m["net_1h"] or 0) > 0] + [m for m in eff if (m["net_1h"] or 0) == 0]
    for m in eff:
        g, cls = grade(m)
        od = m["net_orders_1h"] or 0
        cpo = f"¥{m['cost'] / od:,.2f}" if od and m["cost"] else ("—" if not od else "未取到")
        A(f"""<tr><td class="l">{mname(m)}</td><td><b>{fmt_roi(m['roi_1h'])}</b></td><td>{fmt_money(m['net_1h'])}</td>
<td>{od:.0f}</td><td>{cpo}</td><td>{fmt_money(m['cost'])}</td><td>{fmt_pct(m['ctr'])}</td><td>{fmt_pct(m['cvr'])}</td>
<td class="l"><span class="tag {cls}">{g}</span></td></tr>""")
    A("""</tbody></table>
<div class="bigcon green"><span class="lab">结论</span>钱要跟着净ROI走：AI自产对标(54.64)、01e9(46.54)小幅加预算；4.13先核24h退款；12.10消耗¥103零成交＝劣质暂停；其余未起量保持观察。</div></section>""")
    # 03 乘方/全域 白话怎么读
    A(f"""<section><div class="sec-title"><span class="num">03</span>千川乘方 / 全域 · 白话怎么读</div>
<div class="read">
<div class="r"><b>乘方 / 全域是什么</b><span>乘方=千川一种投放产品（含商品自选＋全店托管＋直播）；全域=另一种。本账户消耗全在乘方，全域<b>{qy['status']}</b>（如实记录）。大盘≠01素材级短视频子集，禁止相加。</span></div>
<div class="r"><b>1h净成交有意义吗</b><span>有。=用户支付后<b>1小时内没退款</b>的真实成交额，剔除了冲动秒退，比"支付金额"更真。净ROI=1h净成交÷消耗，计划目标<b>4.35</b>，达到才赚钱。</span></div>
<div class="r"><b>后面红字是什么</b><span>=<b>环比</b>（和上一周期比）的涨跌。<b style="color:var(--red)">红=涨</b>、<b style="color:var(--green)">绿=跌</b>。如净成交7776 <b style="color:var(--red)">+16.09%</b>=比上期涨；ROI 5.34 <b style="color:var(--green)">-4.64%</b>=略降但仍高于目标4.35。</span></div>
<div class="r"><b>主要看什么</b><span>① 净ROI是否≥目标4.35；② 24h退款率（防1h好看、24h退光）；③ 净成交/订单趋势。别只看消耗或支付金额。</span></div>
</div>
<table><thead><tr><th class="l">窗口</th><th>1h净ROI</th><th>1h净成交</th><th>1h订单</th><th>用户实付</th><th>1h退款率</th><th>24h净ROI</th></tr></thead><tbody>
<tr><td class="l">同窗 {cfs['window']}<br><span style="color:var(--muted);font-size:11px">快照{cfs['snapshot_at']}·与01同窗</span></td>
<td>{cfs['roi_1h']} {dod_span(cfs['roi_1h_dod'])}</td><td>¥{cfs['net_1h']:,.0f} {dod_span(cfs['net_1h_dod'])}</td>
<td>{cfs['orders_1h']} {dod_span(cfs['orders_dod'])}</td><td>¥{cfs['actual_pay_1h']:,.0f} {dod_span(cfs['actual_pay_dod'])}</td>
<td>{cfs['refund_rate_1h'] * 100:.2f}% {dod_span(cfs['refund_dod'])}</td><td>{cfs['roi_24h']} {dod_span(cfs['roi_24h_dod'])}</td></tr>
<tr><td class="l">含今日 {cf['window']}<br><span style="color:var(--muted);font-size:11px">快照{cf.get('snapshot_at', '')}·截止10点口径</span></td>
<td>{cf['roi_1h']} {dod_span(cf['roi_1h_dod'])}</td><td>¥{cf['net_1h']:,.0f} {dod_span(cf['net_1h_dod'])}</td>
<td>{cf['orders_1h']} {dod_span(cf['orders_dod'])}</td><td>—</td><td>—</td><td>{cf['roi_24h']} {dod_span(cf['roi_24h_dod'])}</td></tr>
</tbody></table>
<div class="bigcon"><span class="lab">结论</span>同窗净ROI 5.34≥目标4.35＝达标，净成交/订单环比双涨；但24h净ROI 4.95环比-11.61%＋4.13退款100%提示退款侵蚀，加预算前先过24h退款复核。</div></section>""")
    # 04 罗盘榜 + 实际视频举例
    A(f"""<section><div class="sec-title"><span class="num">04</span>罗盘短视频带货榜（{cp['window']}）＋一个实际视频举例</div>
<div class="sec-note">{cp['scope']}；支付为区间串不取点值。GPM=千次观看成交。</div>
<table><thead><tr><th class="l">榜</th><th class="l">视频/账号</th><th>观看</th><th>支付</th><th>赞</th><th>转发</th><th class="l">类型</th></tr></thead><tbody>""")
    for r in cp["rows"]:
        kind = "转化力验证·零分发" if r["rank"] == "我的视频" else ("社交货币" if r["rank"] == 1 else ("直效实测" if r["rank"] == 5 else ("季节场景" if r["rank"] in (2, 3) else "流量型")))
        A(f"""<tr><td class="l">{r['rank']}</td><td class="l">{E(r['title'])}<br><span style="color:var(--muted);font-size:11px">{E(r['account'])}</span></td>
<td>{r['plays']}</td><td>{r['pay']}</td><td>{r['likes']:,}</td><td>{r['shares']:,}</td><td class="l">{kind}</td></tr>""")
    A("""</tbody></table>
<div class="card"><h4>实际视频举例 · 罗盘TOP1 瑾伊礼物铺「没关系我的好朋友刷到也会给我安排的」</h4>
<div class="row"><span>观看 <b>500万-750万</b></span><span>支付 <b>¥10万-25万</b></span><span>赞 <b>8.47万</b></span><span>转发 <b>11.13万</b></span></div>
<div class="sec-note" style="margin-top:8px"><b>镜头/钩子拆解：</b>转发(11.13万)>赞(8.47万)＝典型社交货币。钩子句「没关系我的好朋友刷到也会给我安排的」把礼物写成"替我安排"——用户不是在看产品，是在转给朋友暗示"给我买"。礼物只是载体，转发关系才是转化引擎。</div>
<div class="bigcon"><span class="lab">对照我们＋优化</span>我们送礼A/B同样打礼物，但缺"替我安排"转发句＋收礼人惊喜反应同镜，CTR仅2.5-3.33%（低于账户均值4.69%）、CVR 0%。优化：送礼片加闺蜜安排句「刷到也会给我安排的」＋开箱惊喜表情同镜，做A/B。</div></div>
<div class="card"><h4>实际视频举例 · 罗盘TOP5「爆火的AI表白机器人，实测来了！」</h4>
<div class="row"><span>观看 <b>250万-500万</b></span><span>支付 <b>¥10万-25万</b></span><span>赞 <b>73</b></span><span>转发 <b>10</b></span></div>
<div class="sec-note" style="margin-top:8px"><b>镜头/钩子拆解：</b>赞73/转发10极低但支付10-25万＝直效型。"实测来了"认知冲突钩子不靠互动靠成交：前3秒抛冲突→当场实测给结果→直接带下单。</div>
<div class="bigcon green"><span class="lab">对照我们＋优化</span>我们12-14 AI自产对标正是实测路线，本周CTR 11.36%＋CVR 20%＋净ROI 54.64＝验证成功。优化：冲突问句＋产品原声答继续前置3秒，时长压20-35s投千川，裂变≤3版。</div></div>
<div class="card"><h4>我们 organic「Walulu智能ai仿真宠物猫咪」</h4>
<div class="row"><span>观看 <b>83</b></span><span>支付 <b>¥509</b></span><span>GPM方向 <b>极高(小样本)</b></span></div>
<div class="bigcon green"><span class="lab">结论＋优化</span>83播放¥509＝转化力已验证但零分发，问题在分发不在内容。裁20-35s＋前置原声钩子→千川¥50/天×3天小预算测试，ROI≥3再放量。</div></div>
</section>""")
    # 05 脚本对照（重点素材 12-11后）
    A("""<section><div class="sec-title"><span class="num">05</span>脚本对照拆解 · 重点素材（12-11后5条）vs 对标视频脚本</div>
<div class="sec-note">对标=我做这条视频时参照的原片（项目内本地原片＋ffmpeg切镜＋ASR实测，证据等级强）。我们脚本=平台ASR逐字。先拆最完整的 12.10-内容带货（对标 usmile-B），再拆 12-14 四条钩子级。</div>""")
    A(f"""<div class="card"><h4>① 2026.12.10-内容带货（123s）vs 对标 usmile-B 焕白牙膏（161.2s）</h4>
<div class="row"><span>我们 <b>消耗¥103.01／CTR 4.60%／CVR 0%／净ROI 0</b></span><span>对标 <b>{USMILE_B['cuts']}</b></span></div>
<div class="sec-note" style="margin-top:6px">对标前3秒原文：「{USMILE_B['hook']}{USMILE_B['pain']}{USMILE_B['attr']}」；{USMILE_B['boundary']}；CTA {USMILE_B['cta']}。</div>
<table class="cmp"><thead><tr><th class="l">节拍</th><th class="l">对标 usmile-B（原片实测）</th><th class="l">我们 12.10（平台ASR）</th><th class="l">判定</th></tr></thead><tbody>""")
    for beat, bench, ours, flag, judge in COMPARE_1210:
        A(f"""<tr><td class="l"><b>{beat}</b></td><td class="l">{E(bench)}</td><td class="l">{E(ours)}</td><td class="l {flag}">{E(judge)}</td></tr>""")
    A("""</tbody></table>
<div class="bigcon red"><span class="lab">结论＋优化</span>我们照搬了 usmile 的冲突开场/归因反问/分类对照（钩子对，CTR 4.6%），却把"可观察实证＋主动边界＋65~75%反转介入"换成了功能词科普，还把161s自然流长剧压成123s硬投千川冷流量＝CVR 0%。优化：千川位裁20-35s，保留冲突问句＋产品原声实证，删功能词，补一句边界再CTA；长剧转自然流。</div></div>""")
    A("""<div class="card"><h4>② 12-14 四条重点素材 · 钩子级对照（逐字脚本未取到：本机无原片、内容分析T+1未出数）</h4>
<table class="cmp"><thead><tr><th class="l">素材</th><th class="l">钩子路线</th><th class="l">对标视频（项目内）</th><th class="l">实测数据</th><th class="l">判定</th></tr></thead><tbody>""")
    for name, route, bench, data, flag, judge in HOOK_1214:
        m = find(ms, name.replace("2026.12.14-", ""))
        nm = mname(m) if m else E(name)
        A(f"""<tr><td class="l">{nm}</td><td class="l">{E(route)}</td><td class="l">{E(bench)}</td><td class="l">{E(data)}</td><td class="l {flag}">{E(judge)}</td></tr>""")
    A("""</tbody></table>
<div class="bigcon green"><span class="lab">结论＋优化</span>AI自产对标（实测冲突）CTR 11.36%＋CVR 20%＝钩子与闭环都对，裂变放大；送礼A/B（礼物）CTR低于均值＋CVR 0%＝缺社交转发句与惊喜镜，按罗盘TOP1改；GPT6.3Astra未分发先观察。12-14四条逐字脚本待内容分析出数后补全对照。</div></div>
</section>""")
    # 06 同类/非同类
    A("""<section><div class="sec-title"><span class="num">06</span>同类 / 非同类对标 → 我们重点素材映射</div>
<div class="sec-note">七套口径不混算：蝉妈妈播放/赞/转真值、即创ctr/cvr真百分比、罗盘支付区间。每条对标落到我们一条重点素材。</div>""")
    for kind, title, data, lesson, ours in BENCH_MAP:
        A(f"""<div class="card"><h4>{E(kind)} · {E(title)}</h4>
<div class="row"><span>数据 <b>{E(data)}</b></span></div>
<div class="sec-note">可迁移：{E(lesson)}</div>
<div class="bigcon"><span class="lab">落到我们</span>{E(ours)}</div></div>""")
    A("</section>")
    # 07 译法表
    A("""<section><div class="sec-title"><span class="num">07</span>卖点场景化译法表 v1（硬门槛）</div>
<div class="sec-note">禁功能名词硬套（❌"会聊天的小猫"）；每条卖点=具体使用场景＋可观察行为＋用户语言钩子（✅"陪聊又陪学 开口说英语"/"这只猫竟然会说话？喵~我在呢"）。脚本评审一票否决。</div>
<table><thead><tr><th class="l">功能词（内部）</th><th class="l">用户场景句（对外）</th><th class="l">可观察实证镜</th><th class="l">红线</th></tr></thead><tbody>""")
    for t in TRANS:
        A(f"<tr><td class='l'>{E(t[0])}</td><td class='l'>{E(t[1])}</td><td class='l'>{E(t[2])}</td><td class='l'>{E(t[3])}</td></tr>")
    A("</tbody></table></section>")
    # 08 制作反推
    A("""<section><div class="sec-title"><span class="num">08</span>制作反推：思路 → 做法（精简版）</div>
<div class="sec-note">从真实投放结果反推素材制作调整。每条=一句结论＋一句做法＋一个自家vs对标实例。</div>""")
    for i, (t, concl, do, ex) in enumerate(adjust, 1):
        A(f"""<div class="adj"><b>{i}. {E(t)}</b>
<div class="bigcon green" style="margin-top:8px"><span class="lab">结论</span>{E(concl)}</div>
<div class="do">{E(do)}</div><div class="ex">{E(ex)}</div></div>""")
    A("</section>")
    # 09 执行清单
    A("""<section><div class="sec-title"><span class="num">09</span>执行落地清单（处理建议=直接结论）</div>
<div class="sec-note">花钱参数只给方案不代改；暂停/加预算先确认、先小范围。执行结果回填列由火娃执行后维护。</div>
<table><thead><tr><th class="l">素材/事项</th><th class="l">分级</th><th class="l">动作</th><th class="l">优先级</th><th>消耗</th><th>净ROI</th><th class="l">处理建议</th></tr></thead><tbody>""")
    for m in ms:
        g, _ = grade(m); r, rcls = rec(m)
        if m["verdict"] == "未起量":
            act, pri = "保持观察，不急着判断", "观察"
        elif m["verdict"] == "烧钱零成交":
            act, pri = "暂停该素材，先小范围验证", "紧急"
        elif m["verdict"].startswith("优质"):
            if (m.get("refund_rate_24h") or 0) >= 0.30:
                act, pri = "先核24h退款订单，再小幅加预算观察3天", "重要"
            else:
                act, pri = "小幅加预算，观察3天是否稳住（小样本）", "重要"
        else:
            act, pri = m["action"], m["priority"]
        A(f"""<tr><td class="l">{mname(m)}</td><td class="l"><span class="tag {grade(m)[1]}">{g}</span></td><td class="l">{act}</td>
<td class="l">{pri}</td><td>{fmt_money(m['cost'])}</td><td>{fmt_roi(m['roi_1h'])}</td><td class="l"><span class="tag {rcls}">{r}</span></td></tr>""")
    prod = [
        ("新片钩子改写", "前3秒冲突/实测＋原声实证；钩子A/B各1版", "重要", "建议本周执行"),
        ("场景化译法闸上线", "译法表v1进脚本评审一票否决", "重要", "建议本周执行"),
        ("时长分流量语境", "千川位只排20-35s；长剧转自然流", "重要", "建议本周执行"),
        ("AI自产对标裂变", "实测冲突路线CTR11.36%验证成功，裂变≤3版", "重要", "建议小幅加预算"),
        ("送礼A/B改社交货币", "加『替我安排』转发句＋收礼人惊喜镜", "重要", "建议改写后重投"),
        ("organic高GPM接千川", "裁20-35s+前置钩子→¥50/天×3天测试", "观察", "建议小预算测试"),
    ]
    for name, act, pri, r in prod:
        A(f"""<tr><td class="l">{E(name)}</td><td class="l">—</td><td class="l">{E(act)}</td><td class="l">{pri}</td>
<td>—</td><td>—</td><td class="l"><span class="tag t-green">{r}</span></td></tr>""")
    A("</tbody></table></section>")
    A(f"""<div class="foot">口径与缺口：①1h净成交随退款滚动更新，跨期对比须同批采集标注时点；②乘方≠全域不相加，全域本期暂无数据；③素材级窗{win}(实时抽屉)与乘方大盘两窗与罗盘{cp['window']}分开；④未取到=不补零；⑤罗盘支付为区间串；⑥12-14四条时长/逐字脚本未取到（实时抽屉不提供时长、内容分析T+1未出数、本机无原片），按钩子级对照；⑦信息流60/61/62本窗0单无退款分母；⑧花钱参数不代定、暂停先确认。<br>
脚本套件：qc_review/{{qc_parse.py, qc_report.py}}＋采集runbook；数据正本 .data_qc/。对标拆解证据：_交付报告/对标拆解结论.md（本地原片实测）。生成 {now}。</div>""")
    A("</div></body></html>")
    out.write_text("\n".join(L), encoding="utf-8")
    print("report written:", out, out.stat().st_size, "bytes")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".data_qc")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    snap, contents, ctx = load(Path(a.dir))
    build(snap, contents, ctx, Path(a.out))


if __name__ == "__main__":
    main()