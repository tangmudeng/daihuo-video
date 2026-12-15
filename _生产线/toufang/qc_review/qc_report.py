# -*- coding: utf-8 -*-
"""qc_report.py — 本项目专用千川投流复盘报告渲染（浅色自包含HTML）v2。
v2 按火娃 12-15 六条意见改版：
  ① 窗口收窄最近1周（截止采集时点）；② 赢家/输家→优质/劣质等直白分级；
  ③ 素材名带千川深链（点击直达可看视频与数据的页面）；
  ④ 04/05/06 每条结尾加醒目大字号「结论＋优化」（对比自家素材）；
  ⑤ 08 每条加结论＋自家素材实例；⑥ 09 状态列直接给处理建议（不再"待确认"）。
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
    return "未取到" if v is None else f"{v:.2f}"


def grade(m):
    """直白分级：优质/劣质/待优化/观察（替代赢家输家）。"""
    v = m["verdict"]
    if v.startswith("优质"):
        return "优质", "t-green"
    if v in ("烧钱零成交", "亏损"):
        return "劣质", "t-red"
    if v in ("退款偏高", "低效"):
        return "待优化", "t-amber"
    return "观察", "t-gray"


def rec(m):
    """09 处理建议列：直接给结论。"""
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
    if v == "未起量":
        return "建议保持观察", "t-gray"
    return "建议维持观察", "t-gray"


def load(dirp: Path):
    mats = sorted(dirp.glob("materials_*.json"))
    snap = json.loads(mats[-1].read_text(encoding="utf-8"))
    contents = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(dirp.glob("content_*.json"))]
    ctx = json.loads((dirp / "context_cf_compass.json").read_text(encoding="utf-8"))
    return snap, contents, ctx


def find(ms, frag):
    return next((m for m in ms if frag in m["name"]), None)


def mlink(m):
    return m.get("link") or QC_LIST_URL


def mname(m):
    return f'<a class="mat" href="{E(mlink(m))}" target="_blank" rel="noopener" title="点击跳转千川查看该素材视频与数据">{E(m["name"])}</a>'


BENCH = [
    {"id": "dy7706368654794837929", "kind": "同类·AI玩具", "title": "瞒着老公给女儿买了一个AI口语陪练机…真的是太省妈了！…不用连手机…还能打电话开视频看定位…1~9年级同步",
     "dur": "88.5s", "play": "860万", "like": "20,255", "share": "11,950", "src": "蝉妈妈·冻结库12-08快照",
     "lesson": "长不是原罪：真人妈妈独白+省妈可观察结果+先说边界再CTA",
     "concl": "结论：88.5s自然流照样860万播放——时长不是死因，结构与流量语境才是。对照我们123s情景剧千川CVR=0（15天出数窗）：差在它是妈妈独白叙事＋可观察省妈结果，我们是多人问答科普。优化：长剧只投自然流养GPM；千川位裁20-35s并把'省妈结果镜'前置。"},
    {"id": "dy7714198661614633146", "kind": "同类·AI玩具", "title": "终于找到不用插卡不用联网还不用连手机的AI口语陪练机了，走到哪里用到哪里",
     "dur": "64.8s", "play": "250万", "like": "6,503", "share": "3,095", "src": "蝉妈妈·冻结库12-08快照",
     "lesson": "边界句即场景句：'走到哪里用到哪里'把'离线'翻译成使用场景",
     "concl": "结论：'不用插卡不用联网'是边界，'走到哪里用到哪里'才是用户听得懂的收益。对照我们脚本常把参数当卖点堆（'云端大模型'反例）。优化：每句边界后必须跟一句场景收益（如'出门坐车也能玩'），译法表v1已列闸。"},
    {"id": "dy7709113633661767131", "kind": "非同类·磁力积木", "title": "在家多亏了这套磁力积木，孩子一玩一个不吱声，电视不要，妈也不喊了",
     "dur": "27.1s", "play": "470万", "like": "5,290", "share": "1,276", "src": "蝉妈妈·冻结库12-08快照",
     "lesson": "省妈可观察范式：'电视不要妈也不喊'＝妈妈能亲眼验证的行为结果",
     "concl": "结论：跨品类验证'省妈=可观察行为结果'而非功能词。对照我们信息流33'不用喂粮不用铲屎'同范式且CVR3.85%（15天出数窗）＝已踩对。优化：每条千川片固定一栏'省妈镜'（孩子自主玩+妈妈同框做自己的事），验收必勾。"},
    {"id": "JC-V2-01", "kind": "同类·AI玩具", "title": "飞飞兔终于出升级款了，AI飞飞兔可以练口语",
     "dur": "36s", "play": "未取到", "like": "128", "share": "未取到", "src": "即创·冻结库12-08快照 ctr4.41%/cvr2.31%",
     "lesson": "即创真百分比口径：ctr4.41/cvr2.31 为同类投放基准线",
     "concl": "结论：同类投放基准 ctr4.41%/cvr2.31%。对照我们账户CTR落后同行-9.73%、优质片CVR2.92-5.26%（15天出数窗）＝转化不输、钩子输。优化：预算优先给钩子A/B实验而不是新建数量。"},
    {"id": "compass-top1", "kind": "同类·玩具榜TOP1", "title": "没关系我的好朋友刷到也会给我安排的#玩偶 #礼物",
     "dur": "未取到", "play": "500万-750万", "like": "8.47万", "share": "11.13万", "src": "罗盘视频榜·12-14采",
     "lesson": "礼物=社交货币：转发11.13万远超点赞，钩子是'替我安排'",
     "concl": "结论：转发>点赞＝社交货币型钩子，用户转给朋友'替我安排'。对照我们4.13礼物钩子只有单向CTA'快给你家宝贝安排'，缺社交转发句。优化：4.13裂变版加'刷到也会给我安排的'式闺蜜句＋收礼人惊喜反应同镜。"},
    {"id": "compass-top5", "kind": "同类·AI机器人", "title": "爆火的AI表白机器人，实测来了！全网很火的多关节",
     "dur": "未取到", "play": "250万-500万", "like": "73", "share": "10", "src": "罗盘视频榜·12-14采",
     "lesson": "直效型：赞73/转发10但支付¥10万-25万＝认知冲突钩子直接带成交",
     "concl": "结论：'实测来了'认知冲突钩子不靠互动靠成交（赞73但支付10-25万）。对照我们12-14 AI自产对标片正是实测路线且本周已出净成交559/ROI54.64＝方向对。优化：前3秒冲突问句＋产品原声当场答，别把实测放中段。"},
]

COMPASS_CONCL = {
    "我的视频": "结论：83播放¥509＝转化力已验证但零分发，问题在分发不在内容。对照我们千川片'有流量没转化'、这条'有转化没流量'，正好互补。优化：裁20-35s＋前置原声钩子→千川¥50/天×3天小预算测试，ROI≥3再放量。",
    1: "结论：礼物=社交货币（转发11.13万>赞8.47万）。对照我们4.13同用礼物钩子但缺'替我安排'转发句。优化：加闺蜜安排句＋开箱惊喜反应镜，做4.13裂变版A/B。",
    2: "结论：季节场景+'神器'口吻拿大盘播放（非AI品类）。对照我们礼物场景可挂年货/开学季时令。优化：借'季节场景入口'不借品类话术；12月片头挂'新年礼物'时令词。",
    3: "结论：户外玩雪+'轻松发射'演示＝3秒看见结果。对照我们触摸舵机镜常先讲原理后给反馈。优化：实证镜反馈前置——摸头瞬间抬头摆尾同镜，原理一个字不说。",
    4: "结论：萌系IP内容高赞低支付（GPM 2-10）＝流量型非转化型。对照我们千川考核净ROI，不能对标这类。优化：只作自然流涨赞参照，不进千川对标池。",
    5: "结论：'实测来了'直效钩子赞73但支付10-25万。对照我们12-14 AI自产对标片同路线本周已出成交＝验证中。优化：冲突问句+原声答前置3秒；时长压20-35s投千川。",
}

TRANS = [
    ("语音对话/会聊天", "「这只猫竟然会说话？」＋原声「喵~我在呢」；或「孩子问'影子为什么跟着我'，它真能接住下一句」", "实机问答同镜：孩子提问→产品原声答句（影子问答前置作钩子，不放中段）", "禁写'会聊天的小猫'功能直述；答句须真实发声镜(R3)"),
    ("英语陪学/早教", "「陪聊又陪学，开口说英语」；「睡前讲一段英语故事，孩子跟着念 shadow my shadow」", "实机英语原声＋孩子跟读同镜", "禁'支持英语启蒙'厂商词；年级同步等断言须产品依据"),
    ("长记忆", "「上周她说怕黑，今晚它自己提起」", "跨天记忆召回实机镜（补拍A缺口，未验证前标演绎或删）", "R4未验证断言红线：样机未召回前不得当实证"),
    ("触摸+金属舵机", "「摸头就抬头摆尾，逆着摸它扭头看你」", "触摸+舵机反馈同镜（实拍库动作组/顺逆摸条）", "禁'金属舵机/14自由度'参数词；手推触发即舵机反馈(v4裁定)"),
    ("情绪感知", "「孩子被说哭了，它凑过来蹭手撒娇哄」", "实机情绪反馈镜；无实证则标演绎", "禁剪辑前后对比暗示治愈(R5)"),
    ("智能降噪", "「家里开着电视，它也听得见孩子悄悄话」", "噪声环境实机拾音镜", "禁'智能降噪芯片'词"),
    ("不掉毛/安全", "「塞被窝抱着睡，也不担心鼻子进毛」＋3C证书插页", "抱睡镜＋证书插页(--cert)", "证书号CCC 2025152202058294；禁医疗/绝对安全断言"),
    ("省妈(不用喂粮铲屎)", "「不用喂粮不用铲屎，孩子一玩一个不吱声，电视不要妈也不喊」", "孩子自主玩长镜＋妈妈同框做自己的事", "跨品类已验证范式(磁力积木470万播放)；写妈妈可观察行为结果"),
    ("亲密度/云养宠", "「爸爸出差也能喂它，猫旅行还会带回明信片」", "明信片实物镜＋旁白；禁APP录屏入实拍混剪(R1)", "屏幕/APP画面硬否决；口播提及可"),
    ("礼物场景", "「没关系我的好朋友刷到也会给我安排的」；「谁家姑娘收到这样的礼物不得高兴坏了」", "开箱惊喜反应镜（收礼人表情同镜）", "罗盘TOP1转发11.13万验证；礼物=社交货币"),
]


def build_adjust(ms):
    """08 制作反推：每条带证据＋结论优化＋自家素材实例（数值实时取自本窗口）。"""
    m413 = find(ms, "4.13")
    m33 = find(ms, "信息流33") or find(ms, "33")
    m1210 = find(ms, "2026.12.10")
    mnew = find(ms, "AI自产对标")
    def mdesc(m):
        if not m:
            return "（本窗口无此素材，见上一版15天报告）"
        return f"{m['name']}：消耗{fmt_money(m['cost'])}、1h净ROI {fmt_roi(m['roi_1h'])}、{m['net_orders_1h'] or 0:.0f}单"
    n_pay = sum(1 for m in ms if (m["net_1h"] or 0) > 0)
    waste = sum(m["cost"] or 0 for m in ms if (m["net_1h"] or 0) == 0)
    return [
        ("思路1·钩子前置认知冲突+原声实证", "前3秒=冲突问句/礼物场景/跟风开箱＋产品原声当场答；禁科普设问与功能名词开场",
         "4.13点击峰值第4秒(内容分析12-14采)；罗盘TOP5'实测来了'赞73但支付10-25万；账户基线2秒跳出50.08%；平台CTR落后同行-9.73%",
         "做法：开局模板库A礼物/B跟风开箱/C宝妈痛点/D惊喜问句；每条新片前3秒必须含产品原声或可观察动作；钩子A/B各1版同投",
         "结论：钩子决定点击、实证决定转化，两者都要在前3秒兑现。优化：新片立项先写'前3秒画面+声音'两栏，写不出就不立项。",
         f"自家实例：{mdesc(m413)}——点击峰值第4秒＝礼物钩子生效；对照{mdesc(m1210)}＝科普开场零成交。把12.10的开场换成4.13式礼物/冲突句就是最小改法。"),
        ("思路2·卖点场景化译法闸(火娃12-14硬门槛)", "功能词→用户场景句→可观察实证镜 三段译法；脚本评审一票否决功能直述",
         "劣质脚本='第三代智能ai玩偶/智能ai芯片/云端ai大模型'厂商词堆砌CVR=0；优质='不用喂粮不用铲屎'场景句CVR3.85%（CVR均为15天出数窗口径）；火娃示例'陪聊又陪学开口说英语'",
         "做法：译法表v1进_产品知识/；walulu-script-review增加场景化闸；每句卖点标注[场景]+[可观察行为]",
         "结论：用户为'看得懂的场景收益'买单，不为参数买单。优化：评审表加一票否决项，功能直述句当场改写再投。",
         f"自家实例：{mdesc(m1210)}脚本原句'第三代智能ai玩偶瓦噜噜/云端ai大模型'＝典型功能堆砌；对照信息流33'不用喂粮不用铲屎'＝场景句（15天窗CVR 0 vs 3.85%）。同一产品两种译法，转化天差地别。"),
        ("思路3·时长分流量语境而非一刀切", "千川冷流量主投20-35s实拍真人有语音；问答乒乓长剧转自然流/种草线",
         "123s/72s/61s情景剧CVR全0但CTR4.95-7.14%(好奇点击)；24-27s实拍CVR2.92-5.26%（15天出数窗）；反证:省妈88.5s自然流860万播放→长≠坏",
         "做法：排期表加'流量语境'列(千川冷/自然流)；千川位只排20-35s场景钩子片；长剧留自然流养GPM",
         "结论：时长本身无罪，错配流量语境才有罪。优化：排期表语境列必填，千川位>35s一律打回。",
         f"自家实例：{mdesc(m1210)}＝123s千川冷流量零成交；{mdesc(m413)}＝24s同账户有净成交。反证省妈88.5s自然流860万：长片去自然流，别在千川硬投。"),
        ("思路4·省妈可观察结果+先边界再CTA", "每条必含1个妈妈可亲眼验证的行为结果；CTA前先说边界(联网/离线/记忆前提)",
         "信息流33'不用喂粮不用铲屎'(15天窗)；磁力积木'电视不要妈也不喊'470万播放；跨样本硬结论③先边界再CTA",
         "做法：分镜表固定'省妈镜'与'边界句'两栏；验收checklist加对应勾选",
         "结论：省妈是结果不是形容词；边界先说=预期管理=降退款。优化：两栏进分镜模板与验收单。",
         f"自家实例：信息流33'不用喂粮不用铲屎'＋孩子自主玩镜＝可观察省妈；4.13本周24h退款100%提示礼物预期管理更要靠边界句前置。"),
        ("思路5·退款侵蚀入决策", "1h净ROI判好坏但加24h退款复核列；退款集中先核订单再砍",
         "4.13本周1h退款0%但24h退款100%(1h净559→24h净0,ROI3.99→0)；1单全退×559",
         "做法：核退款订单是否同批/同承诺(礼物预期管理)；详情页开箱承诺与实物对齐；加预算前先过退款复核",
         "结论：1h好看≠真赚钱，24h退款才是利润表。优化：加预算审批加'24h退款复核'前置条件。",
         f"自家实例：{mdesc(m413)}但24h退款100%→ROI掉到0。先核这1单退款是否同批/同承诺，再决定加不加预算。"),
        ("思路6·产能从数量转钩子质量", "停止扩新建素材数(已领先同行+552%)，转钩子A/B与场景化改写的少而精",
         "平台诊断:新建素材数+552.17%领先但CTR-9.73%落后；罗盘rank1教训50-75条¥50-75万>100-250条¥25-50万",
         "做法：周产能上限改'钩子实验数'；每条优质结构裂变≤3版；淘汰连续7天零成交且消耗≥10的素材",
         "结论：产量已过剩、钩子质量欠账。优化：周会改报'钩子实验数/胜出率'，不报新建条数。",
         f"自家实例：本窗口{len(ms)}条素材中仅{n_pay}条有净成交；其余消耗合计{fmt_money(waste)}＝无效产能。把这部分制作工时转给优质片裂变。"),
        ("思路7·实拍供给优先于AI情景剧", "优质片全为实拍真人有语音；补拍A(触摸舵机/原声/记忆召回)优先级提到P0",
         "4.13/信息流33均实拍；AI情景剧123s零成交；实拍库A/B级发声实证仅6条",
         "做法：补拍A清单升P0；AI产能转自然流线；千川混剪以实拍beat+原声实证为骨架",
         "结论：千川冷流量信'真人真机真声'，不信AI演绎。优化：补拍A排期提到本周，AI线只供自然流。",
         f"自家实例：{mdesc(m413)}与信息流33均实拍真人有语音；{mdesc(m1210)}AI情景剧零成交。但本周{mdesc(mnew)}＝AI自产实测路线也出成交＝AI并非全否，否的是'科普长剧'不是'AI实测短钩子'。补拍A补实证弹药。"),
        ("思路8·自然流高GPM内容接千川测试", "自然流已验证转化力的内容改钩子后接千川冷流量小预算测试",
         "自营organic 'Walulu智能ai仿真宠物猫咪'83播放¥509(GPM方向极高,小样本)但无分发；千川有流量但长剧不闭环",
         "做法：该organic片裁20-35s+前置原声钩子→千川¥50/天小预算3天测试；过ROI≥3再放量",
         "结论：两条线各缺一半（organic缺流量、千川缺转化），拼接即闭环。优化：本周内上¥50/天测试计划。",
         "自家实例：organic片83播放¥509（罗盘'我的视频'行）＝GPM方向极高但无分发；对照千川123s片有曝光无成交。裁短+换钩子后小预算对接，是唯一同时补两块短板的做法。"),
    ]


def build(snap, contents, ctx, out: Path):
    ms = snap["materials"]
    per = snap["period"]
    win = f"{per['begin']} ~ {per['end']}"
    cost = sum(m["cost"] or 0 for m in ms)
    net = sum(m["net_1h"] or 0 for m in ms)
    orders = sum(m["net_orders_1h"] or 0 for m in ms)
    roi = net / cost if cost else 0
    burn = [m for m in ms if m["verdict"] == "烧钱零成交"]
    good = [m for m in ms if m["verdict"].startswith("优质")]
    idle = [m for m in ms if m["verdict"] == "未起量"]
    burn_cost = sum(m["cost"] or 0 for m in burn)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cf = ctx["chengfang"]; qy = ctx["quanyu"]; cp = ctx["compass_video_rank"]; peer = ctx["peer_benchmark_qianchuan"]
    supp = ctx.get("realtime_supplement") or []
    adjust = build_adjust(ms)

    L = []
    A = L.append
    A("""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Walulu毛绒旗舰店 · 千川投流与素材制作反推复盘（最近1周）</title><style>
:root{--bg:#f4f7fb;--card:#fff;--ink:#17233b;--muted:#6b7a90;--line:#e5ebf4;--blue:#3f6fb5;--blue-soft:#eaf1fb;--red:#d94a4a;--amber:#c98a12;--green:#2e8b57}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,"PingFang SC","Microsoft YaHei",Arial,sans-serif;padding:32px 20px}
.wrap{max-width:1180px;margin:0 auto}.hero{background:linear-gradient(135deg,#fff,#eef4fd);border:1px solid var(--line);border-radius:18px;padding:28px 30px}
.eyebrow{font-size:12px;letter-spacing:.12em;color:var(--blue);font-weight:700}h1{margin:8px 0 6px;font-size:26px}
.sub{color:var(--muted);font-size:13px;line-height:1.75}.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}
.chip{background:#fff;border:1px solid var(--line);border-radius:999px;padding:6px 12px;font-size:12px;color:#40506a}
.lights{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px;margin-top:18px}
.light{display:flex;gap:10px;background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 14px}
.lamp{width:12px;height:12px;border-radius:50%;margin-top:4px;flex:0 0 12px}.light b{display:block;font-size:13px;margin-bottom:2px}.light span{font-size:12px;color:var(--muted);line-height:1.55}
.kpis{display:grid;grid-template-columns:repeat(5,1fr);gap:14px;margin:18px 0}.kpi{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px 18px}
.kpi .k{font-size:12px;color:var(--muted)}.kpi .v{font-size:24px;font-weight:800;margin:6px 0 2px}.kpi .n{font-size:11px;color:var(--muted)}
section{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:24px 26px;margin-top:16px}
.sec-title{font-size:19px;font-weight:800;display:flex;align-items:center;gap:10px}.num{width:26px;height:26px;border-radius:8px;background:var(--blue-soft);color:var(--blue);display:inline-flex;align-items:center;justify-content:center;font-size:13px;font-weight:800}
.sec-note{font-size:12px;color:var(--muted);line-height:1.7;margin-top:6px}
table{width:100%;border-collapse:collapse;margin-top:14px;font-size:12.5px}th,td{padding:8px 9px;text-align:right;border-bottom:1px solid var(--line)}
th{background:#f7fafe;font-size:12px;color:#55657e;font-weight:700}td{color:#33435c}td.l,th.l{text-align:left}
tbody tr:hover{background:#fafcff}.tag{display:inline-block;border-radius:6px;padding:2px 8px;font-size:11px;font-weight:700}
.t-red{background:#fbe9e9;color:var(--red)}.t-amber{background:#fbf2df;color:var(--amber)}.t-green{background:#e8f4ed;color:var(--green)}.t-gray{background:#eef1f6;color:var(--muted)}
a.mat{color:var(--blue);font-weight:700;text-decoration:none;border-bottom:1px dashed var(--blue)}a.mat:hover{background:var(--blue-soft)}
.bar-row{display:grid;grid-template-columns:200px 1fr 90px;gap:10px;align-items:center;padding:6px 0;border-bottom:1px dashed #eef2f8}
.bar-track{height:12px;background:#f1f5fa;border-radius:999px;overflow:hidden}.bar-fill{height:100%;border-radius:999px}
.script{background:#fcfdff;border:1px solid var(--line);border-left:4px solid var(--blue);border-radius:12px;padding:14px 18px;margin-top:12px}
.script h4{margin:0 0 6px;font-size:14px}.script .meta{font-size:12px;color:var(--muted);margin-bottom:8px}
.script ol{margin:6px 0 0;padding-left:20px}.script li{font-size:12.5px;line-height:1.8;color:#33435c}
.script .audit{margin-top:8px;font-size:12px;color:var(--amber);line-height:1.7}
.adj{background:#fcfdff;border:1px solid var(--line);border-left:4px solid var(--green);border-radius:12px;padding:12px 16px;margin-top:12px}
.adj b{font-size:13.5px}.adj .ev{font-size:12px;color:var(--muted);line-height:1.7;margin-top:6px}.adj .do{font-size:12.5px;color:#33435c;line-height:1.7;margin-top:6px}
.bigcon{margin-top:10px;background:#fff8e8;border:1px solid #f0dfae;border-left:5px solid var(--amber);border-radius:10px;padding:10px 14px;font-size:15px;font-weight:800;line-height:1.75;color:#5c4a12}
.bigcon.green{background:#eef7f1;border-color:#cfe6d8;border-left-color:var(--green);color:#1d5c38}
.bigcon.red{background:#fbeeec;border-color:#f0d2cd;border-left-color:var(--red);color:#8c2f26}
.bigcon .lab{display:inline-block;border-radius:6px;padding:1px 8px;margin-right:8px;font-size:12px;font-weight:800;background:rgba(255,255,255,.75)}
.ex{margin-top:8px;background:var(--blue-soft);border-radius:10px;padding:8px 12px;font-size:13px;font-weight:600;line-height:1.7;color:#2c4a7c}
.card{background:#fcfdff;border:1px solid var(--line);border-radius:12px;padding:12px 16px;margin-top:12px}
.card .row{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:12.5px;color:#33435c}.card .row b{color:var(--ink)}
.card h4{margin:0 0 6px;font-size:14px}
.foot{margin-top:18px;background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 20px;font-size:12px;color:var(--muted);line-height:1.8}
@media(max-width:900px){.kpis{grid-template-columns:1fr 1fr}.bar-row{grid-template-columns:120px 1fr 70px}}
</style></head><body><div class="wrap">""")
    A(f"""<div class="hero"><div class="eyebrow">抖音 · 千川投流 × 素材制作反推 · 最近1周版</div>
<h1>Walulu毛绒旗舰店 · 投流素材复盘与制作调整方案</h1>
<div class="sub">数据源：千川计划视图·素材抽屉<b>实时</b>(最近7天,含12-14新素材)＋乘方大盘实时(含今日上午)＋罗盘视频榜＋千川内容分析脚本逐字(12-14采)＋冻结参照库(12-08快照)。
主窗口 <b>{win}</b>（素材级实时口径，采集时点 {now}）；乘方大盘窗口 {cf['window']}（快照{cf.get('snapshot_at', '见注')}，含今日上午=截止10点口径）；罗盘窗口 {cp['window']}。三窗口分开标注，不相加。
01素材级表=商品自选3计划短视频；全店托管/直播明细未取到；实时抽屉不提供CTR/CVR标未取到。
素材名带链接：点击直达千川对应计划素材页看视频与数据。分级直白化：<b>优质</b>=有净成交且净ROI≥3；<b>劣质</b>=消耗≥¥10零净成交；<b>待优化</b>=有成交但退款高/ROI低；<b>观察</b>=未起量。</div>
<div class="chips"><span class="chip">账户 aavid 1848390232182019</span><span class="chip">素材 {len(ms)} 条</span><span class="chip">生成 {now}</span><span class="chip">口径 1h净成交/净ROI</span><span class="chip">涨=红 跌=绿</span></div>
<div class="lights">
<div class="light"><span class="lamp" style="background:var(--green);box-shadow:0 0 0 4px #e8f4ed"></span><div><b>素材级数据</b><span>{len(ms)}条全解析(实时周窗)，含1h/24h净成交与退款；12-14新素材已纳入</span></div></div>
<div class="light"><span class="lamp" style="background:var(--red);box-shadow:0 0 0 4px #fbe9e9"></span><div><b>劣质(烧钱零成交) {len(burn)} 条</b><span>消耗¥{burn_cost:,.2f}（占{burn_cost / cost * 100:.1f}%）零回报，建议暂停</span></div></div>
<div class="light"><span class="lamp" style="background:var(--amber);box-shadow:0 0 0 4px #fbf2df"></span><div><b>头部素材24h退款复核</b><span>4.13：1h净¥559→24h净¥0（24h退款100%），加预算前先核订单</span></div></div>
<div class="light"><span class="lamp" style="background:var(--amber);box-shadow:0 0 0 4px #fbf2df"></span><div><b>CTR落后同行 {peer['ctr_vs_peers']}</b><span>新建素材数却领先+552%：钩子质量是瓶颈，不是产量</span></div></div>
<div class="light"><span class="lamp" style="background:var(--red);box-shadow:0 0 0 4px #fbe9e9"></span><div><b>全域数据</b><span>{qy['status']}：消耗全在乘方/商品自选，如实记录</span></div></div>
</div></div>""")
    A(f"""<div class="kpis">
<div class="kpi"><div class="k">素材总消耗</div><div class="v">¥{cost:,.2f}</div><div class="n">{win} 逐条汇总(商品自选)</div></div>
<div class="kpi"><div class="k">1h净成交</div><div class="v" style="color:var(--red)">¥{net:,.2f}</div><div class="n">扣1h退款</div></div>
<div class="kpi"><div class="k">净ROI</div><div class="v" style="color:var(--red)">{roi:.2f}</div><div class="n">1h净成交÷消耗</div></div>
<div class="kpi"><div class="k">净成交订单</div><div class="v">{orders:.0f}</div><div class="n">集中在 {len(good)} 条优质素材</div></div>
<div class="kpi"><div class="k">优质/劣质/观察</div><div class="v">{len(good)} / {len(burn)} / {len(idle)}</div><div class="n">{len(ms)}条结构</div></div>
</div>""")
    # 01 素材逐条
    A(f"""<section><div class="sec-title"><span class="num">01</span>投放素材逐条深度分析</div>
<div class="sec-note">口径：1h净成交=支付后1小时未退款结算额；净ROI=1h净成交÷消耗；24h单列看退款侵蚀；按消耗降序；'-'/未取到=不补零。本表=商品自选3计划短视频(实时)；全店托管/直播明细未取到；CTR/CVR实时抽屉不提供。素材名可点击跳转千川计划素材页。</div>
<table><thead><tr><th class="l">素材（点击跳转）</th><th class="l">时长</th><th>消耗</th><th>1h净成交</th><th>单数</th><th>1h退款率</th><th>24h退款率</th><th>24h净成交</th><th>CTR</th><th>CVR</th><th>净ROI</th><th class="l">分级</th></tr></thead><tbody>""")
    for m in ms:
        g, cls = grade(m)
        A(f"""<tr><td class="l">{mname(m)}<br><span style="color:var(--muted);font-size:11px">ID {m['material_id']}</span></td>
<td class="l">{m['duration_sec'] if m['duration_sec'] is not None else '未取到'}s</td><td>{fmt_money(m['cost'])}</td><td>{fmt_money(m['net_1h'])}</td>
<td>{m['net_orders_1h'] if m['net_orders_1h'] is not None else '未取到'}</td><td>{fmt_pct(m['refund_rate_1h'])}</td><td>{fmt_pct(m['refund_rate_24h'])}</td>
<td>{fmt_money(m['net_24h'])}</td><td>{fmt_pct(m['ctr'])}</td><td>{fmt_pct(m['cvr'])}</td><td>{fmt_roi(m['roi_1h'])}</td>
<td class="l"><span class="tag {cls}">{g}</span></td></tr>""")
    A("</tbody></table>")
    if supp:
        A(f"""<div class="sec-note" style="margin-top:12px"><b>实时补充（素材分析页未出数部分）</b>：以下来自乘方计划素材页实时视图（{supp[0].get('window', '')}，快照{supp[0].get('snapshot_at', '')}），与上表出数口径分开不相加。</div>
<table><thead><tr><th class="l">素材</th><th>消耗</th><th>1h净成交</th><th>24h净成交</th><th>净ROI</th><th class="l">分级</th></tr></thead><tbody>""")
        for s in supp:
            g = "优质" if (s.get("roi_1h") or 0) >= 3 else ("劣质" if (s.get("net_1h") or 0) == 0 and (s.get("cost") or 0) >= 10 else "观察")
            cls = {"优质": "t-green", "劣质": "t-red", "观察": "t-gray"}[g]
            A(f"""<tr><td class="l"><a class="mat" href="{E(s.get('link') or QC_LIST_URL)}" target="_blank" rel="noopener">{E(s['name'])}</a><br><span style="color:var(--muted);font-size:11px">ID {s['material_id']}</span></td>
<td>{fmt_money(s.get('cost'))}</td><td>{fmt_money(s.get('net_1h'))}</td><td>{fmt_money(s.get('net_24h'))}</td><td>{fmt_roi(s.get('roi_1h'))}</td><td class="l"><span class="tag {cls}">{g}</span></td></tr>""")
        A("</tbody></table>")
    A("</section>")
    # 02 消耗排行
    top = ms[:10]
    mx = max((m["cost"] or 0) for m in top) or 1
    A("""<section><div class="sec-title"><span class="num">02</span>消耗排行 TOP10</div>
<div class="sec-note">条色=分级：红=劣质(烧钱零成交/亏损)，绿=优质，灰=观察/待优化。钱花在哪、回报在哪一眼对照。</div><div style="margin-top:14px">""")
    for m in top:
        g, _ = grade(m)
        c = {"劣质": "var(--red)", "优质": "var(--green)"}.get(g, "#b9c4d6")
        w = (m["cost"] or 0) / mx * 100
        A(f"""<div class="bar-row"><div style="font-size:12.5px;font-weight:600">{mname(m)}</div>
<div class="bar-track"><div class="bar-fill" style="width:{w:.1f}%;background:{c}"></div></div>
<div style="font-size:12.5px;font-weight:700;text-align:right">{fmt_money(m['cost'])}</div></div>""")
    A("</div></section>")
    # 03 乘方/全域
    A(f"""<section><div class="sec-title"><span class="num">03</span>千川乘方 / 全域（分开展示不相加）</div>
<div class="sec-note">乘方期间数据·{cf['window']}·实时含今日上午(截止10点口径)·快照{cf.get('snapshot_at', '见注')}；1h净成交随退款滚动更新，跨期对比须同批采集标注时点。{cf.get('scope_note', '')}</div>
<table><thead><tr><th class="l">口径</th><th>1h净成交综合营销ROI</th><th>1h净成交金额</th><th>1h净成交订单</th><th>24h净成交ROI</th><th class="l">智能优惠券</th></tr></thead><tbody>
<tr><td class="l">乘方期间·商品</td><td style="color:var(--red)">{cf['roi_1h']} <span style="color:var(--red);font-size:11px">{cf['roi_1h_dod']}</span></td>
<td>¥{cf['net_1h']:,.2f} <span style="color:var(--red);font-size:11px">{cf['net_1h_dod']}</span></td><td>{cf['orders_1h']} <span style="color:var(--red);font-size:11px">{cf['orders_dod']}</span></td>
<td>{cf['roi_24h']} <span style="color:var(--red);font-size:11px">{cf['roi_24h_dod']}</span></td><td class="l">¥{cf['smart_coupon']:,.2f}（平台补贴无需出资）</td></tr>
<tr><td class="l">全域期间</td><td colspan="5" class="l" style="color:var(--muted)">{qy['status']}——{qy['note']}</td></tr>
</tbody></table>
<div class="sec-note">注：乘方大盘窗口{cf['window']}(含今日)与素材级窗口{win}不同、且大盘含全店托管/直播，禁止相加或互推；素材级{len(ms)}条消耗¥{cost:,.2f}为{win}商品自选口径。</div></section>""")
    # 04 罗盘（卡片化＋每条醒目结论）
    A(f"""<section><div class="sec-title"><span class="num">04</span>罗盘短视频带货榜（{cp['window']}）</div>
<div class="sec-note">{cp['scope']}；{cp['caliber']}。GPM=千次观看成交，由支付区间÷播放区间推导。每条结尾大字=对比我们自己素材后的结论与优化。</div>""")
    for r in cp["rows"]:
        gpm = r.get("gpm_range") or (f"≈¥{r['gpm_point']:,.0f}（83播放极小样本）" if r.get("gpm_point") else "未取到")
        concl = COMPASS_CONCL.get(r["rank"], "结论：对照我们素材结构找差距。优化：见08反推清单。")
        tone = "green" if r["rank"] == "我的视频" else ""
        A(f"""<div class="card"><h4>{r['rank']} · {E(r['title'])}</h4>
<div class="row"><span>账号 <b>{E(r['account'])}</b></span><span>发布 <b>{r['publish']}</b></span><span>观看 <b>{r['plays']}</b></span><span>支付 <b>{r['pay']}</b></span><span>赞 <b>{r['likes']:,}</b></span><span>转发 <b>{r['shares']:,}</b></span><span>GPM <b>{gpm}</b></span></div>
<div class="bigcon {tone}"><span class="lab">结论＋优化</span>{E(concl)}</div></div>""")
    A("</section>")
    # 05 脚本对照（优质/劣质＋醒目结论）
    A("""<section><div class="sec-title"><span class="num">05</span>内容脚本对照（千川内容分析·逐字）</div>
<div class="sec-note">分级：优质=有净成交且净ROI≥3；劣质=烧钱零成交；其余=待优化。脚本为平台ASR逐字（个别误听已注）；脚本逐字与CTR/CVR来自内容分析12-14采(出数窗)，与01实时周窗口分开不相加。每条结尾大字=对比我们自己素材后的结论与优化。</div>""")
    for c in contents:
        roi_c = c.get("roi_1h") or 0
        net_c = c.get("net_1h") or 0
        if net_c > 0 and roi_c >= 3:
            tag, col, tone = "优质", "var(--green)", "green"
        elif net_c == 0 and (c.get("cost") or 0) >= 10:
            tag, col, tone = "劣质", "var(--red)", "red"
        else:
            tag, col, tone = "待优化", "var(--amber)", ""
        concl = c.get("concl") or c.get("scenario_rule_audit") or c.get("diagnosis", "")
        A(f"""<div class="script" style="border-left-color:{col}"><h4><span class="tag" style="background:{col};color:#fff">{tag}</span> {mname(c)}（{c['duration_sec']}s）</h4>
<div class="meta">消耗{fmt_money(c['cost'])} · 净ROI {fmt_roi(c['roi_1h'])} · CTR {fmt_pct(c['ctr'])} · CVR {fmt_pct(c['cvr'])} · 公式：{E(' + '.join(c['content_formula']))} · 形式：{E(c['form'])}
＋点击峰值：第{c.get('click_peak_sec', '未取到')}秒</div><ol>""")
        for s in c["script_verbatim"]:
            A(f"<li>{E(s)}</li>")
        A(f"</ol><div class='audit'>场景化审计：{E(c.get('scenario_rule_audit') or c.get('diagnosis', ''))}</div>")
        A(f'<div class="bigcon {tone}"><span class="lab">结论＋优化</span>{E(concl)}</div></div>')
    A("</section>")
    # 06 爆款对照（卡片化＋每条醒目结论）
    A("""<section><div class="sec-title"><span class="num">06</span>同类 / 非同类爆款对照</div>
<div class="sec-note">冻结参照库12-08快照（历史参照不作实时）＋罗盘12-14采。七套口径不混算：蝉妈妈播放/赞/转真值、即创ctr/cvr真百分比、罗盘支付区间。每条结尾大字=对比我们自己素材后的结论与优化。</div>""")
    for b in BENCH:
        A(f"""<div class="card"><h4>{b['kind']} · {E(b['title'])}</h4>
<div class="row"><span>时长 <b>{b['dur']}</b></span><span>播放 <b>{b['play']}</b></span><span>赞 <b>{b['like']}</b></span><span>转发 <b>{b['share']}</b></span><span>来源 <b>{b['src']}</b></span></div>
<div class="sec-note">可迁移点：{E(b['lesson'])}</div>
<div class="bigcon"><span class="lab">结论＋优化</span>{E(b['concl'])}</div></div>""")
    A("</section>")
    # 07 译法表
    A("""<section><div class="sec-title"><span class="num">07</span>卖点场景化译法表 v1（火娃12-14硬门槛）</div>
<div class="sec-note">规则：禁功能名词硬套（❌"会聊天的小猫"）；每条卖点＝具体使用场景＋可观察行为/结果＋用户语言钩子（✅"陪聊又陪学 开口说英语"/"这只猫竟然会说话？喵~我在呢"）。脚本评审一票否决。</div>
<table><thead><tr><th class="l">功能词（内部）</th><th class="l">用户场景句（对外文案）</th><th class="l">可观察实证镜</th><th class="l">红线备注</th></tr></thead><tbody>""")
    for t in TRANS:
        A(f"<tr><td class='l'>{E(t[0])}</td><td class='l'>{E(t[1])}</td><td class='l'>{E(t[2])}</td><td class='l'>{E(t[3])}</td></tr>")
    A("</tbody></table></section>")
    # 08 制作反推（结论＋自家实例）
    A("""<section><div class="sec-title"><span class="num">08</span>制作反推：思路 → 做法（每条带证据＋自家素材实例）</div>
<div class="sec-note">从真实投放结果反推素材制作调整；证据=素材ID/指标/脚本行/对标条目。每条结尾大字=结论与优化，蓝底=拿我们自己的素材举例。反向验证已做：省妈88.5s自然流爆款证明"长≠坏"；本周AI自产对标出成交证明"AI≠全否"。</div>""")
    for i, (t, s, ev, do, concl, ex) in enumerate(adjust, 1):
        A(f"""<div class="adj"><b>{i}. {E(t)}</b><div style="font-size:12.5px;margin-top:4px">{E(s)}</div>
<div class="ev">证据：{E(ev)}</div><div class="do">{E(do)}</div>
<div class="bigcon green"><span class="lab">结论＋优化</span>{E(concl)}</div>
<div class="ex">举例（自家素材）：{E(ex)}</div></div>""")
    A("</section>")
    # 09 执行清单（处理建议=直接结论）
    A("""<section><div class="sec-title"><span class="num">09</span>执行落地清单（明天你该做什么）</div>
<div class="sec-note">花钱参数只给方案不代改；暂停/加预算先确认、先小范围。处理建议列=直接给结论；执行结果回填列由火娃执行后维护，下次复盘带上形成闭环。</div>
<table><thead><tr><th class="l">素材/事项</th><th class="l">分级</th><th class="l">动作</th><th class="l">预期</th><th class="l">优先级</th><th>花费</th><th>净ROI</th><th class="l">处理建议</th><th class="l">执行结果回填</th></tr></thead><tbody>""")
    for m in ms:
        g, _ = grade(m)
        r, rcls = rec(m)
        if m["verdict"] == "未起量":
            act, pri, exp = "保持观察，不急着判断", "观察", "等起量再评估"
        elif m["verdict"] == "烧钱零成交":
            act, pri, exp = "暂停该素材，先小范围验证", "紧急", "止住无效消耗"
        elif m["verdict"].startswith("优质"):
            if (m.get("refund_rate_24h") or 0) >= 0.30:
                act, pri, exp = "先核24h退款订单集中度，再小幅加预算观察3天", "重要", "放大优质但防退款侵蚀"
            else:
                act, pri, exp = "小幅加预算，观察3天是否稳住（小样本）", "重要", "放大优质素材"
        else:
            act, pri, exp = m["action"], m["priority"], "减少低效消耗"
        A(f"""<tr><td class="l">{mname(m)}</td><td class="l"><span class="tag {grade(m)[1]}">{g}</span></td><td class="l">{act}</td><td class="l">{exp}</td>
<td class="l">{pri}</td><td>{fmt_money(m['cost'])}</td><td>{fmt_roi(m['roi_1h'])}</td><td class="l"><span class="tag {rcls}">{r}</span></td><td class="l" style="color:var(--muted)">（执行后填：日期/实际效果）</td></tr>""")
    for s in supp:
        r = "建议小幅加预算" if (s.get("roi_1h") or 0) >= 3 else "建议保持观察"
        g = "优质" if (s.get("roi_1h") or 0) >= 3 else "观察"
        A(f"""<tr><td class="l"><a class="mat" href="{E(s.get('link') or QC_LIST_URL)}" target="_blank" rel="noopener">{E(s['name'])}</a>（实时补充）</td><td class="l"><span class="tag {'t-green' if g == '优质' else 't-gray'}">{g}</span></td><td class="l">实时已出成交，纳入下一轮出数复核</td><td class="l">确认出数后放大</td>
<td class="l">重要</td><td>{fmt_money(s.get('cost'))}</td><td>{fmt_roi(s.get('roi_1h'))}</td><td class="l"><span class="tag t-green">{r}</span></td><td class="l" style="color:var(--muted)">（执行后填：日期/实际效果）</td></tr>""")
    prod = [
        ("新片钩子改写", "CTR落后同行-9.73%", "前3秒冲突/礼物/开箱＋原声实证；钩子A/B各1版", "CTR回到同行线", "重要", "建议本周执行"),
        ("场景化译法闸上线", "劣质片功能词堆砌CVR0", "译法表v1进脚本评审一票否决", "卖点句全部场景化", "重要", "建议本周执行"),
        ("时长分流量语境", "123s情景剧CVR0", "千川位只排20-35s；长剧转自然流", "千川CVR≥2%", "重要", "建议本周执行"),
        ("补拍A升P0", "优质片全实拍/AI剧零成交", "触摸舵机+原声+记忆召回实证镜补拍", "实证镜缺口清零", "紧急", "建议本周排期"),
        ("organic高GPM接千川", "83播放¥509无分发", "裁20-35s+前置钩子→¥50/天×3天测试", "ROI≥3再放量", "观察", "建议小预算测试"),
    ]
    for name, diag, act, exp, pri, r in prod:
        A(f"""<tr><td class="l">{E(name)}</td><td class="l">{E(diag)}</td><td class="l">{E(act)}</td><td class="l">{E(exp)}</td>
<td class="l">{pri}</td><td>—</td><td>—</td><td class="l"><span class="tag t-green">{r}</span></td><td class="l" style="color:var(--muted)">（执行后填：日期/实际效果）</td></tr>""")
    A("</tbody></table></section>")
    A(f"""<div class="foot">口径与缺口：①1h净成交随退款滚动更新，跨期对比须同批采集标注时点；②乘方≠全域不相加，全域本期暂无数据；③素材级窗口{win}(实时抽屉最近7天,含12-14)与乘方大盘{cf['window']}(实时含今日上午)与罗盘{cp['window']}三窗口分开；④'-'/未取到=不补零；⑤罗盘支付为区间串不取点值；⑥冻结库为12-08历史参照；⑦organic GPM点值83播放极小样本仅作方向信号；⑧花钱参数不代定、暂停先确认；⑨素材分析页(T+1)当前整窗空，故素材级改走计划视图实时抽屉；实时抽屉不提供CTR/CVR；全店托管/直播素材明细未取到。<br>
脚本套件：qc_review/{{qc_parse.py, qc_report.py}}＋采集runbook（浏览器导出/实时抽屉路线）；数据正本 .data_qc/。生成 {now}。</div>""")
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