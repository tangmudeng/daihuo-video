# -*- coding: utf-8 -*-
"""修复目录重排后活数据里的陈旧媒体路径（2026-12-10）。

只改**活数据**：materials.db 的 local_video、筛选清单.json、breakdowns/*.json|md、
exports/Walulu对标总结.html。
**不改历史存档**：_引擎/.comfy/runs/report_*.json（生成时的历史记录）、
首轮存档/过程存档 QC（历史验收快照）、exports/materials_*.json（采集快照）、
samples/（样例）、LibTV jobs（已放弃线的存档）。改这些等于篡改历史事实。

规则：旧路径片段 -> 新路径片段；替换后**校验完整路径真实存在**才落盘，
否则整条/整文件跳过并报告（绝不写入指向不存在文件的路径）。
用法：python fix_media_paths.py [--dry-run]
"""
import re
import sqlite3
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent          # _生产线/toufang
LINE = HERE.parent.parent                        # 带货内容设计-投流素材
VBD = LINE.parent                                # video-breakdown
LIB = LINE / "_素材库" / "qianchuan"
DRY = "--dry-run" in sys.argv

MAP = [
    ("video-breakdown/qianchuan/", "video-breakdown/带货内容设计-投流素材/_素材库/qianchuan/"),
    ("video-breakdown/usmile-a.mp4", "video-breakdown/带货内容设计-投流素材/_对标素材/usmile-a.mp4"),
    ("video-breakdown/usmile-b.mp4", "video-breakdown/带货内容设计-投流素材/_对标素材/usmile-b.mp4"),
    ("video-breakdown/usmile-a-audio.wav", "video-breakdown/带货内容设计-投流素材/_对标素材/usmile-a-audio.wav"),
    ("video-breakdown/usmile-b-audio.wav", "video-breakdown/带货内容设计-投流素材/_对标素材/usmile-b-audio.wav"),
]
# 新路径前缀（用于替换后抽出完整路径做存在性校验）
NEW_PREFIX = "video-breakdown/带货内容设计-投流素材/"


def pairs(old, new):
    """确定性配对：正/反斜杠 × JSON 转义/非转义，共 4 组，先长后短。"""
    out = []
    for sep in ("/", "\\"):
        ov, nv = old.replace("/", sep), new.replace("/", sep)
        out.append((ov, nv))
        out.append((ov.replace("\\", "\\\\"), nv.replace("\\", "\\\\")))
    return sorted(out, key=lambda x: len(x[0]), reverse=True)


def apply(text):
    n = 0
    for old, new in MAP:
        for ov, nv in pairs(old, new):
            if ov in text:
                n += text.count(ov)
                text = text.replace(ov, nv)
    return text, n


def targets_in(text):
    """抽出替换后所有指向新位置的完整路径（还原转义与分隔符）。"""
    flat = text.replace("\\\\", "\\").replace("\\", "/")
    out = set()
    for m in re.finditer(re.escape(NEW_PREFIX) + r"[^\s\"'<>|）)，,；;]+", flat):
        s = m.group(0)
        idx = s.find("video-breakdown/")
        out.add(VBD / s[idx + len("video-breakdown/"):])
    return out


def fix_db():
    c = sqlite3.connect(LIB / "materials.db")
    rows = c.execute("select dedup_key,local_video from materials "
                     "where local_video is not null and local_video!=''").fetchall()
    ok = skip = 0
    for key, lv in rows:
        new, n = apply(lv)
        if not n:
            continue
        if Path(new).exists():
            print("  [db] %s\n        -> %s" % (key, new))
            if not DRY:
                c.execute("update materials set local_video=? where dedup_key=?", (new, key))
            ok += 1
        else:
            print("  [db] %s 跳过：目标不存在 %s" % (key, new))
            skip += 1
    if not DRY:
        c.commit()
    c.close()
    return ok, skip


def fix_files():
    targets = [LINE / "_筛选与排期" / "筛选清单.json",
               LIB / "exports" / "Walulu对标总结.html"]
    targets += sorted((LIB / "breakdowns").glob("*.json"))
    targets += sorted((LIB / "breakdowns").glob("*.md"))
    ok = skip = 0
    for p in targets:
        if not p.exists():
            continue
        t = p.read_text(encoding="utf-8")
        new, n = apply(t)
        if not n:
            continue
        tg = targets_in(new)
        bad = [x for x in tg if not x.exists()]
        if bad:
            print("  [%s] 整文件跳过：%d 个目标不存在" % (p.name, len(bad)))
            for b in bad[:3]:
                print("        %s" % b)
            skip += 1
            continue
        print("  [%s] %d 处，%d 个目标全部存在" % (p.name, n, len(tg)))
        if not DRY:
            p.write_text(new, encoding="utf-8")
        ok += n
    return ok, skip


if __name__ == "__main__":
    print("=" * 70)
    print("模式：%s" % ("DRY-RUN" if DRY else "执行"))
    a, sa = fix_db()
    b, sb = fix_files()
    print("=" * 70)
    print("db 修复 %d 条（跳过 %d）｜文件修复 %d 处（整文件跳过 %d）" % (a, sa, b, sb))
