# -*- coding: utf-8 -*-
"""
千川爆款素材库 · Walulu 模仿分镜脚本生成
==========================================
对接 breakdown.py 的拆解产物，前期以「模仿」为主：照搬对标视频的叙事结构、
镜头段落与时长分配，产品直接替换为 Walulu；命中红线/专业内容的句子标
「需改写」并给出 Walulu 口径改写方向（remake-playbook.md），不硬套。

复用既有能力：
  - openpyxl 多 sheet 分镜表样式与结构（make_storyboard_integrated_v07.py）
  - .comfy/prompts.py 的 build()/共用模块/WALULU_GUARD/REFS 机制（--emit-h3）
  - rhythm-method.md 的 Walulu 节奏硬指标（节奏对照 sheet）
  - 单元字数预算 62 字/10s（V4 已验证）与 H3 尾帧 0.125s 口径

产物（storyboards/）：
  <素材键>_模仿分镜.xlsx   主分镜表＋对标来源与可复用要素＋节奏对照＋红线口径＋H3单元
  <素材键>_模仿分镜.md     速览报告
  <素材键>_h3_handoff.json 单元划分/台词/参考图建议（--emit-h3 时另出逐单元提示词草稿）

用法:
  python storyboard.py --material-id LOCAL-USMILE-B
  python storyboard.py --breakdown breakdowns/qc_LOCAL-USMILE-B.json --target-duration 141.75 --emit-h3
"""
import json
import re
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
VBD = BASE.parent
sys.path.insert(0, str(BASE))
import lexicon as L            # noqa: E402
import filters as F            # noqa: E402
from store import Store        # noqa: E402

OUT = BASE / "storyboards"
UNIT_CHARS_BUDGET = 62         # V4 已验证预算（字/10s 单元）
UNIT_LEN = 10.0                # H3 生成单元时长档
TAIL = 0.125                   # H3 17n+5 帧网格尾帧（实际 10.125s）

# 原片说话人 → Walulu 演员表（送礼科普片口径：妈妈被科普＋亲手试用，无孩子）
SPEAKER_MAP = {"外星人": "外星人(S2)", "地球人": "妈妈(S1)",
               "妈": "妈妈(S1)", "玩": "Walulu(S3)", "外": "外星人(S2)"}

# 专业内容拍 → Walulu 能力拍（只给方向，不自动编台词）
BEAT_MAP = [
    (["摩擦剂", "砂纸", "釉质", "牙本质", "磨薄"], "一代/二代旧玩具的客观局限（尊重不贬损）：一代给身体、二代给声音，接不住话"),
    (["甘氨酸锌", "生物酶", "爆珠", "专利成分", "硫化物", "发泡剂", "香精", "芬美意"], "Walulu 三大实测能力拍：触摸回应／语音对话／跨次AI记忆（动/聊/记）"),
    (["色渍", "色素", "牙黄", "染黄", "着色剂"], "痛点拍迁移：玩具吃灰、孩子提问没人接（不贬损普通毛绒）"),
    (["认证", "报告", "检测", "红章"], "信任状迁移：国家3C认证 CCC 2025152202058294，认监委可查（证书极特写插页）"),
    (["留香", "美白", "7天", "色阶", "提亮"], "效果承诺改写：只演示实测互动行为，不承诺结果/时长/永久记忆"),
    (["口腔", "黏膜", "牙齿", "牙缝", "刷牙", "牙膏", "牙"], "品类词迁移：口腔护理叙事 → 毛绒陪伴叙事（外观同类、相处体验不同）"),
]


def rewrite_line(text, speaker):
    """模仿改写：照搬/替换/需改写 三档。返回 (draft, mark, note)。"""
    if not text:
        return "", "无台词", "此处只有环境声"
    rl = F.redline_check(text)
    if rl:
        return ("【需改写·%s】%s" % (rl[0]["reason"], rl[0]["rewrite"]),
                "需改写", "红线:%s" % "/".join(r["reason"] for r in rl))
    for words, direction in BEAT_MAP:
        hit = [w for w in words if w in text]
        if hit:
            return ("【需改写·专业内容】%s" % direction, "需改写",
                    "命中:%s" % "/".join(hit[:4]))
    new = text
    for brand in ("Usmile", "usmile", "USMILE", "优 smile"):
        new = new.replace(brand, "Walulu")
    for k in sorted(L.SWAP_MAP, key=len, reverse=True):
        if k in new and k != "普通毛绒":
            new = new.replace(k, L.SWAP_MAP[k])
    if new != text:
        return new, "替换", "品牌/品类词替换，需润色口吻"
    return new, "照搬", "叙事原句保留"


def visual_suggestion(shot, draft, mark):
    func = shot["func"]
    sp = shot.get("speaker") or ""
    if "黄金3秒" in func:
        return ("客厅/玄关钩子位：妈妈包礼物或持旧玩具自语，外星人突现打断（照搬原片开场冲突机制）；"
                "产品未入画或仅旧玩具入画")
    if "痛点场景" in func:
        return ("货架角/收纳箱：一代泰迪、二代发声玩具被尊重地陈列拿起（不贬损）；"
                "妈妈质疑短插话位，台词对象锚定画内玩具")
    if "卖点" in func:
        return ("茶几演示位：恰一只 R3 Walulu 静止（无嘴内心独白），妈妈先问/亲手触摸，"
                "玩具后答；问与答拆独立口型镜（H3硬规则③⑥）")
    if "转化引导" in func:
        return ("茶几收尾位：R6 礼盒/R7 手提袋入画，妈妈对镜头轻 CTA；"
                "冲突收尾可用'你这台给我吧/想得美'机制")
    if "呼吸口" in func:
        return ("情感长镜（刻意慢）：妈妈与 Walulu 的锚点句，中近景静态，撤音乐；"
                "密度差本身就是情绪")
    return ("双人中景反应/过渡位：外星人左三分线、妈妈右三分线，"
            "短质疑→解答乒乓球切点；口型镜静态结果态")


def jb_suggestion(shot):
    d = shot["dur"]
    sp = shot.get("speaker") or ""
    base = ("特写·亚秒闪切" if d < 1.0 else
            "近景/特写·硬切" if d < 2.5 else
            "中近景·硬切或缓推" if d < 4.0 else
            "中近景·静态长镜(呼吸口)")
    if "/" in sp:
        base = "中景双人·正反打"
    if "卖点" in shot["func"]:
        base += "＋产品微距"
    return base


def sfx_suggestion(shot):
    func = shot["func"]
    if "黄金3秒" in func:
        return "环境声＋突发轻响（拍窗/放置），无BGM压对白"
    if "呼吸口" in func:
        return "撤音乐，只留安静房间底噪"
    if "转化引导" in func:
        return "稀疏暖钢琴软回收＋轻微盒袋放置声"
    if "卖点" in func:
        return "稀疏暖钢琴点缀（对白优先）＋绒毛压缩/织物轻响"
    return "安静房间底噪＋轻微织物声（SOUND_BASE 口径）"


def selling_tag(shot, draft):
    hits = [w for w in L.SELL_WORDS if w in (shot["text"] or "")]
    tags = []
    if "痛点场景" in shot["func"]:
        tags.append("痛点")
    if "卖点" in shot["func"]:
        tags.append("卖点")
    if "转化引导" in shot["func"]:
        tags.append("CTA")
    if "黄金3秒" in shot["func"]:
        tags.append("钩子")
    if hits:
        tags.append("词:" + "/".join(hits[:3]))
    return "；".join(tags) or "—"


def group_units(shots, total, segments=None, scale=1.0):
    """按 10s 生成单元分组（H3 时长档），尾帧 0.125s 并入单元末镜。
    字数预算按台词起点归属单元计（一句跨多刀/跨单元不重复计数）。"""
    units = []
    n_units = max(1, int(round(total / UNIT_LEN)))
    for i in range(n_units):
        s, e = i * UNIT_LEN, min((i + 1) * UNIT_LEN, total)
        rows = [sh for sh in shots if sh["s"] < e and sh["e"] > s]
        if not rows:
            continue
        if segments:
            chars = sum(len(seg.get("text") or "") for seg in segments
                        if s <= seg["start"] * scale < e)
        else:
            uniq = list(dict.fromkeys(sh.get("orig_text") or "" for sh in rows))
            chars = sum(len(t) for t in uniq)
        refs = ["R1", "R2"]
        funcs = set(f for sh in rows for f in sh["func"])
        if "痛点场景" in funcs:
            refs += ["R4", "R5"]
        if "卖点" in funcs or "转化引导" in funcs or "呼吸口" in funcs:
            refs.append("R3")
        if "转化引导" in funcs and i == n_units - 1:
            refs += ["R6", "R7"]
        units.append({"unit": "U%02d" % (i + 1), "s": round(s, 3),
                      "e": round(e + (TAIL if i < n_units - 1 else 0), 3),
                      "shots": [sh["no"] for sh in rows], "chars": chars,
                      "over_budget": chars > UNIT_CHARS_BUDGET, "refs": refs,
                      "tail_note": "单元尾帧0.125s并入(H3实际10.125s)" if i < n_units - 1 else ""})
    return units


def emit_h3_drafts(units, shots_by_no, key):
    """复用 .comfy/prompts.py 的 build() 出逐单元提示词草稿（视觉段待精修）。"""
    sys.path.insert(0, str(VBD / ".comfy"))
    import prompts as P
    drafts = {}
    for u in units:
        rows = [shots_by_no[n] for n in u["shots"]]
        en_shots, lines = [], []
        for idx, sh in enumerate(rows):
            draft, mark = sh.get("draft") or "", sh.get("mark")
            sp = SPEAKER_MAP.get(sh.get("speaker") or "", "妈妈(S1)")
            head = "" if idx == 0 else "[Shot %d] At 00:%06.3f, the camera cuts to " % (
                idx + 1, sh["s"] - u["s"])
            if mark in ("照搬", "替换") and draft and not draft.startswith("【"):
                line = draft
                lines.append(line)
                if "外星人" in sp:
                    body = ("a close-up of the silver-gray alien at the left third, his lips moving "
                            "in sync with the Mandarin: <d>[Mandarin Chinese] %s</d>" % line)
                elif "Walulu" in sp:
                    body = ("a close-up of the R3 white plush toy's still mouthless face as its soft "
                            "synthetic inner-monologue voice answers without any mouth movement: "
                            "<d>[Mandarin Chinese] %s</d>" % line)
                else:
                    body = ("a close-up of the woman, her lips moving in sync with the Mandarin: "
                            "<d>[Mandarin Chinese] %s</d>" % line)
            else:
                body = ("a static medium close-up reaction shot, lips closed, no dialogue "
                        "(placeholder for a line that needs rewriting)")
            en_shots.append(head + body + ".")
        scene = P.SC_TABLE if any("卖点" in sh["func"] for sh in rows) else P.SC_LIVING
        props = "walulu" if "R3" in u["refs"] else ("gen12" if "R4" in u["refs"] else "none")
        sound = ("Quiet room tone underneath with %d spoken Mandarin lines: %s. "
                 "No other voices." % (len(lines), "; ".join(lines))) if lines else P.SOUND_BASE
        text = P.build(en_shots, scene=scene, props=props,
                       walulu_guard=("R3" in u["refs"]), soundscape=sound)
        drafts[u["unit"]] = {
            "prompt_draft": text, "duration": UNIT_LEN, "refs": u["refs"],
            "status": "草稿：视觉段需按 .comfy/prompts.py 惯例精修（H3硬规则①-⑥），精修后交 comfy_driver.py unit %s" % u["unit"],
        }
    return drafts


# ----------------------------------------------------------------------------
# xlsx（样式复用 make_storyboard_integrated_v07.py）
# ----------------------------------------------------------------------------
def write_xlsx(dest, rows, units, bd, record, scale):
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter
    HDR_FILL = PatternFill("solid", fgColor="1F4E5F")
    HDR_FONT = Font(color="FFFFFF", bold=True, size=11)
    WRAP = Alignment(wrap_text=True, vertical="top")
    THIN = Border(*[Side(style="thin", color="BBBBBB")] * 4)
    REWRITE_FILL = PatternFill("solid", fgColor="FCE4D6")   # 需改写=橙
    SWAP_FILL = PatternFill("solid", fgColor="FFF2CC")      # 替换=黄
    KEEP_FILL = PatternFill("solid", fgColor="E2EFDA")      # 照搬=绿

    def style_header(ws, ncol):
        for c in range(1, ncol + 1):
            cell = ws.cell(row=1, column=c)
            cell.fill, cell.font, cell.alignment, cell.border = HDR_FILL, HDR_FONT, WRAP, THIN
        ws.freeze_panes = "A2"

    def widths(ws, ww):
        for i, w in enumerate(ww, 1):
            ws.column_dimensions[get_column_letter(i)].width = w

    def body_wrap(ws):
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment, cell.border = WRAP, THIN

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "模仿主分镜"
    H = ["镜号", "成片起(s)", "成片止(s)", "时长(s)", "画面描述(Walulu建议)", "景别/运镜",
         "口播/字幕(Walulu改写稿)", "原片口播(对标)", "音效或BGM", "卖点标注",
         "说话人", "功能标签", "改写标记", "备注"]
    ws.append(H)
    for sh in rows:
        ws.append([sh["no"], sh["s"], sh["e"], sh["dur"], sh["visual"], sh["jb"],
                   sh["draft"], sh["orig_text"], sh["sfx"], sh["sell"],
                   SPEAKER_MAP.get(sh.get("speaker") or "", sh.get("speaker") or "待定"),
                   "/".join(sh["func"]), sh["mark"], sh["note"]])
    style_header(ws, len(H))
    widths(ws, [6, 9, 9, 8, 46, 18, 44, 44, 26, 18, 12, 14, 10, 30])
    body_wrap(ws)
    for r in range(2, ws.max_row + 1):
        mark = ws.cell(row=r, column=13).value
        fill = REWRITE_FILL if mark == "需改写" else SWAP_FILL if mark == "替换" else KEEP_FILL if mark == "照搬" else None
        if fill:
            for c in range(1, len(H) + 1):
                ws.cell(row=r, column=c).fill = fill

    ws = wb.create_sheet("对标来源与可复用要素")
    rec = record or {}
    info = [
        ["项", "内容"],
        ["素材键", bd["key"]],
        ["标题", rec.get("title") or bd.get("video")],
        ["链接", rec.get("url") or "（本地文件）"],
        ["作者", rec.get("author")], ["投放品类", rec.get("category")],
        ["时长(s)", rec.get("duration_sec") or bd["duration"]],
        ["点赞/评论/分享", "%s / %s / %s" % (rec.get("likes"), rec.get("comments"), rec.get("shares"))],
        ["CTR/CVR/ROI", "%s / %s / %s" % (rec.get("ctr"), rec.get("cvr"), rec.get("roi"))],
        ["榜单名次/热度", "%s / %s" % (rec.get("rank_pos"), rec.get("rank_heat"))],
        ["来源", rec.get("source")], ["数据缺失项", rec.get("data_quality")],
        ["数据判读", bd["data_verdict"]],
        ["钩子类型", bd["reusable"]["hook_type"]],
        ["结构链路", bd["reusable"]["structure_chain"]],
        ["问答乒乓球", "短质疑%d句/交替%d次" % (bd["reusable"]["pingpong"]["short_lines"],
                                              bd["reusable"]["pingpong"]["alternations"])],
        ["呼吸口", ", ".join("%.1f-%.1fs" % (b["s"], b["e"]) for b in bd["reusable"]["breathing_shots"])],
        ["信任状", "/".join(bd["reusable"]["trust_markers"]) or "未见"],
        ["CTA风格", bd["reusable"]["cta_style"]],
        ["时长缩放", "×%.4f（原片%.2fs→本片%.2fs）" % (scale, bd["duration"], bd["duration"] * scale)],
        ["模仿策略", "前期照搬叙事结构/镜头段落/时长分配；产品替换为Walulu；红线与专业内容句标'需改写'并给方向"],
    ]
    for r in info:
        ws.append(r)
    style_header(ws, 2)
    widths(ws, [20, 110])
    body_wrap(ws)

    ws = wb.create_sheet("节奏对照")
    m = bd["metrics"]
    rr = [["指标", "原片实测", "Walulu目标(rhythm-method)", "判定"],
          ["平均镜长", m["avg_shot_len"], "2.0-2.4s", "模仿保留原片密度"],
          ["每句旁白跨刀", m["avg_cuts_per_line"], "≥2，关键句4-6", "一句跨多刀用<scenetrans>"],
          ["每刀承载字数", m["chars_per_cut"], "10-13字", "超13字的刀拆镜或补画面"],
          ["平均语速", m["avg_speed"], "5.2-5.6字/s", "质疑插话7-9字/s"],
          ["呼吸口", len(m["breathing_shots"]), "2处4-5s长镜", "情绪最高点刻意慢镜"],
          ["卖点段密度", bd["selling"]["sell_shot_density"], "全片最密1.3-1.6s/镜", "卖点段切得更碎"],
          ["单元字数预算", "—", "≤62字/10s(V4已验证)", "见H3单元sheet超预算标记"]]
    for r in rr:
        ws.append(r)
    style_header(ws, 4)
    widths(ws, [18, 16, 30, 34])
    body_wrap(ws)

    ws = wb.create_sheet("红线与Walulu口径")
    rr = [["类型", "内容", "处置"]]
    for rl in bd["redlines"]:
        rr.append(["原片红线", "%s（命中:%s）" % (rl["reason"], "/".join(rl["words"])), rl["rewrite"]])
    for k, v in L.WALULU.items():
        rr.append(["产品口径", k, str(v)])
    rr += [["硬红线", "不价格战/不比价", "主冲突='外观同类、相处体验不同'"],
           ["硬红线", "尊重普通毛绒", "不贬损、不写'抱完就忘'，好抱与情感价值被承认"],
           ["硬红线", "无孩子出镜/无童声", "孩子只存在于大人口述；妈妈是被科普者＋亲手试用者"],
           ["硬红线", "无嘴内心独白", "WALULU_GUARD：不张嘴/不发光/不眨眼/不动肢体，台词走S3合成音"],
           ["硬红线", "功效不承诺", "不写医疗/成绩/替代家长/永久记忆；功能以实测为准"]]
    for r in rr:
        ws.append(r)
    style_header(ws, 3)
    widths(ws, [12, 60, 60])
    body_wrap(ws)

    ws = wb.create_sheet("H3单元划分")
    H5 = ["单元", "起(s)", "止(s)", "镜号", "台词字数(原片)", "超62字预算", "参考图建议", "备注"]
    ws.append(H5)
    for u in units:
        ws.append([u["unit"], u["s"], u["e"], ",".join(str(n) for n in u["shots"]),
                   u["chars"], "★超预算" if u["over_budget"] else "",
                   "/".join(u["refs"]), u.get("tail_note", "")])
    style_header(ws, len(H5))
    widths(ws, [8, 9, 9, 24, 14, 12, 20, 34])
    body_wrap(ws)
    for r in range(2, ws.max_row + 1):
        if ws.cell(row=r, column=6).value:
            for c in range(1, len(H5) + 1):
                ws.cell(row=r, column=c).fill = REWRITE_FILL

    Path(dest).parent.mkdir(parents=True, exist_ok=True)
    wb.save(dest)


def render_md(rows, units, bd, record, scale, xlsx_name):
    rec = record or {}
    md = ["# Walulu 模仿分镜脚本｜对标：%s\n" % (rec.get("title") or bd["key"])]
    md.append("**素材键** %s｜**链接** %s｜**来源** %s" % (
        bd["key"], rec.get("url") or "本地文件", rec.get("source") or "—"))
    md.append("**模仿策略**：照搬原片叙事结构/镜头段落/时长分配（缩放×%.4f），产品替换为 Walulu；"
              "红线与专业内容句标「需改写」并给 Walulu 口径方向。完整表格见 `%s`。\n" % (scale, xlsx_name))
    n_keep = sum(1 for r in rows if r["mark"] == "照搬")
    n_swap = sum(1 for r in rows if r["mark"] == "替换")
    n_rw = sum(1 for r in rows if r["mark"] == "需改写")
    md.append("**改写统计**：照搬 %d 镜／替换 %d 镜／需改写 %d 镜（绿/黄/橙）。\n" % (n_keep, n_swap, n_rw))
    md.append("\n## 一、对标来源与可复用爆款要素\n")
    md.append("- 钩子类型：%s" % bd["reusable"]["hook_type"])
    md.append("- 结构链路：%s" % bd["reusable"]["structure_chain"])
    md.append("- 节奏指标：均镜 %ss／每句跨 %s 刀／每刀 %s 字／语速 %s 字/s" % (
        bd["metrics"]["avg_shot_len"], bd["metrics"]["avg_cuts_per_line"],
        bd["metrics"]["chars_per_cut"], bd["metrics"]["avg_speed"]))
    md.append("- 问答乒乓球：短质疑 %d 句／说话人交替 %d 次（模仿时保留质疑→解答对）" % (
        bd["reusable"]["pingpong"]["short_lines"], bd["reusable"]["pingpong"]["alternations"]))
    md.append("- 呼吸口：%s" % ", ".join("%.1f-%.1fs" % (b["s"], b["e"]) for b in bd["reusable"]["breathing_shots"]))
    md.append("- 数据判读：%s\n" % bd["data_verdict"])
    md.append("\n## 二、逐镜分镜速览\n")
    md.append("| 镜 | 时码 | 时长 | 景别/运镜 | 口播(Walulu稿) | 卖点 | 标记 |")
    md.append("|---|---|---|---|---|---|---|")
    for sh in rows:
        md.append("| %d | %.2f-%.2f | %.2f | %s | %s | %s | %s |" % (
            sh["no"], sh["s"], sh["e"], sh["dur"], sh["jb"],
            (sh["draft"] or "—").replace("|", "/")[:60], sh["sell"].replace("|", "/"), sh["mark"]))
    md.append("\n## 三、H3 生成单元划分（10s 档）\n")
    md.append("| 单元 | 时码 | 镜号 | 字数 | 参考图 | 预算 |")
    md.append("|---|---|---|---|---|---|")
    for u in units:
        md.append("| %s | %.2f-%.2f | %s | %d | %s | %s |" % (
            u["unit"], u["s"], u["e"], ",".join(map(str, u["shots"])), u["chars"],
            "/".join(u["refs"]), "★超62字" if u["over_budget"] else "OK"))
    md.append("\n## 四、红线与口径（模仿边界）\n")
    for rl in bd["redlines"]:
        md.append("- 原片命中「%s」→ %s" % (rl["reason"], rl["rewrite"]))
    md.append("- 不价格战、尊重普通毛绒、无孩子出镜、Walulu 无嘴内心独白、功效不承诺（remake-playbook.md）。")
    md.append("- 「需改写」句只给方向不自动编台词；台词定稿后按 .comfy/prompts.py 惯例精修英文视觉段，"
              "再交 comfy_driver.py 生成、assemble.py 合成。")
    return "\n".join(md)


def run(material_id=None, breakdown_file=None, target_duration=None, emit_h3=False):
    store = Store()
    if breakdown_file:
        bd = json.loads(Path(breakdown_file).read_text(encoding="utf-8"))
    elif material_id:
        safe = re.sub(r"[^0-9A-Za-z_\-]", "_", material_id)
        cand = OUT.parent / "breakdowns" / ("%s.json" % safe)
        if not cand.exists():
            rec = store.find(material_id)
            if rec:
                safe = re.sub(r"[^0-9A-Za-z_\-]", "_", rec["dedup_key"])
                cand = OUT.parent / "breakdowns" / ("%s.json" % safe)
        if not cand.exists():
            print("未找到拆解产物，请先运行 breakdown.py（%s）" % material_id)
            store.close()
            return 1
        bd = json.loads(cand.read_text(encoding="utf-8"))
    else:
        print("需要 --material-id 或 --breakdown")
        store.close()
        return 1

    record = bd.get("material") or (store.find(material_id) if material_id else None)
    scale = (float(target_duration) / bd["duration"]) if target_duration else 1.0
    rows = []
    for sh in bd["shots"]:
        draft, mark, note = rewrite_line(sh["text"], sh.get("speaker"))
        row = dict(sh)
        row["s"] = round(sh["s"] * scale, 3)
        row["e"] = round(sh["e"] * scale, 3)
        row["dur"] = round((sh["e"] - sh["s"]) * scale, 3)
        row["orig_text"] = sh["text"]
        row["draft"], row["mark"], row["note"] = draft, mark, note
        row["visual"] = visual_suggestion(sh, draft, mark)
        row["jb"] = jb_suggestion(row)
        row["sfx"] = sfx_suggestion(sh)
        row["sell"] = selling_tag(sh, draft)
        rows.append(row)
    total = round(bd["duration"] * scale, 3)
    units = group_units(rows, total, segments=bd.get("segments"), scale=scale)
    shots_by_no = {r["no"]: r for r in rows}

    safe = re.sub(r"[^0-9A-Za-z_\-]", "_", bd["key"])
    OUT.mkdir(parents=True, exist_ok=True)
    xlsx = OUT / ("%s_模仿分镜.xlsx" % safe)
    write_xlsx(xlsx, rows, units, bd, record, scale)
    md = OUT / ("%s_模仿分镜.md" % safe)
    md.write_text(render_md(rows, units, bd, record, scale, xlsx.name), encoding="utf-8")

    handoff = {"key": bd["key"], "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
               "scale": scale, "total_duration": total,
               "benchmark": {"title": (record or {}).get("title"),
                             "url": (record or {}).get("url"),
                             "reusable": bd["reusable"]},
               "units": units, "shots": rows,
               "next_step": "台词定稿→.comfy/prompts.py 精修→comfy_driver.py unit/all→assemble.py 合成"}
    if emit_h3:
        drafts = emit_h3_drafts(units, shots_by_no, bd["key"])
        handoff["h3_drafts"] = drafts
        ddir = OUT / ("%s_h3" % safe)
        ddir.mkdir(parents=True, exist_ok=True)
        for uid, d in drafts.items():
            (ddir / ("%s_prompt_draft.txt" % uid)).write_text(d["prompt_draft"], encoding="utf-8")
    hp = OUT / ("%s_h3_handoff.json" % safe)
    hp.write_text(json.dumps(handoff, ensure_ascii=False, indent=1), encoding="utf-8")
    store.close()

    n_rw = sum(1 for r in rows if r["mark"] == "需改写")
    over = [u["unit"] for u in units if u["over_budget"]]
    print("分镜生成 -> %s / %s / %s" % (xlsx.name, md.name, hp.name))
    print("  %d 镜 | %.2fs | %d 单元 | 需改写 %d 镜 | 超预算单元 %s" % (
        len(rows), total, len(units), n_rw, ",".join(over) or "无"))
    if emit_h3:
        print("  H3 提示词草稿 %d 份（视觉段待精修，不自动提交生成）" % len(units))
    return 0


def main():
    args = sys.argv[1:]
    def opt(name, default=None):
        if name in args:
            i = args.index(name)
            if i + 1 < len(args):
                return args[i + 1]
        return default
    if not args or "--help" in args:
        print(__doc__)
        return 1
    return run(material_id=opt("--material-id"), breakdown_file=opt("--breakdown"),
               target_duration=opt("--target-duration"), emit_h3="--emit-h3" in args)


if __name__ == "__main__":
    sys.exit(main())
