# -*- coding: utf-8 -*-
"""P5 单元/成片 ASR 实测（whisper small，镜像 asr_v04 但目录自持）。
用法: python p5_asr.py [P5-U05 ... | final]   缺省＝全部单元
产出: P5/验收/asr/{name}.json＋打印分段时码（供混剪刀窗与0丢句验收）。
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
P5 = ROOT / "_对标新片" / "P5-不用时刻陪"
ASR = P5 / "验收" / "asr"
ASR.mkdir(parents=True, exist_ok=True)


def transcribe(src, name):
    wav = ASR / (name + ".wav")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src),
                    "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)
    subprocess.run(["whisper", str(wav), "--model", "small", "--language", "zh",
                    "--output_format", "json", "--output_dir", str(ASR),
                    "--fp16", "False"], check=True, capture_output=True, text=True)
    d = json.loads((ASR / (name + ".json")).read_text(encoding="utf-8"))
    print("=" * 68)
    print(name)
    for s in d.get("segments", []):
        print("   %5.2f - %5.2f  %s" % (s["start"], s["end"], s["text"].strip()))
    return d


def main():
    args = sys.argv[1:]
    if not args:
        args = ["P5-U0%d" % i for i in range(1, 6)]
    for name in args:
        if name == "final":
            src = P5 / "成片" / "walulu_P5_v1.mp4"
        else:
            ex = P5 / "单元" / (name + ".mp4")
            src = ex if ex.exists() else sorted((P5 / "单元").glob(name + "_*.mp4"))[-1]
        transcribe(src, name)


if __name__ == "__main__":
    main()