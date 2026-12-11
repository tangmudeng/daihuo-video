#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v05 逐单元 ASR 校准辅助
========================
把 units/UXX.mp4 抽音轨 -> whisper small 转写 -> units/asr_v05/UXX.json，
并打印与设计台词的对照，便于人工回填 assemble.py 的 _RAW 表。

用法:
  python asr_v05.py            # 对已存在的全部单元跑 ASR
  python asr_v05.py U01 U07    # 只跑指定单元
"""
import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
VBD = BASE.parent
UNITS = VBD / "ai-preview" / "units"
ASR = UNITS / "asr_v05"
MODEL = "small"

sys.path.insert(0, str(BASE))
import prompts as P  # noqa: E402

ALL = ["U%02d" % i for i in range(1, 15)]


def extract_wav(uid):
    src = UNITS / ("%s.mp4" % uid)
    if not src.exists():
        cand = sorted(UNITS.glob("%s_*.mp4" % uid))
        if not cand:
            print("  [skip] 缺 %s.mp4" % uid)
            return None
        src = cand[-1]
    wav = ASR / ("%s.wav" % uid)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-i", str(src), "-vn", "-ac", "1", "-ar", "16000",
                    str(wav)], check=True)
    return wav


def transcribe(wav):
    out = ASR / wav.stem
    subprocess.run(["whisper", str(wav), "--model", MODEL, "--language", "zh",
                    "--output_format", "json", "--output_dir", str(ASR),
                    "--fp16", "False"],
                   check=True, capture_output=True, text=True)
    return Path(str(out) + ".json")


def design_lines(uid):
    """从提示词里抽出该单元的设计台词（<d>[Mandarin Chinese] ...</d>）。"""
    text = P.UNITS[uid][0]
    import re
    raw = re.findall(r"<d>\[Mandarin Chinese\]\s*(?:<scenetrans>)?(.*?)</d>",
                     text, flags=re.S)
    return [r.strip() for r in raw]


def main():
    args = [a.upper() for a in sys.argv[1:] if a.upper().startswith("U")]
    targets = args or ALL
    ASR.mkdir(parents=True, exist_ok=True)
    for uid in targets:
        wav = extract_wav(uid)
        if wav is None:
            continue
        js = transcribe(wav)
        d = json.loads(js.read_text(encoding="utf-8"))
        print("=" * 68)
        print("%s  ASR 实测 (%s)" % (uid, js.name))
        for s in d.get("segments", []):
            print("   %5.2f - %5.2f  %s" % (s["start"], s["end"], s["text"].strip()))
        print("  设计台词:")
        for i, t in enumerate(design_lines(uid), 1):
            print("   %d. %s" % (i, t))


if __name__ == "__main__":
    main()
