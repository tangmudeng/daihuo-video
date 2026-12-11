# -*- coding: utf-8 -*-
"""
千川爆款素材库 · 对标视频拆解
================================
复用项目既有取证方式（rhythm-method.md / .comfy/asr_v05.py / assemble.py）：
  ffmpeg 抽音轨 + whisper small 中文转写（句级时间戳）
  ffmpeg 切镜检测 select=gt(scene,阈值)（对标片默认 0.36，生成片验收 0.20）
  rhythm-align.txt 逐句对齐缓存可直接复用（--align-txt，免重跑 ASR）

输出七段拆解（qianchuan-baokuan-breakdown 技能框架）：
  逐字稿 / 分镜头表 / 黄金3秒钩子 / 结构与节奏 / 卖点与可视化 / CTA / 节奏风格
  ＋ 量化节奏指标（均镜长、每句跨刀、每刀字数、语速、10s 密度窗、呼吸口）
  ＋ 模仿红线扫描（Walulu 口径）＋ 可复用爆款要素清单

产物：breakdowns/<素材键>.json（供 storyboard.py 消费）＋ 同名 .md 报告。
容错：视频缺失/whisper 不可用/转写失败 → 登记 failures，降级为纯切镜结构分析。

用法:
  python breakdown.py --material-id LOCAL-USMILE-B --align-txt ../03-对标拆解与素材/rhythm-align.txt --part B
  python breakdown.py --video ../03-对标拆解与素材/usmile-b.mp4 --material-id LOCAL-USMILE-B
  python breakdown.py --video 新素材.mp4 --cuts-threshold 0.36
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
VBD = BASE.parent
sys.path.insert(0, str(BASE))
import lexicon as L            # noqa: E402
import filters as F            # noqa: E402
from store import Store        # noqa: E402

OUT = BASE / "breakdowns"
ASR_CACHE = OUT / "asr"


# ----------------------------------------------------------------------------
# 取证：切镜 / 音轨 / ASR（复用 asr_v05.py 与 assemble.py 的调用方式）
# ----------------------------------------------------------------------------
def probe_duration(video):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(video)],
        capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def detect_cuts(video, threshold=0.36):
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(video),
         "-vf", "select=gt(scene\\,%s),showinfo" % threshold, "-f", "null", "-"],
        capture_output=True, text=True)
    return [float(t) for t in re.findall(r"pts_time:([0-9.]+)", r.stderr)]


def extract_wav(video, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(dest)],
                   check=True, capture_output=True)
    return dest


def whisper_transcribe(video, key):
    """whisper small 中文转写，缓存复用；不可用时抛异常由上层降级。"""
    ASR_CACHE.mkdir(parents=True, exist_ok=True)
    cached = ASR_CACHE / ("%s.json" % key)
    if cached.exists():
        return json.loads(cached.read_text(encoding="utf-8")), str(cached)
    wav = extract_wav(video, ASR_CACHE / ("%s.wav" % key))
    subprocess.run(["whisper", str(wav), "--model", "small", "--language", "zh",
                    "--output_format", "json", "--output_dir", str(ASR_CACHE),
                    "--fp16", "False"], check=True, capture_output=True, text=True)
    js = ASR_CACHE / ("%s.json" % wav.stem)
    data = json.loads(js.read_text(encoding="utf-8"))
    cached.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data, str(cached)


def parse_align_txt(path, part="B"):
    """解析 rhythm-align.txt 的逐句对齐缓存（含说话人/时间戳/跨切数）。"""
    text = Path(path).read_text(encoding="utf-8")
    blocks = re.split(r"#{10,}", text)
    segs = []
    in_part = False
    for blk in blocks:
        if ("片%s" % part) in blk.split("\n")[0] or ("片%s " % part) in blk[:80]:
            in_part = True
        elif re.search(r"片[A-Z]\s", blk[:80]):
            in_part = False
        if not in_part:
            continue
        pat = re.compile(
            r"^\s*([0-9.]+)-\s*([0-9.]+)\s*\([0-9.]+s\)\s*(\S+)\s*字\s*(\d+)\s*语速([0-9.]+)字/s\s*跨切(\d+)刀",
            re.M)
        lines = blk.split("\n")
        for i, ln in enumerate(lines):
            m = pat.match(ln)
            if not m:
                continue
            body = ""
            for j in range(i + 1, min(i + 4, len(lines))):
                nxt = lines[j].strip()
                if nxt and not pat.match(lines[j]) and not nxt.startswith(">>"):
                    body = nxt
                    break
            segs.append({"start": float(m.group(1)), "end": float(m.group(2)),
                         "speaker": m.group(3), "text": body,
                         "chars": int(m.group(4)), "speed": float(m.group(5)),
                         "cuts_in_line": int(m.group(6))})
    return segs


# ----------------------------------------------------------------------------
# 镜头行：切点区间 × 台词重叠
# ----------------------------------------------------------------------------
def build_shots(duration, cuts, segments):
    bounds = [0.0] + [c for c in cuts if 0 < c < duration] + [duration]
    bounds = sorted(set(round(b, 3) for b in bounds))
    shots = []
    for i in range(len(bounds) - 1):
        s, e = bounds[i], bounds[i + 1]
        texts, speakers = [], []
        for seg in segments:
            ov = min(e, seg["end"]) - max(s, seg["start"])
            if ov > 0.15 or (seg["start"] >= s and seg["start"] < e):
                texts.append(seg["text"])
                if seg.get("speaker") and seg["speaker"] not in speakers:
                    speakers.append(seg["speaker"])
        shots.append({"no": i + 1, "s": round(s, 3), "e": round(e, 3),
                      "dur": round(e - s, 3),
                      "text": " ".join(t for t in texts if t),
                      "speaker": "/".join(speakers) or None})
    return shots


def tag_func(shot, duration):
    t = shot["text"] or ""
    tags = []
    if shot["s"] < 3.0:
        tags.append("黄金3秒")
    if any(w in t for w in L.PAIN_WORDS):
        tags.append("痛点场景")
    if any(w in t for w in L.SELL_WORDS):
        tags.append("卖点")
    if any(w in t for w in L.CTA_WORDS):
        tags.append("转化引导")
    if shot["dur"] >= 4.0:
        tags.append("呼吸口")
    if not tags:
        tags.append("铺垫/过渡")
    shot["func"] = tags
    return shot


# ----------------------------------------------------------------------------
# 量化节奏（rhythm-method.md 口径）
# ----------------------------------------------------------------------------
def rhythm_metrics(duration, cuts, segments, shots):
    n_cuts = len(cuts)
    total_chars = sum(s.get("chars") or len(s["text"]) for s in segments)
    speech_time = sum(s["end"] - s["start"] for s in segments)
    per_line_cuts = [s.get("cuts_in_line") for s in segments if s.get("cuts_in_line") is not None]
    windows = []
    for w0 in range(0, int(duration), 10):
        wc = [c for c in cuts if w0 <= c < w0 + 10]
        windows.append({"win": "%d-%ds" % (w0, w0 + 10), "cuts": len(wc),
                        "avg_shot": round(10.0 / (len(wc) + 1), 2)})
    breathe = [sh for sh in shots if sh["dur"] >= 4.0]
    short_lines = [s for s in segments if (s.get("chars") or len(s["text"])) <= 14
                   and s["end"] - s["start"] <= 2.5]
    alternations = 0
    for a, b in zip(segments, segments[1:]):
        if a.get("speaker") and b.get("speaker") and a["speaker"] != b["speaker"]:
            alternations += 1
    return {
        "total_duration": round(duration, 2),
        "cut_count": n_cuts,
        "avg_shot_len": round(duration / (n_cuts + 1), 2) if n_cuts else None,
        "line_count": len(segments),
        "total_chars": total_chars,
        "avg_speed": round(total_chars / speech_time, 2) if speech_time else None,
        "chars_per_cut": round(total_chars / n_cuts, 1) if n_cuts else None,
        "avg_cuts_per_line": round(sum(per_line_cuts) / len(per_line_cuts), 2) if per_line_cuts else None,
        "speech_coverage": round(speech_time / duration, 3) if duration else None,
        "density_windows": windows,
        "breathing_shots": [{"s": sh["s"], "e": sh["e"], "dur": sh["dur"]} for sh in breathe],
        "short_question_lines": len(short_lines),
        "speaker_alternations": alternations,
        "pingpong_ratio": round(len(short_lines) / len(segments), 3) if segments else None,
    }


def hook_analysis(segments):
    head = " ".join(s["text"] for s in segments if s["start"] < 3.0)
    types = []
    for name, pool in (("强冲突/反差", L.HOOK_CONFLICT), ("强痛点/提问", L.HOOK_QUESTION),
                       ("强利益/结果", L.HOOK_BENEFIT), ("强好奇/悬念", L.HOOK_CURIOSITY)):
        hit = [w for w in pool if w in head]
        if hit:
            types.append({"type": name, "hits": hit})
    return {"first3s_text": head, "types": types or [{"type": "画面冲击(文本未命中词池)", "hits": []}],
            "retain_mechanism": "＋".join(t["type"] for t in types) if types else "待人工判读"}


def selling_analysis(segments, shots):
    order, seen = [], set()
    for s in segments:
        for w in L.SELL_WORDS:
            if w in s["text"] and w not in seen:
                seen.add(w)
                order.append({"word": w, "t": s["start"], "line": s["text"][:60]})
    sell_shots = [sh for sh in shots if "卖点" in sh["func"]]
    other = [sh for sh in shots if "卖点" not in sh["func"]]
    sell_density = (sum(1 for sh in sell_shots) / sum(sh["dur"] for sh in sell_shots)) if sell_shots else None
    other_density = (sum(1 for sh in other) / sum(sh["dur"] for sh in other)) if other else None
    trust = [w for w in ("认证", "3C", "证书", "检测", "报告", "专利", "实测")
             if any(w in s["text"] for s in segments)]
    return {"selling_points_in_order": order,
            "sell_shot_density": round(sell_density, 3) if sell_density else None,
            "other_shot_density": round(other_density, 3) if other_density else None,
            "trust_markers": trust}


def cta_analysis(segments, duration):
    cta = [s for s in segments if any(w in s["text"] for w in L.CTA_WORDS)]
    tail = [s for s in segments if s["start"] >= duration * 0.85]
    return {"cta_lines": [{"t": s["start"], "text": s["text"]} for s in cta],
            "tail_lines": [{"t": s["start"], "text": s["text"]} for s in tail],
            "has_explicit_cta": bool(cta)}


def structure_chain(shots):
    chain = []
    for sh in shots:
        for f in sh["func"]:
            if f in ("铺垫/过渡", "呼吸口"):
                continue
            if chain and chain[-1]["func"] == f:
                chain[-1]["e"] = sh["e"]
            else:
                chain.append({"func": f, "s": sh["s"], "e": sh["e"]})
    return chain


def data_verdict(record, metrics, hook):
    """结合投放数据反推流量成因（技能框架）；无数据则如实标注。"""
    if not record:
        return "素材库无此条目：纯内容分析。"
    ctr, cvr, roi = record.get("ctr"), record.get("cvr"), record.get("roi")
    if ctr is None and cvr is None and roi is None:
        return "投放数据未提供：以下为纯内容分析；补充消耗/CTR/CVR/ROI 后可给出流量成因判断。"
    notes = []
    if ctr is not None:
        notes.append("CTR %.2f%%：%s" % (ctr * 100 if ctr <= 1 else ctr,
                     "钩子偏弱，重点改前3秒" if (ctr <= 1 and ctr < 0.03) else "前3秒留人有效"))
    if cvr is not None:
        notes.append("CVR %.2f%%：%s" % (cvr * 100 if cvr <= 1 else cvr,
                     "卖点没讲透或CTA不明确" if (cvr <= 1 and cvr < 0.01) else "转化链路成立"))
    if roi is not None:
        notes.append("ROI %.2f：%s" % (roi, "跑量模型成立" if roi >= 2 else "需压消耗或提转化"))
    return "；".join(notes)


# ----------------------------------------------------------------------------
# 主流程
# ----------------------------------------------------------------------------
def run(video=None, material_id=None, align_txt=None, part="B",
        cuts_threshold=0.36, no_asr=False):
    store = Store()
    record = store.find(material_id) if material_id else None
    key = (record or {}).get("dedup_key") or material_id or (Path(video).stem if video else None)
    if not key:
        print("需要 --material-id 或 --video")
        store.close()
        return 1
    safe = re.sub(r"[^0-9A-Za-z_\-]", "_", key)
    if not video and record and record.get("local_video"):
        video = record["local_video"]
    if not video or not Path(video).exists():
        store.log_failure("breakdown", key, "本地视频缺失",
                          "千川素材需登录态下载；请用浏览器通道下载后 --video 指定，或提供 --align-txt 缓存")
        store.close()
        print("[容错] 视频缺失已登记 failures：%s（千川素材需登录态下载；可用 --align-txt 提供既有逐句对齐缓存）" % key)
        return 1

    video = Path(video)
    duration = probe_duration(video)
    if duration is None:
        store.log_failure("breakdown", key, "ffprobe 无法读取时长", str(video))
        store.close()
        return 1
    cuts = detect_cuts(video, cuts_threshold)

    segments, asr_source = [], None
    if align_txt:
        segments = parse_align_txt(align_txt, part)
        asr_source = "align-txt:%s#片%s" % (Path(align_txt).name, part)
    elif not no_asr:
        try:
            data, cached = whisper_transcribe(video, safe)
            segments = [{"start": s["start"], "end": s["end"], "text": s["text"].strip(),
                         "speaker": None, "chars": len(s["text"].strip())}
                        for s in data.get("segments", [])]
            asr_source = "whisper-small:%s" % cached
        except Exception as e:
            store.log_failure("breakdown-asr", key, str(e))
            print("[容错] ASR 失败已登记，降级为纯切镜结构分析：%s" % e)
    if not segments:
        asr_source = asr_source or "无转写（纯切镜）"

    shots = [tag_func(sh, duration) for sh in build_shots(duration, cuts, segments)]
    metrics = rhythm_metrics(duration, cuts, segments, shots)
    hook = hook_analysis(segments)
    selling = selling_analysis(segments, shots)
    cta = cta_analysis(segments, duration)
    chain = structure_chain(shots)
    transcript = " ".join(s["text"] for s in segments)
    redlines = F.redline_check(transcript)
    verdict = data_verdict(record, metrics, hook)

    reusable = {
        "hook_type": "＋".join(t["type"] for t in hook["types"]),
        "structure_chain": "→".join(c["func"] for c in chain),
        "rhythm_targets": {k: metrics[k] for k in
                           ("avg_shot_len", "avg_cuts_per_line", "chars_per_cut", "avg_speed")},
        "pingpong": {"short_lines": metrics["short_question_lines"],
                     "alternations": metrics["speaker_alternations"]},
        "breathing_shots": metrics["breathing_shots"],
        "trust_markers": selling["trust_markers"],
        "cta_style": "显性CTA" if cta["has_explicit_cta"] else "金句收尾/无显性CTA",
    }

    result = {
        "key": key, "material": record, "video": str(video),
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "asr_source": asr_source, "cuts_threshold": cuts_threshold,
        "duration": duration, "cuts": cuts, "segments": segments, "shots": shots,
        "metrics": metrics, "hook": hook, "selling": selling, "cta": cta,
        "structure_chain": chain, "redlines": redlines,
        "data_verdict": verdict, "reusable": reusable,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    jp = OUT / ("%s.json" % safe)
    jp.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    mp = OUT / ("%s.md" % safe)
    mp.write_text(render_md(result), encoding="utf-8")
    store.close()
    print("拆解完成 -> %s / %s" % (jp.name, mp.name))
    print("  时长 %.2fs | %d 刀 | 均镜 %ss | %d 句 | 语速 %s字/s | 红线 %d 处" % (
        duration, len(cuts), metrics["avg_shot_len"], len(segments),
        metrics["avg_speed"], len(redlines)))
    return 0


def render_md(r):
    rec = r.get("material") or {}
    m = r["metrics"]
    md = ["# 千川爆款素材拆解报告｜%s\n" % (rec.get("title") or r["key"])]
    md.append("> **素材键**：%s｜**来源**：%s" % (r["key"], rec.get("source") or "本地文件"))
    if rec.get("url"):
        md.append("> **链接**：%s" % rec["url"])
    md.append("> **时长**：%.2fs｜**画幅取证**：ffmpeg scene>%s｜**转写**：%s" % (
        r["duration"], r["cuts_threshold"], r["asr_source"]))
    md.append("> **投放数据**：%s\n" % r["data_verdict"])

    md.append("## 1️⃣ 脚本文案（逐字稿）\n")
    md.append(" ".join(s["text"] for s in r["segments"]) or "（无转写）")
    md.append("\n\n## 2️⃣ 分镜头分析表\n")
    md.append("| 时间戳 | 口播文案 | 说话人 | 功能标签 | 镜长(s) |\n|---|---|---|---|---|")
    for sh in r["shots"]:
        md.append("| %05.2f-%05.2f | %s | %s | %s | %.2f |" % (
            sh["s"], sh["e"], (sh["text"] or "—").replace("|", "/"),
            sh["speaker"] or "—", "/".join(sh["func"]), sh["dur"]))

    md.append("\n## 3️⃣ 开头分析＋黄金3秒\n")
    md.append("- **前3秒台词**：%s\n" % (r["hook"]["first3s_text"] or "（无）"))
    md.append("- **钩子类型**：%s\n" % r["hook"]["retain_mechanism"])
    md.append("- **停留机制**：%s\n" % r["hook"]["retain_mechanism"])

    md.append("\n## 4️⃣ 脚本结构与节奏\n")
    md.append("- **结构链路**：%s\n" % "→".join("%s(%.1f-%.1fs)" % (c["func"], c["s"], c["e"])
                                              for c in r["structure_chain"]))
    md.append("- **节奏量化**：%d 刀／均镜 %ss／每句跨 %s 刀／每刀 %s 字／语速 %s 字/s／口播覆盖 %s\n" % (
        m["cut_count"], m["avg_shot_len"], m["avg_cuts_per_line"],
        m["chars_per_cut"], m["avg_speed"], m["speech_coverage"]))
    md.append("- **问答乒乓球**：短质疑 %d 句／说话人交替 %d 次\n" % (
        m["short_question_lines"], m["speaker_alternations"]))
    md.append("- **呼吸口（≥4s 长镜）**：%s\n" % ", ".join(
        "%.1f-%.1fs" % (b["s"], b["e"]) for b in m["breathing_shots"]))
    md.append("- **10s 密度窗**：%s\n" % ", ".join(
        "%s:%d刀" % (w["win"], w["cuts"]) for w in m["density_windows"]))

    md.append("\n## 5️⃣ 卖点分析与可视化\n")
    for sp in r["selling"]["selling_points_in_order"]:
        md.append("- %.1fs「%s」：%s\n" % (sp["t"], sp["word"], sp["line"]))
    md.append("- **卖点段切镜密度** %s vs 其他段 %s（卖点段应更碎）\n" % (
        r["selling"]["sell_shot_density"], r["selling"]["other_shot_density"]))
    md.append("- **信任状**：%s\n" % ("/".join(r["selling"]["trust_markers"]) or "未见"))

    md.append("\n## 6️⃣ 结尾分析（CTA）\n")
    for c in r["cta"]["cta_lines"]:
        md.append("- %.1fs：%s\n" % (c["t"], c["text"]))
    if not r["cta"]["has_explicit_cta"]:
        md.append("- 无显性 CTA，金句收尾（转化后置到主页/私域）\n")

    md.append("\n## 7️⃣ 节奏与风格\n")
    md.append("- 节奏型：%s\n" % ("快切型(均镜<2.5s)" if (m["avg_shot_len"] or 9) < 2.5 else "长镜型"))
    md.append("- 风格：对白乒乓球＋跳剪（说话人交替 %d 次）\n" % m["speaker_alternations"])

    md.append("\n## 🎯 综合判断\n")
    md.append("- **数据判读**：%s\n" % r["data_verdict"])
    md.append("- **可复用爆款要素**：%s\n" % json.dumps(r["reusable"], ensure_ascii=False))
    if r["redlines"]:
        md.append("- **模仿红线（Walulu 口径，需改写）**：\n")
        for rl in r["redlines"]:
            md.append("  - %s（命中:%s）→ %s\n" % (rl["reason"], "/".join(rl["words"]), rl["rewrite"]))
    md.append("\n> 边界：切点为场景差阈值检测，含转场与硬切，不等于逐刀人工剪辑点；"
              "ASR 为句级时间戳。数据用于节奏规律与模仿改写，不作帧级剪辑依据。\n")
    return "\n".join(md)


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
    return run(video=opt("--video"), material_id=opt("--material-id"),
               align_txt=opt("--align-txt"), part=opt("--part", "B"),
               cuts_threshold=float(opt("--cuts-threshold", "0.36")),
               no_asr="--no-asr" in args)


if __name__ == "__main__":
    sys.exit(main())
