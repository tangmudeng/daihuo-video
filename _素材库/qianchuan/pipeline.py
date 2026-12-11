# -*- coding: utf-8 -*-
"""
千川爆款素材库 · 全链路编排
============================
串联：采集入库(collector) → 排序导出(store) → 对标拆解(breakdown)
      → Walulu 模仿分镜(storyboard) → H3 生成衔接(.comfy/comfy_driver)。

每步独立容错：失败登记 store.failures 并写入报告，能继续的步骤继续；
拆解失败（视频缺失/ASR 不可用）时下游分镜自动跳过并给出补救指引。
--dry-run 只打印执行计划，不落盘不抓取。

用法（离线验证，全程不依赖网络/whisper/ComfyUI）:
  python pipeline.py --import samples/qianchuan_export_sample.json \
      --material-id LOCAL-USMILE-B --align-txt ../03-对标拆解与素材/rhythm-align.txt --part B --emit-h3

真实采集链路:
  python pipeline.py --import 千川导出.json --material-id <素材键> --video 素材.mp4 --emit-h3
"""
import json
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
from store import Store        # noqa: E402

PY = sys.executable


def step(name, cmd, dry):
    print("\n" + "=" * 66)
    print("[%s] %s" % (name, " ".join(str(c) for c in cmd)))
    print("=" * 66)
    if dry:
        return {"step": name, "status": "dry-run"}
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    print(r.stdout.strip())
    if r.returncode != 0:
        print(r.stderr.strip()[-1500:])
        return {"step": name, "status": "failed", "code": r.returncode,
                "stderr": r.stderr.strip()[-1500:]}
    return {"step": name, "status": "ok"}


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
    dry = "--dry-run" in args
    imp = opt("--import")
    mid = opt("--material-id")
    video = opt("--video")
    align = opt("--align-txt")
    part = opt("--part", "B")
    target = opt("--target-duration")
    emit = "--emit-h3" in args
    if not mid:
        print("需要 --material-id（素材库键/素材ID/标题关键词）")
        return 1

    results = []
    if imp:
        results.append(step("1.采集入库", [PY, BASE / "collector.py", "import", imp], dry))
    results.append(step("2.排序导出", [PY, BASE / "collector.py", "export"], dry))

    bcmd = [PY, BASE / "breakdown.py", "--material-id", mid]
    if video:
        bcmd += ["--video", video]
    if align:
        bcmd += ["--align-txt", align, "--part", part]
    results.append(step("3.对标拆解", bcmd, dry))

    if results[-1]["status"] == "failed":
        print("\n[容错] 拆解失败，跳过分镜生成。补救：登录态下载素材后 --video 指定本地文件，"
              "或提供 --align-txt 逐句对齐缓存；失败详情见 collector.py failures")
        results.append({"step": "4.模仿分镜", "status": "skipped"})
    else:
        scmd = [PY, BASE / "storyboard.py", "--material-id", mid]
        if target:
            scmd += ["--target-duration", target]
        if emit:
            scmd.append("--emit-h3")
        results.append(step("4.模仿分镜", scmd, dry))

    report = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "material_id": mid,
              "dry_run": dry, "steps": results,
              "next": "台词定稿 → .comfy/prompts.py 精修英文视觉段 → python comfy_driver.py unit UXX "
                      "→ python assemble.py 合成（生成需局域网 ComfyUI 192.168.6.246:8188 在线）"}
    rp = BASE / ("pipeline_report_%s.json" % time.strftime("%Y%m%d_%H%M%S"))
    if not dry:
        rp.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        print("\n链路报告 -> %s" % rp.name)
    ok = sum(1 for r in results if r["status"] == "ok")
    print("链路完成：ok %d / %d%s" % (ok, len(results), "（dry-run）" if dry else ""))
    print("下一步：%s" % report["next"])
    return 0 if ok >= len(results) - sum(1 for r in results if r["status"] == "skipped") else 1


if __name__ == "__main__":
    sys.exit(main())
