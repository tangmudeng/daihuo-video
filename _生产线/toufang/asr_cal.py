#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P1/P2/P3 逐单元 ASR 校准（沿用 .comfy/asr_v04.py 的做法：ffmpeg 抽音轨 →
whisper CLI small → json → 与设计台词对照）。

用法:
  python asr_cal.py P1              # 转写该片全部单元并对照设计台词
  python asr_cal.py P1 --srt        #  additionally 用实测时码重写成片 SRT

产物:
  ai-preview/units/asr_toufang/<unit>.wav / .json
  ai-preview/walulu_<片>_9x16_calibrated.srt   （--srt 时）
"""
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMFY = HERE.parent.parent / "_引擎" / ".comfy"
sys.path.insert(0, str(COMFY))
import comfy_driver as D          # noqa: E402
import assemble as A              # noqa: E402
import films as F                 # noqa: E402

ASR = D.OUT / "asr"
MODEL = "small"
FILMS = {f["key"]: f for f in F.FILMS}


def units(key):
    # P1A / P1B 是同一份 P1 分镜的两套提示词，台词一致，只是单元号与输出文件不同
    if key in ("P1A", "P1B"):
        F.set_variant(key[-1])
        return F.h3_units(FILMS["P1"])
    return F.h3_units(FILMS[key])


def unit_file(uid):
    p = D.OUT / ("%s.mp4" % uid)
    if p.exists():
        return p
    cand = sorted(D.OUT.glob("%s_*.mp4" % uid))
    return cand[-1] if cand else None


def transcribe(uid):
    src = unit_file(uid)
    if src is None:
        print("  [skip] 缺 %s.mp4" % uid)
        return None
    ASR.mkdir(parents=True, exist_ok=True)
    cached = ASR / ("%s.json" % uid)
    if "--reuse" in sys.argv and cached.exists():
        return cached
    wav = ASR / ("%s.wav" % uid)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", str(wav)],
                   check=True)
    subprocess.run(["whisper", str(wav), "--model", MODEL, "--language", "zh",
                    "--output_format", "json", "--output_dir", str(ASR),
                    "--fp16", "False"], check=True, capture_output=True, text=True)
    return ASR / ("%s.json" % uid)


_DIG = {"0": "零", "1": "一", "2": "二", "3": "三", "4": "四",
        "5": "五", "6": "六", "7": "七", "8": "八", "9": "九"}


# whisper 有时整段输出繁体（实测 P1-U06：他不是替我當媽／有人接他的話）。
# 繁简差异不是丢句，必须先归一，否则相似度被压到 0.59 触发误报。
_T2S = dict(zip(
    "當媽時話這裡實讓點說覺們個來會沒對開關東車馬鳥魚蟲貓買賣錢給記憶認識課學習練網聯線電腦機聲樂頭臉腳絨軟觸搖擺動靜轉舉聽見聞響燈熱溫涼乾濕淨髒簡單複雜難現過剛還無著嗎樣誰為何幾長舊壞錯醜聰們麼",
    "当妈时话这里实让点说觉们个来会没对开关东车马鸟鱼虫猫买卖钱给记忆认识课学习练网联线电脑机声乐头脸脚绒软触摇摆动静转举听见闻响灯热温凉干湿净脏简单复杂难现过刚还无着吗样谁为何几长旧坏错丑聪们么"))


def norm(s):
    # whisper 常把「五分钟/二十分钟」输出成「5分钟/20分钟」，先归一再比对，
    # 否则会把念法差异误判成丢句。
    s = re.sub(r"\d+", lambda m: "".join(_DIG[c] for c in m.group(0)), s)
    s = "".join(_T2S.get(c, c) for c in s)         # 繁→简
    s = s.replace("他", "它").replace("她", "它")   # 同音代词不计入差异
    return re.sub(r"[^\u4e00-\u9fff]", "", s)


def line_spans(lines, segs, dur):
    """把设计台词映射到 ASR 实测时码。

    whisper 的分段数常与台词句数不一致（一句被切成两段、两句合成一段），
    所以不能按下标一一对应。做法：先把 ASR 段落摊成「每个汉字一个时间戳」的
    时间轴，再用 SequenceMatcher 把设计文本对齐到 ASR 文本，取每句首尾字的时间。
    """
    n = len(lines)
    if not segs:
        seg = dur / n
        return [(k * seg, (k + 1) * seg) for k in range(n)]
    # 1) ASR 字符时间轴
    chars, times = [], []
    for a, b, txt in segs:
        cs = list(norm(txt))
        if not cs:
            continue
        step = (b - a) / len(cs)
        for i, c in enumerate(cs):
            chars.append(c)
            times.append((a + i * step, a + (i + 1) * step))
    if not chars:
        seg = dur / n
        return [(k * seg, (k + 1) * seg) for k in range(n)]
    # 2) 设计文本字符 -> ASR 字符下标
    want_lines = [norm(x) for x in lines]
    want = "".join(want_lines)
    sm = difflib.SequenceMatcher(None, want, "".join(chars), autojunk=False)
    mapping = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                mapping[i1 + k] = j1 + k
        elif tag in ("replace", "delete"):
            # 未对齐的设计字：按比例落在对应 ASR 区间内
            span = max(1, j2 - j1)
            for k in range(i2 - i1):
                mapping[i1 + k] = min(len(chars) - 1,
                                      j1 + int(span * k / max(1, i2 - i1)))
    # 3) 每句取首尾字的实测时间，并保证单调不回退
    spans, pos, last_end = [], 0, 0.0
    for wl in want_lines:
        idxs = [mapping.get(pos + k) for k in range(len(wl))]
        idxs = [i for i in idxs if i is not None]
        if idxs:
            a = times[min(idxs)][0]
            b = times[max(idxs)][1]
        else:
            a, b = last_end, last_end + dur / n
        a = max(a, last_end)
        b = max(b, a + 0.35)
        spans.append((a, min(b, dur)))
        last_end = b
        pos += len(wl)
    return spans


def main():
    global ASR
    key = sys.argv[1] if len(sys.argv) > 1 else "P1"
    want_srt = "--srt" in sys.argv
    pd = D.set_project(key)          # 单元/ASR/字幕/验收 全归该视频项目
    ASR = pd["asr"]
    us = units(key)
    measured, total_missing = [], 0
    for u in us:
        js = transcribe(u["unit_id"])
        print("=" * 68)
        print("%s  设计 %d 字 / %d 句" % (u["unit_id"], u["chars"], len(u["spoken"])))
        if js is None:
            continue
        jd = json.loads(js.read_text(encoding="utf-8"))
        segs = [(s["start"], s["end"], s["text"].strip()) for s in jd.get("segments", [])]
        got = norm("".join(t for _, _, t in segs))
        for a, b, t in segs:
            print("   %5.2f - %5.2f  %s" % (a, b, t))
        # 逐句比对：按顺序在转写全文里找最接近的窗口
        pos, rows = 0, []
        for line in u["spoken"]:
            want = norm(line)
            win = got[pos:pos + len(want) + 4]
            ratio = difflib.SequenceMatcher(None, want, win).ratio()
            ok = ratio >= 0.72
            total_missing += 0 if ok else 1
            print("   [%s] %.2f  设计：%s" % ("OK" if ok else "!!", ratio, line))
            rows.append((line, ok, ratio))
            pos += len(want)
        measured.append(dict(unit=u["unit_id"], segs=segs, rows=rows,
                             coverage=len(got) / max(1, sum(len(norm(x)) for x in u["spoken"]))))
    pd["qc"].mkdir(parents=True, exist_ok=True)
    (pd["qc"] / ("%s_ASR校准.json" % key)).write_text(
        json.dumps(measured, ensure_ascii=False, indent=1), encoding="utf-8")
    print("=" * 68)
    print("疑似丢句/错句：%d 处；明细 -> %s/%s_ASR校准.json"
          % (total_missing, pd["qc"], key))

    if want_srt:
        files = [unit_file(u["unit_id"]) for u in us]
        if any(f is None for f in files):
            raise SystemExit("单元不齐，无法出校准 SRT")
        durs = []
        for fp in files:
            r = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=nw=1:nk=1", str(fp)],
                capture_output=True, text=True, check=True)
            durs.append(float(r.stdout.strip()))
        out, idx, t = [], 1, 0.0
        for u, du, m in zip(us, durs, measured):
            spans = line_spans(u["spoken"], m["segs"], du)
            for line, (a, b) in zip(u["spoken"], spans):
                out += [str(idx), "%s --> %s" % (A.ts(t + a), A.ts(t + b)), line, ""]
                idx += 1
            t += du
        pd["srt"].mkdir(parents=True, exist_ok=True)
        dest = pd["srt"] / ("walulu_%s_9x16_calibrated.srt" % key)
        dest.write_text("\n".join(out), encoding="utf-8")
        print("校准 SRT -> %s（%d 条，按 ASR 实测时码）" % (dest, idx - 1))


if __name__ == "__main__":
    main()