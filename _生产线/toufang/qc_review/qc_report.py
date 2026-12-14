# -*- coding: utf-8 -*-
"""qc_report.py — 本项目专用千川投流复盘报告渲染（浅色自包含HTML）。
输入：.data_qc/materials_*.json + content_*.json + context_cf_compass.json
输出：红黄绿灯→KPI→素材逐条→消耗排行→乘方/全域→罗盘短视频榜→脚本对照→
      卖点场景化译法表→制作反推→执行落地清单(9列回填)→口径页脚。
口径：1h净ROI判好坏；乘方≠全域不相加；窗口分开标注；缺口不补零；涨红跌绿。
用法：python qc_report.py --dir .data_qc --out <report.html>
"""
import json, argparse, html
from pathlib import Path
from datetime import datetime

E = html.escape


def fmt_money(v):
    return "未取到" if v is None else f"¥{v:,.2f}"


def fmt_pct(v):
    return "未取到" if v is None else f"{v * 100:.2f}%"


def fmt_roi(v):
    return "未取到" if v is None else f"{v:.2f}"


def load(dirp: Path):
    mats = sorted(dirp.glob("materials_*.json"))
    snap = json.loads(mats[-1].read_text(encoding="utf-8"))
    contents = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(dirp.glob("content_*.json"))]
    ctx = json.loads((dirp / "context_cf_compass.json").read_text(encoding="utf-8"))
    return snap, contents, ctx


BENCH = [
    {"id": "dy7706368654794837929", "kind": "同类·AI玩具", "title": "瞒着老公给女儿买了一个AI口语陪练机…真的是太省妈了！…不用连手机…还能打电话开视频看定位…1~9年级同步",
     "dur": "88.5s", "play": "860万", "like": "20,255", "share": "11,950", "src": "蝉妈妈·冻结库12-08快照",
     "lesson": "长不是原罪：真人妈妈独白+省妈可观察结果(天天陪练/英语环境)+先说边界(不用连手机)再CTA；88.5s照样860万播放"},
    {"id": "dy7714198661614633146", "kind": "同类·AI玩具", "title": "终于找到不用插卡不用联网还不用连手机的AI口语陪练机了，走到哪里用到哪里",
     "dur": "64.8s", "play": "250万", "like": "6,503", "share": "3,095", "src": "蝉妈妈·冻结库12-08快照",
     "lesson": "边界句即场景句：'走到哪里用到哪里'把'离线'翻译成使用场景"},
    {"id": "dy7709113633661767131", "kind": "非同类·磁力积木", "title": "在家多亏了这套磁力积木，孩子一玩一个不吱声，电视不要，妈也不喊了",
     "dur": "27.1s", "play": "470万", "like": "5,290", "share": "1,276", "src": "蝉妈妈·冻结库12-08快照",
     "lesson": "省妈可观察范式：'电视不要妈也不喊'＝妈妈能亲眼验证的行为结果，跨品类可迁移"},
    {"id": "JC-V2-01", "kind": "同类·AI玩具", "title": "飞飞兔终于出升级款了，AI飞飞兔可以练口语",
     "dur": "36s", "play": "未取到", "like": "128", "share": "未取到", "src": "即创·冻结库12-08快照 ctr4.41%/cvr2.31%",
     "lesson": "即创真百分比口径：ctr4.41/cvr2.31 为同类投放基准线"},
    {"id": "compass-top1", "kind": "同类·玩具榜TOP1", "title": "没关系我的好朋友刷到也会给我安排的#玩偶 #礼物",
     "dur": "未取到", "play": "500万-750万", "like": "8.47万", "share": "11.13万", "src": "罗盘视频榜12-07~13·12-14采",
     "lesson": "礼物=社交货币：转发11.13万远超点赞比，钩子是'替我安排'的送礼场景而非功能"},
    {"id": "compass-top5", "kind": "同类·AI机器人", "title": "爆火的AI表白机器人，实测来了！全网很火的多关节",
     "dur": "未取到", "play": "250万-500万", "like": "73", "share": "10", "src": "罗盘视频榜12-07~13·12-14采",
     "lesson": "直效型：赞73/转发10但支付¥10万-25万→'实测来了'认知冲突钩子直接带成交，不靠互动"},
]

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

ADJUST = [
    ("思路1·钩子前置认知冲突+原声实证", "前3秒=冲突问句/礼物场景/跟风开箱＋产品原声当场答；禁科普设问与功能名词开场",
     "4.13点击峰值第4秒；信息流33'你们听是不是超有意思'；罗盘TOP5'实测来了'赞73但支付10-25万；账户基线2秒跳出50.08%；平台CTR落后同行-9.73%",
     "做法：开局模板库A礼物/B跟风开箱/C宝妈痛点/D惊喜问句；每条新片前3秒必须含产品原声或可观察动作；钩子A/B各1版同投"),
    ("思路2·卖点场景化译法闸(火娃12-14硬门槛)", "功能词→用户场景句→可观察实证镜 三段译法；脚本评审一票否决功能直述",
     "输家123s脚本='第三代智能ai玩偶/智能ai芯片/云端ai大模型'厂商词堆砌CVR=0；赢家='不用喂粮不用铲屎''没人陪就苦恼'场景句CVR3.85%；火娃示例'陪聊又陪学开口说英语'",
     "做法：译法表v1进_产品知识/；walulu-script-review增加场景化闸；每句卖点标注[场景]+[可观察行为]"),
    ("思路3·时长分流量语境而非一刀切", "千川冷流量主投20-35s实拍真人有语音；问答乒乓长剧转自然流/种草线",
     "123s/72s/61s情景剧CVR全0但CTR4.95-7.14%(好奇点击)；24-27s实拍CVR2.92-5.26%；反证:省妈88.5s自然流860万播放→长≠坏,结构+语境才是变量",
     "做法：排期表加'流量语境'列(千川冷/自然流)；千川位只排20-35s场景钩子片；长剧留自然流养GPM"),
    ("思路4·省妈可观察结果+先边界再CTA", "每条必含1个妈妈可亲眼验证的行为结果；CTA前先说边界(联网/离线/记忆前提)",
     "信息流33'不用喂粮不用铲屎'+11月28日(24)ROI9.09；磁力积木'电视不要妈也不喊'470万播放；跨样本硬结论③先边界再CTA",
     "做法：分镜表固定'省妈镜'与'边界句'两栏；验收checklist加对应勾选"),
    ("思路5·退款侵蚀入决策", "1h净ROI判好坏但加24h退款复核列；退款集中先核订单再砍",
     "4.13 1h退款0%但24h退款40%(1h净2795→24h净1677,ROI4.18→2.51)；5单中退款约2单×559",
     "做法：核退款订单是否同批/同承诺(礼物预期管理)；详情页开箱承诺与实物对齐；加预算前先过退款复核"),
    ("思路6·产能从数量转钩子质量", "停止扩新建素材数(已领先同行+552%)，转钩子A/B与场景化改写的少而精",
     "平台诊断:新建素材数+552.17%领先但CTR-9.73%落后；26条仅4条有成交；罗盘rank1教训50-75条¥50-75万>100-250条¥25-50万",
     "做法：周产能上限改'钩子实验数'；每条赢家结构裂变≤3版；淘汰连续7天零成交且消耗≥10的素材"),
    ("思路7·实拍供给优先于AI情景剧", "赢家全为实拍真人有语音；补拍A(触摸舵机/原声/记忆召回)优先级提到P0",
     "4.13/信息流33/11月28日(24)均实拍；AI情景剧123s零成交；实拍库A/B级发声实证仅6条",
     "做法：补拍A清单升P0；AI产能转自然流线；千川混剪以实拍beat+原声实证为骨架"),
    ("思路8·自然流高GPM内容接千川测试", "自然流已验证转化力的内容改钩子后接千川冷流量小预算测试",
     "自营 organic 'Walulu智能ai仿真宠物猫咪'83播放¥509(GPM方向极高,小样本)但无分发；千川有流量但长剧不闭环",
     "做法：该organic片裁20-35s+前置原声钩子→千川¥50/天小预算3天测试；过ROI≥3再放量"),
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

    L = []
    A = L.append
    A("""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Walulu毛绒旗舰店 · 千川投流与素材制作反推复盘</title><style>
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
.bar-row{display:grid;grid-template-columns:200px 1fr 90px;gap:10px;align-items:center;padding:6px 0;border-bottom:1px dashed #eef2f8}
.bar-track{height:12px;background:#f1f5fa;border-radius:999px;overflow:hidden}.bar-fill{height:100%;border-radius:999px}
.script{background:#fcfdff;border:1px solid var(--line);border-left:4px solid var(--blue);border-radius:12px;padding:14px 18px;margin-top:12px}
.script h4{margin:0 0 6px;font-size:14px}.script .meta{font-size:12px;color:var(--muted);margin-bottom:8px}
.script ol{margin:6px 0 0;padding-left:20px}.script li{font-size:12.5px;line-height:1.8;color:#33435c}
.script .audit{margin-top:8px;font-size:12px;color:var(--amber);line-height:1.7}
.adj{background:#fcfdff;border:1px solid var(--line);border-left:4px solid var(--green);border-radius:12px;padding:12px 16px;margin-top:12px}
.adj b{font-size:13.5px}.adj .ev{font-size:12px;color:var(--muted);line-height:1.7;margin-top:6px}.adj .do{font-size:12.5px;color:#33435c;line-height:1.7;margin-top:6px}
.foot{margin-top:18px;background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 20px;font-size:12px;color:var(--muted);line-height:1.8}
@media(max-width:900px){.kpis{grid-template-columns:1fr 1fr}.bar-row{grid-template-columns:120px 1fr 70px}}
</style></head><body><div class="wrap">""")
    A(f"""<div class="hero"><div class="eyebrow">抖音 · 千川投流 × 素材制作反推</div>
<h1>Walulu毛绒旗舰店 · 投流素材复盘与制作调整方案</h1>
<div class="sub">数据源：巨量千川素材分析导出(26条×49列)＋乘方期间数据＋罗盘视频榜单＋千川内容分析脚本逐字＋冻结参照库(12-08快照)。
主窗口 <b>{win}</b>（素材级T+1）；乘方实时补充窗口 {cf['window']}（含今日，快照21:39）；罗盘窗口 {cp['window']}。三窗口分开标注，不相加。</div>
<div class="chips"><span class="chip">账户 aavid 1848390232182019</span><span class="chip">素材 {len(ms)} 条</span><span class="chip">生成 {now}</span><span class="chip">口径 1h净成交/净ROI</span><span class="chip">涨=红 跌=绿</span></div>
<div class="lights">
<div class="light"><span class="lamp" style="background:var(--green);box-shadow:0 0 0 4px #e8f4ed"></span><div><b>素材级数据</b><span>26条全解析，含1h/24h净成交与退款</span></div></div>
<div class="light"><span class="lamp" style="background:var(--red);box-shadow:0 0 0 4px #fbe9e9"></span><div><b>烧钱零成交 {len(burn)} 条</b><span>消耗¥{burn_cost:,.2f}（占{burn_cost / cost * 100:.1f}%）零回报，优先处理</span></div></div>
<div class="light"><span class="lamp" style="background:var(--amber);box-shadow:0 0 0 4px #fbf2df"></span><div><b>头部素材24h退款40%</b><span>4.13 4.mp4：1h净¥2,795→24h净¥1,677，加预算前先核订单</span></div></div>
<div class="light"><span class="lamp" style="background:var(--amber);box-shadow:0 0 0 4px #fbf2df"></span><div><b>CTR落后同行 {peer['ctr_vs_peers']}</b><span>新建素材数却领先+552%：钩子质量是瓶颈，不是产量</span></div></div>
<div class="light"><span class="lamp" style="background:var(--red);box-shadow:0 0 0 4px #fbe9e9"></span><div><b>全域数据</b><span>{qy['status']}：消耗全在乘方/商品自选，如实记录</span></div></div>
</div></div>""")
    A(f"""<div class="kpis">
<div class="kpi"><div class="k">素材总消耗</div><div class="v">¥{cost:,.2f}</div><div class="n">{win} 逐条汇总</div></div>
<div class="kpi"><div class="k">1h净成交</div><div class="v" style="color:var(--red)">¥{net:,.2f}</div><div class="n">扣1h退款</div></div>
<div class="kpi"><div class="k">净ROI</div><div class="v" style="color:var(--red)">{roi:.2f}</div><div class="n">1h净成交÷消耗</div></div>
<div class="kpi"><div class="k">净成交订单</div><div class="v">{orders:.0f}</div><div class="n">集中在 {len(good)} 条素材</div></div>
<div class="kpi"><div class="k">优质/零成交/未起量</div><div class="v">{len(good)} / {len(burn)} / {len(idle)}</div><div class="n">26条结构</div></div>
</div>""")
    # 01 素材逐条
    A(f"""<section><div class="sec-title"><span class="num">01</span>投放素材逐条深度分析</div>
<div class="sec-note">口径：1h净成交=支付后1小时未退款结算额；净ROI=1h净成交÷消耗；24h单列看退款侵蚀；按消耗降序；'-'=未取到不补零。</div>
<table><thead><tr><th class="l">素材</th><th class="l">时长</th><th>消耗</th><th>1h净成交</th><th>单数</th><th>1h退款率</th><th>24h退款率</th><th>24h净成交</th><th>CTR</th><th>CVR</th><th>净ROI</th><th class="l">诊断</th></tr></thead><tbody>""")
    for m in ms:
        cls = {"烧钱零成交": "t-red", "亏损": "t-red", "退款偏高": "t-amber", "优质素材": "t-green",
               "优质素材(小样本)": "t-green", "低效": "t-amber", "未起量": "t-gray", "中等": "t-gray"}[m["verdict"]]
        A(f"""<tr><td class="l">{E(m['name'])}<br><span style="color:var(--muted);font-size:11px">ID {m['material_id']}</span></td>
<td class="l">{m['duration_sec'] if m['duration_sec'] is not None else '未取到'}s</td><td>{fmt_money(m['cost'])}</td><td>{fmt_money(m['net_1h'])}</td>
<td>{m['net_orders_1h'] if m['net_orders_1h'] is not None else '未取到'}</td><td>{fmt_pct(m['refund_rate_1h'])}</td><td>{fmt_pct(m['refund_rate_24h'])}</td>
<td>{fmt_money(m['net_24h'])}</td><td>{fmt_pct(m['ctr'])}</td><td>{fmt_pct(m['cvr'])}</td><td>{fmt_roi(m['roi_1h'])}</td>
<td class="l"><span class="tag {cls}">{m['verdict']}</span></td></tr>""")
    A("</tbody></table></section>")
    # 02 消耗排行
    top = ms[:10]
    mx = max((m["cost"] or 0) for m in top) or 1
    A("""<section><div class="sec-title"><span class="num">02</span>消耗排行 TOP10</div>
<div class="sec-note">条色=诊断：红=烧钱零成交/亏损，绿=优质，灰=未起量。钱花在哪、回报在哪一眼对照。</div><div style="margin-top:14px">""")
    for m in top:
        c = {"烧钱零成交": "var(--red)", "优质素材": "var(--green)", "优质素材(小样本)": "var(--green)"}.get(m["verdict"], "#b9c4d6")
        w = (m["cost"] or 0) / mx * 100
        A(f"""<div class="bar-row"><div style="font-size:12.5px;font-weight:600">{E(m['name'])}</div>
<div class="bar-track"><div class="bar-fill" style="width:{w:.1f}%;background:{c}"></div></div>
<div style="font-size:12.5px;font-weight:700;text-align:right">{fmt_money(m['cost'])}</div></div>""")
    A("</div></section>")
    # 03 乘方/全域
    A(f"""<section><div class="sec-title"><span class="num">03</span>千川乘方 / 全域（分开展示不相加）</div>
<div class="sec-note">乘方期间数据·{cf['window']}·实时含今日·快照12-14 21:39；1h净成交随退款滚动更新（21:25曾显示5.06）。</div>
<table><thead><tr><th class="l">口径</th><th>1h净成交综合营销ROI</th><th>1h净成交金额</th><th>1h净成交订单</th><th>24h净成交ROI</th><th class="l">智能优惠券</th></tr></thead><tbody>
<tr><td class="l">乘方期间·商品</td><td style="color:var(--red)">{cf['roi_1h']} <span style="color:var(--green);font-size:11px">{cf['roi_1h_dod']}</span></td>
<td>¥{cf['net_1h']:,.2f} <span style="color:var(--red);font-size:11px">{cf['net_1h_dod']}</span></td><td>{cf['orders_1h']} <span style="color:var(--red);font-size:11px">{cf['orders_dod']}</span></td>
<td>{cf['roi_24h']} <span style="color:var(--green);font-size:11px">{cf['roi_24h_dod']}</span></td><td class="l">¥{cf['smart_coupon']:,.2f}（平台补贴无需出资）</td></tr>
<tr><td class="l">全域期间</td><td colspan="5" class="l" style="color:var(--muted)">{qy['status']}——{qy['note']}</td></tr>
</tbody></table>
<div class="sec-note">注：乘方7天窗口与素材级15天窗口不同，禁止相加或互推；素材级26条消耗¥{cost:,.2f}为15天口径。</div></section>""")
    # 04 罗盘
    A(f"""<section><div class="sec-title"><span class="num">04</span>罗盘短视频带货榜（{cp['window']}）</div>
<div class="sec-note">{cp['scope']}；{cp['caliber']}。GPM=千次观看成交，由支付区间÷播放区间推导。</div>
<table><thead><tr><th class="l">排名</th><th class="l">短视频</th><th class="l">账号/发布</th><th>观看次数</th><th>用户支付金额</th><th>点赞</th><th>转发</th><th>GPM</th></tr></thead><tbody>""")
    for r in cp["rows"]:
        gpm = r.get("gpm_range") or (f"≈¥{r['gpm_point']:,.0f}（83播放极小样本）" if r.get("gpm_point") else "未取到")
        A(f"""<tr><td class="l">{r['rank']}</td><td class="l">{E(r['title'])}</td><td class="l">{E(r['account'])}<br><span style="color:var(--muted);font-size:11px">{r['publish']}</span></td>
<td>{r['plays']}</td><td>{r['pay']}</td><td>{r['likes']:,}</td><td>{r['shares']:,}</td><td>{gpm}</td></tr>""")
    A("""</tbody></table>
<div class="sec-note">解读：自营organic片83播放¥509＝转化力已验证但无分发；行业TOP1礼物钩子转发11.13万＝礼物是社交货币；TOP5 AI实测赞73但支付10-25万＝直效型认知冲突钩子。内容线停摆单列：本窗口自营仅1条入榜观察。</div></section>""")
    # 05 脚本对照
    A("""<section><div class="sec-title"><span class="num">05</span>内容脚本对照（千川内容分析·逐字）</div>
<div class="sec-note">赢家=有成交；输家=烧钱零成交。脚本为平台ASR逐字（个别误听已注）。对照维度：钩子/卖点译法/省妈可观察/实证镜/时长。</div>""")
    for c in contents:
        win_tag = "赢家" if (c.get("roi_1h") or 0) > 0 else "输家"
        col = "var(--green)" if win_tag == "赢家" else "var(--red)"
        A(f"""<div class="script" style="border-left-color:{col}"><h4>{win_tag} · {E(c['name'])}（{c['duration_sec']}s）</h4>
<div class="meta">消耗{fmt_money(c['cost'])} · 净ROI {fmt_roi(c['roi_1h'])} · CTR {fmt_pct(c['ctr'])} · CVR {fmt_pct(c['cvr'])} · 公式：{E(' + '.join(c['content_formula']))} · 形式：{E(c['form'])}
＋点击峰值：第{c.get('click_peak_sec', '未取到')}秒</div><ol>""")
        for s in c["script_verbatim"]:
            A(f"<li>{E(s)}</li>")
        A(f"</ol><div class='audit'>场景化审计：{E(c.get('scenario_rule_audit') or c.get('diagnosis', ''))}</div></div>")
    A("</section>")
    # 06 爆款对照
    A("""<section><div class="sec-title"><span class="num">06</span>同类 / 非同类爆款对照</div>
<div class="sec-note">冻结参照库12-08快照（历史参照不作实时）＋罗盘12-14采。七套口径不混算：蝉妈妈播放/赞/转真值、即创ctr/cvr真百分比、罗盘支付区间。</div>
<table><thead><tr><th class="l">参照</th><th class="l">类型</th><th class="l">标题/钩子</th><th>时长</th><th>播放</th><th>赞</th><th>转发</th><th class="l">可迁移结论</th></tr></thead><tbody>""")
    for b in BENCH:
        A(f"""<tr><td class="l" style="font-size:11px;color:var(--muted)">{b['id']}<br>{b['src']}</td><td class="l">{b['kind']}</td>
<td class="l">{E(b['title'])}</td><td>{b['dur']}</td><td>{b['play']}</td><td>{b['like']}</td><td>{b['share']}</td><td class="l">{E(b['lesson'])}</td></tr>""")
    A("</tbody></table></section>")
    # 07 译法表
    A("""<section><div class="sec-title"><span class="num">07</span>卖点场景化译法表 v1（火娃12-14硬门槛）</div>
<div class="sec-note">规则：禁功能名词硬套（❌"会聊天的小猫"）；每条卖点＝具体使用场景＋可观察行为/结果＋用户语言钩子（✅"陪聊又陪学 开口说英语"/"这只猫竟然会说话？喵~我在呢"）。脚本评审一票否决。</div>
<table><thead><tr><th class="l">功能词（内部）</th><th class="l">用户场景句（对外文案）</th><th class="l">可观察实证镜</th><th class="l">红线备注</th></tr></thead><tbody>""")
    for t in TRANS:
        A(f"<tr><td class='l'>{E(t[0])}</td><td class='l'>{E(t[1])}</td><td class='l'>{E(t[2])}</td><td class='l'>{E(t[3])}</td></tr>")
    A("</tbody></table></section>")
    # 08 制作反推
    A("""<section><div class="sec-title"><span class="num">08</span>制作反推：思路 → 做法（每条带证据）</div>
<div class="sec-note">从真实投放结果反推素材制作调整；证据=素材ID/指标/脚本行/对标条目。反向验证已做：省妈88.5s自然流爆款证明"长≠坏"，变量是结构与流量语境。</div>""")
    for i, (t, s, ev, do) in enumerate(ADJUST, 1):
        A(f"""<div class="adj"><b>{i}. {E(t)}</b><div style="font-size:12.5px;margin-top:4px">{E(s)}</div>
<div class="ev">证据：{E(ev)}</div><div class="do">{E(do)}</div></div>""")
    A("</section>")
    # 09 执行清单
    A("""<section><div class="sec-title"><span class="num">09</span>执行落地清单（明天你该做什么）</div>
<div class="sec-note">花钱参数只给方案不代改；暂停/加预算先确认、先小范围。状态与执行结果回填两列由火娃执行后手动维护，下次复盘带上形成闭环。</div>
<table><thead><tr><th class="l">素材/事项</th><th class="l">诊断</th><th class="l">动作</th><th class="l">预期</th><th class="l">优先级</th><th>花费</th><th>净ROI</th><th class="l">状态</th><th class="l">执行结果回填</th></tr></thead><tbody>""")
    for m in ms:
        if m["verdict"] in ("未起量",):
            act, pri, exp = "保持观察，不急着判断", "观察", "等起量再评估"
        elif m["verdict"] == "烧钱零成交":
            act, pri, exp = "暂停该素材，先小范围验证", "紧急", "止住无效消耗"
        elif m["verdict"].startswith("优质"):
            if m["material_id"] == "7628177630613766182":
                act, pri, exp = "先核24h退款订单集中度，再小幅加预算观察3天", "重要", "放大优质但防退款侵蚀"
            else:
                act, pri, exp = "小幅加预算，观察3天是否稳住（小样本）", "重要", "放大优质素材"
        else:
            act, pri, exp = m["action"], m["priority"], "减少低效消耗"
        A(f"""<tr><td class="l">{E(m['name'])}</td><td class="l">{m['verdict']}</td><td class="l">{act}</td><td class="l">{exp}</td>
<td class="l">{pri}</td><td>{fmt_money(m['cost'])}</td><td>{fmt_roi(m['roi_1h'])}</td><td class="l">待确认</td><td class="l" style="color:var(--muted)">（执行后填：日期/实际效果）</td></tr>""")
    prod = [
        ("新片钩子改写", "CTR落后同行-9.73%", "前3秒冲突/礼物/开箱＋原声实证；钩子A/B各1版", "CTR回到同行线", "重要"),
        ("场景化译法闸上线", "输家功能词堆砌CVR0", "译法表v1进脚本评审一票否决", "卖点句全部场景化", "重要"),
        ("时长分流量语境", "123s情景剧CVR0", "千川位只排20-35s；长剧转自然流", "千川CVR≥2%", "重要"),
        ("补拍A升P0", "赢家全实拍/AI剧零成交", "触摸舵机+原声+记忆召回实证镜补拍", "实证镜缺口清零", "紧急"),
        ("organic高GPM接千川", "83播放¥509无分发", "裁20-35s+前置钩子→¥50/天×3天测试", "ROI≥3再放量", "观察"),
    ]
    for name, diag, act, exp, pri in prod:
        A(f"""<tr><td class="l">{E(name)}</td><td class="l">{E(diag)}</td><td class="l">{E(act)}</td><td class="l">{E(exp)}</td>
<td class="l">{pri}</td><td>—</td><td>—</td><td class="l">待确认</td><td class="l" style="color:var(--muted)">（执行后填：日期/实际效果）</td></tr>""")
    A("</tbody></table></section>")
    A(f"""<div class="foot">口径与缺口：①1h净成交随退款滚动更新，跨期对比须同批采集标注时点；②乘方≠全域不相加，全域本期暂无数据；③素材级窗口{win}(T+1)与乘方{cf['window']}(实时)与罗盘{cp['window']}三窗口分开；④'-'=未取到不补零；⑤罗盘支付为区间串不取点值；⑥冻结库为12-08历史参照；⑦organic GPM点值83播放极小样本仅作方向信号；⑧花钱参数不代定、暂停先确认。<br>
脚本套件：qc_review/{{qc_parse.py, qc_report.py}}＋采集runbook（浏览器导出路线）；数据正本 .data_qc/。生成 {now}。</div>""")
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
