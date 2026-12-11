# -*- coding: utf-8 -*-
"""Walulu 实拍素材库：登记 → 抽帧 → 打标 → 按分镜选片（火娃 2026-12-10 17:14 裁定）。

分工：**火娃只负责把实拍文件丢进 `_实拍素材/原始/`**，登记/抽帧/打标/选片由 agent 做。
这样避免「按分镜提需求→火娃不知道给什么」的来回：库先建起来，分镜定了直接选片，
缺的镜头再出「补拍清单」，火娃照着补即可。

目录：
  _实拍素材/原始/      火娃丢进来的文件（文件名随意，平铺）
  _实拍素材/抽帧/      自动抽帧（每条 3 帧：10%/50%/90%），供 agent 看图标标签
  _实拍素材/索引.json  自动 probe 结果（重扫会更新，不含人工标签）
  _实拍素材/标签.json  agent 打的标签（与索引分离，重扫不丢）
  _实拍素材/选片单/    按分镜产出的选片单与补拍清单

用法：
  python live_lib.py scan [--dir 路径]     # 登记＋抽帧（默认扫 _实拍素材/原始/）
  python live_lib.py list                  # 打印库清单与打标状态
  python live_lib.py label <id> --cats 物理触摸,舵机动作反馈 --size 近景 \
         --cam 侧向 --in 1.2 --out 4.8 --sound "产品童声对话" --form ok --note "..."
  python live_lib.py match P1              # 结合互动镜闸门出选片单＋补拍清单
"""
import json
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
import paths as P  # noqa: E402

LIVE = P.LINE / "_实拍素材"
RAW = LIVE / "原始"
FRAMES = LIVE / "抽帧"
IDX = LIVE / "索引.json"
TAGS = LIVE / "标签.json"
PICKS = LIVE / "选片单"
EXTS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}

# 与 interaction_gate 的七类保持一致
CATS = ["物理触摸", "舵机动作反馈", "产品发声对话", "记忆召回演示",
        "抱姿/姿态变化", "指令/语音交互", "情绪/亲密度"]

# 类别级的额外用法说明（写进选片单，火娃照着给素材即可）
EXTRA = {
    "产品发声对话":
        "**画面可以只拍产品**（不必有真人脸）：我把它当插入镜，与 AI 人物倾听镜对切。"
        "若实机真说的那句与脚本台词不一致，我按实机原话改写该句（保持单句≤20字、字数±10%），"
        "不拿生成童声冒充实机输出。",
    "记忆召回演示":
        "**要给两段**：录入当天一段＋隔日产品主动提起一段。跨天证据用衣着/光线/桌面物件变化体现，"
        "**不要给手机或 APP 截图**（屏幕界面是硬否决，会被判改脚本）。",
    "物理触摸":
        "顺摸与逆摸**各给一段**（背部顺摸/逆摸反应不同，是官方卖点）；"
        "手与接触点、产品反应必须在同一帧里看得见。",
    "舵机动作反馈":
        "摇头与摆尾**各给一段**，固定机位、别跟拍，我要看清动作幅度与节奏用来对齐 AI 镜。",
    "指令/语音交互":
        "给「说指令→产品反应」的完整一条，中间别剪断；指令原声保留。",
    "抱姿/姿态变化":
        "这类镜 AI 已能稳定生成，你的素材我只用来**核对产品形态基准**，不必专门补拍。",
}

# 部分缺口时写进补拍清单 A 的类别级需求（与 EXTRA 同源，简版）
NEED_TXT = {
    "物理触摸": "背部顺摸/逆摸各一段，手与接触点、产品反应同镜同帧",
    "舵机动作反馈": "摇头/摆尾各一段固定机位，看清幅度与节奏",
    "产品发声对话": "产品喵星语/童声同期声一条（画面可只拍产品），不得后期配音",
    "记忆召回演示": "跨天记忆召回实机演示：先录入事件、隔日产品主动提起，需可验证的时间证据（不得给屏幕截图）",
    "指令/语音交互": "说指令→产品执行完整一条不剪断，指令原声保留",
    "情绪/亲密度": "触摸触发具体情绪动作一种（轻松/得意/害怕/惊喜/委屈等），同期声保留",
    "抱姿/姿态变化": "真实抱姿一段（仅形态校准，可不补）",
}


# 互动类别 → 期望的画面用途（选片排序用：用途对口的排前面）
ROLE_PRI = {
    "物理触摸": ("触摸互动镜",),
    "舵机动作反馈": ("舵机动作镜", "舵机幅度校准/产品特写插入"),
    "产品发声对话": ("产品发声实证插入镜",),
    "记忆召回演示": ("记忆召回镜",),
    "抱姿/姿态变化": ("抱姿/形态校准镜",),
    "指令/语音交互": ("指令交互镜",),
    "情绪/亲密度": ("触摸互动镜", "舵机动作镜"),
    "送礼/开箱": ("送礼仪式/开箱镜",),
}


def sh(cmd, cwd=None):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", cwd=cwd)


def probe(p):
    r = sh(["ffprobe", "-v", "quiet", "-print_format", "json",
            "-show_format", "-show_streams", str(p)])
    if r.returncode != 0:
        return None
    d = json.loads(r.stdout)
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    num, _, den = (v.get("r_frame_rate") or "0/1").partition("/")
    fps = round(float(num) / float(den or 1), 3) if float(den or 1) else 0
    return dict(
        duration=round(float(d.get("format", {}).get("duration", 0)), 3),
        width=v.get("width"), height=v.get("height"), fps=fps,
        vcodec=v.get("codec_name"),
        has_audio=a is not None,
        acodec=(a or {}).get("codec_name"),
        channels=(a or {}).get("channels"),
        sample_rate=(a or {}).get("sample_rate"),
        size_mb=round(int(d.get("format", {}).get("size", 0)) / 1048576, 2))


def sid(p, root=None):
    """素材 ID＝文件名主干；子目录内的加目录前缀（动作/带背景音），避免跨目录重名。"""
    root = Path(root) if root else RAW
    try:
        rel = Path(p).resolve().relative_to(root.resolve())
    except ValueError:
        rel = Path(p.name)
    if len(rel.parts) > 1:
        return "%s_%s" % (rel.parts[0], Path(p).stem)
    return Path(p).stem


def group_of(p, root=None):
    """分组＝原始下的一级子目录名；根目录为「主库」。"""
    root = Path(root) if root else RAW
    try:
        rel = Path(p).resolve().relative_to(root.resolve())
    except ValueError:
        return "主库"
    return rel.parts[0] if len(rel.parts) > 1 else "主库"


def load(p, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def scan(src=None):
    src = Path(src) if src else RAW
    for d in (RAW, FRAMES, PICKS):
        d.mkdir(parents=True, exist_ok=True)
    files = sorted([p for p in src.rglob("*") if p.is_file() and p.suffix.lower() in EXTS])
    idx = load(IDX, {})
    new = 0
    for p in files:
        k = sid(p, src)
        grp = group_of(p, src)
        info = probe(p)
        if not info:
            print("  [跳过] probe 失败：%s" % p.name)
            continue
        info.update(id=k, file=str(p), name=p.name, group=grp)
        # 抽帧：主库/带背景音 3 帧（10/50/90%）；动作组 6 帧（看动作序列）
        fracs = ([("a", .08), ("b", .24), ("c", .40), ("d", .56), ("e", .72), ("f", .88)]
                 if grp == "动作" else [("a", .1), ("b", .5), ("c", .9)])
        fr = []
        for tag, frac in fracs:
            out = FRAMES / ("%s_%s.jpg" % (k, tag))
            if not out.exists():
                t = max(0.0, info["duration"] * frac)
                sh(["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % t, "-i", str(p),
                    "-frames:v", "1", "-vf", "scale=540:-2", "-q:v", "3", str(out)])
            if out.exists():
                fr.append(str(out))
        info["frames"] = fr
        idx[k] = info
        new += 1
        print("  [登记] %-28s %6ss %5sx%-5s %5sfps 声音:%s  组:%s" % (
            k, info["duration"], info["width"], info["height"], info["fps"],
            "有" if info["has_audio"] else "无", grp), flush=True)
    IDX.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
    print("索引 -> %s（本次 %d 条，库内共 %d 条）" % (IDX, new, len(idx)))
    un = [k for k in idx if k not in load(TAGS, {})]
    if un:
        print("待打标 %d 条：%s" % (len(un), "、".join(un[:12])))
        print("抽帧在 %s，agent 看图标标签后用 label 子命令写入。" % FRAMES)
    return idx


def label(args):
    if not args:
        print("用法：label <id> --cats 类别1,类别2 [--size 景别] [--cam 机位] "
              "[--in 起秒] [--out 止秒] [--sound 声音内容] [--form ok|bad] [--note 备注]")
        return
    k = args[0]
    idx = load(IDX, {})
    if k not in idx:
        print("库内无此 id：%s（现有：%s）" % (k, "、".join(list(idx)[:20])))
        return
    opt = {}
    for i, a in enumerate(args):
        if a.startswith("--") and i + 1 < len(args):
            opt[a[2:]] = args[i + 1]
    tags = load(TAGS, {})
    t = tags.get(k, {})
    if "cats" in opt:
        cs = [c.strip() for c in opt["cats"].split(",") if c.strip()]
        bad = [c for c in cs if c not in CATS]
        if bad:
            print("⚠ 未知类别 %s（可用：%s）" % (bad, "、".join(CATS)))
        t["cats"] = cs
    for f in ("plays", "forbidden"):
        if f in opt:
            t[f] = [x.strip() for x in opt[f].split(",") if x.strip()]
    for f in ("size", "cam", "sound", "form", "note", "audio_grade", "role", "verdict"):
        if f in opt:
            t[f] = opt[f]
    for f in ("in", "out"):
        if f in opt:
            t[f] = float(opt[f])
    if "in" in t and "out" in t:
        t["usable_sec"] = round(t["out"] - t["in"], 3)
    t["labeled"] = True
    tags[k] = t
    TAGS.write_text(json.dumps(tags, ensure_ascii=False, indent=1), encoding="utf-8")
    print("已打标 %s：%s" % (k, json.dumps(t, ensure_ascii=False)))


def apply(path):
    """批量写入验收标签：JSON 为 {id: {字段...}}，逐条 merge，自动算 usable_sec。

    逐条 CLI 打标 157 次太慢，验收结论用本命令一次落盘。
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    tags = load(TAGS, {})
    idx = load(IDX, {})
    n, miss = 0, []
    for k, t in data.items():
        if k not in idx:
            miss.append(k)
            continue
        cur = tags.get(k, {})
        cur.update(t)
        if "in" in cur and "out" in cur:
            cur["usable_sec"] = round(float(cur["out"]) - float(cur["in"]), 3)
        cur["labeled"] = True
        tags[k] = cur
        n += 1
    TAGS.write_text(json.dumps(tags, ensure_ascii=False, indent=1), encoding="utf-8")
    print("批量打标 %d 条，库内已打标 %d/%d。" % (n, len(tags), len(idx)))
    if miss:
        print("⚠ 索引中不存在的 id：%s" % "、".join(miss))


def lst():
    idx, tags = load(IDX, {}), load(TAGS, {})
    if not idx:
        print("库为空。把实拍文件丢进 %s 后跑 scan。" % RAW)
        return
    print("%-22s %7s %11s %6s %5s %s" % ("ID", "秒", "分辨率", "fps", "声音", "标签"))
    for k, v in idx.items():
        t = tags.get(k)
        lab = ("、".join(t.get("cats", [])) or "已标未分类") if t else "**待打标**"
        print("%-22s %7s %5sx%-5s %6s %5s %s" % (
            k, v["duration"], v["width"], v["height"], v["fps"],
            "有" if v["has_audio"] else "无", lab))
    print("共 %d 条，已打标 %d 条。" % (len(idx), len(tags)))


def seg_need(s, sec):
    """拆刀级：返回 (全部刀段, 需实拍的刀段, 每刀秒数)。

    选片门槛按**刀长**而不是整镜长——5s 单元里只有 1 刀要实拍时，
    一段 1.7s 的素材就够用，不该按 5s 去卡候选。
    """
    import re
    import interaction_gate as G
    vis = str(s.get("visual", ""))
    parts = re.split(r"刀(\d+)\s*", vis)
    segs = []
    if len(parts) > 2:
        for i in range(1, len(parts) - 1, 2):
            segs.append((parts[i], parts[i + 1].strip(" ，,；;")))
    per = round(float(sec) / (len(segs) or 1), 2)
    need = []
    for no, txt in segs:
        hit = [cat for cat, pat, _n, _s in G.RULES if re.search(pat, txt)]
        if hit:
            need.append((no, txt, hit))
    return segs, need, per


def usage(s, sec, cats, src="建议实拍混剪"):
    """把「这一镜怎么用实拍」讲清楚：拆到刀级，指出哪一刀要实拍、要多长、声音怎么处理。

    依据＝分镜 visual 里的「刀1/刀2/刀3」分段（H3 单元内切镜写法），
    逐段跑闸门正则，命中的段才是需要实拍的段，其余段仍可 AI 生成。
    """
    segs, need, per = seg_need(s, sec)
    n = len(segs) or 1
    head = ("**怎么用**" if src == "建议实拍混剪"
            else "**怎么用（本镜我默认 AI 生成；库内实拍只作形态校准/插入镜，不阻塞出片，也不需要你确认）**")
    L = ["%s：本镜 %ss 内 %d 刀，每刀约 %ss。" % (head, sec, n, per)]
    if need:
        for no, txt, hit in need:
            L.append("- **刀%s 用实拍**（命中：%s）：%s" % (no, "、".join(hit), txt[:110]))
        L.append("- 给素材时请按**连续可用段 ≥ %ss** 给（宁可长一点，我这边裁）；"
                 "接触点与产品反应必须**同镜同帧**，不能靠前后剪接暗示。" % per)
        rest = [no for no, _t in segs if no not in [x[0] for x in need]]
        if rest:
            L.append("- 刀%s 仍走 AI 生成（人物口型镜），不必实拍。" % "、".join(rest))
    else:
        L.append("- 未定位到具体刀级动作，按整镜 %ss 给一段连续可用素材即可。" % sec)
    for c in cats:
        if c in EXTRA:
            L.append("- %s" % EXTRA[c])
    if "产品发声对话" in cats:
        L.append("- **声音**：这一镜要作「产品真实发声实证」，必须用**同期声**原片"
                 "（不要消音、不要后期配音），我保留原声并把 AI 镜的音量/音色向它对齐。"
                 "库内没有可用同期声时，本镜**降级为旁白/自白镜**：画面照样用实拍，"
                 "声音由分镜旁白或 AI 后期铺，但**不计作实机发声实证**（合规红线 R3）。")
    else:
        L.append("- **声音（21:10 裁定）**：画面与声音解耦——**明显的非 Walulu 音一律干掉**，"
                 "由 AI 合成后期或分镜旁白/自白覆盖；产品自己的动作音/喵星语要留。"
                 "所以无声、带现场指导人声、带环境噪声的素材**画面都可用**，不必为声音卡素材。")
    L.append("- **画布**：不用你预处理，我按 736×1280／24fps 归一（优先裁切不补边）；"
             "**调色以你的实拍为基准**，AI 镜向它靠拢。")
    return L


def match(key):
    import interaction_gate as G
    import films as F
    idx, tags = load(IDX, {}), load(TAGS, {})
    data = G.run([key])
    if not data:
        print("未匹配到片：%s" % key)
        return
    film = data[0]
    shotmap = {}
    for f in F.FILMS:
        if f["key"] == film["film"]:
            shotmap = {s["no"]: s for s in f["shots"]}
    L = ["# %s《%s》实拍选片单" % (film["film"], film["name"]), "",
         "> 画布归一 736×1280／24fps（优先裁切不补边）；**调色以实拍为基准**，AI 镜向它靠拢。",
         "> **使用分类（火娃 12-10 21:10 裁定）**：画面与声音解耦。明显的非 Walulu 音一律干掉，"
         "由 AI 合成后期或分镜旁白/自白覆盖；产品自己的动作音保留。**素材画面皆可用**，"
         "不再设「待抽听/hold」闸门；唯一外部依赖＝儿童出镜的监护人授权（法律项），"
         "以及屏幕/第三方标识的局部裁切。",
         "> 音频方案：A 同期声直用｜B 去非产品音·留产品音｜C 画面用＋声音替换｜D 无声画面＋声音替换。"
         "**只有 A/B 能作「实机发声实证」**，C/D 配旁白不算实证（R3 不得用 AI 合成音冒充实机）。",
         "> 库内 %d 条，已打标 %d 条。" % (len(idx), len(tags)), ""]
    gaps, part = [], []
    for r in film["shots"]:
        if r["source"] == "硬否决·改脚本":
            L += ["## 镜%d ⚠ 硬否决" % r["shot"], r["why"], ""]
            continue
        if r["source"] == "可AI生成":
            continue
        L += ["## 镜%d（%ss，%s）— %s" % (r["shot"], r["sec"], r["size"], r["source"]),
              "需要类别：%s" % "、".join(r["cats"]),
              "台词：%s" % "／".join(r["lines"]), ""]
        want = r["sec"]
        if r["shot"] in shotmap:
            s = shotmap[r["shot"]]
            _segs, need, per = seg_need(s, r["sec"])
            L += usage(s, r["sec"], r["cats"], r["source"]) + [""]
            if need:
                want = per          # 只需覆盖要实拍的那一刀
        need_voice0 = "产品发声对话" in r["cats"]
        cands, blocked, pic_only = [], [], []
        for k, t in tags.items():
            if not set(t.get("cats", [])) & set(r["cats"]):
                continue
            info = idx.get(k, {})
            usable = t.get("usable_sec", info.get("duration", 0))
            if usable + 0.05 < want:
                continue
            # 21:10 使用分类：画面皆可用；唯一硬排除＝形态不符 与 儿童授权（法律项）
            if t.get("form") == "bad" or t.get("verdict") == "reject":
                blocked.append((k, t, "形态不符"))
                continue
            if t.get("gate") == "authorization":
                blocked.append((k, t, "儿童出镜待监护人授权"))
                continue
            plan = t.get("audio_plan") or ("D" if t.get("audio_grade") == "D" else "C")
            if need_voice0 and plan not in ("A", "B"):
                # 画面可用但无产品同期声 → 只能作「画面＋旁白」，不作发声实证
                pic_only.append((k, t, info, usable))
                continue
            cands.append((k, t, info, usable))
        # 排序：覆盖类别数 > 无外部闸门 > 验收档 > 竖屏优先 > 音频方案 > 时长余量
        vrank = {"pass": 0, "conditional": 1}
        grank = {"none": 0, "crop": 1, "authorization": 2}
        arank = {"A": 0, "B": 1, "C": 2, "D": 3}
        want_roles = set()
        for c in r["cats"]:
            want_roles |= set(ROLE_PRI.get(c, ()))

        def skey(x):
            return (-len(set(x[1].get("cats", [])) & set(r["cats"])),
                    0 if x[1].get("use_role") in want_roles else 1,
                    grank.get(x[1].get("gate", "none"), 1),
                    vrank.get(x[1].get("verdict"), 2),
                    0 if x[1].get("form") == "ok" else 1,
                    0 if (x[2].get("height", 0) > x[2].get("width", 0)) else 1,
                    arank.get(x[1].get("audio_plan", "C"), 2) if need_voice0 else 0,
                    -x[3])
        cands.sort(key=skey)
        pic_only.sort(key=skey)

        def row(k, t, info, usable):
            seg = ("%.2f–%.2f" % (t["in"], t["out"])) if "in" in t else "全片"
            plan = t.get("audio_plan", "C")
            snd = {"A": "A 同期声直用", "B": "B 去非产品音·留产品音",
                   "C": "C 画面用＋声音替换", "D": "D 无声画面＋声音替换"}[plan]
            take = t.get("variant", "") or "原片画面"
            au = (t.get("audio_use") or "").split("；")[0]
            if plan == "B" and au:
                take = au if au.startswith(take) else take + "·" + au
            if plan in ("C", "D"):
                take += "·静音，旁白/AI后期铺"
            if len(take) > 52:
                take = take[:52] + "…"
            gate = t.get("gate", "none")
            gt = {"none": "—", "crop": "需裁切（屏幕/标识）",
                  "authorization": "待监护人授权"}[gate]
            note = t.get("note", "") or ""
            if len(note) > 64:
                note = note[:64] + "…"
            return "| %s | %s | %s | %s | %s | %ss | %sx%s | %s | %s |" % (
                k, t.get("use_role", ""), snd, gt, seg, usable,
                info.get("width"), info.get("height"), take, note)

        head = ["| 候选 | 画面用途 | 音频方案 | 外部闸门 | 可用秒段 | 可用时长 | 分辨率 | 取用 | 备注 |",
                "|---|---|---|---|---|---|---|---|---|"]
        if cands:
            L += head
            for k, t, info, usable in cands[:8]:
                L.append(row(k, t, info, usable))
            if len(cands) > 8:
                L.append("")
                L.append("> 另有 %d 条同类可用候选未列出（按覆盖类别/用途对口/闸门/验收/竖屏排序取前8），"
                         "全量见 标签.json。" % (len(cands) - 8))
            cr = [k for k, t, _i, _u in cands if t.get("gate") == "crop"]
            if cr:
                L.append("")
                L.append("> 其中 **%d 条需局部裁切后可用**（背景屏幕/第三方标识，裁产品+手特写即可）：%s。"
                         % (len(cr), "、".join(cr[:8])))
            L.append("")
        if pic_only:
            L += ["**画面可用但无产品同期声（%d 条）→ 本镜可降级为「实拍画面＋旁白/自白」**，"
                  "声音由 AI 后期或分镜旁白覆盖；**不作实机发声实证**（R3）。" % len(pic_only), ""]
            L += head
            for k, t, info, usable in pic_only[:5]:
                L.append(row(k, t, info, usable))
            L.append("")
        if blocked:
            L += ["> 同类但**本轮不启用**：%s。" % "、".join(
                "%s（%s）" % (k, why) for k, _t, why in blocked[:6]), ""]
        if not cands:
            must = r["source"] == "建议实拍混剪"
            if pic_only:
                msg = ("库内无「产品同期声」候选，但有 %d 条画面可用 → **两条路**："
                       "①按补拍 A 补一条真同期声（作实证）；②本镜降级为旁白/自白镜，"
                       "画面照用实拍，出片不阻塞（全片仍需至少一条真发声镜才算实证）。" % len(pic_only))
            else:
                msg = "库内无合格匹配 → %s" % (
                    "需补拍" if must else "若走实拍则需补拍，否则我按 AI 生成")
            L += ["**%s**" % msg, ""]
            gaps.append(r)
        miss_cats = [c for c in r["cats"]
                     if not any(c in t.get("cats", []) for _k, t, _i, _u in cands)]
        if miss_cats and r["source"] == "建议实拍混剪":
            L += ["**本镜部分缺口**：%s 类库内 0 条合格候选 → 需补拍（其余类别已有候选）。"
                  % "、".join(miss_cats), "",
                  "> 不阻塞出片的降级路：本镜画面仍用已有实拍候选，缺口卖点改由**妈妈口述/旁白**带过，"
                  "**不宣称已验证**（R4）；等补拍到真演示再换回实证版。", ""]
            part.append((r, miss_cats))
        L.append("")
    must = [r for r in gaps if r["source"] == "建议实拍混剪"]
    opt = [r for r in gaps if r["source"] != "建议实拍混剪"]
    if must or part:
        L += ["## 补拍清单 A｜必补（这些镜建议实拍，库内没有或只有部分类别）", ""]
        seen = set()
        for r in must:
            for n in r["needs"]:
                dk = n.split("：")[0]
                if dk not in seen:
                    seen.add(dk)
                    L.append("- [ ] %s" % n)
        for r, mc in part:
            for c in mc:
                n = NEED_TXT.get(c, c)
                dk = n.split("：")[0]
                if dk not in seen:
                    seen.add(dk)
                    L.append("- [ ] %s" % n)
        allshot, sseen = [], set()
        for r in must + [r for r, _mc in part]:
            if r["shot"] not in sseen:
                sseen.add(r["shot"])
                allshot.append(r)
        L += ["", "缺口镜号：%s" % "、".join("镜%d(%ss)" % (r["shot"], r["sec"]) for r in allshot), ""]
    if opt:
        L += ["## 补拍清单 B｜可选（仅用于形态校准，不补也能出片）", "",
              "这些镜是人物抱姿/姿态镜，AI 已能稳定生成。给一段真实抱姿素材只是让我"
              "核对产品形态基准，**不必专门补拍**。", ""]
        L += ["- [ ] 镜%d：%s" % (r["shot"], "、".join(r["cats"])) for r in opt]
        L.append("")
    # 通用插入镜池：不绑定具体互动镜，任何片都能拿来垫（21:10 裁定：画面皆可用）
    import collections
    pool = [(k, t) for k, t in tags.items()
            if t.get("gate") != "authorization" and t.get("form") != "bad"
            and (t.get("insert_pool") or t.get("group") == "动作")]
    if pool:
        cnt = collections.Counter(t.get("use_role", "") for _k, t in pool)
        L += ["## 通用插入镜池（%d 条，画面可用，不绑定具体互动镜）" % len(pool), "",
              "这些素材不一定命中某一镜的互动类别，但**画面都能用**：产品特写、空镜转场、"
              "环境交代、舵机幅度校准。声音一律由 AI 后期或分镜旁白/自白铺。", ""]
        for role, n in cnt.most_common():
            L.append("- %s：%d 条" % (role, n))
        L += ["", "| 素材 | 用途 | 音频方案 | 外部闸门 | 时长 | 分辨率 |", "|---|---|---|---|---|---|"]
        pool.sort(key=lambda x: (x[1].get("gate", "none") != "none",
                                 x[1].get("use_role", ""), -idx.get(x[0], {}).get("duration", 0)))
        for k, t in pool[:12]:
            info = idx.get(k, {})
            L.append("| %s | %s | %s | %s | %ss | %sx%s |" % (
                k, t.get("use_role", ""), t.get("audio_plan", ""),
                "需裁切" if t.get("gate") == "crop" else "—",
                info.get("duration"), info.get("width"), info.get("height")))
        if len(pool) > 12:
            L += ["", "> 另有 %d 条同类插入镜素材，全量见 标签.json（insert_pool / use_role 字段）。"
                  % (len(pool) - 12)]
        L.append("")
    done = [(k, t) for k, t in tags.items() if t.get("child_authorized")]
    if done:
        L += ["## 儿童出镜素材：授权已解决，解禁可用（%d 条）" % len(done), "",
              "火娃 2026-12-10 21:42 确认监护人授权已解决 → 授权闸门撤销，正常入候选（不再单列待办）。", ""]
        L += ["- %s：%s" % (k, t.get("use_role", "")) for k, t in done]
        L.append("")
    auth = [(k, t) for k, t in tags.items() if t.get("gate") == "authorization"]
    if auth:
        L += ["## 唯一外部依赖：儿童出镜的监护人授权（%d 条）" % len(auth), "",
              "画面本身合格，**授权前不启用**（合同/法律硬项，不是听验）。"
              "拿到监护人书面授权后即可入候选；不授权也不影响出片，同类镜头已有成人手素材。", ""]
        L += ["- %s：%s" % (k, t.get("note", "")) for k, t in auth]
        L.append("")
    un = [k for k in idx if k not in tags]
    if un:
        L += ["## ⚠ 尚未打标的素材（可能可用，先打标再选）", "",
              "、".join(un), ""]
    PICKS.mkdir(parents=True, exist_ok=True)
    out = PICKS / ("%s_选片单.md" % key)
    out.write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))
    print("选片单 ->", out)


SHEETS = LIVE / "宫格"
# drawtext 的 fontfile/textfile 走**相对路径＋cwd**，避开 Windows 盘符冒号
# （filtergraph 里 `C\:` 会被两层解析吃掉，报 "Both text and text file provided"）
FONT_SRC = Path("C:/Windows/Fonts/Deng.ttf")


_FSIZE = {}


def frame_size(p):
    """抽帧实际像素（含旋转后的显示尺寸），供宫格自算缩放目标。"""
    p = str(p)
    if p in _FSIZE:
        return _FSIZE[p]
    r = sh(["ffprobe", "-v", "quiet", "-print_format", "json", "-show_streams", p])
    wh = (0, 0)
    if r.returncode == 0:
        try:
            d = json.loads(r.stdout)
            s = next((x for x in d.get("streams", []) if x.get("codec_type") == "video"), {})
            wh = (int(s.get("width") or 0), int(s.get("height") or 0))
            rot = int(s.get("rotation") or 0) if "rotation" in s else 0
            for sd in s.get("side_data_list", []) or []:
                rot = int(sd.get("rotation", rot) or rot)
            if abs(rot) in (90, 270):
                wh = (wh[1], wh[0])
        except Exception:
            pass
    _FSIZE[p] = wh
    return wh


def sheets(per=6, group=None, fw=200, keys=None, tag=None):
    """把抽帧拼成宫格供逐条看画面验收。

    每张＝per 条素材，2 列 × ceil(per/2) 行；每条 3 帧横排（动作组取 a/c/e 三帧），
    帧统一缩放到 fw 宽并补边到同一画幅，顶部黑条写 ID。
    只用 ffmpeg（本机无 PIL/cv2）。keys 指定子集、tag 指定输出名前缀（防覆盖）。
    """
    idx = load(IDX, {})
    if keys is None:
        keys = [k for k, v in idx.items() if not group or v.get("group") == group]
        keys.sort(key=lambda k: (idx[k].get("group", ""), k))
    prefix = tag or group or "主库"
    SHEETS.mkdir(parents=True, exist_ok=True)
    tmp = SHEETS / "_tmp"
    tmp.mkdir(exist_ok=True)
    if FONT_SRC.exists() and not (tmp / "Deng.ttf").exists():
        (tmp / "Deng.ttf").write_bytes(FONT_SRC.read_bytes())
    fh = int(round(fw * 16 / 9))
    made = []
    for i in range(0, len(keys), per):
        chunk = keys[i:i + per]
        strips = []
        for j, k in enumerate(chunk):
            fr = idx[k].get("frames", [])
            if len(fr) >= 6:
                fr = [fr[0], fr[2], fr[4]]
            fr = fr[:3]
            if not fr:
                continue
            # 每帧统一画幅：自己按 floor 算目标尺寸，不用 force_original_aspect_ratio
            # （实测 540×960 → 220:391 时 scale 会向上取整到 392，pad 报
            #  "Padded dimensions cannot be smaller than input dimensions"）
            norm = []
            for m, f in enumerate(fr):
                o = tmp / ("n_%d_%d.jpg" % (i, m))
                sw, shh = frame_size(f)
                if sw and shh:
                    r = min(fw / sw, fh / shh)
                    tw, th = max(2, int(sw * r)), max(2, int(shh * r))
                else:
                    tw, th = fw, fh
                sh(["ffmpeg", "-y", "-v", "error", "-i", f, "-vf",
                    "scale=%d:%d,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:black" % (tw, th, fw, fh),
                    "-q:v", "3", str(o)])
                norm.append(str(o))
            strip = tmp / ("s_%d_%d.jpg" % (i, j))
            inputs = []
            for f in norm:
                inputs += ["-i", f]
            fc = "".join("[%d:v]" % m for m in range(len(norm))) + \
                 "hstack=%d,pad=iw:ih+26:0:26:black" % len(norm)
            lab = tmp / ("t_%d_%d.txt" % (i, j))
            lab.write_text(k, encoding="utf-8")
            fc += (",drawtext=fontfile=Deng.ttf:textfile=%s:fontcolor=white:"
                   "fontsize=18:x=6:y=3" % lab.name)
            sh(["ffmpeg", "-y", "-v", "error"] + inputs +
               ["-filter_complex", fc, "-frames:v", "1", "-q:v", "3", str(strip)], cwd=str(tmp))
            if strip.exists():
                strips.append(str(strip))
        if not strips:
            continue
        # 补齐到偶数条，便于 2 列排版
        while len(strips) % 2:
            blank = tmp / ("blank_%d.jpg" % i)
            sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                "-i", "color=c=black:s=%dx%d" % (fw * 3, fh + 26),
                "-frames:v", "1", str(blank)])
            strips.append(str(blank))
        rows = []
        for r in range(0, len(strips), 2):
            o = tmp / ("r_%d_%d.jpg" % (i, r))
            sh(["ffmpeg", "-y", "-v", "error", "-i", strips[r], "-i", strips[r + 1],
                "-filter_complex", "[0:v][1:v]hstack=2", "-frames:v", "1", "-q:v", "3", str(o)])
            rows.append(str(o))
        out = SHEETS / ("%s_sheet_%02d.jpg" % (prefix, i // per + 1))
        inputs = []
        for f in rows:
            inputs += ["-i", f]
        fc = "".join("[%d:v]" % m for m in range(len(rows))) + "vstack=%d" % len(rows)
        sh(["ffmpeg", "-y", "-v", "error"] + inputs +
           ["-filter_complex", fc, "-frames:v", "1", "-q:v", "3", str(out)])
        if out.exists():
            made.append((str(out), chunk))
            print("宫格 %s ← %s" % (out.name, "、".join(chunk)), flush=True)
    man = SHEETS / "宫格清单.json"
    old = {d["sheet"]: d for d in load(man, [])}
    for s, c in made:
        old[s] = {"sheet": s, "ids": c}
    man.write_text(json.dumps(list(old.values()), ensure_ascii=False, indent=1), encoding="utf-8")
    print("共 %d 张宫格，清单 -> %s" % (len(made), man))
    return made


def wm_sheets(per=8, keys=None, tag="水印", fw=700, frac=0.16):
    """水印/第三方标识复核：把每条中段帧的**底部 frac 区域**放大拼条，逐条读文字。

    6565656 实测底部有「@账号名 | 小红书」水印（R6），说明水印不是个例，
    必须全库扫一遍底部（平台水印通常在底部左/右下角）。
    """
    idx = load(IDX, {})
    if keys is None:
        keys = sorted(idx, key=lambda k: (idx[k].get("group", ""), k))
    SHEETS.mkdir(parents=True, exist_ok=True)
    tmp = SHEETS / "_tmp"
    tmp.mkdir(exist_ok=True)
    if FONT_SRC.exists() and not (tmp / "Deng.ttf").exists():
        (tmp / "Deng.ttf").write_bytes(FONT_SRC.read_bytes())
    made = []
    for i in range(0, len(keys), per):
        chunk = keys[i:i + per]
        strips = []
        for j, k in enumerate(chunk):
            fr = idx[k].get("frames", [])
            if not fr:
                continue
            f = fr[len(fr) // 2]
            sw, shh = frame_size(f)
            if not sw:
                continue
            ch = max(8, int(shh * frac))
            o = tmp / ("w_%d_%d.jpg" % (i, j))
            # 裁底部 → 放大到 fw 宽（文字更清楚）→ 顶部加 ID 黑条
            r = sh(["ffmpeg", "-y", "-v", "error", "-i", f, "-vf",
                    "crop=iw:%d:0:ih-%d,scale=%d:-2,pad=iw:ih+24:0:24:black" % (ch, ch, fw),
                    "-q:v", "2", str(o)])
            if not o.exists():
                continue
            lab = tmp / ("wt_%d_%d.txt" % (i, j))
            lab.write_text(k, encoding="utf-8")
            o2 = tmp / ("wl_%d_%d.jpg" % (i, j))
            sh(["ffmpeg", "-y", "-v", "error", "-i", str(o), "-vf",
                "drawtext=fontfile=Deng.ttf:textfile=%s:fontcolor=white:fontsize=17:x=6:y=3"
                % lab.name, "-frames:v", "1", "-q:v", "2", str(o2)], cwd=str(tmp))
            strips.append(str(o2 if o2.exists() else o))
        if not strips:
            continue
        out = SHEETS / ("%s_sheet_%02d.jpg" % (tag, i // per + 1))
        inputs = []
        for f in strips:
            inputs += ["-i", f]
        fc = "".join("[%d:v]" % m for m in range(len(strips))) + "vstack=%d" % len(strips)
        sh(["ffmpeg", "-y", "-v", "error"] + inputs +
           ["-filter_complex", fc, "-frames:v", "1", "-q:v", "2", str(out)])
        if out.exists():
            made.append((str(out), chunk))
            print("水印宫格 %s ← %d 条" % (out.name, len(chunk)), flush=True)
    man = SHEETS / "宫格清单.json"
    old = {d["sheet"]: d for d in load(man, [])}
    for s, c in made:
        old[s] = {"sheet": s, "ids": c}
    man.write_text(json.dumps(list(old.values()), ensure_ascii=False, indent=1), encoding="utf-8")
    print("共 %d 张水印复核宫格" % len(made))
    return made


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[0] if a else "list"
    rest = a[1:]
    if cmd == "scan":
        src = None
        if "--dir" in rest:
            src = rest[rest.index("--dir") + 1]
        scan(src)
    elif cmd == "label":
        label(rest)
    elif cmd == "apply":
        apply(rest[0])
    elif cmd == "sheets":
        g = rest[rest.index("--group") + 1] if "--group" in rest else None
        n = int(rest[rest.index("--per") + 1]) if "--per" in rest else 6
        sheets(n, g)
    elif cmd == "wm":
        n = int(rest[rest.index("--per") + 1]) if "--per" in rest else 8
        wm_sheets(n)
    elif cmd == "match":
        match(rest[0] if rest else "P1")
    else:
        lst()
