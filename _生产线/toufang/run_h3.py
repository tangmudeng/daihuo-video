#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Walulu 千川投流素材 P1/P2/P3 —— H3 提交 / 回收 / 合成驱动。

复用 `../.comfy/comfy_driver.py`（上传/提交/轮询/回收/存档）与 `assemble.py`
（ffmpeg run/probe/ts），不重写提交链路；提示词与分镜唯一数据源是 `films.py`。

用法:
  python run_h3.py check                    # 离线自检：字数/语速/违禁词/槽位/画幅
  python run_h3.py plan P1                  # 打印该片单元清单与设计时码
  python run_h3.py all P1 --dry-run --offline   # 只出 prompt+graph 存档，不联网
  python run_h3.py all P1 --dry-run         # 联网上传参考图但不提交
  python run_h3.py unit P1-U01              # 提交单个单元
  python run_h3.py all P1                   # 顺序提交整片（前一单元失败即中止）
  python run_h3.py status                   # 队列与显存
  python run_h3.py collect P1               # 只回收已完成输出
  python run_h3.py assemble P1              # 拼接 + 字幕 + 切镜验收 + 宫格

关键接线（勿回退）:
  1) 画幅：千川信息流用竖屏。ResolutionSelector 合法选项实测含
     "9:16 (Portrait Widescreen)"，本驱动把 comfy_driver.ASPECT 覆盖为该值，
     0.9MP / multiple=32。合成时宽高从首个单元实测 probe 取，不写死。
  2) 参考图：comfy_driver 模板预接 ref_image_1=R1(妈妈)、ref_image_2=R2(外星人)，
     且 build_graph 只增不删。P1 外星人不登场 —— 按 H3 硬规则①「不登场的参考图
     一律不喂」，本驱动在 build_graph 之后**删除 node 365 与 ref_images.ref_image_2
     接线**（该槽位是 optional，可缺省），而不是覆盖成别的图。
  3) 单元时长 5s：comfy_driver 的 N_DUR 是 PrimitiveFloat，5.0 合法。
     每单元 3 个 [Shot]，单元内相对时码 00:00.000 / 00:01.667 / 00:03.333。
  4) 字幕为设计时码初版，生成后须逐单元 ASR 校准（历史经验：切点系统性后移）。
"""
import argparse
import json
import re
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMFY = HERE.parent.parent / "_引擎" / ".comfy"
sys.path.insert(0, str(COMFY))

import comfy_driver as D          # noqa: E402  复用提交链路
import assemble as A              # noqa: E402  复用 run/probe/ts
import films as F                 # noqa: E402  本片提示词与分镜

OUT = HERE / "out"
FILMS = {f["key"]: f for f in F.FILMS}


def _paths(key):
    """把生成/合成/字幕/验收全部切到该视频项目自持目录（目录规则 2026-12-10）。"""
    d = D.set_project(key)
    A.OUT_DIR = d["film"]
    for p in (d["units"], d["film"], d["srt"], d["qc"], d["archive"]):
        p.mkdir(parents=True, exist_ok=True)
    return d


def _resolve(key):
    """P1A / P1B → 同一份 P1 分镜的两套提示词与资产包；其余片原样。"""
    if key in ("P1A", "P1B"):
        F.set_variant(key[-1])
        return "P1"
    return key

# ---------------------------------------------------------------- 画幅覆盖
D.ASPECT = "9:16 (Portrait Widescreen)"
D.MEGAPIXELS = 0.9
D.MULTIPLE = 32

# ---------------------------------------------------------------- 违禁词
# 专家基线：不写字幕/贴片/价格贴/AI 字样；H3 硬规则②：否定句名词会被画出，
# 禁入必须纯正向计数，故提示词里不得出现下列否定式表达。
# 违禁＝「要求画面出现字幕/贴片/价格/AI 字样」，以及把不登场的产品标号写进文本。
# 注意：项目 prompts.py 本身使用 "Render no text…" / "No children…" / "No voices other
# than those…" 这类**禁入声明**，属已验收写法，不算违禁。
# 注意：P1 v2 起 R4=产品面部微距、R5=客厅场景，是**登场资产**，不再属禁入标号。
BAN = ["add subtitles", "burn in subtitles", "show captions", "price tag",
       "watermark logo", "字幕条", "贴片", "价格贴", "AI字样", "R6",
       "R7", "R8", "R9"]

# 项目 prompts.build() 的模块顺序与必备写法（缺一即判不合规）
REQUIRED = [
    ("integrated_multimodal_description 前缀", "integrated_multimodal_description: [Shot 1] "),
    # P1 v2：STYLE 由 Cinematic 改为手机随手拍；EMOTE 由夸张小品改为克制对话＋皮肤纹理
    ("STYLE 模块", ("Cinematic live-action, vertical 9:16 portrait",
                    "Handheld smartphone footage shot by a family member at home")),
    ("CHARS 参考图锁", "Use R1 to preserve"),
    ("PROPS 产品锁", "Use R3 to preserve"),
    ("FRAME 字幕安全区", "bottom fifth of the frame"),
    ("FRAME 禁渲染文字", "Render no text, captions, watermarks"),
    ("SPEAKERS 声部登记", "voices appear: (S1)"),
    ("EMOTE 表演强度", ("exaggerated sketch-comedy energy",
                        "The woman's skin shows real texture")),
    ("GUARD 无儿童", "No children, no child figures"),
    ("GUARD 尊重普通毛绒", "Ordinary plush toys are treated with respect"),
    ("口型同步写法", ("lips moving in sync with the Mandarin",
                      "lips moving clearly in sync with the Mandarin",
                      "without any mouth movement",
                      "off-screen voiceover, her lips not visible")),
    ("soundscape 显式台词", "overall_soundscape: "),
    ("soundscape 收口", "No voices other than those"),
    ("配乐字段", "non_diegetic_music: "),
]


# ---------------------------------------------------------------- 槽位裁剪
_orig_build_graph = D.build_graph


def _build_graph_vertical(prompt_text, duration, unit_id, seed=None, refs=None,
                          ref_files=None):
    g = _orig_build_graph(prompt_text, duration, unit_id, seed=seed, refs=refs,
                          ref_files=ref_files)
    refs = refs or D.ALL_REFS
    # P1 v2：R1/R2 槽位的文件也要能覆盖（原 build_graph 只对 R3–R8 支持 ref_files）。
    # R1=妈妈正面、R2=妈妈侧面 —— 外星人不登场，把它那一路让给同一人的第二视角。
    for key, nid in (("R1", D.N_IMG_MOM), ("R2", D.N_IMG_ALIEN)):
        if key in refs and (ref_files or {}).get(key):
            g[nid]["inputs"]["image"] = ref_files[key]
            g[nid]["_meta"] = {"title": "LoadImage %s" % ref_files[key]}
    if "R2" not in refs:
        # 外星人不登场：删节点 + 删接线（optional 槽位可缺省）
        g.pop(D.N_IMG_ALIEN, None)
        g[D.N_COND]["inputs"].pop("ref_images.ref_image_2", None)
    c = g[D.N_COND]["inputs"]
    assert c["ref_images.ref_image_1"] == [D.N_IMG_MOM, 0]
    assert c.get("ref_images.ref_image_3") == [D.N_IMG_WALULU, 0]
    wired = [k for k in c if k.startswith("ref_images.")]
    assert len(wired) == len(refs), "参考图路数与 refs 不符：%s vs %s" % (wired, refs)
    assert len(wired) <= 8, "超过后端 8 路硬上限"
    assert g[D.N_RESO]["inputs"]["aspect_ratio"] == D.ASPECT
    assert float(g[D.N_DUR]["inputs"]["value"]) == float(duration)
    return g


D.build_graph = _build_graph_vertical


# ---------------------------------------------------------------- 自检
def cmd_check():
    ok = True
    for key in ("P1A", "P1B", "P2", "P3"):
        f = FILMS[_resolve(key)]
        st = F.stats(f)
        us = _units(key)
        print("=" * 66)
        print("%s《%s》 %ds / %d镜 / %d句 / %d字 / %.2f字每秒"
              % (key, f["name"], st["dur"], st["shots"], st["lines"],
                 st["chars"], st["speed"]))
        checks = [
            ("语速 10~15 字/秒", 10 <= st["speed"] <= 15),
            ("单句 ≤20 字", st["max_line"] <= 20),
            ("单镜 5~15s", all(5 <= d <= 15 for d in st["shot_durs"])),
            ("镜长合计＝总时长", sum(st["shot_durs"]) == st["dur"]),
            ("每单元字数 ≥ 时长×10",
             all(c >= d * 10 for c, d in zip(st["per_shot_chars"], st["shot_durs"]))),
            ("每单元字数 ≤62（H3 已验证预算）", all(c <= 62 for c in st["per_shot_chars"])),
            ("单元数＝镜数", len(us) == st["shots"]),
            # 项目写法：[Shot 1] 不带时码（＝0），后续刀带单元内相对时码
            ("单元内相对时码（首刀无时码）",
             all("[Shot 2] At 00:01.667" in u["prompt"]
                 and "[Shot 1] At" not in u["prompt"] for u in us)),
            ("参考图 ≤8 路", all(len(u["refs"]) <= 8 for u in us)),
        ]
        bad = [w for w in BAN if any(w.lower() in u["prompt"].lower() for u in us)]
        checks.append(("无违禁表达/未登场产品标号", not bad))
        def hit(p, token):
            if isinstance(token, tuple):
                return any(t in p for t in token)
            return token in p

        miss = [nm for nm, token in REQUIRED if not all(hit(u["prompt"], token) for u in us)]
        checks.append(("项目 prompts.build() 模块齐备", not miss))
        if miss:
            print("      缺失模块：", miss)
        # 问答拆镜：玩具发声必须独占一镜，且该镜不含人物口型
        toy_ok = all(
            ("without any mouth movement" in blk)
            for u in us for blk in u["prompt"].split("\n\n")
            if "The white plush toy on the table answers" in blk)
        checks.append(("玩具答句独占镜·无口型", toy_ok))
        # 复杂动作镜用画外音，唇不可见
        vo_ok = any("off-screen voiceover, her lips not visible" in u["prompt"] for u in us)
        checks.append(("产品基准图＝turnaround（微距垫图已移除）",
                       all("face_macro" not in json.dumps(u.get("ref_files") or {})
                           for u in us)))
        checks.append(("复杂动作镜＝画外音唇不可见", vo_ok))
        # H3 规则①的通用化：提示词点名的每个 R 标号都必须真喂进槽位。
        # 历史 bug：P2/P3 只喂 R1/R2/R3，SCENE_EN/PROPS_EN 却写 "Use R4/R5"。
        ghost = set()
        for u in us:
            fed = set(u["ref_files"]) if u.get("ref_files") else {
                r.split("_")[0] for r in u["refs"]}
            ghost |= set(re.findall(r"\bR\d\b", u["prompt"])) - fed
        checks.append(("提示词标号均已喂图（无幽灵 R 槽）", not ghost))
        if ghost:
            print("      幽灵标号：", sorted(ghost))
        # 火娃 21:11 裁掉的场景物件：参考图已换 v2，文本层也不许再点名。
        # 按 H3 规则②用纯正向计数替代否定句，这里只查"有没有又要回来"。
        if key == "P1B":
            clutter = [w for w in ("mug", "cup of hot water", "charging cable",
                                   "slipper", "laundry basket", "socket")
                       if any(w in u["prompt"].lower() for u in us)]
            checks.append(("场景物件已按裁定清除（杯/充电线/拖鞋/洗衣篮）", not clutter))
            if clutter:
                print("      残留物件：", clutter)
            # 2026-12-10 根因门禁：产品保真度取决于参考图里产品占比。
            # A/首轮 2 路（产品 50%）六镜全对；B 原 4 路（产品 25%）灰尾变灰球/长腿。
            # 故 B 基础必须 2 路、抱姿镜 3 路，且不得喂场景照片与第二张人物图。
            def _prod_share(u):
                rf = u.get("ref_files") or {}
                return (1.0 / len(rf)) if rf else 0
            checks.append(("B 参考图＝2路基础/抱姿3路（产品占比≥1/3）",
                           all(len(u["ref_files"]) in (2, 3) and _prod_share(u) >= 1 / 3
                               for u in us)))
            checks.append(("B 不喂场景照片与第二张人物图",
                           all(not any(("SCENE-" in v) or ("mom_side" in v)
                                       for v in (u.get("ref_files") or {}).values())
                               for u in us)))
            checks.append(("B 产品基准图＝turnaround",
                           all("R3_walulu_turnaround.jpg" in (u.get("ref_files") or {}).values()
                               for u in us)))
        for name, good in checks:
            print("  [%s] %s" % ("OK" if good else "!!", name))
            ok = ok and good
        if bad:
            print("      命中：", bad)
        # 槽位离线校验（不联网）
        g = D.build_graph(us[0]["prompt"], us[0]["duration"], us[0]["unit_id"],
                          refs=us[0]["ref_keys"], ref_files=us[0]["ref_files"])
        wired = sorted(k for k in g[D.N_COND]["inputs"] if k.startswith("ref_images."))
        print("  参考图接线：%s → %s" % (us[0]["ref_keys"], wired))
        if us[0]["ref_files"]:
            for k in us[0]["ref_keys"]:
                print("      %s = %s" % (k, us[0]["ref_files"][k]))
    print("=" * 66)
    print("自检%s" % ("全部通过" if ok else "存在未通过项"))
    return 0 if ok else 1


def cmd_plan(key):
    f = FILMS[key]
    us = F.h3_units(f)
    print("%s《%s》 共 %d 单元" % (key, f["name"], len(us)))
    for u in us:
        print("  %-8s %5.2f–%5.2fs  %2d字  refs=%s" % (
            u["unit_id"], u["start"], u["end"], u["chars"], ",".join(u["ref_keys"])))
        for s in u["spoken"]:
            print("      · %s" % s)


# ---------------------------------------------------------------- 提交
def _units(key):
    us = F.h3_units(FILMS[_resolve(key)])
    for u in us:
        # P1 v2 由 asset_lib 按镜头姿态装配槽位；其余片沿用文件名前缀推导
        if not u.get("ref_keys"):
            u["ref_keys"] = [r.split("_")[0] for r in u["refs"]]
        u.setdefault("ref_files", None)
    return us


def cmd_unit(unit_id, dry_run=False, seed=None):
    key = unit_id.split("-")[0]          # P1A-U01 → P1A
    u = next((x for x in _units(key) if x["unit_id"] == unit_id), None)
    if u is None:
        raise SystemExit("未知单元 %s" % unit_id)
    _paths(key)
    cid = uuid.uuid4().hex
    D.run_unit(u["unit_id"], u["prompt"], u["duration"], cid,
               dry_run=dry_run, seed=seed, refs=u["ref_keys"],
               ref_files=u["ref_files"])


def cmd_all(key, dry_run=False, offline=False, seed=None):
    us = _units(key)
    _paths(key)
    if offline:
        # 完全离线：只写 prompt 与 graph 存档，不触碰网络
        D.ARCHIVE.mkdir(parents=True, exist_ok=True)
        for u in us:
            (D.ARCHIVE / ("%s_prompt.txt" % u["unit_id"])).write_text(
                u["prompt"], encoding="utf-8")
            g = D.build_graph(u["prompt"], u["duration"], u["unit_id"],
                              seed=seed, refs=u["ref_keys"],
                              ref_files=u["ref_files"])
            (D.ARCHIVE / ("%s_graph.json" % u["unit_id"])).write_text(
                json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")
            print("  [offline] %s prompt+graph 已存档" % u["unit_id"])
        print("存档目录：%s" % D.ARCHIVE)
        return
    for u in us:
        cid = uuid.uuid4().hex
        r = D.run_unit(u["unit_id"], u["prompt"], u["duration"], cid,
                       dry_run=dry_run, seed=seed, refs=u["ref_keys"],
                       ref_files=u["ref_files"])
        if not dry_run and not (r or {}).get("ok"):
            raise SystemExit("单元 %s 失败，中止后续：%s"
                             % (u["unit_id"], (r or {}).get("reason")))


def cmd_collect(key):
    us = _units(key)
    _paths(key)
    hist = D.http_json("/history")
    got = 0
    for pid, rec in hist.items():
        prefix = None
        try:
            prompt = rec["prompt"][2]
            prefix = prompt[D.N_COMBINE]["inputs"]["filename_prefix"]
        except Exception:
            continue
        for u in us:
            if prefix and prefix.endswith(u["unit_id"]):
                D.collect_outputs(rec, u["unit_id"])
                got += 1
    print("回收 %d 个单元" % got)


# ---------------------------------------------------------------- 合成
def _dur(fp):
    """单元实测时长。A.probe 输出的是 width=/height= 行，不含 Duration:，
    所以必须直接问 ffprobe 的 format=duration，不能正则猜。"""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration", "-of", "default=nw=1:nk=1", str(fp)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def _unit_files(key):
    files = []
    for u in _units(key):
        exact = D.OUT / ("%s.mp4" % u["unit_id"])
        if exact.exists():
            files.append(exact)
            continue
        cand = sorted(D.OUT.glob("%s_*.mp4" % u["unit_id"]))
        if not cand:
            raise SystemExit("缺少单元文件 %s（目录 %s）；先跑 unit/all 或 collect"
                             % (u["unit_id"], D.OUT))
        files.append(cand[-1])
    return files


def cmd_assemble(key):
    f = FILMS[_resolve(key)]
    us = _units(key)
    d = _paths(key)
    files = _unit_files(key)
    info = A.probe(files[0])
    mw = re.search(r"^width=(\d+)", info, re.M)
    mh = re.search(r"^height=(\d+)", info, re.M)
    if not (mw and mh):
        raise SystemExit("无法从 probe 取宽高：%s" % info)
    W, H = int(mw.group(1)), int(mh.group(1))
    print("成片画幅（实测首单元）：%dx%d" % (W, H))

    name = "walulu_%s_9x16" % key
    args = [A.FFMPEG, "-hide_banner", "-loglevel", "error", "-y"]
    for fp in files:
        args += ["-i", str(fp)]
    n = len(files)
    fc = []
    for i in range(n):
        fc.append("[%d:v]scale=%d:%d:force_original_aspect_ratio=decrease,"
                  "pad=%d:%d:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=%d,format=yuv420p[v%d];"
                  % (i, W, H, W, H, A.FPS, i))
        fc.append("[%d:a]aresample=48000,aformat=sample_fmts=fltp:"
                  "channel_layouts=stereo[a%d];" % (i, i))
    fc.append("".join("[v%d][a%d]" % (i, i) for i in range(n)))
    fc.append("concat=n=%d:v=1:a=1[vcat][aout];" % n)
    fc.append("[vcat]null[vout]")
    out_mp4 = A.OUT_DIR / (name + ".mp4")
    args += ["-filter_complex", "".join(fc), "-map", "[vout]", "-map", "[aout]",
             "-c:v", "libx264", "-crf", "19", "-preset", "medium",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
             str(out_mp4)]
    print("合成中（%d 单元归一化 + concat）..." % n)
    A.run(args)
    print("成片 -> %s" % out_mp4)

    # 字幕：设计时码初版（单元实测时长回填后须 ASR 校准）
    durs = [_dur(fp) for fp in files]
    srt, idx, t = [], 1, 0.0
    for u, du in zip(us, durs):
        seg = du / len(u["spoken"])
        for k, line in enumerate(u["spoken"]):
            a, b = t + k * seg, t + (k + 1) * seg
            srt += [str(idx), "%s --> %s" % (A.ts(a), A.ts(b)), line, ""]
            idx += 1
        t += du
    srt_path = d["srt"] / (name + ".srt")
    srt_path.write_text("\n".join(srt), encoding="utf-8")
    print("字幕 -> %s（%d 条，设计时码初版，须 ASR 校准）" % (srt_path, idx - 1))

    def _cuts(th):
        rr = subprocess.run([A.FFMPEG, "-hide_banner", "-nostats", "-i", str(out_mp4),
                             "-vf", "select=gt(scene\\,%s),showinfo" % th,
                             "-f", "null", "-"], capture_output=True, text=True)
        ts = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", rr.stderr)]
        # 低阈值会把同一刀相邻两帧各报一次（实测 29.125 与 29.167 只隔 1 帧）。
        # 0.1s 内的相邻检出合并为一刀，否则切点数会虚高、误判成"多切了一镜"。
        out = []
        for t in ts:
            if not out or t - out[-1] > 0.1:
                out.append(t)
        return out

    cuts = _cuts("0.20")
    cuts_soft = _cuts("0.08")
    shots = sum(u["prompt"].count("[Shot ") for u in us)
    design = shots - 1          # N 个镜头之间只有 N-1 个切点
    print("切镜检测：0.20 阈值 %d 刀 / 0.08 阈值 %d 刀（设计 %d 镜＝%d 切点）"
          % (len(cuts), len(cuts_soft), shots, design))
    sheet = d["qc"] / (name + "_sheet.jpg")
    A.run([A.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", str(out_mp4),
           "-vf", "fps=1/2,scale=240:-1,tile=6x4", "-frames:v", "1", str(sheet)])
    print("宫格 -> %s" % sheet)

    # 实测 QC 落盘，供 report.py 直接读取，避免交付页写死数字
    qc = dict(key=key, film=f["name"], width=W, height=H,
              film_sec=round(_dur(out_mp4), 3),
              design_sec=f["dur"],
              units=[dict(unit_id=u["unit_id"], chars=u["chars"],
                          lines=len(u["spoken"]), sec=round(d, 3),
                          shots=u["prompt"].count("[Shot "),
                          speed=round(u["chars"] / d, 2),
                          file=fp.name)
                     for u, d, fp in zip(us, durs, files)],
              shots_design=shots, cuts_design=design,
              cuts_measured=len(cuts), cuts_soft=len(cuts_soft),
              cut_times=[float(x) for x in cuts],
              cut_times_soft=[float(x) for x in cuts_soft],
              mp4=str(out_mp4), srt=str(srt_path), sheet=str(sheet))
    qp = d["qc"] / ("%s_实测QC.json" % key)
    qp.write_text(json.dumps(qc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("实测QC -> %s" % qp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "plan", "unit", "all", "status",
                                    "collect", "assemble"])
    ap.add_argument("arg", nargs="?", default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args()
    if a.cmd == "check":
        sys.exit(cmd_check())
    if a.cmd == "status":
        D.cmd_status()
        return
    if a.cmd == "plan":
        cmd_plan(a.arg or "P1")
    elif a.cmd == "unit":
        cmd_unit(a.arg, a.dry_run, a.seed)
    elif a.cmd == "all":
        cmd_all(a.arg or "P1", a.dry_run, a.offline, a.seed)
    elif a.cmd == "collect":
        cmd_collect(a.arg or "P1")
    elif a.cmd == "assemble":
        cmd_assemble(a.arg or "P1")


if __name__ == "__main__":
    main()