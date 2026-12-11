# -*- coding: utf-8 -*-
"""
千川爆款素材库 · 结构化存储
============================
SQLite 单文件库（qianchuan/materials.db），与项目"缺失留空不填0"的数据规则一致：
所有指标字段缺失存 NULL，导出 JSON 时为 null，绝不补 0。

去重键 dedup_key 优先级：
  1. 抖音链接中的 video id（/video/(\\d+)）
  2. 千川素材 id（material_id）
  3. sha1(标题+作者) 兜底
同键 upsert：非空字段合并覆盖，保留首次 collected_at，累计 seen_count。

排序 heat_score（0-100，透明加权，缺失分量自动重新归一权重）：
  互动热度 0.35（点赞 log 归一）＋ 传播热度 0.15（评论+分享）
  ＋ 转化表现 0.30（ctr/cvr/roi 可得项均值）＋ 榜单热度 0.20（1/rank 或 heat 值）
"""
import hashlib
import json
import math
import re
import sqlite3
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "materials.db"

FIELDS = [
    "dedup_key", "material_id", "title", "url", "author", "category",
    "duration_sec", "likes", "comments", "shares", "play_cnt",
    "ctr", "cvr", "roi", "cost", "show_cnt", "click_cnt", "pay_cnt",
    "rank_pos", "rank_heat", "source", "publish_time", "collected_at",
    "last_seen_at", "seen_count", "has_goods", "tags", "hit_reason",
    "local_video", "data_quality", "heat_score", "extra_json",
]
NUMERIC = {"duration_sec", "likes", "comments", "shares", "play_cnt", "ctr", "cvr",
           "roi", "cost", "show_cnt", "click_cnt", "pay_cnt", "rank_pos", "rank_heat",
           "seen_count", "heat_score"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS materials (
  dedup_key TEXT PRIMARY KEY,
  material_id TEXT, title TEXT, url TEXT, author TEXT, category TEXT,
  duration_sec REAL, likes INTEGER, comments INTEGER, shares INTEGER, play_cnt INTEGER,
  ctr REAL, cvr REAL, roi REAL, cost REAL, show_cnt INTEGER, click_cnt INTEGER,
  pay_cnt INTEGER, rank_pos INTEGER, rank_heat REAL, source TEXT,
  publish_time TEXT, collected_at TEXT, last_seen_at TEXT, seen_count INTEGER DEFAULT 1,
  has_goods INTEGER, tags TEXT, hit_reason TEXT, local_video TEXT,
  data_quality TEXT, heat_score REAL, extra_json TEXT
);
CREATE TABLE IF NOT EXISTS failures (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT, stage TEXT, key TEXT, reason TEXT, detail TEXT
);
"""


def dedup_key(record):
    url = record.get("url") or ""
    m = re.search(r"/video/(\d+)", url)
    if m:
        return "dy:%s" % m.group(1)
    mid = record.get("material_id")
    if mid:
        return "qc:%s" % mid
    raw = "%s|%s" % (record.get("title") or "", record.get("author") or "")
    return "tx:%s" % hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def _num(v):
    if v is None or v == "":
        return None
    try:
        f = float(v)
        return None if math.isnan(f) else f
    except (TypeError, ValueError):
        return None


def _log_norm(v, vmax):
    if v is None or vmax is None or vmax <= 0:
        return None
    return math.log10(1 + max(v, 0)) / math.log10(1 + vmax)


def heat_score(record, context=None):
    """context = {"likes_max":…, "engage_max":…, "rank_heat_max":…}，缺省用自身值归一。"""
    ctx = context or {}
    parts = []  # (weight, value0-1)
    likes = _num(record.get("likes"))
    engage = None
    if record.get("comments") is not None or record.get("shares") is not None:
        engage = (_num(record.get("comments")) or 0) + (_num(record.get("shares")) or 0)
    conv = [_num(record.get(k)) for k in ("ctr", "cvr", "roi")]
    conv = [c for c in conv if c is not None]
    rh = _num(record.get("rank_heat"))
    rp = _num(record.get("rank_pos"))

    parts.append((0.35, _log_norm(likes, ctx.get("likes_max", likes))))
    parts.append((0.15, _log_norm(engage, ctx.get("engage_max", engage))))
    if conv:
        # 转化分量按行业常见量级封顶归一：CTR 10%、CVR 5%、ROI 5；
        # 百分数写法（>1）先折成小数。缺失项不计，权重自动归一。
        caps = {"ctr": 0.10, "cvr": 0.05, "roi": 5.0}
        cv = []
        for k in ("ctr", "cvr", "roi"):
            v = _num(record.get(k))
            if v is None:
                continue
            if k != "roi" and v > 1:
                v = v / 100.0
            cv.append(min(max(v, 0) / caps[k], 1.0))
        parts.append((0.30, sum(cv) / len(cv)))
    if rh is not None:
        parts.append((0.20, _log_norm(rh, ctx.get("rank_heat_max", rh))))
    elif rp is not None and rp > 0:
        parts.append((0.20, 1.0 / rp))

    avail = [(w, v) for w, v in parts if v is not None]
    if not avail:
        return None
    tw = sum(w for w, _ in avail)
    return round(100 * sum(w * v for w, v in avail) / tw, 2)


def data_quality(record):
    """缺失字段清单（留空不填0），供导出与容错提示。"""
    missing = [k for k in ("duration_sec", "likes", "ctr", "cvr", "roi", "rank_pos")
               if _num(record.get(k)) is None]
    return ",".join(missing) if missing else "complete"


class Store:
    def __init__(self, db_path=None):
        self.path = Path(db_path or DB_PATH)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def close(self):
        self.conn.close()

    def upsert(self, record):
        """合并入库：非空覆盖、缺失保留旧值；返回 dedup_key。"""
        key = record.get("dedup_key") or dedup_key(record)
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        old = self.get(key)
        merged = dict(old) if old else {}
        for k, v in record.items():
            if k in FIELDS and v is not None and v != "":
                merged[k] = v
        merged["dedup_key"] = key
        merged.setdefault("collected_at", now)
        merged["last_seen_at"] = now
        merged["seen_count"] = (old["seen_count"] if old else 0) + 1
        if isinstance(merged.get("tags"), (list, tuple)):
            merged["tags"] = ",".join(str(t) for t in merged["tags"])
        if isinstance(merged.get("has_goods"), bool):
            merged["has_goods"] = int(merged["has_goods"])
        extra = {k: v for k, v in record.items() if k not in FIELDS}
        if extra:
            merged["extra_json"] = json.dumps(extra, ensure_ascii=False)
        merged["data_quality"] = data_quality(merged)
        merged["heat_score"] = heat_score(merged)
        cols = [k for k in FIELDS if k in merged]
        sql = "INSERT OR REPLACE INTO materials (%s) VALUES (%s)" % (
            ",".join(cols), ",".join("?" for _ in cols))
        self.conn.execute(sql, [merged[k] for k in cols])
        self.conn.commit()
        return key

    def get(self, key):
        r = self.conn.execute("SELECT * FROM materials WHERE dedup_key=?", (key,)).fetchone()
        return dict(r) if r else None

    def find(self, needle):
        """按 dedup_key / material_id / 标题模糊 / url 查找。"""
        r = self.get(needle)
        if r:
            return r
        for col in ("material_id", "url"):
            r = self.conn.execute("SELECT * FROM materials WHERE %s=?" % col, (needle,)).fetchone()
            if r:
                return dict(r)
        r = self.conn.execute("SELECT * FROM materials WHERE title LIKE ?",
                              ("%" + needle + "%",)).fetchone()
        return dict(r) if r else None

    def ranked(self, limit=None, category=None):
        sql = "SELECT * FROM materials"
        args = []
        if category:
            sql += " WHERE category=?"
            args.append(category)
        sql += " ORDER BY (heat_score IS NULL), heat_score DESC, collected_at DESC"
        if limit:
            sql += " LIMIT %d" % int(limit)
        return [dict(r) for r in self.conn.execute(sql, args)]

    def rescore(self):
        """全库统一上下文重算热度分（导入/补充后调用，保证横向可比）。"""
        rows = [dict(r) for r in self.conn.execute("SELECT * FROM materials")]
        ctx = {
            "likes_max": max((_num(r.get("likes")) or 0 for r in rows), default=0),
            "engage_max": max(((_num(r.get("comments")) or 0) + (_num(r.get("shares")) or 0)
                               for r in rows), default=0),
            "rank_heat_max": max((_num(r.get("rank_heat")) or 0 for r in rows), default=0),
        }
        for r in rows:
            hs = heat_score(r, ctx)
            self.conn.execute("UPDATE materials SET heat_score=? WHERE dedup_key=?",
                              (hs, r["dedup_key"]))
        self.conn.commit()
        return len(rows)

    def log_failure(self, stage, key, reason, detail=""):
        self.conn.execute(
            "INSERT INTO failures (ts,stage,key,reason,detail) VALUES (?,?,?,?,?)",
            (time.strftime("%Y-%m-%d %H:%M:%S"), stage, str(key), reason, str(detail)[:2000]))
        self.conn.commit()

    def failures(self, limit=50):
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM failures ORDER BY id DESC LIMIT %d" % int(limit))]

    def export_json(self, dest, limit=None):
        rows = self.ranked(limit=limit)
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        Path(dest).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        return rows

    def export_xlsx(self, dest, limit=None):
        import openpyxl
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        from openpyxl.utils import get_column_letter
        rows = self.ranked(limit=limit)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "爆款素材库"
        H = ["排名", "素材ID", "标题", "链接", "作者", "投放品类", "时长(s)",
             "点赞", "评论", "分享", "CTR", "CVR", "ROI", "消耗", "榜单名次",
             "榜单热度", "热度分", "来源", "判定依据", "数据缺失项", "采集时间"]
        ws.append(H)
        keys = ["material_id", "title", "url", "author", "category", "duration_sec",
                "likes", "comments", "shares", "ctr", "cvr", "roi", "cost", "rank_pos",
                "rank_heat", "heat_score", "source", "hit_reason", "data_quality", "collected_at"]
        for i, r in enumerate(rows, 1):
            ws.append([i] + [r.get(k) for k in keys])
        fill = PatternFill("solid", fgColor="1F4E5F")
        font = Font(color="FFFFFF", bold=True, size=11)
        wrap = Alignment(wrap_text=True, vertical="top")
        thin = Border(*[Side(style="thin", color="BBBBBB")] * 4)
        for c in range(1, len(H) + 1):
            cell = ws.cell(row=1, column=c)
            cell.fill, cell.font, cell.alignment, cell.border = fill, font, wrap, thin
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment, cell.border = wrap, thin
        for i, w in enumerate([5, 16, 44, 40, 14, 18, 8, 9, 8, 8, 7, 7, 7, 10,
                               8, 9, 8, 14, 40, 22, 18], 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A2"
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        wb.save(dest)
        return rows
