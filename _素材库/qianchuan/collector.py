# -*- coding: utf-8 -*-
"""
千川爆款素材库 · 采集器
========================
把千川投流平台（巨量千川「创意灵感/热门素材榜」等）的爆款素材收进结构化素材库。

能力边界（如实）：千川无公开免登录 API，榜单数据需广告主登录态。本采集器提供
四条入库通道，全部落到同一 schema（store.py）：
  1. import   千川后台导出的 JSON/CSV（含浏览器登录态下抓到的榜单 XHR JSON）
  2. enrich   补充字段文件（如 MoliData 链接提取结果，由助手离线写入 JSON 后合并）
              或命令行手动补字段（--field likes=10778）
  3. fetch-meta  对公开链接做元数据抓取（重试+退避+限流；失败入 failures 不阻塞）
  4. 样本通道 samples/qianchuan_export_sample.json（离线验证用，source 标注 sample）

过滤口径：负向词（金融炒作/黑灰产）硬剔除；《AI带货视频关键词.md》三重机制作为
打标层（hit_reason/category），默认不拦截非 AI 制作的真人爆款（对标需要）；
--strict-ai 时才按 AI 带货规则硬筛。缺失字段一律留空（NULL），不填 0。

用法:
  python collector.py import samples/qianchuan_export_sample.json
  python collector.py import 千川导出.csv --source qianchuan_csv
  python collector.py enrich --file molidata_result.json
  python collector.py enrich --key dy:7694576561013476671 --field likes=10778
  python collector.py rank --top 20
  python collector.py export --top 50
  python collector.py show dy:7694576561013476671
  python collector.py failures
"""
import csv
import io
import json
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import filters as F          # noqa: E402
from store import Store, dedup_key, _num   # noqa: E402

EXPORTS = BASE / "exports"

# 千川后台/榜单 XHR/CSV 常见字段别名 → 统一 schema
ALIASES = {
    "material_id": ["material_id", "materialId", "creative_id", "素材id", "素材ID", "material_id_str"],
    "title": ["title", "素材名称", "标题", "creative_title", "video_title", "desc"],
    "url": ["url", "素材链接", "video_url", "preview_url", "play_url", "链接", "item_url"],
    "author": ["author", "作者", "nickname", "author_name", "达人昵称"],
    "category": ["category", "投放品类", "行业", "category_name", "industry", "品类"],
    "duration_sec": ["duration_sec", "duration", "时长", "video_duration", "时长(s)", "时长（秒）"],
    "likes": ["likes", "点赞", "点赞数", "digg_count", "like_cnt"],
    "comments": ["comments", "评论", "评论数", "comment_cnt"],
    "shares": ["shares", "分享", "分享数", "share_cnt", "forward_cnt"],
    "play_cnt": ["play_cnt", "播放", "播放量", "play_count", "vv"],
    "ctr": ["ctr", "点击率", "click_rate"],
    "cvr": ["cvr", "转化率", "convert_rate", "conversion_rate"],
    "roi": ["roi", "ROI", "支付ROI", "pay_roi"],
    "cost": ["cost", "消耗", "stat_cost", "花费"],
    "show_cnt": ["show_cnt", "曝光", "展示数", "impression"],
    "click_cnt": ["click_cnt", "点击数", "click"],
    "pay_cnt": ["pay_cnt", "成交数", "支付数", "pay_count", "转化数"],
    "rank_pos": ["rank_pos", "rank", "榜单名次", "排名", "名次"],
    "rank_heat": ["rank_heat", "heat", "榜单热度", "热度", "hot_value", "热度值"],
    "publish_time": ["publish_time", "发布时间", "create_time", "publish_date"],
    "has_goods": ["has_goods", "has_cart", "is_commerce", "是否挂车"],
    "tags": ["tags", "标签", "challenges", "话题"],
    "local_video": ["local_video", "本地文件", "local_path"],
}


def normalize(raw, source=None):
    """任意来源记录 → 统一 schema；未识别字段收进 extra。"""
    rec = {}
    used = set()
    for std, aliases in ALIASES.items():
        for a in aliases:
            if a in raw and raw[a] not in (None, ""):
                rec[std] = raw[a]
                used.add(a)
                break
    rec["source"] = raw.get("source") or source
    # 数值清洗：带单位/千分位/百分号
    for k in ("duration_sec", "likes", "comments", "shares", "play_cnt", "cost",
              "show_cnt", "click_cnt", "pay_cnt", "rank_pos", "rank_heat"):
        if k in rec:
            rec[k] = _parse_num(rec[k])
    for k in ("ctr", "cvr"):
        if k in rec:
            rec[k] = _parse_pct(rec[k])
    if "roi" in rec:
        rec["roi"] = _parse_num(rec["roi"])
    if isinstance(rec.get("has_goods"), str):
        rec["has_goods"] = rec["has_goods"].strip().lower() in ("true", "1", "是", "yes")
    extra = {k: v for k, v in raw.items() if k not in used and k not in ("source",)}
    if extra:
        rec["_extra"] = extra
    return rec


def _parse_num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return v
    s = str(v).strip().replace(",", "").replace("，", "")
    mult = 1
    if s.endswith("万"):
        mult, s = 10000, s[:-1]
    elif s.endswith("w") or s.endswith("W"):
        mult, s = 10000, s[:-1]
    try:
        return float(s) * mult
    except ValueError:
        return None


def _parse_pct(v):
    n = _parse_num(str(v).replace("%", "")) if v is not None else None
    if n is None:
        return None
    return n / 100.0 if isinstance(v, str) and "%" in v else n


def load_records(path):
    """支持：JSON 数组 / {data:{list:[…]}} / {list:[…]} / CSV（含中文表头）。"""
    p = Path(path)
    if p.suffix.lower() == ".csv":
        text = p.read_text(encoding="utf-8-sig")
        return [dict(r) for r in csv.DictReader(io.StringIO(text))]
    data = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data
    for path_keys in (("data", "list"), ("data", "materials"), ("list",),
                      ("materials",), ("data", "aweme_list"), ("aweme_list",)):
        cur = data
        ok = True
        for k in path_keys:
            if isinstance(cur, dict) and k in cur:
                cur = cur[k]
            else:
                ok = False
                break
        if ok and isinstance(cur, list):
            return cur
    if isinstance(data, dict):
        return [data]
    raise ValueError("无法识别的记录结构: %s" % p)


# ----------------------------------------------------------------------------
# 网络抓取（可选通道）：重试 + 指数退避 + 限流
# ----------------------------------------------------------------------------
MIN_INTERVAL = 1.5     # 相邻请求最小间隔（秒）
MAX_RETRY = 3
_last_req = [0.0]


def http_get(url, timeout=30):
    wait = MIN_INTERVAL - (time.time() - _last_req[0])
    if wait > 0:
        time.sleep(wait)
    backoff = 2.0
    last_err = None
    for attempt in range(1, MAX_RETRY + 1):
        _last_req[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                "Accept": "application/json,text/html;q=0.9,*/*;q=0.8",
            })
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            last_err = "HTTP %s" % e.code
            if e.code in (429, 503):          # 限流：加长退避
                time.sleep(backoff * 2)
            elif e.code in (401, 403, 404):   # 登录态/权限/不存在：不重试
                break
            else:
                time.sleep(backoff)
        except Exception as e:
            last_err = str(e)
            time.sleep(backoff)
        backoff *= 2
    raise RuntimeError(last_err or "unknown")


# ----------------------------------------------------------------------------
# 命令
# ----------------------------------------------------------------------------
def cmd_import(args):
    if not args:
        print("用法: python collector.py import <file.json|file.csv> [--source X] [--strict-ai]")
        return 1
    path = args[0]
    source = _opt(args, "--source") or "qianchuan_export"
    strict = "--strict-ai" in args
    store = Store()
    raws = load_records(path)
    n_in = n_dup = n_neg = n_ai = 0
    for raw in raws:
        rec = normalize(raw, source=source)
        if not rec.get("title") and not rec.get("url") and not rec.get("material_id"):
            store.log_failure("import", path, "记录无标题/链接/素材ID，跳过", json.dumps(raw, ensure_ascii=False)[:300])
            continue
        verdict = F.classify(rec)
        if verdict["suppressed"]:
            n_neg += 1
            store.log_failure("import", rec.get("title"), verdict["suppressed"])
            continue
        if strict and not verdict["passed"]:
            store.log_failure("import", rec.get("title"), "strict-ai 未命中AI带货规则")
            continue
        if verdict["passed"]:
            n_ai += 1
            rec["hit_reason"] = verdict["hit_reason"]
            rec.setdefault("category", verdict["category"])
        elif not rec.get("category"):
            rec["category"] = verdict["category"] or "真人/剧情带货(非AI)"
        key = dedup_key(rec)
        if store.get(key):
            n_dup += 1
        extra = rec.pop("_extra", None)
        if extra:
            rec.update({k: v for k, v in extra.items() if k not in rec})
        store.upsert(rec)
        n_in += 1
    store.rescore()
    store.close()
    print("导入 %s：入库/更新 %d 条（重复键合并 %d），负向剔除 %d，AI带货打标 %d" % (
        Path(path).name, n_in, n_dup, n_neg, n_ai))
    return 0


def cmd_enrich(args):
    store = Store()
    file = _opt(args, "--file")
    key = _opt(args, "--key")
    fields = _pairs(args, "--field")
    n = 0
    if file:
        for raw in load_records(file):
            rec = normalize(raw)
            k = rec.get("dedup_key") or dedup_key(rec)
            target = store.get(k) or store.find(rec.get("url") or rec.get("material_id") or rec.get("title") or "")
            if not target:
                store.log_failure("enrich", k, "素材库中无此条目，跳过")
                continue
            merged = {kk: vv for kk, vv in rec.items() if vv is not None and kk != "dedup_key"}
            merged["dedup_key"] = target["dedup_key"]
            store.upsert(merged)
            n += 1
    elif key and fields:
        target = store.find(key)
        if not target:
            print("未找到条目 %s" % key)
            store.close()
            return 1
        rec = {"dedup_key": target["dedup_key"]}
        for k, v in fields.items():
            rec[k] = _parse_num(v) if k not in ("title", "url", "author", "category", "source", "local_video", "publish_time") else v
        store.upsert(rec)
        n = 1
    else:
        print("用法: enrich --file <json> 或 enrich --key <id> --field likes=10778 --field cvr=0.03")
        store.close()
        return 1
    store.rescore()
    store.close()
    print("补充字段完成：%d 条" % n)
    return 0


def cmd_fetch_meta(args):
    if not args:
        print("用法: python collector.py fetch-meta <url> [--key <dedup_key>]")
        return 1
    url = args[0]
    key = _opt(args, "--key")
    store = Store()
    try:
        body = http_get(url)
        title = None
        import re
        m = re.search(r"<title[^>]*>(.*?)</title>", body, re.S)
        if m:
            title = m.group(1).strip()[:200]
        rec = {"url": url, "title": title, "source": "fetch_meta"}
        if key:
            rec["dedup_key"] = key
        store.upsert(rec)
        print("抓取成功：%s" % (title or url))
    except Exception as e:
        store.log_failure("fetch_meta", url, str(e))
        print("[容错] 抓取失败已登记 failures：%s（不影响库内其他条目；可改用后台导出或 MoliData 提取）" % e)
    store.close()
    return 0


def cmd_rank(args):
    top = int(_opt(args, "--top") or 20)
    cat = _opt(args, "--category")
    store = Store()
    store.rescore()   # 全库统一上下文，保证横向可比
    rows = store.ranked(limit=top, category=cat)
    print("%-4s %-22s %-8s %-6s %s" % ("名次", "热度分", "品类", "缺失", "标题"))
    for i, r in enumerate(rows, 1):
        hs = r.get("heat_score")
        print("%-4d %-22s %-8s %-6s %s" % (
            i, "%.1f" % hs if hs is not None else "—",
            (r.get("category") or "—")[:8],
            "有" if r.get("data_quality") != "complete" else "无",
            (r.get("title") or "")[:40]))
    store.close()
    return 0


def cmd_export(args):
    top = _opt(args, "--top")
    limit = int(top) if top else None
    stamp = time.strftime("%Y%m%d_%H%M%S")
    jp = _opt(args, "--json") or str(EXPORTS / ("materials_%s.json" % stamp))
    xp = _opt(args, "--xlsx") or str(EXPORTS / ("爆款素材库_%s.xlsx" % stamp))
    store = Store()
    store.rescore()
    rows = store.export_json(jp, limit=limit)
    store.export_xlsx(xp, limit=limit)
    store.close()
    print("导出 %d 条 -> %s / %s" % (len(rows), jp, xp))
    return 0


def cmd_show(args):
    if not args:
        print("用法: python collector.py show <dedup_key|material_id|标题关键词>")
        return 1
    store = Store()
    r = store.find(args[0])
    store.close()
    if not r:
        print("未找到 %s" % args[0])
        return 1
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0


def cmd_failures(args):
    store = Store()
    rows = store.failures()
    store.close()
    if not rows:
        print("无失败记录")
    for r in rows:
        print("%s [%s] %s | %s" % (r["ts"], r["stage"], r["key"], r["reason"]))
    return 0


def _opt(args, name):
    if name in args:
        i = args.index(name)
        if i + 1 < len(args):
            return args[i + 1]
    return None


def _pairs(args, name):
    out = {}
    for i, a in enumerate(args):
        if a == name and i + 1 < len(args) and "=" in args[i + 1]:
            k, v = args[i + 1].split("=", 1)
            out[k] = v
    return out


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1
    cmd = args[0]
    table = {"import": cmd_import, "enrich": cmd_enrich, "fetch-meta": cmd_fetch_meta,
             "rank": cmd_rank, "export": cmd_export, "show": cmd_show,
             "failures": cmd_failures}
    if cmd not in table:
        print("未知命令 %s" % cmd)
        print(__doc__)
        return 1
    return table[cmd](args[1:])


if __name__ == "__main__":
    sys.exit(main())
