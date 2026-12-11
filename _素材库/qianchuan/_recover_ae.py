# -*- coding: utf-8 -*-
"""一次性恢复脚本：从会话 transcript 中取回此前已计费的抖音榜返回，避免重复扣费。"""
import io
import json
import os
import re

TRANSCRIPT = (
    r"C:\Users\root\.workbuddy\projects"
    r"\c-Users-root-WorkBuddy-2026-10-28-13-44-43"
    r"\3f81663c-7342-4a81-a6d5-2e7f40403157.jsonl"
)
HERE = os.path.dirname(os.path.abspath(__file__))


def walk(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def payloads(text):
    """在任意字符串里找出所有 {"code":200,...} 顶层 JSON 片段。"""
    for m in re.finditer(r'\{"code":200', text):
        start = m.start()
        depth = 0
        in_str = False
        esc = False
        for j in range(start, len(text)):
            ch = text[j]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
                continue
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    yield text[start:j + 1]
                    break


def main():
    batches = {}
    with io.open(TRANSCRIPT, "r", encoding="utf-8") as f:
        for line in f:
            if "fetch_hot_total_video_list" not in line or "objs" not in line:
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            for s in walk(rec):
                if "objs" not in s or "item_id" not in s:
                    continue
                for raw in payloads(s):
                    try:
                        obj = json.loads(raw)
                    except Exception:
                        continue
                    data = obj.get("data", {}).get("data", {})
                    page = data.get("page", {})
                    objs = data.get("objs") or []
                    if not objs:
                        continue
                    key = objs[0]["item_id"]
                    if key in batches:
                        continue
                    batches[key] = {
                        "total": page.get("total"),
                        "returned": len(objs),
                        "objs": objs,
                    }
    dst = os.path.join(HERE, "samples", "_ae_raw_recovered.json")
    with io.open(dst, "w", encoding="utf-8") as f:
        json.dump(batches, f, ensure_ascii=False, indent=1)
    print("batches:", len(batches))
    for k, v in batches.items():
        titles = [o["item_title"][:22] for o in v["objs"][:3]]
        print(" ", k, "total=", v["total"], "n=", v["returned"], titles)
    print("saved:", dst)


if __name__ == "__main__":
    main()
