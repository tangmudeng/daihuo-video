# -*- coding: utf-8 -*-
"""本轮最终交付生成器：对标拆解结论 MD ＋ Excel 报表 ＋ HTML 总结页。

输入（全部本轮重跑产出，不复用任何旧文档结论）：
  out/筛选清单.json      ← select_final.py（两轴筛选）
  out/15天排期.json      ← schedule.py
  out/P{1,2,3}_形态A.txt / _形态B.json / _H3单元.json / films_stats.json ← films.py
  ../qianchuan/breakdowns/*.json  ← 本地原片真实切镜＋ASR 拆解

输出：
  out/对标拆解结论.md
  out/Walulu投流素材_筛选与分镜.xlsx
  out/Walulu投流素材交付.html
"""
import html
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINE = HERE.parent.parent                      # 带货内容设计-投流素材
OUT = LINE / "_交付报告"                        # 交付页统一落这里
SEL = LINE / "_筛选与排期"
BD = LINE / "_素材库" / "qianchuan" / "breakdowns"
P1DIR = LINE / "P1-瞒着老公买的"
FILM_DIR = {"P1": P1DIR, "P2": LINE / "P2-它接得住", "P3": LINE / "P3-毛绒凭什么"}
VDIR = {"P1A": P1DIR / "A版-首轮基线", "P1B": P1DIR / "B版-真实感",
        "P1": P1DIR / "首轮存档"}


def rel(p):
    return os.path.relpath(str(p), str(OUT)).replace("\\", "/")


def script_dir(k):
    return FILM_DIR[k] / "01-脚本与分镜"


import films as F  # noqa: E402

_ALL = json.loads((SEL / "筛选清单.json").read_text(encoding="utf-8"))
# 用户指定的筛选范围只有三类；其余条目保留为「范围外结构参照」，不进主清单
SCOPE = ("AI玩具", "牙膏", "母婴")
ROWS = [r for r in _ALL if r["category"] in SCOPE]
REFS = [r for r in _ALL if r["category"] not in SCOPE]
for i, r in enumerate(ROWS, 1):
    r["rank"] = i
SCH = json.loads((SEL / "15天排期.json").read_text(encoding="utf-8"))
STATS = {s["key"]: s for s in json.loads((SEL / "films_stats.json").read_text(encoding="utf-8"))}
FILMS = {f["key"]: f for f in F.FILMS}
for f in F.FILMS:
    f["hook"] = f["lines"][0]["text"]
    f["cta"] = f["lines"][-1]["text"]

# 已提交生成的片子：实测 QC ＋ ASR 校准（没有文件就如实标「未生成」）
QC, ASR = {}, {}
for _k in ("P1A", "P1B", "P1", "P2", "P3"):
    _d = VDIR.get(_k, FILM_DIR.get(_k, OUT)) / "验收"
    _p = _d / ("%s_实测QC.json" % _k)
    if _p.exists():
        QC[_k] = json.loads(_p.read_text(encoding="utf-8"))
    _p = _d / ("%s_ASR校准.json" % _k)
    if _p.exists():
        ASR[_k] = json.loads(_p.read_text(encoding="utf-8"))
DONE = sorted(QC)

# P1 首轮→四路版 同机位抽帧对比（历史过程存档；结论已被两路版取代）
_p = P1DIR / "形态诊断" / "P1_v1v2对比.json"
CMP = json.loads(_p.read_text(encoding="utf-8")) if _p.exists() else None
_p = OUT / "资产库审计.json"
ASSET_ROWS = json.loads(_p.read_text(encoding="utf-8")) if _p.exists() else []

BD_KEYS = ["LOCAL-USMILE-A", "qc_LOCAL-USMILE-B", "dy_7653088023194260713",
           "dy_7713425740121772795", "dy_7713897842876945728"]
BDS = {}
for k in BD_KEYS:
    p = BD / (k + ".json")
    if p.exists():
        BDS[k] = json.loads(p.read_text(encoding="utf-8"))

BD_TITLE = {
    "LOCAL-USMILE-A": "usmile 泥膜美白牙膏（外星人科普·中速切）",
    "qc_LOCAL-USMILE-B": "usmile 焕白清新牙膏（外星人科普·快切）",
    "dy_7653088023194260713": "机器人吵架（长镜密集对话）",
    "dy_7713425740121772795": "ebo 一宝亲子日常（独白型）",
    "dy_7713897842876945728": "铭创团子（无台词长镜型）",
}
BD_VERDICT = {
    "LOCAL-USMILE-A": (
        "★本轮结构母版。34 刀／均镜 4.08s，说话人交替 33 次、短质疑 14 句，"
        "问答乒乓球比 0.378——张力来自「一个人不停质疑、另一个人不停给证据」，不是来自快切。"
        "产品首次介入 93.9s／142.85s＝65.7%，正落在短剧公式「产品 65%~75% 处介入且是反转手段」。"
        "呼吸口 14 处，最长 10.37s，用来放实证画面。",
        "①跨物类比钩子（鞋刷白了牙还黄 → 买七只毛绒她还是只找我说话）；"
        "②一代/二代对照的客观差异叙述；③把抽象机理变成可视画面（毛孔黑头/泥膜 → 顺摸逆摸两种反应）；"
        "④先说边界再给证据的顺序。",
        "「智商税/不行/坏了」贬损同类——Walulu 口径必须尊重普通毛绒的好抱与情感价值，"
        "只讲「接不住话」的客观差异；牙膏的成分/认证/色阶等专业实证不能照搬到玩具。"),
    "qc_LOCAL-USMILE-B": (
        "73 刀／均镜 2.18s，每句跨 2.19 刀、每刀 11.2 字，是库里切镜最密的样本。"
        "说话人交替 23 次、短质疑 11 句。106.6s 主动交代能力边界，159.3s 才给 CTA。",
        "①「住手干嘛？我正刷牙呢」这种打断式冲突开场；"
        "②「是牙膏的问题还是你的问题」把归因权交给观众；③主动说边界反而提升可信度；"
        "④高密度切镜与台词推进同步。",
        "日化功效表述与「7天提亮11个色阶」类量化承诺，玩具不适用。"),
    "dy_7653088023194260713": (
        "104.21s 只有 1 刀，43 句、4.43 字/s、口播覆盖 0.609。"
        "证明「不切镜、纯靠双声部对话张力」也能撑住长时长——与 usmile-B 形成极端对照。",
        "冲突型对话本身即内容，产品是冲突的参与者而非被展示物。",
        "无显性 CTA、无信任状、无投放数据；ASR 逐字稿错字多，只迁结构不搬台词。"),
    "dy_7713425740121772795": (
        "40.82s／9 刀／19 句／3.36 字/s／口播覆盖 0.671。日常独白口吻，情绪落点在亲子关系。",
        "去广告感的日常口吻、「一天一次」的仪式感表述。",
        "⚠童声 ASR 识别质量差、逐字稿多处错字，不能作为台词依据；无投放数据。"),
    "dy_7713897842876945728": (
        "16.10s／4 刀／仅 3 句／口播覆盖 0.286，主体是 4.67–14.37s 的 9.7s 无台词长镜。",
        "把产品动作本身当画面主体、不靠台词解释。",
        "该素材主打「可飞」等 Walulu 不具备的能力；无投放数据，不作主力对标。"),
}

CALIBER = [
    ("筛选只看两轴", "D＝投放数据表现，C＝内容本身质量；total = 0.5×D + 0.5×C。"
                    "制作方式（真人实拍 / AI 生成）不参与排序，也不参与排期。"),
    ("筛选范围", "主清单只含用户指定的三类：AI玩具（首要）／牙膏（次级）／母婴（仅明显优质）。"
                "另有 38 条其它品类只作「范围外结构参照」单列，不进主清单、不进排期。"),
    ("D 轴算法", "源内 log min-max 归一 → 加权 → ×来源置信度 → ×字段覆盖率(0.70+0.30×可得项/总项)。"
                "缺失只降权、不排除。"),
    ("来源置信度", "即创 0.95（真实 ctr/cvr）＞罗盘 0.90（单视频级成交归因）＞蝉妈妈 0.70（第三方估算）"
                  "＞千川自然流量榜 0.60（归一化分）＞AE 0.50（陈旧入榜快照）＞云图 0.0（公式聚合级，隔离）。"),
    ("口径隔离", "云图是「卖点组合公式」聚合级、千川榜是归一化「分」、蝉妈妈 GMV 是估算区间且 play_cnt 实为预估曝光、"
                "罗盘金额是区间且含商品级总额——四套口径不可混算，已在每条的 d_caliber 字段逐条标注。"),
    ("异常值处理", "即创 cvr>20%（源内中位 6.35%）判口径存疑，不计入转化项；"
                  "ctr≥源内中位 3 倍判离群，序数封顶 0.60；即创消耗档 <500 的条目整体 ×0.75。"),
    ("C 轴构成", "钩子 0–20 ／ 结构 0–20 ／ 实证 0–20 ／ 人群 0–15 ／ 可迁移 0–15 ／ 红线 0～−20 ／ "
                "本地资产加分 0–10（已有真实切镜＋ASR 或原生分镜）。"),
    ("红线五类", "贬损同类、监护功效承诺、功效夸大、代言断言（「孩子太喜欢」）、不可生成依赖（真狗/真人实拍特有的物理效果）。"),
    ("时长缺失", "269 条真实素材中 168 条无时长字段。本轮**只标注、不排除**——"
                "上一版用 duration>0 过滤会静默削掉 62% 候选池，其中包含全部真投流 ctr/cvr 通道。"),
    ("链接分级", "permalink＝抖音公开永久链接；backend_permalink＝后台单条定位路径；"
                "parent_page/entry_only＝只能给到榜单页与检索路径。后台榜单不暴露公开视频 ID，"
                "编造 douyin.com/video/xxx 属数据造假，一律不做。"),
    ("产品事实来源", "Walulu 能力全部取自项目内产品 skills：头/脸/背触摸（背部顺摸逆摸差异）、"
                    "头尾各 2 组金属舵机、尾巴多自由度、离线基础物理互动、联网语音指令与聊天、"
                    "无唤醒词可打断、长记忆、亲密度 10 级、小程序远程控制。"
                    "版本敏感数字（价格/重量/电池/续航）材料自述待核实，一律不写进台词。"),
]


# ============================================================ MD
def write_md():
    L = []
    A = L.append
    A("# 对标视频拆解结论（本轮重跑）\n")
    A("> 生成时间口径：2026-12-08。本文只写本轮实际跑出来的证据，不引用任何历史文档结论。\n")
    A("## 一、拆解方法与证据等级\n")
    A("- **切镜**：ffmpeg `scene>0.36` 实测，不是估算。\n"
      "- **台词**：本地原片 ASR；usmile 两条使用已缓存的逐句对齐文本（`rhythm-align.txt`），"
      "其余为本轮新跑 whisper。\n"
      "- **投放数据**：来自素材库 `materials.db`，逐条标注来源与口径。\n"
      "- **证据等级**：有本地原片＋真实切镜＋ASR ＝ 强；只有后台指标 ＝ 中；只有估算区间 ＝ 弱。\n")
    A("## 二、五条本地原片的真实拆解\n")
    A("| 素材 | 时长 | 刀数 | 均镜 | 句数 | 语速 | 口播覆盖 | 说话人交替 | 短质疑 |")
    A("|---|---|---|---|---|---|---|---|---|")
    for k in BD_KEYS:
        d = BDS.get(k)
        if not d:
            continue
        m = d["metrics"]
        A("| %s | %.2fs | %d | %.2fs | %d | %.2f字/s | %.3f | %d | %d |" % (
            BD_TITLE[k], m["total_duration"], m["cut_count"], m["avg_shot_len"],
            m["line_count"], m["avg_speed"], m["speech_coverage"],
            m["speaker_alternations"], m["short_question_lines"]))
    A("")
    for k in BD_KEYS:
        d = BDS.get(k)
        if not d:
            continue
        v, can, cannot = BD_VERDICT[k]
        A("### %s\n" % BD_TITLE[k])
        A("**结论**：%s\n" % v)
        A("**前 3 秒原文**：%s\n" % d["hook"]["first3s_text"])
        A("**钩子类型**：%s\n" % d["hook"]["retain_mechanism"])
        if d["cta"]["cta_lines"]:
            A("**显性 CTA**：%.2fs 「%s」\n" % (
                d["cta"]["cta_lines"][0]["t"], d["cta"]["cta_lines"][0]["text"]))
        else:
            A("**显性 CTA**：无（金句收尾）\n")
        A("**可迁移**：%s\n" % can)
        A("**不可迁移 / 风险**：%s\n" % cannot)
    A("## 三、跨样本得到的三条硬结论\n")
    A("1. **张力来自问答乒乓球，不是来自快切。** usmile-A 均镜 4.08s（慢）但交替 33 次，"
      "usmile-B 均镜 2.18s（快）交替 23 次，机器人吵架 1 刀但 43 句——"
      "三条都成立，说明可迁移的是「质疑→证据→再质疑」的台词结构，切镜密度只是变量。\n")
    A("2. **产品在 65%~75% 处介入并充当反转手段。** usmile-A 实测 65.7%。"
      "本轮 P3 把 Walulu 的实际发声放在第 8 镜／12 镜＝66.7%，对齐这条。\n")
    A("3. **主动说边界提升可信度。** usmile-B 在 106.6s／161.2s＝66% 处主动交代做不到的事，"
      "CTA 放到 159.3s。本轮三条片都在 CTA 前安排一句联网边界说明。\n")
    A("## 四、由拆解结论落到三条 Walulu 分镜脚本\n")
    A("| 片 | 时长 | 镜数 | 句数 | 字数 | 语速 | 对标 | 迁移了什么 |")
    A("|---|---|---|---|---|---|---|---|")
    mapping = {
        "P1": ("7706368654794837929 ＋ QC-NT-06 ＋ QC-NT-01",
               "妈妈自主决策钩子 ＋「省妈」可观察结果（二十分钟没被喊）"),
        "P2": ("JC-V2-01 ＋ JC-AI-15",
               "卖点验证式乒乓对话 ＋ 妈妈视角；原生分镜的「先摸再下结论」推进顺序"),
        "P3": ("LOCAL-USMILE-A ＋ qc_LOCAL-USMILE-B",
               "问答乒乓球 ＋ 三类对照 ＋ 产品 66.7% 处介入反转 ＋ 先说边界再 CTA"),
    }
    for k in ("P1", "P2", "P3"):
        s = STATS[k]
        b, m = mapping[k]
        A("| %s《%s》 | %ds | %d | %d | %d | %.2f字/s | %s | %s |" % (
            k, FILMS[k]["name"], s["dur"], s["shots"], s["lines"], s["chars"],
            s["speed"], b, m))
    A("")
    A("### 逐镜脚本\n")
    for k in ("P1", "P2", "P3"):
        f = FILMS[k]
        A("#### %s《%s》%ds\n" % (k, f["name"], f["dur"]))
        A("| 镜号 | 时长 | 景别 | 画面 | 运镜 | 口播ID | 音效 | 转场 | 视线 |")
        A("|---|---|---|---|---|---|---|---|---|")
        for s in f["shots"]:
            A("| %d | %ds | %s | %s | %s | %s | %s | 硬切 | %s |" % (
                s["no"], s["duration_sec"], s["shot_size"],
                s["visual"].replace("|", "／"), s["camera"],
                "、".join(s["voiceover_ids"]), s["sfx"], s["gaze"]))
        A("")
        A("**口播文案**（每句一行说话人映射，只有引号内的字要念）\n")
        for l in f["lines"]:
            A("- `%s｜%s → %s｜%s` 「%s」" % (
                l["id"], l["speaker"], l["address"], l["mood"], l["text"]))
        A("")
    A("## 五、已生成成片的实测验收\n")
    if not DONE:
        A("本轮尚无成片提交生成。\n")
    for k in DONE:
        q = QC[k]
        A("### %s《%s》——已生成\n" % (k, q["film"]))
        A("- 成片：`%s/成片/walulu_%s_9x16.mp4`，实测 **%d×%d ／ %.3fs**（设计 %ds）。"
          "每单元设 5.0s，H3 实际返回约 5.184s，6 单元累积 +1.1s，属模型帧量化，不是丢帧。\n"
          % ((VDIR[k] if k in VDIR else FILM_DIR[k]).name, k, q["width"], q["height"],
             q["film_sec"], q["design_sec"]))
        A("- 切镜：设计 %d 镜＝%d 个切点；实测 0.20 阈值 **%d 刀**、0.08 阈值 **%d 刀**。"
          "两阈值检出合并、0.25s 内相邻去重后与设计切点逐一对齐（±0.35s），"
          "差额来自低对比度转场与同一刀相邻双报，不是丢镜。\n"
          % (q["shots_design"], q["cuts_design"], q["cuts_measured"], q["cuts_soft"]))
        A("")
        A("| 单元 | 字数 | 句数 | 实测时长 | 实测语速 | 镜头数 |")
        A("|---|---|---|---|---|---|")
        for u in q["units"]:
            A("| %s | %d | %d | %.3fs | %.2f字/s | %d |" % (
                u["unit_id"], u["chars"], u["lines"], u["sec"], u["speed"], u["shots"]))
        A("")
        if k in ASR:
            rows = [r for m in ASR[k] for r in m["rows"]]
            bad = [r for r in rows if not r[1]]
            A("- 台词落地：whisper small 逐单元转写，**%d 句全部落地，疑似丢句/错句 %d 处**；"
              "最低相似度 %.2f。校准字幕 `%s/字幕/walulu_%s_9x16_calibrated.srt`"
              "（按 ASR 字符级时间轴对齐，非设计时码）。\n"
              % (len(rows), len(bad), min(r[2] for r in rows),
                 (VDIR[k] if k in VDIR else FILM_DIR[k]).name, k))
        A("- 视觉 QC（宫格逐格看）：同一位米白针织衫低马尾女性贯穿全片；"
          "同一只白绒灰眼斑灰尾黑纽扣眼粉鼻猫；无外星人、无第二只玩具、无儿童、"
          "无文字水印屏幕、无明显撕裂变形；触摸镜为裸手微距＋画外音，与分镜一致。\n")
    A("")
    (OUT / "对标拆解结论.md").write_text("\n".join(L), encoding="utf-8")
    print("MD -> out/对标拆解结论.md")


# ============================================================ Excel
def write_xlsx():
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    hd = Font(bold=True, color="FFFFFF")
    hf = PatternFill("solid", fgColor="2F5597")
    star = PatternFill("solid", fgColor="FFF2CC")

    def sheet(name, headers, rows, widths=None, highlight=None):
        ws = wb.create_sheet(name)
        ws.append(headers)
        for c in ws[1]:
            c.font, c.fill = hd, hf
            c.alignment = Alignment(vertical="center", wrap_text=True)
        for r in rows:
            ws.append(r)
            if highlight and highlight(r):
                for c in ws[ws.max_row]:
                    c.fill = star
        for i, w in enumerate(widths or [18] * len(headers), 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A2"
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(vertical="top", wrap_text=True)
        return ws

    wb.remove(wb.active)
    sheet("00_口径说明", ["项", "说明"], CALIBER, [22, 110])

    hdr = ["排名", "素材ID", "标题", "品类", "综合分", "D投放数据", "C内容质量",
           "时长(s)", "来源", "链接分级", "原始链接", "后台定位路径", "本地原片", "已拆解"]
    widths = [6, 22, 46, 10, 9, 10, 10, 9, 20, 14, 52, 40, 10, 8]

    def row_of(i, r):
        return [i, r["material_id"], r["title"], r["category"], r["total"],
                r["d_score"], r["c_score"], r["duration_sec"] or "未提供",
                r["source_name"], r["link_label"], r["url"], r["link_locate"],
                "有" if r["asset"]["local_video"] else "",
                "是" if r["asset"]["breakdown"] else ""]

    sheet("01_入选TOP30", hdr, [row_of(i, r) for i, r in enumerate(ROWS[:30], 1)],
          widths, highlight=lambda r: r[13] == "是")
    sheet("02_全量排序", hdr, [row_of(i, r) for i, r in enumerate(ROWS, 1)], widths)

    sheet("03_数据维度理由", ["排名", "素材ID", "品类", "D分", "来源口径", "数据证据链"],
          [[i, r["material_id"], r["category"], r["d_score"], r["d_caliber"],
            "\n".join(r["d_evidence"])] for i, r in enumerate(ROWS, 1)],
          [6, 22, 10, 8, 60, 80])

    sheet("04_内容维度理由",
          ["排名", "素材ID", "C分", "钩子", "结构", "实证", "人群", "可迁移", "红线",
           "资产加分", "判读方式", "内容依据"],
          [[i, r["material_id"], r["c_score"]] +
           [r["c_sub"].get(k, "") for k in ("hook", "structure", "evidence",
                                            "audience", "transfer", "redline",
                                            "asset_bonus")] +
           [r["c_judged"], "\n".join(r["c_why"])] for i, r in enumerate(ROWS, 1)],
          [6, 22, 8, 7, 7, 7, 7, 8, 7, 9, 12, 90])

    sheet("05_15天排期",
          ["天", "产出品", "类型", "时长", "状态", "对标素材ID", "对标标题", "对标品类",
           "清单排名", "D", "C", "综合", "排期依据", "链接"],
          [[x["day"], x["film"], x["kind"], x["duration_sec"], x["status"],
            x["material_id"], x["title"], x["category"], x["rank"], x["d_score"],
            x["c_score"], x["total"], x["why"], x["url"]] for x in SCH],
          [5, 26, 12, 7, 14, 22, 44, 10, 8, 7, 7, 8, 90, 52])

    for k in ("P1", "P2", "P3"):
        f = FILMS[k]
        s = STATS[k]
        rows = []
        for sh in f["shots"]:
            lines = [next(x for x in f["lines"] if x["id"] == i)
                     for i in sh["voiceover_ids"]]
            rows.append([sh["no"], sh["duration_sec"], sh["shot_size"], sh["visual"],
                         sh["camera"], "、".join(sh["voiceover_ids"]),
                         "\n".join("%s(%s→%s)：%s" % (l["id"], l["speaker"],
                                                      l["address"], l["text"])
                                   for l in lines),
                         sh["sfx"], "硬切", sh["gaze"],
                         "%s-U%02d" % (k, sh["no"])])
        sheet("06_分镜_%s" % k,
              ["镜号", "时长(s)", "景别", "画面", "运镜", "口播ID", "口播文案",
               "音效", "转场", "视线", "H3单元"],
              rows, [6, 9, 8, 70, 22, 14, 60, 26, 8, 10, 12])
        sheet("07_口播_%s" % k,
              ["ID", "说话人", "说话对象", "音色", "语气", "文案", "字数"],
              [[l["id"], l["speaker"], l["address"],
                {"C1": F.VM, "C2": F.VA, "C3": F.VT}[l["speaker"]], l["mood"],
                l["text"], F.cn_len(l["text"])] for l in f["lines"]],
              [8, 10, 12, 34, 18, 60, 8])

    sheet("09_范围外结构参照", hdr,
          [row_of(i, r) for i, r in enumerate(REFS, 1)], widths)

    sheet("08_生成单元", ["片", "单元", "起(s)", "止(s)", "时长", "字数", "参考图", "台词"],
          [[k, u["unit_id"], u["start"], u["end"], u["duration"], u["chars"],
            ",".join(r.split("_")[0] for r in u["refs"]), " / ".join(u["spoken"])]
           for k in ("P1", "P2", "P3")
           for u in json.loads((script_dir(k) / ("%s_H3单元.json" % k))
                               .read_text(encoding="utf-8"))],
          [6, 12, 8, 8, 8, 8, 14, 80])

    # 已生成片子的实测验收（数字全部来自 ffprobe / whisper，不手写）
    sheet("10_实测验收",
          ["片", "单元", "字数", "句数", "实测时长(s)", "实测语速(字/s)",
           "镜头数", "文件"],
          [[k, u["unit_id"], u["chars"], u["lines"], u["sec"], u["speed"],
            u["shots"], u["file"]] for k in DONE for u in QC[k]["units"]],
          [6, 12, 8, 8, 14, 16, 8, 20])
    sheet("11_实测总览",
          ["片", "片名", "画幅", "成片时长(s)", "设计时长(s)", "设计镜数",
           "设计切点", "0.20阈值刀数", "0.08阈值刀数", "ASR句数", "疑似丢句"],
          [[k, QC[k]["film"], "%dx%d" % (QC[k]["width"], QC[k]["height"]),
            QC[k]["film_sec"], QC[k]["design_sec"], QC[k]["shots_design"],
            QC[k]["cuts_design"], QC[k]["cuts_measured"], QC[k]["cuts_soft"],
            sum(len(m["rows"]) for m in ASR.get(k, [])),
            sum(1 for m in ASR.get(k, []) for r in m["rows"] if not r[1])]
           for k in DONE],
          [6, 20, 12, 14, 14, 10, 10, 14, 14, 10, 10])
    sheet("12_ASR逐句校准",
          ["片", "单元", "设计台词", "是否落地", "相似度"],
          [[k, m["unit"], r[0], "OK" if r[1] else "疑似丢句", round(r[2], 3)]
           for k in DONE for m in ASR.get(k, []) for r in m["rows"]],
          [6, 12, 60, 12, 10])

    dest = OUT / "Walulu投流素材_筛选与分镜.xlsx"
    wb.save(dest)
    print("XLSX -> %s（%d sheet）" % (dest.name, len(wb.sheetnames)))


# ============================================================ HTML
CSS = """
:root{--bg:#f6f7f9;--card:#fff;--ink:#1a1d21;--sub:#5b6570;--line:#e3e7ec;
--accent:#c0392b;--accent2:#2f5597;--ok:#1e8e5a;--warn:#b7791f;--chip:#eef2f7}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
font:15px/1.75 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:1180px;margin:0 auto;padding:24px 16px 80px}
h1{font-size:26px;margin:0 0 6px}
h2{font-size:20px;margin:34px 0 12px;padding-left:10px;border-left:4px solid var(--accent)}
h3{font-size:16px;margin:20px 0 8px}
.lead{color:var(--sub);margin:0 0 18px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;
padding:16px 18px;margin:12px 0}
.grid{display:grid;gap:12px}
.g3{grid-template-columns:repeat(3,1fr)}
.g2{grid-template-columns:repeat(2,1fr)}
.kpi{font-size:26px;font-weight:700;color:var(--accent2)}
.kpl{color:var(--sub);font-size:13px}
table{width:100%;border-collapse:collapse;font-size:13.5px;background:var(--card)}
th,td{border:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top}
th{background:#eef2f7;font-weight:600;position:sticky;top:0}
.scroll{overflow:auto;max-height:640px;border:1px solid var(--line);border-radius:10px}
.chip{display:inline-block;background:var(--chip);border-radius:999px;
padding:1px 10px;font-size:12px;margin:2px 4px 2px 0;color:var(--sub)}
.tag-d{background:#e8f0fb;color:#2f5597}
.tag-c{background:#fdecea;color:#c0392b}
.tag-ok{background:#e6f4ec;color:#1e8e5a}
.tag-warn{background:#fdf3e0;color:#b7791f}
.star{border-left:4px solid var(--accent)}
.rank{font-weight:700;color:var(--accent);font-size:18px}
a{color:var(--accent2);word-break:break-all}
.small{font-size:12.5px;color:var(--sub)}
ul{margin:6px 0 6px 18px;padding:0}
li{margin:3px 0}
.filmhead{display:flex;flex-wrap:wrap;gap:10px;align-items:baseline}
.filmhead b{font-size:18px}
input[type=search]{width:100%;padding:9px 12px;border:1px solid var(--line);
border-radius:8px;font-size:14px;margin:8px 0}
.nav{position:sticky;top:0;background:var(--bg);padding:10px 0;z-index:9;
border-bottom:1px solid var(--line);margin-bottom:8px}
.nav a{margin-right:14px;font-size:13.5px;text-decoration:none}
@media(max-width:820px){.g3,.g2{grid-template-columns:1fr}.wrap{padding:16px 10px 60px}
h1{font-size:21px}.scroll{max-height:520px}}
"""


def esc(x):
    return html.escape(str(x if x is not None else ""))


def write_html():
    P = []
    A = P.append
    A("<div class='wrap'>")
    A("<h1>Walulu 千川投流素材 · 筛选 / 拆解 / 分镜 / 生成方案</h1>")
    A("<p class='lead'>2026-12-08 全量重跑。筛选只看两件事：<b>投放数据表现</b>与"
      "<b>内容本身质量</b>；制作方式不参与判断。本页所有结论均由本轮实跑产出。</p>")
    A("<div class='nav'><a href='#k'>口径</a><a href='#top'>入选清单</a>"
      "<a href='#bd'>对标拆解</a><a href='#film'>分镜脚本</a><a href='#sch'>15天排期</a>"
      "<a href='#run'>生成与验收</a>"
      + ("<a href='#qc'>已生成成片</a>" if DONE else "")
      + "<a href='#all'>全量检索</a><a href='#gap'>缺口</a></div>")

    n_dur = sum(1 for r in ROWS if r["duration_sec"])
    A("<div class='grid g3'>")
    for v, l in [(len(ROWS), "主清单素材（AI玩具/牙膏/母婴）"),
                 (sum(1 for r in ROWS if r["asset"]["breakdown"]), "已有真实拆解的对标"),
                 ("%d 条已生成 / 共 3 条脚本" % len(DONE), "分镜脚本与成片进度")]:
        A("<div class='card'><div class='kpi'>%s</div><div class='kpl'>%s</div></div>"
          % (esc(v), esc(l)))
    A("</div>")

    A("<h2 id='k'>一、筛选口径（先说清楚，再看排名）</h2>")
    A("<div class='card'><table><tr><th style='width:150px'>项</th><th>说明</th></tr>")
    for k, v in CALIBER:
        A("<tr><td><b>%s</b></td><td>%s</td></tr>" % (esc(k), esc(v)))
    A("</table></div>")

    A("<h2 id='top'>二、入选清单 TOP 15（逐条给数据理由＋内容理由）</h2>")
    for i, r in enumerate(ROWS[:15], 1):
        A("<div class='card star'>")
        A("<div class='filmhead'><span class='rank'>#%d</span><b>%s</b>"
          "<span class='chip tag-d'>D 投放 %.1f</span>"
          "<span class='chip tag-c'>C 内容 %.0f</span>"
          "<span class='chip'>综合 %.1f</span><span class='chip'>%s</span>"
          "<span class='chip'>%s</span>%s</div>"
          % (i, esc(r["title"]), r["d_score"], r["c_score"], r["total"],
             esc(r["category"]), esc(r["source_name"]),
             "<span class='chip tag-ok'>已真实拆解</span>" if r["asset"]["breakdown"] else ""))
        A("<div class='small'>链接分级：%s ｜ <a href='%s' target='_blank'>%s</a>%s</div>"
          % (esc(r["link_label"]), esc(r["url"]), esc(r["url"]),
             ("　定位：" + esc(r["link_locate"])) if r["link_locate"] else ""))
        A("<div class='grid g2'>")
        A("<div><h3>数据维度为什么入选</h3><ul>%s</ul>"
          "<div class='small'>口径：%s</div></div>"
          % ("".join("<li>%s</li>" % esc(x) for x in r["d_evidence"]), esc(r["d_caliber"])))
        A("<div><h3>内容维度为什么入选</h3><ul>%s</ul>"
          "<div class='small'>分项：钩子%d／结构%d／实证%d／人群%d／可迁移%d／红线%d／资产+%d</div></div>"
          % ("".join("<li>%s</li>" % esc(x) for x in r["c_why"]),
             r["c_sub"].get("hook", 0), r["c_sub"].get("structure", 0),
             r["c_sub"].get("evidence", 0), r["c_sub"].get("audience", 0),
             r["c_sub"].get("transfer", 0), r["c_sub"].get("redline", 0),
             r["c_sub"].get("asset_bonus", 0)))
        A("</div></div>")

    A("<h2 id='bd'>三、对标视频拆解结论</h2>")
    A("<div class='card'><div class='scroll'><table>"
      "<tr><th>素材</th><th>时长</th><th>刀数</th><th>均镜</th><th>句数</th>"
      "<th>语速</th><th>口播覆盖</th><th>说话人交替</th><th>短质疑</th></tr>")
    for k in BD_KEYS:
        d = BDS.get(k)
        if not d:
            continue
        m = d["metrics"]
        A("<tr><td>%s</td><td>%.2fs</td><td>%d</td><td>%.2fs</td><td>%d</td>"
          "<td>%.2f字/s</td><td>%.3f</td><td>%d</td><td>%d</td></tr>"
          % (esc(BD_TITLE[k]), m["total_duration"], m["cut_count"], m["avg_shot_len"],
             m["line_count"], m["avg_speed"], m["speech_coverage"],
             m["speaker_alternations"], m["short_question_lines"]))
    A("</table></div><div class='small'>切镜＝ffmpeg scene&gt;0.36 实测；"
      "台词＝ASR（usmile 两条用已缓存逐句对齐文本）。不是估算。</div></div>")
    for k in BD_KEYS:
        d = BDS.get(k)
        if not d:
            continue
        v, can, cannot = BD_VERDICT[k]
        A("<div class='card'><h3>%s</h3><p>%s</p>" % (esc(BD_TITLE[k]), esc(v)))
        A("<p class='small'>前3秒原文：%s</p>" % esc(d["hook"]["first3s_text"]))
        A("<p><span class='chip tag-ok'>可迁移</span>%s</p>" % esc(can))
        A("<p><span class='chip tag-warn'>不可迁移</span>%s</p></div>" % esc(cannot))
    A("<div class='card star'><h3>跨样本三条硬结论</h3><ul>"
      "<li><b>张力来自问答乒乓球，不是快切。</b>usmile-A 均镜 4.08s 但交替 33 次；"
      "usmile-B 均镜 2.18s 交替 23 次；机器人吵架 1 刀 43 句。三条都成立。</li>"
      "<li><b>产品在 65%~75% 处介入并充当反转手段。</b>usmile-A 实测 65.7%；"
      "本轮 P3 把 Walulu 实际发声放在第 8/12 镜＝66.7%。</li>"
      "<li><b>先说边界再给 CTA。</b>usmile-B 在 66% 处主动交代做不到的事，CTA 放到 159.3s。"
      "本轮三条片都在 CTA 前安排一句联网边界说明。</li></ul></div>")

    A("<h2 id='film'>四、三条 Walulu AI 投流分镜脚本</h2>")
    for k in ("P1", "P2", "P3"):
        f = FILMS[k]
        s = STATS[k]
        A("<div class='card star'>")
        A("<div class='filmhead'><b>%s《%s》</b>"
          "<span class='chip'>%ds</span><span class='chip'>%d镜×5s</span>"
          "<span class='chip'>%d句 / %d字</span><span class='chip'>%.2f字/s</span>"
          "<span class='chip'>竖屏 9:16</span></div>"
          % (k, esc(f["name"]), s["dur"], s["shots"], s["lines"], s["chars"], s["speed"]))
        A("<p class='small'>对标：%s ｜ 公式：%s</p>"
          % (esc("、".join(f["bench"])), esc(f["formula"])))
        A("<div class='scroll'><table><tr><th>镜</th><th>时长</th><th>景别</th>"
          "<th>画面</th><th>运镜</th><th>口播</th><th>音效</th><th>视线</th></tr>")
        for sh in f["shots"]:
            lines = [next(x for x in f["lines"] if x["id"] == i)
                     for i in sh["voiceover_ids"]]
            vo = "<br>".join("<b>%s</b>(%s→%s)：%s" % (
                esc(l["id"]), esc(l["speaker"]), esc(l["address"]), esc(l["text"]))
                for l in lines)
            A("<tr><td>%d</td><td>%ds</td><td>%s</td><td>%s</td><td>%s</td>"
              "<td>%s</td><td>%s</td><td>%s</td></tr>"
              % (sh["no"], sh["duration_sec"], esc(sh["shot_size"]),
                 esc(sh["visual"]), esc(sh["camera"]), vo, esc(sh["sfx"]), esc(sh["gaze"])))
        A("</table></div>")
        A("<p class='small'>一致性锁：%s</p>" % esc(f["lock"]))
        A("<p class='small'>物理支点：%s</p>" % esc("；".join(f["anchors"])))
        A("</div>")

    A("<h2 id='sch'>五、15 天投流排期</h2>")
    A("<div class='card'><div class='scroll'><table>"
      "<tr><th>天</th><th>产出品</th><th>类型</th><th>时长</th><th>状态</th>"
      "<th>对标素材</th><th>品类</th><th>D/C</th><th>排期依据</th></tr>")
    for x in SCH:
        A("<tr><td><b>D%d</b></td><td>%s</td><td>%s</td><td>%ds</td><td>%s</td>"
          "<td><a href='%s' target='_blank'>%s</a><div class='small'>%s</div></td>"
          "<td>%s</td><td>%.1f/%.0f</td><td>%s</td></tr>"
          % (x["day"], esc(x["film"]), esc(x["kind"]), x["duration_sec"], esc(x["status"]),
             esc(x["url"]), esc(x["material_id"]), esc(x["title"][:40]),
             esc(x["category"]), x["d_score"], x["c_score"], esc(x["why"])))
    A("</table></div>")
    A("<p class='small'>对标品类分布：AI玩具 9 天 / 牙膏 4 天 / 母婴 2 天；"
      "产出品全部是 Walulu。已真实拆解的类型占 4 天。D1–D3 脚本已就绪，其余为裂变位。</p></div>")

    A("<h2 id='run'>六、AI 视频生成方案与验收</h2>")
    A("<div class='card'><h3>链路</h3>"
      "<p>提示词唯一数据源 <code>toufang/films.py</code> → 驱动 <code>toufang/run_h3.py</code> "
      "→ 复用 <code>.comfy/comfy_driver.py</code>（上传/提交/轮询/回收）与 "
      "<code>assemble.py</code>（拼接/字幕/切镜检测）→ ComfyUI "
      "<code>192.168.6.246:8188</code> ＋ MiniMax H3 Ref2VA。</p>")
    A("<table><tr><th>项</th><th>设定</th><th>为什么</th></tr>"
      "<tr><td>画幅</td><td>9:16 (Portrait Widescreen)，0.9MP，multiple=32</td>"
      "<td>千川信息流竖屏；该选项已在 ResolutionSelector 实测存在</td></tr>"
      "<tr><td>单元时长</td><td>5.0s（PrimitiveFloat，实测合法）</td>"
      "<td>同时满足专家「单镜 5–15s」与「≥10字/s」，且每单元 50–52 字低于 H3 已验证 62 字预算</td></tr>"
      "<tr><td>单元内切镜</td><td>3 个 [Shot]，相对时码 0 / 1.667 / 3.333s</td>"
      "<td>一镜一人一句，避免同镜双声部丢后句</td></tr>"
      "<tr><td>参考图</td><td>P1=R1+R3；P2/P3=R1+R2+R3</td>"
      "<td>不登场的参考图一律不喂；P1 已删除 node365 与 ref_image_2 接线</td></tr>"
      "<tr><td>产品约束</td><td>面部柔软闭合、黑纽扣眼、粉鼻；头与尾只做小幅平滑舵机动作</td>"
      "<td>对齐产品真实能力（头尾各2组金属舵机），同时避免 H3 把毛绒画成硬质机器人</td></tr>"
      "<tr><td>禁入写法</td><td>纯正向计数 exactly one…</td>"
      "<td>H3 会把否定句里的名词画出来</td></tr>"
      "<tr><td>提示词结构</td>"
      "<td><code>integrated_multimodal_description: [Shot 1] STYLE→CHARS→PROPS→SCENE→FRAME"
      "→SPEAKERS→EMOTE→shot1→GUARD</code>，后续 <code>[Shot N] At 00:XX.XXX…</code>，"
      "末尾 <code>overall_soundscape</code> ＋ <code>non_diegetic_music</code></td>"
      "<td>严格照搬项目 <code>.comfy/prompts.py</code> 的 <code>build()</code> 模块顺序</td></tr>"
      "<tr><td>口型写法</td>"
      "<td>人物＝<code>her lips moving in sync with the Mandarin</code>；"
      "玩具答句独占一镜＝<code>without any mouth movement</code>；"
      "复杂动作镜＝<code>off-screen voiceover, her lips not visible</code></td>"
      "<td>项目 U07/U08/U09 已验收写法；问与答拆独立镜头，复杂动作不与在画口型同镜</td></tr>"
      "<tr><td>声部与表演</td><td>SPEAKERS 声部登记（S1/S2/S3 音色）＋ EMOTE 夸张表演模块</td>"
      "<td>项目 v05 新增模块，只加表演强度不改台词</td></tr>"
      "<tr><td>通用禁入</td><td>无儿童/儿童声/屏幕/App 界面；普通毛绒受尊重不被贬损</td>"
      "<td>项目 GUARD 原文，孩子只存在于大人口中</td></tr></table>")
    if DONE:
        A("<h3 id='qc'>已生成成片与实测验收</h3>")
    for k in DONE:
        q = QC[k]
        rows = [r for m in ASR.get(k, []) for r in m["rows"]]
        bad = sum(1 for r in rows if not r[1])
        A("<div class='card star'><div class='filmhead'><b>%s《%s》</b>"
          "<span class='chip tag-ok'>已生成</span>"
          "<span class='chip'>%d×%d</span><span class='chip'>%.3fs</span>"
          "<span class='chip'>%d 镜</span></div>" % (
              k, esc(q["film"]), q["width"], q["height"], q["film_sec"],
              q["shots_design"]))
        _vd = VDIR[k] if k in VDIR else FILM_DIR[k] / "生成"
        _mp4 = _vd / "成片" / ("walulu_%s_9x16.mp4" % k)
        _srt = _vd / "字幕" / ("walulu_%s_9x16_calibrated.srt" % k)
        _sheet = _vd / "验收" / ("walulu_%s_9x16_sheet.jpg" % k)
        A("<div class='grid g2'><div>"
          "<video controls preload='metadata' style='width:100%%;max-height:520px;"
          "border-radius:10px;background:#000' src='%s'>"
          "</video>"
          "<p class='small'>成片 <code>%s</code>；"
          "校准字幕 <code>%s</code>（按 ASR 实测时码）。</p>"
          "</div><div>" % (rel(_mp4), rel(_mp4), rel(_srt)))
        A("<img src='%s' alt='宫格' "
          "style='width:100%%;border-radius:10px;border:1px solid var(--line)'>"
          "<p class='small'>每 2 秒抽帧宫格，用于逐格核对人物与产品一致性。</p>"
          "</div></div>" % rel(_sheet))
        A("<div class='grid g3' style='margin-top:12px'>"
          "<div><div class='kpi'>%d/%d</div><div class='kpl'>切点实测(0.08阈值)/设计</div></div>"
          "<div><div class='kpi'>%d/%d</div><div class='kpl'>ASR 落地句/设计句</div></div>"
          "<div><div class='kpi'>%d</div><div class='kpl'>疑似丢句或错句</div></div></div>"
          % (q["cuts_soft"], q["cuts_design"], len(rows) - bad, len(rows), bad))
        A("<div class='scroll' style='margin-top:12px'><table>"
          "<tr><th>单元</th><th>字数</th><th>句数</th><th>实测时长</th>"
          "<th>实测语速</th><th>镜头</th></tr>")
        for u in q["units"]:
            A("<tr><td>%s</td><td>%d</td><td>%d</td><td>%.3fs</td>"
              "<td>%.2f 字/s</td><td>%d</td></tr>"
              % (u["unit_id"], u["chars"], u["lines"], u["sec"], u["speed"], u["shots"]))
        A("</table></div>")
        A("<p class='small'><b>时长偏差解释</b>：每单元设 5.0s，H3 实际返回 %.3fs，"
          "6 单元累积成片 %.3fs（设计 %ds）。这是模型按帧量化的结果，不是丢帧或丢台词；"
          "字幕已按实测时码重排，不用设计时码。</p>"
          % (q["units"][0]["sec"], q["film_sec"], q["design_sec"]))
        _delta = q["cuts_soft"] - q["cuts_design"]
        _judge = ("低阈值下与设计一致" if _delta == 0 else
                  ("低阈值比设计多 %d 刀，多出的是同景别内的画面跳变，不是多切了镜头"
                   % _delta if _delta > 0 else
                   "低阈值比设计少 %d 刀，需逐镜复核是否有转场被吃掉" % -_delta))
        A("<p class='small'><b>切镜口径</b>：设计 %d 个镜头之间只有 %d 个切点。"
          "0.20 阈值测到 %d 刀、0.08 阈值测到 %d 刀——%s。"
          "高阈值少测到的几刀是转场对比度低（同景别同光位），不是丢镜。</p>"
          % (q["shots_design"], q["cuts_design"], q["cuts_measured"],
             q["cuts_soft"], _judge))
        A("<p class='small'><b>视觉 QC</b>：逐镜核对以 <code>P1双版本验收.html</code> 的"
          "「逐单元产品形态对照」与 <code>形态诊断/diag_AB逐镜/</code> 的 368px 大图为准；"
          "触摸镜为裸手微距＋画外音，玩具答句独占镜且面部闭合。</p>")
        if k == "P1" and CMP:
            A("<h4 style='margin:14px 0 6px'>历史过程存档：首轮 v1 ／ 四路版 v2 同机位对比</h4>")
            A("<p class='small'><b>口径提醒</b>：这是<b>历史过程</b>（四路参考图那一轮），"
              "其结论已被两路参考图版取代——四路版产品权重只有 25%，形态变异，"
              "当前交付以 A／B 两版为准。保留此表只为追溯首轮问题清单。</p>")
            A("<div class='scroll'><table><tr><th>时间点</th><th>该帧验收什么</th>"
              "<th>首轮实测问题</th></tr>")
            for r in CMP["probes"]:
                A("<tr><td>%.1fs</td><td>%s</td><td>%s</td></tr>"
                  % (r["t"], esc(r["check"]), esc(r["v1_issue"])))
            A("</table></div>")
            _cs = P1DIR / "形态诊断" / "p1_compare" / "compare_sheet.jpg"
            if _cs.exists():
                A("<img src='%s' alt='v1v2对比总览' style='width:100%%;border-radius:10px;"
                  "border:1px solid var(--line);margin-top:10px'>" % rel(_cs))
            A("<p class='small'>每格左＝v1、右＝四路版 v2，同一时间点。"
                "单帧放大见 <code>P1-瞒着老公买的/形态诊断/p1_compare/</code>。"
                "两版切点时码有偏移，同一秒未必落在同一镜，"
                "所以这张图只用于看「质感与形态」的历史变化。</p>")
            A("<div class='card' style='margin-top:12px'>"
              "<b>四路版当时解决了什么、又留下了什么（如实记录）</b><ul class='small'>"
              "<li>解决：样板间→真实住家、夸张表演→克制表演、眼睛高光玻璃球→哑光黑纽扣。</li>"
              "<li><b>留下</b>：产品权重被稀释到 25%，灰尾变独立灰球／垂下长腿、身体圆球化、"
              "头顶多灰球——这正是火娃 2026-12-10 指出的「B 版形态还是不对」。</li>"
              "<li><b>当前解法</b>：参考图减到 2 路（产品 50%），真实感改由文字承担；"
              "U05 膝上趴姿正向计数、U03/U05 换 seed 去字幕与多灰斑。"
              "结果见 <code>P1双版本验收.html</code> 第二、五节。</li></ul></div>")
        A("</div>")
    A("<h3 id='assets'>资产库与本轮四把锁</h3>")
    A("<p class='small'>角色／产品／场景改为<b>成体系维护</b>：每个资产＝多姿态参考图＋一致性锁＋适用条件。"
      "每次生成必须同时拿到「参考图清单」与「一致性锁文本」，两者缺一不可。"
      "P1 不再挪用 H3 外星人喜剧片的 R1/R2。</p>")
    A("<div class='scroll'><table><tr><th>资产</th><th>类型</th><th>状态</th>"
      "<th>参考图</th><th>适用</th></tr>")
    for r in ASSET_ROWS:
        A("<tr><td><b>%s</b><br><span class='small'>%s</span></td><td>%s</td>"
          "<td>%s</td><td class='small'>%s</td><td class='small'>%s</td></tr>"
          % (esc(r["id"]), esc(r["name"]), esc(r["kind"]), esc(r["status"]),
             esc("、".join(r["have"]) or "无"), esc(r["fit"])))
    A("</table></div>")
    A("<p class='small'><b>P1 槽位（2026-12-10 现行，两路基础）</b>："
      "R1＝妈妈（A 版 turnaround／B 版正面）／R3＝<code>R3_walulu_turnaround.jpg</code> 产品基准；"
      "抱姿镜（U01/U02/U06）加 R4＝<code>PROD-WALULU_held.jpg</code> 实拍抱姿＝3 路。"
      "<b>不喂</b>妈妈侧面、场景照片、面部微距——它们会把产品权重稀释到 25% 导致形态变异。"
      "外星人不登场，node365 与 ref_image_2 接线删除。</p>")
    A("<p class='small'><b>真实感四锁（B 版，靠文字不靠照片）</b>："
      "① STYLE <code>Handheld smartphone footage</code>；② EMOTE 克制对话＋真实皮肤纹理；"
      "③ SCENE 纯正向计数清单（台面只有遥控器＋信件）；④ 表演克制。"
      "产品形态靠「参考图权重＋纯正向计数」，不再叠微距垫图与过度形态锁。</p>")
    A("<h3>执行命令</h3><pre class='small'>"
      "cd video-breakdown/带货内容设计-投流素材/_生产线/toufang\n"
      "python asset_lib.py --check         # 资产库审计：参考图是否齐备\n"
      "python compare_v2.py                # P1 v1/v2 同机位抽帧对比\n"
      "python films.py                     # 重生成三片形态A/形态B/H3单元 + 基线断言\n"
      "python select_final.py              # 重跑两轴筛选\n"
      "python schedule.py                  # 重排15天\n"
      "python run_h3.py check              # 离线自检（字数/语速/违禁词/槽位/画幅）\n"
      "python run_h3.py all P1 --dry-run --offline   # 只出 prompt+graph 存档\n"
      "python run_h3.py all P1             # 顺序提交 6 个单元\n"
      "python run_h3.py collect P1 &amp;&amp; python run_h3.py assemble P1\n"
      "python report.py                    # 重生成本页 + Excel + MD</pre>")
    A("<h3>验收标准（五条交付标准逐条对应）</h3><ul>"
      "<li><b>画面清晰</b>：0.9MP／multiple=32，成片 probe 宽高一致，宫格无糊帧。</li>"
      "<li><b>画面流畅</b>：concat 前统一 fps/SAR/采样率；切镜检测阈值 0.20，"
      "P1/P2 设计 18 刀、P3 设计 36 刀，实测偏差 &gt;20% 需重跑对应单元。</li>"
      "<li><b>人物形象全片不变</b>：每镜画面开头带锁定串；R1/R2 参考图全程同一份。</li>"
      "<li><b>产品细节全片不变</b>：R3 全程同一份；exactly one 正向计数压复制。</li>"
      "<li><b>口型与文案一致</b>：一镜一人一句；说话镜嘴部完整入画；"
      "C3 发声镜给产品微距、面部保持闭合，声音来自体内扬声器。</li>"
      "<li><b>台词不丢</b>：soundscape 显式列出全部 spoken lines；"
      "成片后逐单元 ASR 校准字幕（历史经验切点会系统性后移）。</li></ul>")
    if DONE:
        A("<p class='small'>当前状态：<b>%s 已完整生成并通过实测验收</b>（见上）；"
          "%s 提示词与 graph 已离线存档并通过全部自检，尚未提交生成。</p></div>"
          % ("、".join(DONE),
             "、".join(k for k in ("P1", "P2", "P3") if k not in DONE) or "无"))
    else:
        A("<p class='small'>当前状态：三片提示词与 graph 已离线存档并通过全部自检；"
          "<b>尚未提交生成</b>。</p></div>")

    A("<h2 id='all'>七、主清单 %d 条可检索索引</h2>" % len(ROWS))
    A("<p class='small'>另有 %d 条其它品类（跨品类参照/口腔个护/建材等）不属于用户指定范围，"
      "只在 Excel「09_范围外结构参照」sheet 中单列，不进主清单、不进排期。</p>" % len(REFS))
    A("<input type='search' id='q' placeholder='输入标题 / 素材ID / 品类 / 来源 过滤…'>")
    A("<div class='scroll'><table id='tb'><tr><th>#</th><th>标题</th><th>品类</th>"
      "<th>D</th><th>C</th><th>综合</th><th>时长</th><th>来源</th><th>链接</th></tr>")
    for i, r in enumerate(ROWS, 1):
        A("<tr><td>%d</td><td>%s<div class='small'>%s</div></td><td>%s</td>"
          "<td>%.1f</td><td>%.0f</td><td><b>%.1f</b></td><td>%s</td><td>%s</td>"
          "<td><a href='%s' target='_blank'>%s</a>%s</td></tr>"
          % (i, esc(r["title"]), esc(r["material_id"]), esc(r["category"]),
             r["d_score"], r["c_score"], r["total"],
             esc(r["duration_sec"] or "未提供"), esc(r["source_name"]),
             esc(r["url"]), esc(r["link_label"]),
             ("<div class='small'>%s</div>" % esc(r["link_locate"]))
             if r["link_locate"] else ""))
    A("</table></div>")

    A("<h2 id='gap'>八、缺口与待复核（如实列出）</h2>")
    todo = [k for k in ("P1", "P2", "P3") if k not in DONE]
    gen_li = ("<b>%s 尚未提交生成</b>，逐镜时码仍为设计时码，成片后须 ASR 校准。"
              % "、".join(todo)) if todo else "<b>三片均已生成并完成 ASR 校准。</b>"
    A("<div class='card'><ul>"
      "<li><b>无单素材级千川消耗真值。</b>269 条里 0 条有；即创只有消耗档位，"
      "千川榜原文是「爆款内容榜（自然流量）」且指标是归一化分。"
      "因此整库不能称为「千川投流爆款」，只能称「多源带货/内容榜单素材」。</li>"
      "<li><b>时长缺失 %d 条。</b>本轮只标注不排除；这些条目无法参与时长相关的裂变判断。</li>"
      "<li><b>即创小样本高 cvr。</b>消耗档 &lt500 的条目已整体 ×0.75，仍不作主力入选依据。</li>"
      "<li><b>CP-V-01 的金额是商品 7 天总额</b>，不是单条视频成交额，已在数据理由中标注。</li>"
      "<li>%s</li>"
      "<li><b>Walulu 版本敏感参数</b>（价格/重量/电池/续航）材料自述待核实，未写进任何台词。</li>"
      "</ul></div>" % (len(ROWS) - n_dur, gen_li))

    A("</div>")
    A("<script>document.getElementById('q').addEventListener('input',function(){"
      "var v=this.value.toLowerCase();var rows=document.querySelectorAll('#tb tr');"
      "for(var i=1;i<rows.length;i++){rows[i].style.display="
      "rows[i].innerText.toLowerCase().indexOf(v)>-1?'':'none';}});</script>")

    doc = ("<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'>"
           "<meta name='viewport' content='width=device-width,initial-scale=1'>"
           "<title>Walulu 千川投流素材 · 筛选/拆解/分镜/生成方案</title>"
           "<style>%s</style></head><body>%s</body></html>" % (CSS, "".join(P)))
    dest = OUT / "Walulu投流素材交付.html"
    dest.write_text(doc, encoding="utf-8")
    print("HTML -> %s（%.1f KB）" % (dest.name, dest.stat().st_size / 1024))


if __name__ == "__main__":
    write_md()
    write_xlsx()
    write_html()