# -*- coding: utf-8 -*-
"""
千川爆款素材库 · 判定与过滤
============================
实现《AI带货视频关键词.md》的三重机制：
  规则 A  强特征词交叉：AI特征词 ∩ 电商转化词
  规则 B  元数据/文案触点：电商结构化字段或引流话术 ＋ (AI特征词 ∪ AI工具词)
  规则 C  商业视觉样片：命中商拍与视觉广告词
负向剔除优先：金融炒作/黑灰产/纯理论空谈 → 直接抛弃。
命中后归入 5 个细分赛道之一。

输入 record 为 dict（字段缺失一律按 None 处理，不填 0）。
输出 {"passed": bool, "hit_reason": str, "category": str|None, "suppressed": str|None}
"""
import re

import lexicon as L


def _text_of(record):
    parts = [record.get("title") or "", record.get("desc") or ""]
    tags = record.get("tags") or []
    if isinstance(tags, str):
        tags = re.split(r"[#,，\s]+", tags)
    parts.extend(str(t) for t in tags if t)
    return " ".join(parts)


def _hit(text, pool):
    return [w for w in pool if w.lower() in text.lower()]


def _commerce_meta(record):
    """规则 B 第 1 路：元数据结构命中，返回命中说明列表。"""
    hits = []
    for k in L.COMMERCE_BOOLS:
        if record.get(k) is True:
            hits.append("%s=true" % k)
    anchor = record.get("anchor_info") or {}
    if isinstance(anchor, dict) and anchor:
        atype = anchor.get("anchor_type")
        atitle = str(anchor.get("anchor_title") or "")
        if atype in L.ECOM_ANCHOR_TYPES or _hit(atitle, L.ECOM_ANCHOR_WORDS):
            hits.append("anchor_info(电商锚点)")
    for k in L.COMMERCE_ARRAYS:
        v = record.get(k)
        if isinstance(v, (list, tuple)) and len(v) > 0:
            hits.append("%s非空" % k)
    for k in L.COMMERCE_PRICE_KEYS:
        if record.get(k) is not None:
            hits.append("含%s" % k)
            break
    return hits


def classify(record):
    text = _text_of(record)
    out = {"passed": False, "hit_reason": "", "category": None, "suppressed": None}

    # 负向剔除（优先级最高）
    neg = _hit(text, L.NEGATIVE)
    if neg:
        out["suppressed"] = "负向词:%s" % "/".join(neg)
        return out

    ai1 = _hit(text, L.AI_FEATURE)
    ai2 = _hit(text, L.AI_TOOLS)
    ec = _hit(text, L.EC_CONVERT)
    vis = _hit(text, L.VISUAL_AD)
    touch = _hit(text, L.EC_TOUCH)
    meta = _commerce_meta(record)

    reasons = []
    if ai1 and ec:
        reasons.append("规则A:AI词[%s]×电商词[%s]" % ("/".join(ai1[:3]), "/".join(ec[:3])))
    if (meta or touch) and (ai1 or ai2):
        reasons.append("规则B:%s＋AI词[%s]" % (
            "/".join(meta[:2]) or "文案触点[%s]" % "/".join(touch[:2]),
            "/".join((ai1 or ai2)[:3])))
    if vis:
        reasons.append("规则C:商业视觉词[%s]" % "/".join(vis[:3]))

    if not reasons:
        return out

    out["passed"] = True
    out["hit_reason"] = "；".join(reasons)

    # 赛道归类：按提示词命中数取最多者；无提示命中时按规则兜底
    best, best_n = None, 0
    for cat, hints in L.CATEGORY_HINTS.items():
        n = len(_hit(text, hints))
        if n > best_n:
            best, best_n = cat, n
    if best is None:
        best = "AI商业视觉/产品广告" if vis else "AI剧情/特殊人设带货"
    out["category"] = best
    return out


def redline_check(text):
    """模仿改写红线扫描（Walulu 口径），返回命中清单。"""
    hits = []
    for rl in L.REDLINES:
        w = _hit(text, rl["words"])
        if w:
            hits.append({"key": rl["key"], "words": w,
                         "reason": rl["reason"], "rewrite": rl["rewrite"]})
    return hits
