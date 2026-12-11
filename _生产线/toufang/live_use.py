# -*- coding: utf-8 -*-
"""实拍素材「使用分类」层（火娃 2026-12-10 21:10 裁定）。

裁定原文要点：火娃自己做不了听验验收；**有明显非 Walulu 动作音都可以干掉**，
用 AI 合成后期配置、或通过分镜脚本补旁白/自白的方式运用；**这些素材画面都可以使用**。
→ 不再设「待火娃抽听/hold」闸门；改为在已有验收标签之上加一层**使用分类**：
   画面用途 use_role × 音频方案 audio_plan × 外部闸门 gate。

音频方案（画面与声音解耦）：
  A 同期声直用      ＝产品音清晰干净，整条可作发声实证
  B 去非产品音留产品音＝去背景音版/仅降噪版，产品音保留，可作发声实证（取干净秒段）
  C 画面用+声音替换  ＝全片静音；声音由 AI 后期合成 或 分镜旁白/自白覆盖；**不作发声实证**
  D 无声画面        ＝本就无音轨/数字静音；同 C 的声音兜底

外部闸门 gate（唯一保留的外部依赖是法律项，不是听验）：
  none          可直接用
  crop          裁切掉屏幕/第三方标识后可用（R1/R6）
  authorization 儿童出镜需监护人授权（R2，合同/法律硬项，授权前不启用）

用法：python live_use.py            # 计算并回写 标签.json，打印使用分类矩阵
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
import live_lib as L  # noqa: E402

LIVE = L.LIVE


def role_of(t, idx):
    cats = set(t.get("cats", []))
    plays = set(t.get("plays", []))
    g = t.get("group")
    if g == "动作":
        return "舵机幅度校准/产品特写插入"
    if "产品发声对话" in cats and t.get("audio_grade") in ("A", "B"):
        return "产品发声实证插入镜"
    if "P17" in plays:
        return "送礼仪式/开箱镜"
    if "物理触摸" in cats:
        return "触摸互动镜"
    if "舵机动作反馈" in cats:
        return "舵机动作镜"
    if "抱姿/姿态变化" in cats:
        return "抱姿/形态校准镜"
    if "记忆召回演示" in cats:
        return "记忆召回镜"
    if "指令/语音交互" in cats:
        return "指令交互镜"
    return "场景/空镜"


def audio_of(t, qc):
    g = t.get("group")
    grade = t.get("audio_grade")
    if g == "带背景音":
        r = qc.get(t.get("_id"), {})
        if grade == "A":
            return "A", "去背景音版整条；产品同期声直用"
        if grade == "B":
            var = t.get("variant", "去背景音版")
            return "B", "%s；取产品音干净秒段（见 audio_use）" % var
        return "C", "全片静音；声音由 AI 后期或分镜旁白/自白覆盖；不作发声实证"
    # 主库/动作：未确认产品同期声 → 画面可用、声音替换兜底
    if grade == "D":
        return "D", "本就无声；画面用，声音由 AI 后期或分镜旁白/自白覆盖"
    return "C", "画面用；默认声音替换（旁白/AI后期）；如后续确认产品同期声可升级B"


def gate_of(t):
    fb = set(t.get("forbidden", []))
    if "R2" in fb and not t.get("child_authorized"):
        return "authorization", "儿童出镜：监护人授权前不启用（法律硬项）"
    if fb & {"R1", "R6"}:
        return "crop", "局部特写裁切（产品+手），避开背景屏幕/第三方标识后可用"
    return "none", ""


def tidy(txt):
    """清洗备注：去重复片段、去掉「待火娃听/待抽听」等已作废的听验字样（21:10 裁定）。"""
    if not txt:
        return txt
    drop = ("待火娃听", "待抽听", "待火娃定", "待确认", "需抽听")
    seen, out = set(), []
    for seg in str(txt).split("；"):
        s = seg.strip()
        if not s:
            continue
        for d in drop:
            s = s.replace("，" + d, "").replace(d, "").strip("，, ")
        if not s or s in seen:
            continue
        seen.add(s)
        out.append(s)
    return "；".join(out)


CANVAS = 736 / 1280


def crop_of(k, idx, plan):
    """在安全 region 内取最大的 736:1280 画幅矩形，对准产品中心。

    返回 (ffmpeg crop 表达式, 完整度, 说明)。坐标用 iw/ih 分数表达 → 与分辨率无关。
    """
    fr = idx.get(k, {}).get("frames", [])
    W, H = L.frame_size(fr[0]) if fr else (0, 0)
    if not W:
        W, H = 9, 16
    x0, y0, x1, y1 = plan["region"]
    rw, rh = (x1 - x0) * W, (y1 - y0) * H
    if rw / rh > CANVAS:
        rw = rh * CANVAS
    else:
        rh = rw / CANVAS
    px0, py0, px1, py1 = plan.get("prod", plan["region"])
    cx = min(max((px0 + px1) / 2 * W, x0 * W + rw / 2), x1 * W - rw / 2)
    cy = min(max((py0 + py1) / 2 * H, y0 * H + rh / 2), y1 * H - rh / 2)
    lx, ty = cx - rw / 2, cy - rh / 2
    fit = "全产品" if (px0 * W >= lx - 0.01 * W and px1 * W <= lx + rw + 0.01 * W
                      and py0 * H >= ty - 0.01 * H and py1 * H <= ty + rh + 0.01 * H) \
        else "局部特写"
    expr = "crop=iw*%.3f:ih*%.3f:iw*%.3f:ih*%.3f" % (rw / W, rh / H, lx / W, ty / H)
    return expr, fit


def main():
    idx = L.load(L.IDX, {})
    tags = L.load(L.TAGS, {})
    qc = {r["id"]: r for r in L.load(LIVE / "去背景音_QC.json", [])}
    crops = L.load(LIVE / "裁切方案.json", {})
    import collections
    mat = collections.Counter()
    gates = collections.Counter()
    for k, t in tags.items():
        t["_id"] = k
        role = role_of(t, idx)
        plan, anote = audio_of(t, qc)
        gate, gnote = gate_of(t)
        if t.get("child_authorized"):
            gnote = "儿童出镜：监护人授权已解决（火娃 2026-12-10 21:42 确认），解禁入候选"
        t.pop("_id", None)
        t["use_role"] = role
        t["audio_plan"] = plan
        t["audio_note"] = anote
        t["gate"] = gate
        t["gate_note"] = gnote
        if gate == "crop":
            pl = crops.get(k)
            if pl:
                expr, fit = crop_of(k, idx, pl)
                t["crop"] = expr
                t["crop_fit"] = fit
                t["crop_plan"] = "%s；裁切后%s（%s）" % (pl["why"], fit, expr)
                t["crop_risk"] = pl.get("risk", "")
            else:
                t["crop"] = "局部特写裁切（产品+手），避开背景屏幕/标识"
                t["crop_plan"] = t["crop"]
        # 使用分类下的验收档：画面可用性＋外部闸门，不再因音频 hold
        if t.get("form") == "bad":
            t["verdict"] = "reject"
        elif gate == "authorization":
            t["verdict"] = "conditional"
        elif gate == "crop" or t.get("form") == "partial":
            t["verdict"] = "conditional"
        else:
            t["verdict"] = "pass"
        t["need_listen"] = False   # 21:10 裁定：不再要求火娃听验
        for f in ("note", "audio_use", "gate_note"):
            if t.get(f):
                t[f] = tidy(t[f])
        # 通用插入镜池：无互动类别但画面可用（空镜/场景/产品特写），任何片都能拿来垫
        t["insert_pool"] = (not t.get("cats")) and t.get("form") != "bad" \
            and gate != "authorization"
        mat[(role, plan)] += 1
        gates[gate] += 1
    L.TAGS.write_text(json.dumps(tags, ensure_ascii=False, indent=1), encoding="utf-8")
    print("使用分类回写 %d 条" % len(tags))
    print("外部闸门:", dict(gates))
    print("验收档:", dict(collections.Counter(t["verdict"] for t in tags.values())))
    print("音频方案:", dict(collections.Counter(t["audio_plan"] for t in tags.values())))
    cf = collections.Counter(t.get("crop_fit") for t in tags.values() if t.get("gate") == "crop")
    print("裁切完整度:", dict(cf))
    print("\n用途 × 音频方案 矩阵:")
    for (role, plan), n in sorted(mat.items()):
        print("  %-28s %s  %d" % (role, plan, n))


if __name__ == "__main__":
    main()
