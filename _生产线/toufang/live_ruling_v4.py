# -*- coding: utf-8 -*-
"""live_ruling_v4.py — 12-14 11:51 火娃裁定v4落盘
裁定：舵机＝反馈到物理互动上的产品运动结果，不需要额外判断，本就是手推的结果。
→ 原"舵机vs手推"待目视5条直接计P7（P7=9），遗留清零。
用法：python live_ruling_v4.py run
"""
import json, io, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = os.path.normpath(os.path.join(HERE, "..", "..", "_实拍素材"))
TAG = os.path.join(LIVE, "标签.json")

SIDS = ["20251113-110405", "20251113-110521", "带背景音_20260512-105115",
        "飞书20251027-165807", "20251112-161109"]
NOTE = ("〔12-14裁定v4〕舵机＝物理互动反馈的产品运动结果,手推触发的运动本就是舵机反馈,无需额外判断"
        "→P7成立(原待目视清零);触摸场景镜,不作语音指令执行镜(指令池仍用自主镜)")


def run():
    d = json.load(io.open(TAG, encoding="utf-8"))
    for sid in SIDS:
        v = d[sid]
        ps = set(v.get("plays") or [])
        ps.add("P7")
        v["plays"] = sorted(ps, key=lambda p: int(p[1:]))
        if NOTE not in (v.get("note") or ""):
            v["note"] = ((v.get("note") or "") + " " + NOTE).strip()
        v["ruling_v4"] = "12-14"
    json.dump(d, io.open(TAG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    cov = {}
    for sid, v in d.items():
        for p in v.get("plays") or []:
            cov.setdefault(p, []).append(sid)
    print("P7:", len(cov["P7"]), ",".join(cov["P7"]))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "run":
        run()
    else:
        print(__doc__)