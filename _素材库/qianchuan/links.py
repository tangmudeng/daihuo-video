# -*- coding: utf-8 -*-
"""
千川爆款素材库 · 原始链接补全与「可确认性」分级标注
====================================================
火娃要求（2026-12-08）：每条素材都要有可点击的原始链接，链接完整、准确、
与素材一一对应；缺失或无法确认的必须明确标注，**不留空、不填无效地址**。

现实约束（这是第七个口径治理点，和六套指标口径一样不可含糊）：
  只有**抖音公开视频**存在「单条永久链接」。即创／千川／云图／罗盘都是登录态
  后台榜单，页面 DOM 不暴露公开视频 ID（千川/云图只能截图读数）。
  给这些条目编一个 https://www.douyin.com/video/xxxx 是**数据造假**，
  比留空更坏——它会让人以为点开就是那条素材。

所以本模块不做猜测式补全，而是**分级标注 + 给出可执行的定位路径**：

  permalink          公开单视频永久链接（免登录，一一对应）        ★最高
  backend_permalink  后台单对象永久链接（罗盘商品详情 product_id，
                     需登录，一一对应到「商品级」）
  parent_page        链接只到父页面（罗盘单视频 → 所属商品详情页），
                     需在页内视频列表按「标题＋发布时间」定位到那一条
  entry_only         只有平台入口（即创工作台／千川爆款内容榜／云图锦囊），
                     需登录＋按「关键词→时间窗→标题」定位
  local_file         本地已下载原片（file:// 可点，无公开链接）
  unverified         无法确认（明确标注，禁止填无效地址）

url 列永远写入「当前可点击的最佳地址」，绝不为空；
一一对应程度由 link_scope 说明，绝不把入口链接冒充单条永久链接。

每条写入 extra_json（与既有 extra 合并，不覆盖其它字段）：
  link_status / link_label / link_scope / link_login / link_locate /
  link_note / link_checked_at / link_local（本地原片路径，若有）

用法：
  python links.py            # 全库补全并回写 materials.db，打印审计
  python links.py --dry-run  # 只审计不写库
"""
import json
import re
import sys
import time
from pathlib import Path

from store import Store, DB_PATH

BASE = Path(__file__).resolve().parent

# 火娃本轮指定的四个平台入口（原样保留 query，登录态由火娃本人完成）
ENTRY = {
    "qianchuan_backend":
        "https://qianchuan.jinritemai.com/creative/creative-ranking/nature"
        "?aavid=1848390232182019&utm_campaign=top-navigation-qianchuan"
        "&utm_medium=doudian-pc&utm_source=qianchuan-origin-entrance",
    "yuntu_idea":
        "https://yuntu.oceanengine.com/yuntu_lite/industry_content_new/idea"
        "?aadvid=1862514579571912",
    "jichuang_inspiration":
        "https://aic.oceanengine.com/workbench?bpId=1862450582335684",
    "compass_rank":
        "https://compass.jinritemai.com/shop/chance/product-rank",
}

# status -> (中文标签, 对应层级, 是否需登录, 是否一一对应到单条素材)
LINK_META = {
    "permalink":         ("公开永久链接", "单条视频", False, True),
    "backend_permalink": ("后台永久链接", "单个商品", True, True),
    "parent_page":       ("父页面链接",   "所属商品详情页（视频需页内定位）", True, False),
    "entry_only":        ("平台入口链接", "榜单/工作台入口（需按路径定位）", True, False),
    "local_file":        ("本地原片",     "本地文件（无公开链接）", False, True),
    "unverified":        ("无法确认",     "—", False, False),
}

DY_RE = re.compile(r"/video/(\d{6,})")
PID_RE = re.compile(r"product_id=(\d+)")


def _ex(r):
    try:
        return json.loads(r.get("extra_json") or "{}")
    except (TypeError, ValueError):
        return {}


def dy_id(r):
    """从 url 或 dedup_key 取抖音公开视频 ID（两处必须一致，否则判不可确认）。"""
    m = DY_RE.search(r.get("url") or "")
    url_id = m.group(1) if m else None
    key = r.get("dedup_key") or ""
    key_id = key[3:] if key.startswith("dy:") else None
    if url_id and key_id and url_id != key_id:
        return None                      # 两处不一致 → 不猜，标 unverified
    return url_id or key_id


def product_id(r, ex):
    m = PID_RE.search(r.get("url") or "")
    if m:
        return m.group(1)
    return ex.get("product_id")


def _locate_jichuang(r, ex):
    bits = ["即创工作台 → 创意灵感 · 热门素材"]
    if ex.get("search_keyword"):
        bits.append("关键词「%s」" % ex["search_keyword"])
    if ex.get("industry"):
        bits.append("行业「%s」" % ex["industry"])
    if ex.get("time_window"):
        bits.append("时间窗「%s」" % ex["time_window"])
    bits.append("按标题定位「%s」" % (r.get("title") or "")[:24])
    return " → ".join(bits)


def _locate_qianchuan(r, ex):
    bits = ["巨量千川 → 创意 · 创意榜单 → 爆款内容榜（自然流量）"]
    if ex.get("search_keyword"):
        bits.append("关键词「%s」" % ex["search_keyword"])
    if ex.get("time_window"):
        bits.append("时间窗「%s」" % ex["time_window"])
    bits.append("按标题定位「%s」" % (r.get("title") or "")[:24])
    bits.append("⚠标题搜索会把时间窗重置为「昨天」，搜完须手动改回原时间窗")
    return " → ".join(bits)


def _locate_yuntu(r, ex):
    bits = ["巨量云图 → 行业内容 · 创意锦囊"]
    if ex.get("sub_track"):
        bits.append("赛道「%s」" % ex["sub_track"])
    if ex.get("time_window"):
        bits.append("时间窗「%s」" % ex["time_window"])
    if ex.get("record_kind") == "formula":
        bits.append("卖点公式「%s」" % (ex.get("formula") or r.get("title") or ""))
        if ex.get("formula_id"):
            bits.append("公式ID %s" % ex["formula_id"])
    else:
        bits.append("公式 %s 的参考视频" % (ex.get("formula_ref") or "—"))
        if ex.get("exposure_band"):
            bits.append("曝光区间「%s」" % ex["exposure_band"])
        bits.append("按标题定位「%s」" % (r.get("title") or "")[:24])
    return " → ".join(bits)


def _locate_compass(r, ex, pid):
    if ex.get("record_kind") == "video":
        bits = ["抖音电商罗盘 → 商品榜单 → 商品详情（product_id=%s）" % (pid or "—"),
                "页内「视频分析/带货视频」列表",
                "按标题「%s」＋发布时间定位" % (r.get("title") or "")[:24]]
        if r.get("publish_time"):
            bits.append("发布时间 %s" % r["publish_time"])
        return " → ".join(bits)
    bits = ["抖音电商罗盘 → 商机 · 商品榜单"]
    if ex.get("search_keyword"):
        bits.append("类目/关键词「%s」" % ex["search_keyword"])
    if ex.get("time_window"):
        bits.append("时间窗「%s」" % ex["time_window"])
    bits.append("按商品标题「%s」定位" % (ex.get("goods_title") or r.get("title") or "")[:28])
    if ex.get("shop"):
        bits.append("店铺「%s」" % ex["shop"])
    return " → ".join(bits)


# 2026-12-10 目录整理：原片按视频方向归入 带货内容设计-投流素材/_对标素材/。
# 库里 local_video 存的是采集当时的绝对路径，不改历史数据，
# 改为「原路径不存在时按同名文件在分类目录里回退查找」。
_LINE = BASE.parent.parent  # 带货内容设计-投流素材
_MEDIA_DIRS = (_LINE / "_对标素材", BASE / "media")


def local_path(local):
    """返回真实存在的本地原片路径；找不到返回 None（不猜、不编造）。"""
    if not local:
        return None
    p = Path(local)
    if p.exists():
        return p
    for d in _MEDIA_DIRS:
        q = d / p.name
        if q.exists():
            return q
    return None


def resolve(r, pid_by_title=None):
    """返回该条素材的链接判定结果（不写库）。pid_by_title 用于罗盘商品级 ID 传递。"""
    ex = _ex(r)
    src = r.get("source") or ""
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    out = {"link_checked_at": now}
    local = r.get("local_video")
    if local:
        out["link_local"] = local

    # ① 本地基准片：无公开链接，只有本地原片
    if src == "local_benchmark" or (local and not dy_id(r) and src not in ENTRY):
        lp = local_path(local)
        if lp:
            out.update(url=lp.as_uri(), link_status="local_file",
                       link_note="已拆解基准原片，仅本地文件；无公开平台链接。"
                                 "对应拆解产物见 video-breakdown/ 目录。")
        else:
            out.update(url="", link_status="unverified",
                       link_note="本地基准片路径缺失或文件不存在，无法给出可点击地址。")
        return _finish(out, r)

    # ①之二 url 与去重键的 ID 不一致 → 不猜哪个对，明确标无法确认
    m = DY_RE.search(r.get("url") or "")
    key = r.get("dedup_key") or ""
    if m and key.startswith("dy:") and m.group(1) != key[3:]:
        out.update(url="", link_status="unverified",
                   link_note="url 中的视频ID(%s)与去重键ID(%s)不一致，无法确认哪个是原始素材；"
                             "明确标注，不填无效地址。" % (m.group(1), key[3:]))
        return _finish(out, r)

    # ② 抖音公开视频（蝉妈妈／AE／人工回填）：一一对应的永久链接
    vid = dy_id(r)
    if vid and src not in ENTRY:
        if not re.fullmatch(r"\d{19}", vid):
            out.update(url="", link_status="unverified",
                       link_note="视频ID「%s」不符合抖音19位ID格式，无法确认，不填无效地址。" % vid)
            return _finish(out, r)
        url = "https://www.douyin.com/video/%s" % vid
        note = "抖音公开单视频永久链接，免登录可点，与素材一一对应（ID 与去重键一致）。"
        if local:
            note += " 原片已本地化：%s" % local
        if src == "douyin_billboard_ae":
            note += " ⚠该源播放/点赞为入榜时快照，链接内容可能已更新，指标以采集时点为准。"
        out.update(url=url, link_status="permalink", link_note=note)
        return _finish(out, r)

    # ③ 罗盘：商品详情有 product_id → 商品级永久链接；单视频只到父页面
    if src == "compass_rank":
        pid = product_id(r, ex)
        if not pid and pid_by_title:
            gt = ex.get("goods_title") or ""
            pid = pid_by_title.get(gt)
            if pid:
                out["product_id"] = pid
                out["link_note_pid_source"] = "product_id 由同商品标题精确匹配传递（%s）" % gt[:24]
        kind = ex.get("record_kind")
        if pid and kind in ("goods", "goods_detail"):
            out.update(url="https://compass.jinritemai.com/shop/chance/product-rank/detail"
                           "?product_id=%s" % pid,
                       link_status="backend_permalink",
                       link_note="罗盘商品详情永久链接，需登录；一一对应到**商品级**"
                                 "（该商品近7天汇总），不是单条视频。")
        elif pid and kind == "video":
            out.update(url="https://compass.jinritemai.com/shop/chance/product-rank/detail"
                           "?product_id=%s" % pid,
                       link_status="parent_page",
                       link_note="⚠链接指向**所属商品详情页**，不是这条视频的永久链接："
                                 "罗盘不暴露单视频公开ID。需在页内视频列表按标题＋发布时间"
                                 "定位到该条（定位路径见 link_locate）。")
        else:
            out.update(url=ENTRY["compass_rank"], link_status="entry_only",
                       link_note="⚠只有商品榜入口链接，未取到该商品的 product_id，"
                                 "无法给出商品级永久链接；需登录后按商品标题＋店铺定位。")
        out["link_locate"] = _locate_compass(r, ex, pid)
        return _finish(out, r, ex)

    # ④ 云图：公式级/参考视频级都只有入口链接（聚合级数据，无单条永久链接）
    if src == "yuntu_idea":
        kind = ex.get("record_kind")
        if kind == "formula":
            note = ("⚠云图「卖点黄金公式」是**卖点组合的聚合级统计**，本身不是一条视频，"
                    "不存在单条永久链接。入口链接需登录，按赛道＋时间窗＋公式定位。")
        else:
            note = ("⚠云图参考视频只给曝光量区间，页面不暴露公开视频ID，"
                    "无法给出单条永久链接；入口链接需登录，按公式参考视频列表＋标题定位。")
        out.update(url=ENTRY["yuntu_idea"], link_status="entry_only", link_note=note)
        out["link_locate"] = _locate_yuntu(r, ex)
        return _finish(out, r)

    # ⑤ 即创：工作台入口（素材卡片无公开视频ID）
    if src == "jichuang_inspiration":
        out.update(url=ENTRY["jichuang_inspiration"], link_status="entry_only",
                   link_note="⚠即创热门素材是登录态后台条目，卡片不暴露公开视频ID，"
                             "无法给出单条永久链接。入口链接需登录，按关键词＋行业＋时间窗＋标题定位；"
                             "点开素材抽屉可看逐镜台词与互动时序分布。")
        out["link_locate"] = _locate_jichuang(r, ex)
        return _finish(out, r)

    # ⑥ 千川爆款内容榜：榜单入口
    if src == "qianchuan_backend":
        out.update(url=ENTRY["qianchuan_backend"], link_status="entry_only",
                   link_note="⚠千川爆款内容榜是登录态后台榜单，不暴露公开视频ID，"
                             "无法给出单条永久链接。入口链接需登录，按关键词＋时间窗＋标题定位。")
        out["link_locate"] = _locate_qianchuan(r, ex)
        return _finish(out, r)

    # ⑦ 其它/兜底：有 http 就沿用并标待复核，没有就明确标无法确认
    u = (r.get("url") or "").strip()
    if u.startswith("http"):
        out.update(url=u, link_status="entry_only",
                   link_note="沿用采集时记录的地址，未能确认是否为单条永久链接，按入口链接处理。")
    else:
        out.update(url="", link_status="unverified",
                   link_note="来源「%s」未提供可确认的公开链接，且无本地原片；"
                             "明确标注为无法确认，不填无效地址。" % (src or "未知"))
    return _finish(out, r)


def _finish(out, r, ex=None):
    st = out.get("link_status", "unverified")
    label, scope, login, one2one = LINK_META[st]
    out["link_label"] = label
    out["link_scope"] = scope
    out["link_login"] = login
    out["link_one2one"] = one2one
    out.setdefault("link_locate", "")
    out.setdefault("link_note", "")
    out["material_id"] = r.get("material_id")
    out["dedup_key"] = r.get("dedup_key")
    return out


def build_pid_map(rows):
    """罗盘：商品标题 → product_id（只接受精确匹配，不做模糊猜测）。"""
    m = {}
    for r in rows:
        if r.get("source") != "compass_rank":
            continue
        ex = _ex(r)
        pid = product_id(r, ex)
        gt = ex.get("goods_title")
        if pid and gt:
            m.setdefault(gt, pid)
    return m


def apply_all(db_path=None, write=True):
    """全库补全。直接 UPDATE url/extra_json，不走 upsert——
    补链接不是重新采集，不得虚增 seen_count / 刷新 last_seen_at。"""
    store = Store(db_path or DB_PATH)
    rows = [dict(r) for r in store.conn.execute("SELECT * FROM materials")]
    pid_map = build_pid_map(rows)
    audit, ledger = {}, []
    for r in rows:
        res = resolve(r, pid_map)
        ex = _ex(r)
        pid_src = res.pop("link_note_pid_source", None)
        pid_new = res.pop("product_id", None)
        if pid_new:
            ex["product_id"] = pid_new
        mid = res.pop("material_id", None)
        key = res.pop("dedup_key", None)
        url = res.pop("url", "")
        ex.update(res)
        if pid_src:
            ex["link_pid_source"] = pid_src
        if write and r.get("source") != "sample_mock":
            store.conn.execute(
                "UPDATE materials SET url=?, extra_json=? WHERE dedup_key=?",
                (url or None, json.dumps(ex, ensure_ascii=False), key))
        st = res["link_status"]
        a = audit.setdefault(st, {"条数": 0, "来源": {}})
        a["条数"] += 1
        a["来源"][r.get("source")] = a["来源"].get(r.get("source"), 0) + 1
        ledger.append({
            "素材ID": mid, "标题": r.get("title"), "来源": r.get("source"),
            "品类": r.get("category"), "链接": url,
            "链接状态": res["link_label"], "status": st,
            "对应层级": res["link_scope"], "需登录": "是" if res["link_login"] else "否",
            "一一对应": "是" if res["link_one2one"] else "否",
            "定位路径": res.get("link_locate") or "—",
            "说明/局限": res.get("link_note") or "",
            "本地原片": res.get("link_local") or "",
            "核对时间": res["link_checked_at"],
        })
    if write:
        store.conn.commit()
    store.close()
    return ledger, audit


def main():
    args = sys.argv[1:]
    dry = "--dry-run" in args
    ledger, audit = apply_all(write=not dry)
    real = [x for x in ledger if x["来源"] != "sample_mock"]
    print("链接补全%s｜真实素材 %d 条（另有演示 %d 条不计）" % (
        "（dry-run 未写库）" if dry else "已回写 materials.db",
        len(real), len(ledger) - len(real)))
    order = ["permalink", "backend_permalink", "parent_page", "entry_only",
             "local_file", "unverified"]
    for st in order:
        a = audit.get(st)
        if not a:
            continue
        label, scope, login, one = LINK_META[st]
        print("  %-18s %3d 条｜%s｜%s｜一一对应:%s" % (
            st, a["条数"], label, scope, "是" if one else "否"))
        print("      来源：%s" % a["来源"])
    empty = [x["素材ID"] for x in real if not x["链接"]]
    if empty:
        print("⚠ 链接为空（已标 unverified，未填无效地址）：%s" % empty)
    else:
        print("✓ 无空链接：每条都有可点击地址或明确的「无法确认」标注")
    return 0


if __name__ == "__main__":
    sys.exit(main())
