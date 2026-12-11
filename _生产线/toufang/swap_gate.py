# -*- coding: utf-8 -*-
"""换皮可行性闸门：把「不做大改动」从事后要求前移到选片环节。

老板口径（2026-12-09）：每日找千川投流爆款，**只换产品形象与旁白叙事，不做大改动**，
因为对标视频的内容公式已被数据验证。

P1 的教训：主对标（名校堂 AI 口语陪练机）含「打电话/开视频/看定位/同步教材」，
Walulu 完全没有这些能力 → 换皮时必须整段删除 → 结构被迫重写 → 已不是换皮。
结论：**改动大小不该在创作阶段控制，应该在筛选阶段控制。**

本模块给每条素材算一个「换皮成本」，只放行低成本素材进入日更生产。
五个闸门任何一项触红即判「不可换皮」，不是扣分而是排除。

用法：
  python swap_gate.py            # 对主清单全量评级，输出可换皮池
  python swap_gate.py --top 20   # 只看前 20
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
import paths as P  # noqa: E402
OUT = P.SEL

# Walulu 真实具备的能力（skills 原文）
HAVE = ["语音", "对话", "聊天", "陪伴", "触摸", "摸", "互动", "记忆", "情绪",
        "故事", "唱歌", "摇头", "摆尾", "尾巴", "毛绒", "玩偶", "宠物", "猫",
        "狗", "养成", "亲密", "回应", "解压", "治愈"]
# Walulu 明确没有的能力 —— 出现即需删段，换皮成本陡增
LACK = ["打电话", "视频通话", "通话", "定位", "监控", "摄像头", "拍照", "摄像",
        "口语", "英语", "单词", "教材", "同步", "课程", "识字", "算术", "编程",
        "投影", "屏幕", "平板", "点读", "扫描", "翻译", "作业", "刷题", "网课",
        "刷牙", "牙膏", "美白", "成分", "漱口"]
# 产品可被一只毛绒猫整体替换的品类
SWAPPABLE_CAT = ["AI玩具", "母婴"]
# 人物配置：单人成年口播最易换皮
SOLO_HINT = ["妈妈", "我", "分享", "给你们", "推荐", "实测", "开箱"]
KID_HINT = ["宝宝", "女儿", "儿子", "孩子", "娃", "小朋友"]


def gates(r):
    """返回 (等级, 成本分, 触红项, 说明)。等级 A 可直接换皮 / B 局部改写 / C 不可换皮。"""
    title = r.get("title") or ""
    cat = r.get("category") or ""
    dur = r.get("duration_sec")
    asset = r.get("asset") or {}
    red, note = [], []

    # 闸门1：品类可替换性
    if cat not in SWAPPABLE_CAT:
        red.append("品类不可整体替换（%s）" % cat)
        note.append("毛绒猫无法替代该品类的产品形态与使用动作")
    # 闸门2：功能重合度
    lack = [w for w in LACK if w in title]
    have = [w for w in HAVE if w in title]
    if lack:
        red.append("含 Walulu 不具备的能力：%s" % "、".join(lack[:5]))
        note.append("照搬即虚假宣传，必须删段 → 结构被迫改动")
    if not have:
        note.append("标题未出现任何可迁移能力词，需看原片确认")
    # 闸门3：原片可得性（1:1 复刻的硬前提）
    if not asset.get("local_video"):
        red.append("无本地原片")
        note.append("没有原片就无法逐镜复刻，只能凭标题重构 → 必然产生大改动")
    # 闸门4：时长匹配
    if dur is None:
        note.append("时长缺失，换皮前须补测")
    elif dur > 45:
        red.append("时长 %.1fs 超出 30s 档" % dur)
        note.append("压缩超 1/3 即改结构，不属换皮")
    # 闸门5：人物配置
    kid = any(w in title for w in KID_HINT)
    solo = any(w in title for w in SOLO_HINT)
    if kid and not solo:
        note.append("疑似孩子主出镜，AI 线须改为大人述说")

    cost = len(red) * 25 + (10 if dur is None else 0) + (5 if kid and not solo else 0)
    if red:
        lvl = "C"
    elif dur is None or (kid and not solo):
        lvl = "B"
    else:
        lvl = "A"
    return lvl, cost, red, note


def main():
    import sys
    rows = json.loads((OUT / "筛选清单.json").read_text(encoding="utf-8"))
    scope = ("AI玩具", "牙膏", "母婴")
    rows = [r for r in rows if r["category"] in scope]
    res = []
    for r in rows:
        lvl, cost, red, note = gates(r)
        res.append(dict(material_id=r["material_id"], title=r["title"],
                        category=r["category"], duration_sec=r["duration_sec"],
                        source_name=r["source_name"], url=r["url"],
                        total=r["total"], rank=r["rank"],
                        swap_level=lvl, swap_cost=cost,
                        blockers=red, notes=note,
                        local_video=bool((r.get("asset") or {}).get("local_video"))))
    res.sort(key=lambda x: (x["swap_level"], x["swap_cost"], -x["total"]))
    (OUT / "换皮可行性评级.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

    n = len(res)
    ca = sum(1 for x in res if x["swap_level"] == "A")
    cb = sum(1 for x in res if x["swap_level"] == "B")
    cc = sum(1 for x in res if x["swap_level"] == "C")
    print("=" * 74)
    print("主清单 %d 条 · 换皮可行性评级" % n)
    print("  A 可直接换皮：%d 条" % ca)
    print("  B 需局部改写：%d 条" % cb)
    print("  C 不可换皮  ：%d 条" % cc)
    print("\n触红原因分布：")
    from collections import Counter
    cnt = Counter()
    for x in res:
        for b in x["blockers"]:
            cnt[re.sub(r"（.*?）|：.*", "", b)] += 1
    for k, v in cnt.most_common():
        print("   %-28s %d 条" % (k, v))
    print("\n有本地原片的条目：")
    for x in res:
        if x["local_video"]:
            print("   [%s] %-14s %-6s %ss  %s" % (
                x["swap_level"], x["material_id"], x["category"],
                x["duration_sec"], x["title"][:34]))
    top = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 12
    print("\n换皮成本最低的前 %d 条：" % top)
    for x in res[:top]:
        print("   [%s cost%2d] %-16s %-5s %s" % (
            x["swap_level"], x["swap_cost"], x["material_id"],
            x["category"], x["title"][:36]))
        if x["blockers"]:
            print("        触红：%s" % "；".join(x["blockers"]))
    print("\n-> out/换皮可行性评级.json")


if __name__ == "__main__":
    main()