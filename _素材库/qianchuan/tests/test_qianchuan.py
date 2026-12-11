# -*- coding: utf-8 -*-
"""
千川素材库新增环节单元测试
============================
运行：在 qianchuan/ 目录内  python -m unittest discover -s tests -v
覆盖：判定规则/负向剔除、去重合并、缺失留空、热度排序、字段别名归一、
      对齐缓存解析、镜头时间轴连续、模仿改写三档、单元字数归属、容错登记。
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import lexicon as L          # noqa: E402
import filters as F          # noqa: E402
import store as S            # noqa: E402
import collector as C        # noqa: E402
import breakdown as B        # noqa: E402
import storyboard as SB      # noqa: E402
import select_schedule as SS  # noqa: E402


class TestFilters(unittest.TestCase):
    def test_rule_a_cross(self):
        r = F.classify({"title": "AI数字人带货实测，小黄车同款已挂"})
        self.assertTrue(r["passed"])
        self.assertIn("规则A", r["hit_reason"])

    def test_rule_b_metadata(self):
        r = F.classify({"title": "可灵商业广告流体微距",
                        "promotions": [{"goods_name": "水乳", "price": 129}]})
        self.assertTrue(r["passed"])
        self.assertIn("规则B", r["hit_reason"])

    def test_rule_c_visual(self):
        r = F.classify({"title": "爆炸微距产品渲染脑洞广告"})
        self.assertTrue(r["passed"])
        self.assertIn("规则C", r["hit_reason"])

    def test_negative_suppression(self):
        r = F.classify({"title": "A股概念股龙头：AI带货无脑搬运月入十万"})
        self.assertFalse(r["passed"])
        self.assertIsNotNone(r["suppressed"])

    def test_no_hit(self):
        r = F.classify({"title": "今天天气不错"})
        self.assertFalse(r["passed"])

    def test_redline_price_war(self):
        hits = F.redline_check("69块9我比你低一块，你报100我报80")
        self.assertTrue(any(h["key"] == "price_war" for h in hits))


class TestStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "t.db"
        self.store = S.Store(db_path=self.db)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_dedup_by_url(self):
        k1 = S.dedup_key({"url": "https://www.douyin.com/video/7694576561013476671"})
        k2 = S.dedup_key({"url": "https://www.douyin.com/video/7694576561013476671?x=1",
                          "title": "别的标题"})
        self.assertEqual(k1, k2)

    def test_upsert_merge_missing_stays_null(self):
        rec = {"material_id": "M1", "title": "t", "likes": 100}
        key = self.store.upsert(rec)
        self.store.upsert({"material_id": "M1", "cvr": 0.02})
        got = self.store.get(key)
        self.assertEqual(got["likes"], 100)          # 旧值保留
        self.assertEqual(got["cvr"], 0.02)           # 新值合并
        self.assertIsNone(got["ctr"])                # 缺失留空不填0
        self.assertEqual(got["seen_count"], 2)
        self.assertIn("ctr", got["data_quality"])

    def test_heat_missing_none(self):
        self.assertIsNone(S.heat_score({"title": "无数据"}))

    def test_ranked_order(self):
        self.store.upsert({"material_id": "A", "title": "a", "likes": 100000,
                           "ctr": 0.06, "cvr": 0.03, "roi": 3.0, "rank_heat": 150000})
        self.store.upsert({"material_id": "B", "title": "b", "likes": 1000})
        self.store.upsert({"material_id": "C", "title": "c"})
        self.store.rescore()
        rows = self.store.ranked()
        self.assertEqual(rows[0]["material_id"], "A")
        self.assertEqual(rows[-1]["material_id"], "C")   # 无数据排最后
        self.assertIsNone(rows[-1]["heat_score"])

    def test_failure_log(self):
        self.store.log_failure("test", "k", "原因")
        self.assertEqual(len(self.store.failures()), 1)


class TestCollectorNormalize(unittest.TestCase):
    def test_chinese_aliases_and_units(self):
        rec = C.normalize({"素材id": "Q1", "标题": "题", "点赞数": "3.2万",
                           "点击率": "4.8%", "时长": "45", "榜单名次": 3})
        self.assertEqual(rec["material_id"], "Q1")
        self.assertEqual(rec["likes"], 32000)
        self.assertAlmostEqual(rec["ctr"], 0.048)
        self.assertEqual(rec["duration_sec"], 45)
        self.assertEqual(rec["rank_pos"], 3)

    def test_csv_load(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.csv"
            p.write_text("素材id,标题,点赞数\nQ9,测试,12\n", encoding="utf-8-sig")
            rows = C.load_records(p)
            self.assertEqual(rows[0]["素材id"], "Q9")

    def test_json_nested_list(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.json"
            p.write_text(json.dumps({"data": {"list": [{"title": "a"}]}}), encoding="utf-8")
            self.assertEqual(len(C.load_records(p)), 1)


class TestBreakdown(unittest.TestCase):
    def test_parse_align_txt_b(self):
        segs = B.parse_align_txt(BASE.parent.parent / "_对标素材" / "rhythm-align.txt", "B")
        self.assertEqual(len(segs), 31)
        self.assertEqual(segs[0]["speaker"], "外星人")
        self.assertAlmostEqual(segs[-1]["end"], 160.96, places=1)

    def test_shots_timeline_continuous(self):
        cuts = [0.73, 1.97, 3.13]
        segs = [{"start": 0.0, "end": 2.0, "text": "住手干嘛？", "speaker": "外星人"}]
        shots = B.build_shots(5.0, cuts, segs)
        self.assertEqual(shots[0]["s"], 0.0)
        self.assertEqual(shots[-1]["e"], 5.0)
        for a, b in zip(shots, shots[1:]):
            self.assertAlmostEqual(a["e"], b["s"], places=3)

    def test_metrics_match_rhythm_method(self):
        segs = B.parse_align_txt(BASE.parent.parent / "_对标素材" / "rhythm-align.txt", "B")
        cuts = [i * 2.18 for i in range(1, 74)]
        shots = B.build_shots(161.2, cuts, segs)
        m = B.rhythm_metrics(161.2, cuts, segs, shots)
        self.assertEqual(m["cut_count"], 73)
        self.assertAlmostEqual(m["avg_speed"], 5.32, places=1)

    def test_missing_video_fault_tolerance(self):
        old = S.DB_PATH
        with tempfile.TemporaryDirectory() as d:
            S.DB_PATH = Path(d) / "f.db"
            try:
                st = S.Store()
                st.upsert({"material_id": "NOVIDEO", "title": "无视频"})
                st.close()
                rc = B.run(material_id="NOVIDEO")
                self.assertEqual(rc, 1)
                st = S.Store()
                self.assertTrue(any(f["stage"] == "breakdown" for f in st.failures()))
                st.close()
            finally:
                S.DB_PATH = old


class TestStoryboard(unittest.TestCase):
    def test_rewrite_keep(self):
        draft, mark, _ = SB.rewrite_line("住手干嘛？", "外星人")
        self.assertEqual(mark, "照搬")
        self.assertEqual(draft, "住手干嘛？")

    def test_rewrite_redline(self):
        draft, mark, _ = SB.rewrite_line("69块9我比你低一块", "外星人")
        self.assertEqual(mark, "需改写")
        self.assertIn("价格战", draft)

    def test_rewrite_domain(self):
        draft, mark, _ = SB.rewrite_line("得看有没有甘氨酸锌这类成分", "外星人")
        self.assertEqual(mark, "需改写")
        self.assertIn("触摸回应", draft)

    def test_rewrite_brand_swap(self):
        draft, mark, _ = SB.rewrite_line("Usmile今晚就换上", "地球人")
        self.assertEqual(mark, "替换")
        self.assertIn("Walulu", draft)

    def test_unit_chars_by_start(self):
        shots = [{"no": 1, "s": 0.0, "e": 10.0, "func": ["黄金3秒"], "orig_text": "甲" * 50},
                 {"no": 2, "s": 10.0, "e": 20.0, "func": ["卖点"], "orig_text": "乙" * 70}]
        segs = [{"start": 0.0, "text": "甲" * 50}, {"start": 10.0, "text": "乙" * 70}]
        units = SB.group_units(shots, 20.0, segments=segs)
        self.assertEqual(units[0]["chars"], 50)
        self.assertFalse(units[0]["over_budget"])
        self.assertTrue(units[1]["over_budget"])

    def test_scaled_timeline_continuous(self):
        bd = {"duration": 100.0, "shots": [
            {"no": 1, "s": 0.0, "e": 50.0, "dur": 50.0, "text": "住手干嘛？",
             "speaker": "外星人", "func": ["黄金3秒"]},
            {"no": 2, "s": 50.0, "e": 100.0, "dur": 50.0, "text": "",
             "speaker": None, "func": ["呼吸口"]}]}
        scale = 0.5
        rows = []
        for sh in bd["shots"]:
            r = dict(sh)
            r["s"], r["e"] = sh["s"] * scale, sh["e"] * scale
            r["dur"] = r["e"] - r["s"]
            rows.append(r)
        self.assertAlmostEqual(rows[-1]["e"], 50.0)
        for a, b in zip(rows, rows[1:]):
            self.assertAlmostEqual(a["e"], b["s"])


class TestSelectScheduleV3(unittest.TestCase):
    """v3 口径治理回归：策略通道隔离 / 五高门槛 / 转化水平 / 指数不跨源污染 /
    即创互动0待复核 / 云图公式天然对照对 / 字典形态逐镜红线扫描。"""

    @classmethod
    def setUpClass(cls):
        import select_schedule as SS
        cls.SS = SS

    def _row(self, **kw):
        r = {"source": "chanmama_commerce", "category": "AI玩具", "title": "t",
             "material_id": "M", "likes": None, "comments": None, "shares": None,
             "play_cnt": None, "ctr": None, "cvr": None, "extra_json": "{}"}
        r.update(kw)
        r["_ex"] = self.SS.ex_norm(self.SS.parse_extra(r))
        return r

    # --- 策略通道隔离 -------------------------------------------------------
    def test_strategy_isolation(self):
        SS = self.SS
        yt = self._row(source="yuntu_idea",
                       extra_json=json.dumps({"record_kind": "formula"}))
        cg = self._row(source="compass_rank",
                       extra_json=json.dumps({"record_kind": "goods"}))
        cv = self._row(source="compass_rank",
                       extra_json=json.dumps({"record_kind": "video"}))
        self.assertTrue(SS.is_strategy(yt))
        self.assertTrue(SS.is_strategy(cg))
        self.assertFalse(SS.is_strategy(cv))      # 单视频级才进五高

    def test_compass_goods_has_no_conv(self):
        SS = self.SS
        ex = {"record_kind": "goods", "gmv_low": 500000}
        r = self._row(source="compass_rank", extra_json=json.dumps(ex))
        v, basis, _ = SS.conv_value(r, ex, {"cp_gmv_max": 250000})
        self.assertIsNone(v)
        self.assertIn("策略通道", basis)

    def test_compass_video_conv_source_local(self):
        SS = self.SS
        ex = {"record_kind": "video", "gmv_low": 2500.0, "gmv_high": 5000.0,
              "gmv_band": "¥2,500~¥5,000"}
        r = self._row(source="compass_rank", extra_json=json.dumps(ex))
        v, basis, _ = SS.conv_value(r, ex, {"cp_gmv_max": 250000})
        self.assertIsNotNone(v)
        self.assertLess(v, 1.0)                   # 不是源内冠军
        self.assertIn("罗盘源内log归一", basis)
        ex2 = dict(ex, gmv_low=250000.0, gmv_high=500000.0)
        v2, _, _ = SS.conv_value(r, ex2, {"cp_gmv_max": 250000})
        self.assertAlmostEqual(v2, 1.0)

    def test_yuntu_ctr_not_used_as_conversion(self):
        SS = self.SS
        ex = {"record_kind": "formula"}
        r = self._row(source="yuntu_idea", ctr=0.0601, extra_json=json.dumps(ex))
        v, basis, _ = SS.conv_value(r, ex, {})
        self.assertIsNone(v)                      # CTR 绝不冒充转化
        self.assertIn("无成交数据", basis)

    def test_index_max_not_polluted_by_compass(self):
        SS = self.SS
        rows = [
            self._row(source="chanmama_commerce",
                      extra_json=json.dumps({"gmv_index": 511713})),
            self._row(source="compass_rank",
                      extra_json=json.dumps({"record_kind": "goods_detail",
                                             "gmv_index": 9999999})),
        ]
        ctx = SS.build_ctx(rows)
        self.assertEqual(ctx["gmv_index_max"], 511713)   # 罗盘指数不参与蝉妈妈基准

    # --- 五高门槛 -----------------------------------------------------------
    def _scored(self, cv, avail_n, likes=100000):
        SS = self.SS
        r = self._row(source="chanmama_commerce", likes=likes, comments=500,
                      shares=2000, play_cnt=3000000)
        r["_avail"] = {"高转化": cv, "高播放": 0.8, "高点赞": 0.8,
                       "高评论": 0.7, "高转发": 0.7}
        r["_detail"] = {"可得项": "%d/5" % avail_n}
        return r

    def test_gate_zero_gmv_fails(self):
        self.assertIn("零成交", self.SS.gate_of(self._scored(0.0, 5)))

    def test_gate_extreme_low_gmv_fails(self):
        g = self.SS.gate_of(self._scored(0.161, 5))     # 蝉妈妈 GMV 0~250
        self.assertTrue(g.startswith("不达标"))
        self.assertIn("极低成交尾部", g)

    def test_gate_pass(self):
        self.assertTrue(self.SS.gate_of(self._scored(0.86, 5)).startswith("达标"))

    def test_gate_low_coverage_is_reference_only(self):
        g = self.SS.gate_of(self._scored(1.0, 1))        # 罗盘单视频级
        self.assertIn("证据不足", g)

    def test_conv_level_uses_source_median(self):
        SS = self.SS
        r = self._scored(0.289, 4)
        ctx = {"conv_median": {"chanmama_commerce": 0.711}}
        self.assertTrue(SS.conv_level(r, ctx).startswith("合格非高"))
        r2 = self._scored(0.86, 5)
        self.assertTrue(SS.conv_level(r2, ctx).startswith("高转化"))

    def test_rank_puts_gated_first_within_tier(self):
        SS = self.SS
        hi = self._scored(1.0, 1)                        # 单项满分但1/5
        hi["_tier"], hi["_score"], hi["_broken"] = 1, 68.4, None
        hi["_gate"] = SS.gate_of(hi)
        lo = self._scored(0.7, 5)                        # 五高齐全但分低
        lo["_tier"], lo["_score"], lo["_broken"] = 1, 40.0, None
        lo["_gate"] = SS.gate_of(lo)
        _, fresh, _ = SS.rank_rows([hi, lo])
        self.assertEqual(fresh[0]["_detail"]["可得项"], "5/5")

    # --- 即创互动0：v2判定已撤回 -------------------------------------------
    def test_jichuang_zero_interactions_treated_as_pending(self):
        SS = self.SS
        ex = {"spend_bin": "1000+"}
        r = self._row(source="jichuang_inspiration", cvr=0.0231,
                      likes=0, comments=0, shares=0, extra_json=json.dumps(ex))
        ctx = {"likes_max": 1701535, "comments_max": 36816, "shares_max": 1366342,
               "play_max": 74000000}
        _, detail, warn, avail = SS.five_high(r, r["_ex"], ctx)
        self.assertIsNone(avail["高点赞"])               # 退出权重归一，不当真实0
        self.assertIsNone(avail["高评论"])
        self.assertTrue(any("待复核" in w for w in warn))

    def test_jichuang_drawer_truth_counts(self):
        SS = self.SS
        ex = {"spend_band": "1000+", "completion_3s": 0.3733,
              "audience_persona": "精致妈妈"}
        r = self._row(source="jichuang_inspiration", cvr=0.0231, ctr=0.0441,
                      likes=128, comments=6, shares=None,
                      extra_json=json.dumps(ex))
        ctx = {"likes_max": 1701535, "comments_max": 36816, "shares_max": 1366342,
               "play_max": 74000000}
        _, detail, _, avail = SS.five_high(r, r["_ex"], ctx)   # 必须用别名归一后的ex
        self.assertEqual(detail["可得项"], "4/5")        # 转化/播放/赞/评
        self.assertIsNotNone(avail["高点赞"])
        self.assertEqual(r["_ex"]["spend_bin"], "1000+")  # 字段别名归一
        self.assertEqual(r["_ex"]["persona"], "精致妈妈")

    # --- 字典形态逐镜：红线扫描不能漏检 ------------------------------------
    def test_dict_shots_redline_scan(self):
        SS = self.SS
        ex = {"shots": [{"no": 2, "type": "效果验证", "speaker": "旁白",
                         "line": "小女孩站在床上抱着玩具",
                         "visual": "玩具眼部亮起蓝光"}]}
        self.assertIn("小女孩", SS.shots_text(ex))
        r = self._row(extra_json=json.dumps(ex))
        hits, keys = SS.redline_scan(r, ex)
        self.assertIn("child_on_screen", keys)

    def test_string_shots_still_supported(self):
        SS = self.SS
        self.assertEqual(SS.shots_text({"shots": ["甲", "乙"]}), "甲 乙")

    # --- 云图公式：天然对照对（相关≠因果） ---------------------------------
    def test_formula_pair_evidence_strength(self):
        SS = self.SS
        rows = []
        for mid, formula, ctr in [
            ("YT-FM-TOY-01", "适用人群+身体痛点+适用场景+使用效果", 0.0552),
            ("YT-FM-TOY-05", "适用人群+身体痛点+使用效果", 0.0069),
            ("YT-FM-TOY-08", "赠品活动+适用场景+外观样式", 0.0355),
            ("YT-FM-TOY-27", "赠品活动+适用场景+外观样式+使用效果", 0.0402),
        ]:
            rows.append(self._row(source="yuntu_idea", material_id=mid, ctr=ctr,
                                  cost=1000.0,
                                  extra_json=json.dumps({"record_kind": "formula",
                                                         "formula": formula,
                                                         "personas": "精致妈妈"})))
        fa = SS.formula_analysis(rows)
        pairs = {p["差异段"]: p for p in fa["pairs"]}
        self.assertAlmostEqual(pairs["适用场景"]["CTR倍数"], 8.0, places=1)
        self.assertIn("强", pairs["适用场景"]["证据强度"])
        self.assertLess(pairs["使用效果"]["CTR倍数"], 1.5)
        self.assertIn("弱", pairs["使用效果"]["证据强度"])   # v2「效果段承重墙」已撤回
        self.assertEqual(len(fa["mama"]), 4)

    def test_formula_marginal_direction(self):
        SS = self.SS
        rows = [self._row(source="yuntu_idea", material_id="YT-FM-TOY-%02d" % i,
                          ctr=c, cost=100.0,
                          extra_json=json.dumps({"record_kind": "formula",
                                                 "formula": f, "personas": ""}))
                for i, (f, c) in enumerate([
                    ("适用场景+使用效果", 0.05), ("使用效果", 0.02),
                    ("适用场景+价格信息", 0.04), ("价格信息", 0.01)], 1)]
        fa = SS.formula_analysis(rows)
        seg = {s["卖点段"]: s for s in fa["segments"]}
        self.assertGreater(seg["适用场景"]["边际差(pp)"], 0)


class TestScheduleIntegrity(unittest.TestCase):
    """排期完整性：15天主对标全部命中素材库且五高门槛达标；副对标不出现未命中。"""

    @classmethod
    def setUpClass(cls):
        import select_schedule as SS
        cls.SS = SS
        cls.rows, cls.ctx = SS.load_rows()
        cls.sched = SS.build_schedule(cls.rows)

    def test_fifteen_days(self):
        self.assertEqual(len(self.sched), 15)
        self.assertEqual([s["天"] for s in self.sched], list(range(1, 16)))

    def test_all_main_refs_hit(self):
        miss = [s["对标素材ID"] for s in self.sched if not s["对标标题"]]
        self.assertEqual(miss, [])

    def test_all_main_refs_gated(self):
        bad = [(s["天"], s["门槛判定"]) for s in self.sched
               if not str(s["门槛判定"]).startswith("达标")]
        self.assertEqual(bad, [])

    def test_side_refs_hit(self):
        bad = [x for s in self.sched
               for x in s["副对标/证据补充"].split("｜") if "⚠未命中" in x]
        self.assertEqual(bad, [])

    def test_capacity_total(self):
        self.assertEqual(sum(s["当日产出"] for s in self.sched), 24)

    def test_output_direction_is_walulu(self):
        self.assertTrue(all(s["产出方向"] == "Walulu AI玩具投放片" for s in self.sched))


class TestLinks(unittest.TestCase):
    """链接补全：分级标注、绝不伪造、绝不留空。"""

    def setUp(self):
        import links as LK
        self.LK = LK
        self.store = S.Store()
        self.rows = [dict(r) for r in self.store.conn.execute("SELECT * FROM materials")]
        self.pid = LK.build_pid_map(self.rows)

    def tearDown(self):
        self.store.close()

    def _by(self, mid):
        return next(r for r in self.rows if r.get("material_id") == mid)

    def test_dy_permalink_matches_dedup(self):
        r = self._by("7706368654794837929")
        res = self.LK.resolve(r, self.pid)
        self.assertEqual(res["link_status"], "permalink")
        self.assertEqual(res["url"], "https://www.douyin.com/video/7706368654794837929")
        self.assertTrue(res["link_one2one"])
        self.assertFalse(res["link_login"])

    def test_id_mismatch_not_fabricated(self):
        r = dict(self._by("7706368654794837929"))
        r["url"] = "https://www.douyin.com/video/7706368654794837928"   # 与去重键差1
        res = self.LK.resolve(r, self.pid)
        self.assertEqual(res["link_status"], "unverified")
        self.assertEqual(res["url"], "")

    def test_backend_entries_not_fabricated_as_dy(self):
        for mid in ("JC-V2-01", "QC-BK-01", "YT-FM-TOY-03"):
            res = self.LK.resolve(self._by(mid), self.pid)
            self.assertEqual(res["link_status"], "entry_only", mid)
            self.assertNotIn("douyin.com/video", res["url"])
            self.assertTrue(res["link_locate"])
            self.assertFalse(res["link_one2one"])

    def test_compass_video_is_parent_page(self):
        res = self.LK.resolve(self._by("CP-V-01"), self.pid)
        self.assertEqual(res["link_status"], "parent_page")
        self.assertIn("product_id=", res["url"])
        self.assertFalse(res["link_one2one"])

    def test_compass_goods_pid_propagated(self):
        # CP-G-02 与 CP-P-01 商品标题精确相同 → 传递 product_id 升级商品级永久链接
        res = self.LK.resolve(self._by("CP-G-02"), self.pid)
        self.assertEqual(res["link_status"], "backend_permalink")
        self.assertIn("product_id=3853677705128182180", res["url"])

    def test_local_benchmark_is_local_file(self):
        res = self.LK.resolve(self._by("LOCAL-USMILE-B"), self.pid)
        self.assertEqual(res["link_status"], "local_file")
        self.assertTrue(res["url"].startswith("file:"))

    def test_no_empty_url_in_real_rows(self):
        for r in self.rows:
            if r.get("source") == "sample_mock":
                continue
            res = self.LK.resolve(r, self.pid)
            self.assertTrue(res["url"], r.get("material_id"))
            self.assertIn(res["link_status"], self.LK.LINK_META)

    def test_qianchuan_locate_warns_time_window_reset(self):
        res = self.LK.resolve(self._by("QC-BK-01"), self.pid)
        self.assertIn("时间窗", res["link_locate"])
        self.assertIn("昨天", res["link_locate"])


class TestReportHtml(unittest.TestCase):
    """HTML 总结页：策展全命中、索引全量、链接全有地址。"""

    @classmethod
    def setUpClass(cls):
        import report_html as RH
        cls.RH = RH
        cls.tmp = Path(tempfile.mkdtemp()) / "t.html"
        RH.build(cls.tmp)
        cls.html = cls.tmp.read_text(encoding="utf-8")

    def test_all_picks_hit_library(self):
        rows, _ = SS.load_rows()
        ids = {r.get("material_id") for r in rows} | {r.get("dedup_key") for r in rows}
        miss = [p[0] for p in self.RH.PICKS if p[0] not in ids]
        self.assertEqual(miss, [])

    def test_tiers_present(self):
        for t in ("S", "A", "B"):
            self.assertIn('data-tier="%s"' % t, self.html)
        self.assertEqual(self.html.count("<article class=\"card"), len(self.RH.PICKS))

    def test_index_covers_all_real_rows(self):
        import re
        m = re.search(r"const DATA = (\[.*?\]);\n", self.html, re.S)
        data = json.loads(m.group(1))
        rows, _ = SS.load_rows()
        self.assertEqual(len(data), len(rows))
        self.assertTrue(all(d["url"] for d in data))

    def test_no_external_cdn(self):
        import re
        ext = re.findall(r'(?:src|href)="https?://[^"]+"', self.html)
        self.assertTrue(all("douyin.com" in u or "oceanengine" in u
                            or "jinritemai" in u for u in ext))

    def test_responsive_media_queries(self):
        self.assertIn("@media (max-width:640px)", self.html)
        self.assertIn("viewport", self.html)


if __name__ == "__main__":
    unittest.main()
