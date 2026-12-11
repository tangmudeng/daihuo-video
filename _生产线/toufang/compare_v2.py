# -*- coding: utf-8 -*-
"""P1 v1 / v2 同机位抽帧对比 —— 产品形态与真实感的可核查证据。

首轮实测变异点（2026-12-09 抽帧）：
  第 1s / 27s 抱在怀里 → 长出前爪与腿，趴卧圆面包变竖立坐姿
  第 18s 特写         → 眼睛放大成反光玻璃球，绒毛变长，灰斑扩大
  第 22s 桌面         → 唯一合格镜
本轮四把锁就是冲着这三处去的，所以对比帧必须落在同一时间点上。

用法:
  python compare_v2.py            # 抽帧 + 拼图 + 写 out/P1_v1v2对比.json
"""
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
import paths as P  # noqa: E402
PREVIEW = P.FILM_DIR["P1"] / "首轮存档"
V1 = PREVIEW / "v1_archive" / "walulu_P1_9x16.mp4"
V2 = PREVIEW / "walulu_P1_9x16.mp4"
WORK = P.FILM_DIR["P1"] / "形态诊断" / "p1_compare"
WORK.mkdir(parents=True, exist_ok=True)

# (时间点, 该帧要验收什么, 首轮问题)
PROBES = [
    (1.0,  "抱姿·产品有无四肢", "首轮长出前爪与腿，身体竖立"),
    (7.0,  "膝上姿·loaf 是否保持", "首轮身体轮廓不稳"),
    (12.0, "妈妈面部·皮肤纹理与年龄感", "首轮渲染感、读作40+"),
    (14.5, "裸手微距·触摸同镜", "首轮绒毛变长"),
    (18.0, "玩具特写·眼睛材质与直径", "首轮眼睛放大成反光玻璃球"),
    (22.0, "桌面姿·灰斑面积", "首轮此镜合格，作为基准"),
    (27.0, "抱回胸前·产品有无四肢", "首轮再次长腿"),
    (29.5, "收尾·场景生活痕迹", "首轮样板间感"),
]


def grab(src, t, dst):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-ss", "%.3f" % t, "-i", str(src), "-frames:v", "1",
                    "-vf", "scale=360:-1", str(dst)], check=True)
    return dst


def main():
    if not V2.exists():
        raise SystemExit("v2 成片尚未生成：%s" % V2)
    rows = []
    for i, (t, what, old) in enumerate(PROBES, 1):
        a = grab(V1, t, WORK / ("p%02d_v1.jpg" % i)) if V1.exists() else None
        b = grab(V2, t, WORK / ("p%02d_v2.jpg" % i))
        pair = WORK / ("pair_%02d.jpg" % i)
        if a:
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                            "-i", str(a), "-i", str(b), "-filter_complex",
                            "[0:v][1:v]hstack=inputs=2", "-frames:v", "1",
                            str(pair)], check=True)
        rows.append(dict(idx=i, t=t, check=what, v1_issue=old,
                         v1=str(a) if a else None, v2=str(b),
                         pair=str(pair) if a else str(b)))
        print("  %5.1fs  %-22s -> %s" % (t, what, pair.name))

    # 八对拼成一张总览（4行2列）
    sheet = WORK / "compare_sheet.jpg"
    args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    for r in rows:
        args += ["-i", r["pair"]]
    n = len(rows)
    fc = "".join("[%d:v]scale=720:-1[s%d];" % (i, i) for i in range(n))
    fc += "".join("[s%d]" % i for i in range(n))
    fc += "xstack=inputs=%d:layout=%s" % (
        n, "|".join("%d_%d" % ((i % 2) * 720, (i // 2) * 640) for i in range(n)))
    args += ["-filter_complex", fc, "-frames:v", "1", str(sheet)]
    subprocess.run(args, check=True)
    (WORK / "P1_v1v2对比.json").write_text(
        json.dumps(dict(probes=rows, sheet=str(sheet)), ensure_ascii=False, indent=1),
        encoding="utf-8")
    print("总览 -> %s" % sheet)
    print("-> out/P1_v1v2对比.json")


if __name__ == "__main__":
    main()