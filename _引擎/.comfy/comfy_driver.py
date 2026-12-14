#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Walulu 带货视频 ComfyUI 自动化驱动
====================================
局域网 ComfyUI (RTX 4090) + MiniMax H3 Ref2VA 全能参考，逐生成单元出片。

用法:
  python comfy_driver.py probe                 # 5s 探针：验证 16:9 + 多Shot快切 + 跨切台词
  python comfy_driver.py unit U01              # 只跑 U01
  python comfy_driver.py all                   # 顺序跑全部单元
  python comfy_driver.py all --dry-run         # 只生成 prompt/图，不提交
  python comfy_driver.py status                # 查看队列与显存
  python comfy_driver.py collect               # 只回收已完成输出，不提交

设计要点:
  - 复用 history 中已验收成功那次提交(记录6)的 API 图作模板，只改动必要字段。
  - Ref2VA 全能参考：不用首帧，参考图走 ref_image_1 / ref_image_2 槽位。
  - 输出按单元名区分 filename_prefix，便于精确回收。
  - 每个单元的提示词与提交图都落盘存档，可复查、可重跑。
"""

import json
import os
import sys
import time
import uuid
import urllib.request
import urllib.parse
import urllib.error
import mimetypes
from pathlib import Path

# ----------------------------------------------------------------------------
# 配置
# ----------------------------------------------------------------------------
COMFY = "http://192.168.6.246:8188"
BASE = Path(__file__).resolve().parent          # 带货内容设计-投流素材/_引擎/.comfy
LINE = BASE.parent.parent                       # 带货内容设计-投流素材
VBD = LINE.parent                               # video-breakdown
ASSETS = LINE / "_公共资产"

# 2026-12-10 目录规则：方向内按单个视频项目分，项目自持 单元/成片/字幕/验收。
FILM_DIR = {"P1": "P1-瞒着老公买的", "P2": "P2-它接得住", "P3": "P3-毛绒凭什么"}
VARIANT_DIR = {"P1A": "A版-首轮基线", "P1B": "B版-真实感"}


def project_dirs(key):
    """按片/版本返回该项目自持目录（P1A/P1B 同属 P1 项目下两个版本）。"""
    film = "P1" if key in VARIANT_DIR else key
    proj = LINE / FILM_DIR[film]
    sub = proj / VARIANT_DIR[key] if key in VARIANT_DIR else proj / "生成"
    return dict(proj=proj, base=sub, units=sub / "单元", film=sub / "成片",
                srt=sub / "字幕", qc=sub / "验收",
                archive=sub / "02-提示词与提交存档", asr=sub / "单元" / "asr")


def set_project(key):
    """把 OUT/ARCHIVE 切到该视频项目自持目录；返回项目目录字典。"""
    global OUT, ARCHIVE
    d = project_dirs(key)
    OUT, ARCHIVE = d["units"], d["archive"]
    return d


OUT = project_dirs("P1B")["units"]
ARCHIVE = BASE / "runs"

TEMPLATE = BASE / "template_api_graph.json"

# 服务器端已上传的参考图文件名（由 upload 返回，保持原名）
REF_MOM = "R1_mom_turnaround.jpg"      # node 364 -> ref_image_1
REF_ALIEN = "R2_alien_turnaround.jpg"  # node 365 -> ref_image_2
REF_WALULU = "R3_walulu_turnaround.jpg"          # node 366 -> ref_image_3
REF_GEN1 = "R4_gen1_teddy_turnaround.png"        # node 367 -> ref_image_4
REF_GEN2 = "R5_gen2_sound_toy_turnaround.png"    # node 368 -> ref_image_5
REF_BOX = "R6_box_turnaround.jpg"                # node 369 -> ref_image_6（v04 实物包装盒）
REF_BAG = "R7_bag_turnaround.jpg"                # node 370 -> ref_image_7（v04 实物手提袋）
REF_HOOD = "R8_hood.jpg"                         # node 374 -> ref_image_8（v05 双12赠品头套实物）
REF_CLIPS = "R9_clips.png"                       # node 375 -> ref_image_9（v05 双12赠品发卡实物）

# 模板节点 ID（来自 history 记录6，已验收成功）
N_PROMPT = "339"       # PrimitiveStringMultiline -> integrated prompt
N_RESO = "340"         # ResolutionSelector
N_DUR = "350"          # PrimitiveFloat 时长(秒)
N_COMBINE = "360"      # VHS_VideoCombine
N_COND = "363"         # MiniMaxH3AudioConditioningT8
N_IMG_MOM = "364"      # LoadImage
N_IMG_ALIEN = "365"    # LoadImage
N_IMG_WALULU = "366"   # LoadImage（v03 新增）
N_IMG_GEN1 = "367"     # LoadImage（v03 新增）
N_IMG_GEN2 = "368"     # LoadImage（v03 新增）
N_IMG_BOX = "369"      # LoadImage（v04 新增，实物包装盒）
N_IMG_BAG = "370"      # LoadImage（v04 新增，实物手提袋）
N_IMG_HOOD = "374"     # LoadImage（v05 新增，赠品头套实物；372/373 已被模型节点占用）
N_IMG_CLIPS = "375"    # LoadImage（v05 新增，赠品发卡实物）
N_NOISE = "348"        # RandomNoise
N_UNET = "358"         # UNETLoader
N_SAMPLER = "357"      # MiniMaxH3MultiRateSamplerEXPT8

# 16:9 输出规格（工作流尺寸表实测：0.9MP / multiple 32 -> 1280x736）
ASPECT = "16:9 (Widescreen)"
MEGAPIXELS = 0.9
MULTIPLE = 32

POLL_INTERVAL = 10       # 秒
POLL_TIMEOUT = 3600      # 单单元最长等待


# ----------------------------------------------------------------------------
# HTTP 基础
# ----------------------------------------------------------------------------
def http_json(path, data=None, timeout=120):
    url = COMFY + path
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(
            url, data=body, headers={"Content-Type": "application/json"}
        )
    else:
        req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def upload_image(local_path):
    """上传图片到 ComfyUI input 目录，返回服务器文件名。"""
    local_path = Path(local_path)
    boundary = "----wb%s" % uuid.uuid4().hex
    fname = local_path.name
    ctype = mimetypes.guess_type(fname)[0] or "image/jpeg"
    with open(local_path, "rb") as f:
        content = f.read()
    parts = []
    for key, val in (("image", None), ("overwrite", "true"), ("type", "input")):
        if key == "image":
            parts.append(
                ('--%s\r\nContent-Disposition: form-data; name="image"; '
                 'filename="%s"\r\nContent-Type: %s\r\n\r\n' % (boundary, fname, ctype)).encode("utf-8")
            )
            parts.append(content)
            parts.append(b"\r\n")
        else:
            parts.append(
                ('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n'
                 % (boundary, key, val)).encode("utf-8")
            )
    parts.append(("--%s--\r\n" % boundary).encode("utf-8"))
    body = b"".join(parts)
    req = urllib.request.Request(
        COMFY + "/upload/image",
        data=body,
        headers={"Content-Type": "multipart/form-data; boundary=%s" % boundary},
    )
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode("utf-8"))


def download_view(filename, subfolder, ftype, dest):
    q = urllib.parse.urlencode(
        {"filename": filename, "subfolder": subfolder, "type": ftype}
    )
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(COMFY + "/view?" + q, timeout=600) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    return dest


# ----------------------------------------------------------------------------
# 工作流图构建
# ----------------------------------------------------------------------------
ALL_REFS = ["R1", "R2", "R3", "R4", "R5"]


def build_graph(prompt_text, duration, unit_id, seed=None, refs=None,
                ref_files=None):
    """基于已验收模板构造 API 图，只改必要字段。
    refs = 参考图键列表，如 ["R1","R2"] / ["R1","R2","R3"] / ALL_REFS。
    ref_files = 键->服务器文件名 覆盖表（v05：U14 把赠品头套/发卡装进闲置的
    R4/R5 槽位——conditioning 后端实测只接受 ref_image_1..8 八路，第 9 路报
    TypeError，故 R8/R9 槽位弃用）。
    原则（v03 二轮教训）：单元里不登场的产品，其参考图一律不喂——
    H3 Ref2VA 参考图会把对应物体"吸引"进画面，文本禁入压不住
    （U02/U04 首轮露产品、U10/U12 二轮露旧玩具均因此）。"""
    refs = refs or ALL_REFS
    ref_files = ref_files or {}
    g = json.loads(TEMPLATE.read_text(encoding="utf-8"))

    # 提示词
    g[N_PROMPT]["inputs"]["value"] = prompt_text

    # 16:9 尺寸
    g[N_RESO]["inputs"]["aspect_ratio"] = ASPECT
    g[N_RESO]["inputs"]["megapixels"] = MEGAPIXELS
    g[N_RESO]["inputs"]["multiple"] = MULTIPLE

    # 时长
    g[N_DUR]["inputs"]["value"] = float(duration)

    # 参考图（Ref2VA 全能参考，不用首帧）
    g[N_IMG_MOM]["inputs"]["image"] = REF_MOM
    g[N_IMG_ALIEN]["inputs"]["image"] = REF_ALIEN

    # v03/v04/v05：产品、包装与赠品参考图（R3-R8 槽位），按单元清单开关；
    # 槽位文件可被 ref_files 覆盖（U14：R4=头套、R5=发卡）
    for key, nid, ref, slot in (
            ("R3", N_IMG_WALULU, REF_WALULU, "ref_images.ref_image_3"),
            ("R4", N_IMG_GEN1, REF_GEN1, "ref_images.ref_image_4"),
            ("R5", N_IMG_GEN2, REF_GEN2, "ref_images.ref_image_5"),
            ("R6", N_IMG_BOX, REF_BOX, "ref_images.ref_image_6"),
            ("R7", N_IMG_BAG, REF_BAG, "ref_images.ref_image_7"),
            ("R8", N_IMG_HOOD, REF_HOOD, "ref_images.ref_image_8")):
        if key not in refs:
            continue
        ref = ref_files.get(key, ref)
        g[nid] = {
            "class_type": "LoadImage",
            "inputs": {"image": ref},
            "_meta": {"title": "LoadImage %s" % ref},
        }
        g[N_COND]["inputs"][slot] = [nid, 0]

    # 输出前缀按单元区分，便于精确回收
    g[N_COMBINE]["inputs"]["filename_prefix"] = "MiniMaxH3/walulu_%s" % unit_id

    # conditioning：沿用已验收参数
    c = g[N_COND]["inputs"]
    c["task_type"] = "auto"
    c["audio_mode"] = "native"
    c["audio_denoise_strength"] = 1.0
    c["add_source_as_reference"] = False
    c["prompt_primary_audio_ordinal"] = 0
    c["strict_prompt_tags"] = True
    c["ref_image_size"] = "match"
    c["reference_video_policy"] = "official_2_to_15s"

    # 采样：沿用已验收 8/10/12/3
    s = g[N_SAMPLER]["inputs"]
    s["video_steps"] = 8
    s["audio_steps"] = 10
    s["shift_video"] = 12.0
    s["shift_audio"] = 3.0

    # 随机种子（固定值则每单元可复现；传 None 保持模板值）
    if seed is not None:
        g[N_NOISE]["inputs"]["noise_seed"] = seed

    return g


def submit(graph, client_id):
    return http_json("/prompt", {"prompt": graph, "client_id": client_id})


def wait_done(prompt_id, client_id, label=""):
    """轮询直到该 prompt 完成或报错。"""
    t0 = time.time()
    last_q = None
    while True:
        el = time.time() - t0
        if el > POLL_TIMEOUT:
            return {"ok": False, "reason": "timeout after %ds" % POLL_TIMEOUT}
        try:
            h = http_json("/history/%s" % prompt_id)
        except Exception as e:
            print("  [warn] history 读取失败 %s，重试" % e)
            time.sleep(POLL_INTERVAL)
            continue

        if prompt_id in h:
            rec = h[prompt_id]
            st = rec.get("status", {})
            sstr = st.get("status_str")
            if sstr == "success" or rec.get("outputs"):
                return {"ok": True, "record": rec, "elapsed": el}
            if sstr == "error":
                return {"ok": False, "reason": "execution error",
                        "detail": st.get("messages"), "elapsed": el}

        # 队列进度
        try:
            q = http_json("/queue")
            run = q.get("queue_running", [])
            pend = q.get("queue_pending", [])
            cur = "running" if any(x[1] == prompt_id for x in run) else (
                "pending(#%d)" % (1 + [x[1] for x in pend].index(prompt_id))
                if any(x[1] == prompt_id for x in pend) else "?")
            if cur != last_q:
                print("  [%s] %.0fs 队列状态=%s 待处理=%d" % (label, el, cur, len(pend)))
                last_q = cur
        except Exception:
            pass
        time.sleep(POLL_INTERVAL)


def collect_outputs(record, unit_id):
    """从 history 记录里取 VHS_VideoCombine 输出并下载。"""
    got = []
    outs = record.get("outputs", {}) or {}
    for nid, o in outs.items():
        for item in (o.get("gifs") or o.get("videos") or []):
            fn = item.get("filename")
            sub = item.get("subfolder", "")
            typ = item.get("type", "output")
            if not fn:
                continue
            dest = OUT / ("%s%s" % (unit_id, Path(fn).suffix))
            download_view(fn, sub, typ, dest)
            got.append({"local": str(dest), "server_filename": fn,
                        "metadata": item.get("metadata")})
    return got


# ----------------------------------------------------------------------------
# 状态
# ----------------------------------------------------------------------------
def cmd_status():
    st = http_json("/system_stats")
    q = http_json("/queue")
    dev = (st.get("devices") or [{}])[0]
    print("ComfyUI %s | torch %s" % (st.get("system", {}).get("comfyui_version"),
                                     st.get("system", {}).get("torch_version")))
    print("设备: %s  显存 %.1f/%.1f GB" % (
        dev.get("name"),
        (dev.get("vram_total", 0) - dev.get("vram_free", 0)) / 1e9,
        dev.get("vram_total", 0) / 1e9))
    print("队列: running=%d pending=%d" % (len(q.get("queue_running", [])),
                                           len(q.get("queue_pending", []))))
    for x in q.get("queue_running", []):
        print("   运行中 prompt_id=%s" % x[1])
    for x in q.get("queue_pending", [])[:10]:
        print("   等待中 prompt_id=%s" % x[1])


# ----------------------------------------------------------------------------
# 主流程
# ----------------------------------------------------------------------------
def run_unit(unit_id, prompt_text, duration, client_id, dry_run=False, seed=None,
             refs=None, ref_files=None):
    print("=" * 70)
    print("单元 %s | 时长 %ss | 16:9 %s/%sMP | 参考图 %s%s" % (
        unit_id, duration, ASPECT, MEGAPIXELS, refs or ALL_REFS,
        (" 覆盖=%s" % ref_files) if ref_files else ""))
    print("=" * 70)

    ARCHIVE.mkdir(parents=True, exist_ok=True)
    (ARCHIVE / ("%s_prompt.txt" % unit_id)).write_text(prompt_text, encoding="utf-8")

    graph = build_graph(prompt_text, duration, unit_id, seed=seed, refs=refs,
                        ref_files=ref_files)
    (ARCHIVE / ("%s_graph.json" % unit_id)).write_text(
        json.dumps(graph, ensure_ascii=False, indent=1), encoding="utf-8")

    # 参考图确保已上传
    for local, name in ((ASSETS / "R1_mom_turnaround.jpg", REF_MOM),
                        (ASSETS / "R2_alien_turnaround.jpg", REF_ALIEN),
                        (ASSETS / "R3_walulu_turnaround.jpg", REF_WALULU),
                        (ASSETS / "R4_gen1_teddy_turnaround.png", REF_GEN1),
                        (ASSETS / "R5_gen2_sound_toy_turnaround.png", REF_GEN2),
                        (ASSETS / "R6_box_turnaround.jpg", REF_BOX),
                        (ASSETS / "R7_bag_turnaround.jpg", REF_BAG),
                        (ASSETS / "R8_hood.jpg", REF_HOOD),
                        (ASSETS / "R9_clips.png", REF_CLIPS)):
        if local.exists():
            try:
                r = upload_image(local)
                print("  上传参考图 %s -> %s" % (local.name, r.get("name")))
            except Exception as e:
                print("  [warn] 上传 %s 失败（可能已存在）: %s" % (local.name, e))
    # v7r6 根因修复：ref_files 覆盖项（如 U01 墙面裁切ref）此前不在上传循环→服务器404→
    # LoadImage 悬空→执行器静默跳过（0.2s success＋outputs空）。覆盖项必须确保在服务器：
    for name in (ref_files or {}).values():
        local = ASSETS / name
        if local.exists():
            try:
                r = upload_image(local)
                print("  上传覆盖ref %s -> %s" % (local.name, r.get("name")))
            except Exception as e:
                print("  [warn] 上传覆盖ref %s 失败: %s" % (local.name, e))

    if dry_run:
        print("  [dry-run] 已存档，不提交")
        return None

    res = submit(graph, client_id)
    pid = res.get("prompt_id")
    num = res.get("number")
    print("  已提交 prompt_id=%s number=%s" % (pid, num))

    r = wait_done(pid, client_id, label=unit_id)
    if not r.get("ok"):
        print("  [FAIL] %s" % r.get("reason"))
        print("  detail: %s" % json.dumps(r.get("detail"), ensure_ascii=False)[:800])
        return {"unit": unit_id, "ok": False, "reason": r.get("reason")}

    rec = r["record"]
    print("  生成完成，用时 %.0fs" % r.get("elapsed", 0))
    files = collect_outputs(rec, unit_id)
    if not files:
        # v7r6 实证：服务器偶发 execution_cached＋0.2s success＋outputs 空＝静默假成功；
        # 必须 fail-loud 让 submit2 报错重试，不得无下载报 DONE。
        return {"unit": unit_id, "ok": False,
                "reason": "success but empty outputs (server cached anomaly)",
                "prompt_id": pid}
    for f in files:
        md = f.get("metadata") or {}
        print("  下载 -> %s  (%sx%s, %ss, %s帧)" % (
            f["local"], md.get("width"), md.get("height"),
            md.get("duration"), md.get("frame_count")))
    return {"unit": unit_id, "ok": True, "files": files,
            "elapsed": r.get("elapsed"), "prompt_id": pid}


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1
    cmd = args[0]
    dry = "--dry-run" in args

    if cmd == "status":
        cmd_status()
        return 0

    if cmd == "collect":
        h = http_json("/history?max_items=20")
        OUT.mkdir(parents=True, exist_ok=True)
        n = 0
        for pid, rec in h.items():
            outs = rec.get("outputs", {}) or {}
            for nid, o in outs.items():
                for item in (o.get("gifs") or []):
                    fn = item.get("filename", "")
                    if fn.startswith("walulu_"):
                        uid = fn[len("walulu_"):].split("_")[0]
                        dest = OUT / ("%s.mp4" % uid)
                        if dest.exists():
                            continue
                        download_view(fn, item.get("subfolder", ""),
                                      item.get("type", "output"), dest)
                        print("回收 %s -> %s" % (fn, dest))
                        n += 1
        print("共回收 %d 个" % n)
        return 0

    # 提示词模块
    sys.path.insert(0, str(BASE))
    import prompts as P

    # v05：U14 赠品占用闲置 R4/R5 槽位（后端只接受 8 路参考图）
    REF_FILE_OVERRIDES = {
        "U14": {"R4": REF_HOOD, "R5": REF_CLIPS},
    }

    client_id = uuid.uuid4().hex
    results = []

    if cmd == "probe":
        pt, dur = P.PROBE
        results.append(run_unit("probe", pt, dur, client_id, dry_run=dry, seed=4242))
    elif cmd == "unit":
        if len(args) < 2:
            print("需要单元 ID，例如: python comfy_driver.py unit U01")
            return 1
        uid = args[1].upper()
        if uid not in P.UNITS:
            print("未知单元 %s，可用: %s" % (uid, ", ".join(sorted(P.UNITS))))
            return 1
        pt, dur = P.UNITS[uid]
        refs = getattr(P, "REFS", {}).get(uid)
        results.append(run_unit(uid, pt, dur, client_id, dry_run=dry, refs=refs,
                                ref_files=REF_FILE_OVERRIDES.get(uid)))
    elif cmd == "all":
        for uid in sorted(P.UNITS):
            pt, dur = P.UNITS[uid]
            refs = getattr(P, "REFS", {}).get(uid)
            results.append(run_unit(uid, pt, dur, client_id, dry_run=dry, refs=refs,
                                    ref_files=REF_FILE_OVERRIDES.get(uid)))
            if results[-1] and not results[-1].get("ok"):
                print("!! %s 失败，中止后续单元" % uid)
                break
    else:
        print("未知命令 %s" % cmd)
        print(__doc__)
        return 1

    # 汇总
    rep = ARCHIVE / ("report_%s.json" % time.strftime("%Y%m%d_%H%M%S"))
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    rep.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n汇总写入 %s" % rep)
    ok = sum(1 for r in results if r and r.get("ok"))
    print("成功 %d / %d" % (ok, len([r for r in results if r])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
