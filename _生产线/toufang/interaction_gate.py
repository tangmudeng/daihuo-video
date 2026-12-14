# -*- coding: utf-8 -*-
"""互动镜闸门：自动标出必须用 Walulu 实拍素材的镜头（火娃 2026-12-10 15:29 裁定）。

裁定原文要点：
  「分镜中如果有与产品互动，或需要突出产品的互动玩法，如物理抚摸动作表达等，
    你需要提醒我，我会给你大量的 walulu 互动实拍视频素材给你进行使用
    （避免 AI 视频生成时的不稳定，与 walulu 实物差距大的问题），并进行混剪使用，
    后期合成时，统一所有镜头画面的调色即可。」

因此本模块做三件事：
  1. 扫描分镜，按类别命中互动/产品玩法关键词；
  2. 输出「实拍素材需求清单」（给火娃备料用，写明要拍什么、几秒、什么景别）；
  3. 给出每镜的素材来源建议：AI生成 / 实拍混剪 / 可选实拍·AI兜底。

**这是提醒闸门，不是否决闸门**：命中不等于禁止 AI 生成，而是必须在交付时
显式提醒火娃「这几镜建议用实拍」，由火娃决定。违禁类（屏幕/APP/儿童出镜）
才是硬否决，走 run_h3 check。

用法：
  python interaction_gate.py                 # 扫全部三片，打印清单
  python interaction_gate.py P1              # 只扫指定片
  python interaction_gate.py --json out.json # 另存 JSON
  python interaction_gate.py --md out.md     # 另存 Markdown 清单
  python interaction_gate.py P5 --film-json film.json  # 扫外部片（films schema，如 p5_run emit 产物）

叠画豁免（2026-12-14 P5 角标裁定）：shot.post_overlay 描述后期叠画层（非 H3 生成内容），
单独扫描违禁词；填了 overlay_reason 记豁免不否决，没填理由仍硬否决。
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
import paths as P  # noqa: E402

# ---------------------------------------------------------------- 命中规则
# 每条 = (类别, 正则, 实拍需求描述, 是否强烈建议实拍)
RULES = [
    ("物理触摸", r"摸|抚|顺毛|逆毛|掌心|手背|刮背|指尖触|stroke|palm|pet\b|touch",
     "手部接触产品的全过程：掌心贴头顶顺摸、手背逆毛流刮背，接触点与产品反应同镜", True),
    ("舵机动作反馈", r"抬头|扭头|摆尾|摇尾|尾巴摇|尾巴慢摆|舵机|servo|tail sway|head (lift|tilt|turn)",
     "产品头/尾真实舵机动作：小幅抬头、转向、灰尾左右慢摆，需看清动作幅度与节奏", True),
    ("产品发声对话", r"童声|扬声器|机身喇叭|合成器音色|body speaker|childlike",
     "产品真实发声片段：机身喇叭输出的童声对话，需同期录音（不能后期配音冒充实机）", True),
    ("记忆召回演示", r"记住|记忆|召回|自己提起|上周|记得",
     "跨天记忆召回实机演示：先录入事件、隔日产品主动提起，需可验证的时间证据", True),
    ("抱姿/姿态变化", r"抱起|抱回|托在|横托|放到膝上|膝上|cradle|forearms|held|lap",
     "产品被抱起/横托前臂/放膝上的真实姿态，用于校准 AI 镜的产品形态基准", False),
    ("指令/语音交互", r"指令|叫它|喊它|语音唤醒|口令|command",
     "语音指令触发产品反应的实机片段", True),
    ("情绪/亲密度", r"情绪|亲密度|生气|开心|委屈|撒娇",
     "产品情绪表达实机片段（若该功能已实机验证）", False),
]
# 硬否决（与 GUARD_COMMON 一致）：这些不是"用实拍"，是"根本不能出现"
FORBIDDEN = [
    ("屏幕/APP界面", r"APP|app界面|小程序|手机屏幕|屏幕显示|界面截图|screen|interface"),
    ("儿童出镜", r"孩子出镜|儿童出镜|女儿跑|儿子跑|小孩抱|child in frame"),
]


def scan_shot(fkey, s, lines):
    """返回该镜的命中列表。文本来源＝画面描述＋运镜＋音效＋本镜台词。"""
    txt = " ".join(str(s.get(k, "")) for k in ("visual", "camera", "sfx"))
    said = " ".join(l["text"] for l in lines if l["id"] in s.get("voiceover_ids", []))
    blob = txt + " " + said
    hits = []
    for cat, pat, need, strong in RULES:
        m = re.findall(pat, blob)
        if m:
            hits.append(dict(cat=cat, words=sorted(set(m))[:6], need=need, strong=strong))
    # 产品发声按**说话人**判定，不靠台词关键词：
    # 「先跟它说上半小时」是孩子对猫说，不是猫发声，关键词会误报。
    toy = [l for l in lines
           if l["id"] in s.get("voiceover_ids", []) and l.get("speaker") == "C3"]
    if toy and not any(h["cat"] == "产品发声对话" for h in hits):
        need = next(r[2] for r in RULES if r[0] == "产品发声对话")
        hits.append(dict(cat="产品发声对话", words=[l["id"] for l in toy],
                         need=need, strong=True))
    bad = []
    for cat, pat in FORBIDDEN:
        if re.search(pat, blob):
            bad.append(cat)
    # 叠画豁免层（2026-12-14 P5 角标裁定）：post_overlay 描述的是**后期叠画**而非 H3 生成
    # 内容，单独扫描；命中违禁词但填了 overlay_reason → 记豁免不否决；没填理由 → 硬否决。
    ov = []
    overlay = str(s.get("post_overlay", ""))
    if overlay:
        for cat, pat in FORBIDDEN:
            if re.search(pat, overlay):
                if s.get("overlay_reason"):
                    ov.append(dict(cat=cat, reason=s["overlay_reason"]))
                else:
                    bad.append(cat + "(叠画层缺豁免理由)")
    return hits, bad, said, ov


def source_advice(hits, bad):
    if bad:
        return "硬否决·改脚本", "命中违禁：%s（不是换实拍能解决，必须改写）" % "、".join(bad)
    strong = [h for h in hits if h["strong"]]
    if strong:
        return "建议实拍混剪", "、".join(h["cat"] for h in strong)
    if hits:
        return "可选实拍·AI兜底", "、".join(h["cat"] for h in hits)
    return "可AI生成", ""


def run(keys=None, extra=None):
    import films as F
    out = []
    for f in list(F.FILMS) + list(extra or []):
        if keys and f["key"] not in keys:
            continue
        rows = []
        for s in f["shots"]:
            hits, bad, said, ov = scan_shot(f["key"], s, f["lines"])
            src, why = source_advice(hits, bad)
            rows.append(dict(
                film=f["key"], name=f["name"], shot=s["no"], sec=s["duration_sec"],
                size=s["shot_size"], source=src, why=why,
                cats=[h["cat"] for h in hits], needs=[h["need"] for h in hits if h["strong"]],
                lines=s.get("voiceover_ids", []), said=said,
                forbidden=bad, overlay=s.get("post_overlay", ""), overlay_exempt=ov))
        out.append(dict(film=f["key"], name=f["name"], dur=f["dur"], shots=rows,
                        notes=f.get("notes", []),
                        ruling_overrides=f.get("ruling_overrides", [])))
    return out


def render_md(data):
    L = ["# 实拍素材需求清单（互动镜闸门自动产出）", "",
         "> 依据火娃 2026-12-10 裁定：产品互动/玩法镜头优先用 Walulu 实拍素材混剪，",
         "> 避免 AI 生成不稳定与实物差距大；后期合成统一调色。", ""]
    for film in data:
        need = [r for r in film["shots"] if r["source"] == "建议实拍混剪"]
        ask = [r for r in film["shots"] if r["source"] == "可选实拍·AI兜底"]
        bad = [r for r in film["shots"] if r["forbidden"]]
        L += ["## %s《%s》 %ss／%d镜" % (film["film"], film["name"], film["dur"], len(film["shots"])),
              "", "| 镜 | 秒 | 景别 | 素材来源 | 命中类别 | 台词 |", "|---|---|---|---|---|---|"]
        for r in film["shots"]:
            L.append("| %d | %s | %s | **%s** | %s | %s |" % (
                r["shot"], r["sec"], r["size"], r["source"],
                "、".join(r["cats"]) or "—", "／".join(r["lines"])))
        L.append("")
        if need:
            L += ["**需火娃备料的实拍镜头 %d 个：**" % len(need), ""]
            seen = set()
            for r in need:
                for n in r["needs"]:
                    if n not in seen:
                        seen.add(n)
                        L.append("- [ ] %s" % n)
            L.append("")
            L.append("对应镜号：%s" % "、".join("镜%d(%ss)" % (r["shot"], r["sec"]) for r in need))
            L.append("")
        if ask:
            L.append("待确认镜：%s" % "、".join("镜%d" % r["shot"] for r in ask))
            L.append("")
        if bad:
            L.append("⚠ 硬否决镜：%s —— 必须改脚本，不是换实拍能解决。"
                     % "、".join("镜%d(%s)" % (r["shot"], "、".join(r["forbidden"])) for r in bad))
            L.append("")
        ov = [r for r in film["shots"] if r.get("overlay_exempt")]
        if ov:
            L += ["**叠画豁免层（后期 overlay，非 H3 生成内容）：**", ""]
            for r in ov:
                for o in r["overlay_exempt"]:
                    L.append("- 镜%d %s ｜ 理由：%s" % (r["shot"], o["cat"], o["reason"]))
            L.append("")
        if film.get("ruling_overrides"):
            L += ["**建议实拍镜的改道注记（火娃裁定／设计澄清）：**", ""]
            for o in film["ruling_overrides"]:
                L.append("- 镜%d %s ｜ %s ｜ %s" % (o["shot"], "、".join(o["cats"]),
                                                  o.get("kind", "裁定"), o["reason"]))
            L.append("")
        if film.get("notes"):
            L += ["**本片注记：**", ""] + ["- " + n for n in film["notes"]] + [""]
    L += ["## 混剪与调色（待火娃确认的技术口径）", "",
          "1. 实拍素材到位后先 probe：分辨率／帧率／色彩空间／有无同期声。",
          "2. 画布归一到 AI 出片规格（当前 736×1280、24fps）或统一升到 1080×1920，**需定一个基准**。",
          "3. 调色建议以**实拍素材为色彩基准**（真实住家光），AI 镜向它靠拢，而不是反过来。",
          "4. 产品发声镜必须用实拍同期声，不得用生成童声冒充实机输出。",
          "5. 统一调色后再合成，字幕最后加（画面底部五分之一留白）。", ""]
    return "\n".join(L)


if __name__ == "__main__":
    # 片名过滤参数须排除 --json/--md 的**值**，否则文件名会被当成片名 → 扫 0 片
    argv = sys.argv[1:]
    skip = {i + 1 for i, a in enumerate(argv) if a in ("--json", "--md", "--film-json")}
    args = [a for i, a in enumerate(argv) if i not in skip and not a.startswith("--")]
    extra = []
    for i, a in enumerate(argv):
        if a == "--film-json":
            loaded = json.loads(Path(argv[i + 1]).read_text(encoding="utf-8"))
            extra += loaded if isinstance(loaded, list) else [loaded]
    data = run(args or None, extra=extra)
    if not data:
        print("⚠ 未匹配到任何片（可用片名：%s）" % "、".join(
            f["key"] for f in __import__("films").FILMS))
    for film in data:
        print("=" * 70)
        print("%s《%s》" % (film["film"], film["name"]))
        for r in film["shots"]:
            print("  镜%d %ss %-12s %s" % (r["shot"], r["sec"], r["source"],
                                          "、".join(r["cats"]) or ""))
        n = sum(1 for r in film["shots"] if r["source"] == "建议实拍混剪")
        print("  → 建议实拍混剪 %d 镜" % n)
    for i, a in enumerate(sys.argv):
        if a == "--json":
            Path(sys.argv[i + 1]).write_text(json.dumps(data, ensure_ascii=False, indent=1),
                                             encoding="utf-8")
            print("JSON ->", sys.argv[i + 1])
        if a == "--md":
            Path(sys.argv[i + 1]).write_text(render_md(data), encoding="utf-8")
            print("MD   ->", sys.argv[i + 1])
