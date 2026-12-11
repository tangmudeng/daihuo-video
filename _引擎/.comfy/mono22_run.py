#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Walulu 22s 独白短片《你依靠我的时候》提交/回收/合成驱动（mono22）
=================================================================
对标：dy:7712730226115708992 霉豆腐猫（22.3s，拟人内心独白型，照搬档）。
复用 comfy_driver.run_unit()（上传/提交/轮询/回收/存档）与 assemble.py 的
run/probe/ts 工具，不重写提交链路；提示词见 prompts_mono22.py。

用法:
  python mono22_run.py check                 # 离线自检：字数/语速/违禁词/槽位接线
  python mono22_run.py all --dry-run --offline   # 离线出 prompt+graph 存档，不联网不提交
  python mono22_run.py all --dry-run         # 联网上传参考图但不提交（火娃确认后再跑）
  python mono22_run.py unit MONO01           # 真正提交单个单元
  python mono22_run.py all                   # 顺序提交两单元（前一个失败即中止）
  python mono22_run.py status                # 队列与显存
  python mono22_run.py collect               # 只回收已完成输出
  python mono22_run.py assemble              # 两单元拼接 + 设计时码字幕 + 切镜验收

关键接线（勿回退）:
  comfy_driver 的模板预接 ref_image_1=R1(妈妈)、ref_image_2=R2(外星人)，
  build_graph 只增不删。本片外星人不登场，故在 build_graph 之后把 node 365
  的文件覆盖为 R3_face_clean.jpg（Walulu 无嘴脸特写，已裁掉底部字幕带），
  使 slot2/slot3 同为 Walulu 本体；文本用「R2 与 R3 是同一只玩具」＋
  「exactly one」纯正向计数压住复制。参考图仍为 3 路，远低于 8 路上限。

时码:
  H3 每单元实际 10.125s，两单元合计 20.25s（≤30s 要求）。
  字幕为设计时码初版；生成后须逐单元 ASR 校准（v02/v03 经验：切点系统性
  后移 0.2-1.4s）。本轮按火娃要求未跑 whisper。
"""

import json
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

import comfy_driver as D          # noqa: E402  复用提交链路
import prompts_mono22 as M        # noqa: E402  本片提示词
import assemble as A              # noqa: E402  复用 run/probe/ts

OUT_NAME = "walulu_mono22_16x9"
ORDER = ["MONO01", "MONO02"]

# 设计时码字幕（初版，生成后以 ASR 校准）；[玩]＝玩具内心独白声部
SUBS = [
    (0.000, 1.800, "玩", "你依靠我的时候，"),
    (1.800, 3.600, "玩", "有没有想过我会被压扁。"),
    (3.600, 5.600, "玩", "骗你的。"),
    (5.600, 7.600, "玩", "我只想被你多抱一会儿。"),
    (7.600, 10.125, "玩", "久一点也没关系。"),
    (10.125, 11.825, "玩", "你今天说的那句话，"),
    (11.825, 13.525, "玩", "明天我还记得。"),
    (13.525, 15.225, "玩", "我是瓦露露，"),
    (15.225, 16.925, "玩", "一只会记事的毛绒。"),
    (16.925, 18.625, "玩", "你慢慢说，我慢慢记。"),
    (18.625, 20.250, "玩", "今晚，也让你靠着。"),
]


# ----------------------------------------------------------------------------
# 槽位覆盖：把预接的外星人 slot2 换成 Walulu 干净脸特写
# ----------------------------------------------------------------------------
_orig_build_graph = D.build_graph


def _build_graph_mono(prompt_text, duration, unit_id, seed=None, refs=None,
                      ref_files=None):
    g = _orig_build_graph(prompt_text, duration, unit_id, seed=seed, refs=refs,
                          ref_files=ref_files)
    # node 365 原为外星人；本片改为 Walulu 脸特写（同一只玩具的第二参考）
    g[D.N_IMG_ALIEN]["inputs"]["image"] = M.REF_FACE
    g[D.N_IMG_ALIEN]["_meta"] = {"title": "LoadImage %s (Walulu face)" % M.REF_FACE}
    # 断言：slot1=妈妈 slot2=Walulu脸 slot3=Walulu转身，且无外星人文件残留
    c = g[D.N_COND]["inputs"]
    assert c["ref_images.ref_image_1"] == [D.N_IMG_MOM, 0]
    assert c["ref_images.ref_image_2"] == [D.N_IMG_ALIEN, 0]
    assert c["ref_images.ref_image_3"] == [D.N_IMG_WALULU, 0]
    assert g[D.N_IMG_ALIEN]["inputs"]["image"] == M.REF_FACE
    assert g[D.N_IMG_WALULU]["inputs"]["image"] == D.REF_WALULU
    for slot in ("ref_images.ref_image_4", "ref_images.ref_image_5",
                 "ref_images.ref_image_6", "ref_images.ref_image_7",
                 "ref_images.ref_image_8", "ref_images.ref_image_9"):
        assert slot not in c, "本片只喂 3 路参考图，%s 不应接线" % slot
    return g


D.build_graph = _build_graph_mono


def _upload_face():
    """run_unit 的上传清单是 v05 固定九图，不含本片新增脸特写，单独补传。"""
    local = D.ASSETS / M.REF_FACE
    if not local.exists():
        raise SystemExit("缺少参考图 %s（请先由 R3_nomouth_face_ref.jpg 裁掉字幕带生成）"
                         % local)
    try:
        r = D.upload_image(local)
        print("  上传参考图 %s -> %s" % (local.name, r.get("name")))
    except Exception as e:
        print("  [warn] 上传 %s 失败（可能已存在）: %s" % (local.name, e))


# ----------------------------------------------------------------------------
# 离线自检
# ----------------------------------------------------------------------------
def cmd_check():
    print("=" * 70)
    print("mono22 离线自检（不联网）")
    print("=" * 70)
    rc = subprocess.run([sys.executable, str(BASE / "prompts_mono22.py")])
    bad = rc.returncode != 0
    print("\n参考图接线计划:")
    print("  slot1 ref_image_1 = %s（妈妈 R1）" % D.REF_MOM)
    print("  slot2 ref_image_2 = %s（Walulu 无嘴脸特写，覆盖原外星人槽）" % M.REF_FACE)
    print("  slot3 ref_image_3 = %s（Walulu 六视图转身）" % D.REF_WALULU)
    for f in (D.REF_MOM, M.REF_FACE, D.REF_WALULU):
        p = D.ASSETS / f
        print("  %s %s" % ("✓" if p.exists() else "✗ 缺失", p))
        if not p.exists():
            bad = True
    # 离线干跑一遍图构建，确认槽位断言通过
    for uid in ORDER:
        pt, dur = M.UNITS[uid]
        g = _build_graph_mono(pt, dur, uid, refs=M.REFS[uid])
        n_ref = sum(1 for k in g[D.N_COND]["inputs"] if k.startswith("ref_images."))
        print("  %s graph ok｜参考图 %d 路｜时长 %ss｜prompt %d 字符"
              % (uid, n_ref, g[D.N_DUR]["inputs"]["value"], len(pt)))
    print("\n字幕 %d 条｜设计总时长 %.3fs" % (len(SUBS), SUBS[-1][1]))
    print("自检:", "失败" if bad else "通过")
    return 1 if bad else 0


# ----------------------------------------------------------------------------
# 回收（复用 driver 的 history 解析口径，只认 MONO 前缀）
# ----------------------------------------------------------------------------
def cmd_collect():
    h = D.http_json("/history?max_items=40")
    D.OUT.mkdir(parents=True, exist_ok=True)
    n = 0
    for pid, rec in h.items():
        for nid, o in (rec.get("outputs", {}) or {}).items():
            for item in (o.get("gifs") or o.get("videos") or []):
                fn = item.get("filename", "")
                if not fn.startswith("walulu_MONO"):
                    continue
                uid = fn[len("walulu_"):].split("_")[0]
                dest = D.OUT / ("%s.mp4" % uid)
                if dest.exists():
                    continue
                D.download_view(fn, item.get("subfolder", ""),
                                item.get("type", "output"), dest)
                print("回收 %s -> %s" % (fn, dest))
                n += 1
    print("共回收 %d 个" % n)
    return 0


# ----------------------------------------------------------------------------
# 合成：两单元归一化 + concat + 字幕 + 切镜验收 + 宫格
# ----------------------------------------------------------------------------
def cmd_assemble():
    files = []
    for u in ORDER:
        exact = D.OUT / ("%s.mp4" % u)
        if exact.exists():
            files.append(exact)
            continue
        cand = sorted(D.OUT.glob("%s_*.mp4" % u))
        if not cand:
            raise SystemExit("缺少单元文件 %s（目录 %s）；先跑 unit/all 或 collect"
                             % (u, D.OUT))
        files.append(cand[-1])
    print("输入单元:")
    for f in files:
        print("  %s  %s" % (f.name, A.probe(f).replace("\n", " | ")[:120]))

    n = len(files)
    args = [A.FFMPEG, "-hide_banner", "-loglevel", "error", "-y"]
    for f in files:
        args += ["-i", str(f)]
    fc = []
    for i in range(n):
        fc.append("[%d:v]scale=%d:%d:force_original_aspect_ratio=decrease,"
                  "pad=%d:%d:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=%d,format=yuv420p[v%d];"
                  % (i, A.W, A.H, A.W, A.H, A.FPS, i))
        fc.append("[%d:a]aresample=48000,aformat=sample_fmts=fltp:"
                  "channel_layouts=stereo[a%d];" % (i, i))
    fc.append("".join("[v%d][a%d]" % (i, i) for i in range(n)))
    fc.append("concat=n=%d:v=1:a=1[vcat][aout];" % n)
    fc.append("[vcat]null[vout]")
    out_mp4 = A.OUT_DIR / (OUT_NAME + ".mp4")
    args += ["-filter_complex", "".join(fc), "-map", "[vout]", "-map", "[aout]",
             "-c:v", "libx264", "-crf", "19", "-preset", "medium",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
             str(out_mp4)]
    print("合成中（%d 单元归一化 + concat）..." % n)
    A.run(args)
    print("成片 -> %s" % out_mp4)

    srt = A.OUT_DIR / (OUT_NAME + ".srt")
    lines = []
    for i, (a, b, who, txt) in enumerate(SUBS, 1):
        lines += [str(i), "%s --> %s" % (A.ts(a), A.ts(b)),
                  "[%s] %s" % (who, txt), ""]
    srt.write_text("\n".join(lines), encoding="utf-8")
    print("字幕 -> %s (%d 条，设计时码初版，须 ASR 校准)" % (srt, len(SUBS)))

    r = subprocess.run([A.FFMPEG, "-hide_banner", "-nostats", "-i", str(out_mp4),
                        "-vf", "select=gt(scene\\,0.20),showinfo", "-f", "null", "-"],
                       capture_output=True, text=True)
    cuts = re.findall(r"pts_time:([0-9.]+)", r.stderr)
    print("\n成片切镜检测(阈值0.20): %d 刀（设计 %d 刀）"
          % (len(cuts), sum(M.UNITS[u][0].count("[Shot ") for u in ORDER)))
    print("  " + " ".join("%.2f" % float(c) for c in cuts))

    sheet = A.OUT_DIR / (OUT_NAME + "_sheet.jpg")
    A.run([A.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", str(out_mp4),
           "-vf", "fps=1/2,scale=320:-1,tile=5x2", "-frames:v", "1", str(sheet)])
    print("宫格 -> %s" % sheet)
    return 0


# ----------------------------------------------------------------------------
def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1
    cmd = args[0]
    dry = "--dry-run" in args
    offline = "--offline" in args

    if cmd == "check":
        return cmd_check()
    if cmd == "status":
        D.cmd_status()
        return 0
    if cmd == "collect":
        return cmd_collect()
    if cmd == "assemble":
        return cmd_assemble()

    if offline:
        D.upload_image = lambda p: {"name": Path(p).name}
        print("[offline] 跳过参考图上传，仅本地存档")

    if cmd not in ("unit", "all"):
        print("未知命令 %s" % cmd)
        print(__doc__)
        return 1

    targets = ORDER if cmd == "all" else [args[1].upper()] if len(args) > 1 else []
    if not targets:
        print("需要单元 ID，例如: python mono22_run.py unit MONO01")
        return 1
    for uid in targets:
        if uid not in M.UNITS:
            print("未知单元 %s，可用: %s" % (uid, ", ".join(ORDER)))
            return 1

    if not offline:
        _upload_face()

    client_id = uuid.uuid4().hex
    results = []
    for uid in targets:
        pt, dur = M.UNITS[uid]
        res = D.run_unit(uid, pt, dur, client_id, dry_run=dry,
                         refs=M.REFS[uid])
        results.append(res)
        if res and not res.get("ok"):
            print("!! %s 失败，中止后续单元" % uid)
            break

    rep = D.ARCHIVE / ("report_mono22_%s.json" % time.strftime("%Y%m%d_%H%M%S"))
    D.ARCHIVE.mkdir(parents=True, exist_ok=True)
    rep.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n汇总写入 %s" % rep)
    if dry:
        print("[dry-run] 未提交。火娃确认后去掉 --dry-run 再跑。")
    else:
        ok = sum(1 for r in results if r and r.get("ok"))
        print("成功 %d / %d" % (ok, len([r for r in results if r])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
