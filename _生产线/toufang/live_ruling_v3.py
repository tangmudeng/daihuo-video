# -*- coding: utf-8 -*-
"""live_ruling_v3.py — 12-14 火娃裁定v3落盘到 标签.json
P4逆摸翻案4条（方向专扫dense2确认）；摇头/摇尾插入镜池cmd_insert字段；
沙发混剪解注记。用法：python live_ruling_v3.py run
"""
import json, io, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = os.path.normpath(os.path.join(HERE, "..", "..", "_实拍素材"))
TAG = os.path.join(LIVE, "标签.json")

P4 = {
    "15": "〔12-14裁定v3〕方向专扫8帧:f1掌尾根→f2背中→f3肩颈＝逆摸,后灰尾卷曲上抬同镜→P4实证(最强,逆摸+反应)",
    "11（补充3）": "〔12-14裁定v3〕8帧:f1–f5掌尾根→颈＝逆摸段,f6–f8顺摸回＝来回摸;按裁定忽略反应严谨性→P4",
    "20251112-160615": "〔12-14裁定v3〕8帧:f4–f8掌背后→背前＝逆摸段(f1–f4顺摸)→P4",
    "20251024-171835": "〔12-14裁定v3〕8帧:f5–f7掌背后→背前＝逆摸段(f1–f5顺摸)→P4",
}
CMD = {
    "动作_130": ("摇头主镜", "〔12-14裁定v3〕8帧自主往返摆(左前→正→左前→左→左前)＝摇头插入镜主镜,旁白指令+混剪用"),
    "动作_150": ("摇头备镜", "〔12-14裁定v3〕8帧小幅往返(f4→f5→f6)＝摇头备镜"),
    "动作_171": ("摇头备镜", "〔12-14裁定v3〕8帧小幅往返(f4→f5→f6)＝摇头备镜"),
    "动作_135": ("摇尾", "〔12-14裁定v3〕8帧尾平→抬→平＝摇尾插入镜"),
    "动作_141": ("摇尾", "〔12-14裁定v3〕8帧尾现→隐→现往返＝摇尾插入镜"),
    "动作_165": ("摇尾", "〔12-14裁定v3〕8帧尾抬→平往返＝摇尾插入镜"),
    "j676": ("摇尾", "〔12-14裁定v3〕尾左→右→左横摆＝摇尾插入镜(刷背同镜)"),
    "15": ("摇尾+逆摸", "〔12-14裁定v3〕尾平伸→卷曲上抬→平伸＝摇尾/尾反应插入镜"),
}
SOFA = ("16", "〔12-14裁定v3〕沙发摸+舵机＝混剪解:本条沙发抚摸镜+15尾卷/动作_130摇头插入镜,不补拍")


def run():
    d = json.load(io.open(TAG, encoding="utf-8"))
    n = 0
    for sid, note in P4.items():
        v = d[sid]
        ps = set(v.get("plays") or [])
        ps.add("P4")
        v["plays"] = sorted(ps, key=lambda p: int(p[1:]))
        if note not in (v.get("note") or ""):
            v["note"] = ((v.get("note") or "") + " " + note).strip()
        v["ruling_v3"] = "12-14"
        n += 1
    for sid, (tag, note) in CMD.items():
        v = d[sid]
        v["cmd_insert"] = tag
        if note not in (v.get("note") or ""):
            v["note"] = ((v.get("note") or "") + " " + note).strip()
        v["ruling_v3"] = "12-14"
        n += 1
    sid, note = SOFA
    v = d[sid]
    if note not in (v.get("note") or ""):
        v["note"] = ((v.get("note") or "") + " " + note).strip()
    v["ruling_v3"] = "12-14"
    n += 1
    json.dump(d, io.open(TAG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("updated:", n)
    cov = {}
    for sid, v in d.items():
        for p in v.get("plays") or []:
            cov.setdefault(p, []).append(sid)
    for p in ["P4", "P7", "P18"]:
        print(p, len(cov.get(p, [])), ",".join(cov.get(p, [])))
    print("cmd_insert:", {s: v["cmd_insert"] for s, v in d.items() if v.get("cmd_insert")})


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "run":
        run()
    else:
        print(__doc__)