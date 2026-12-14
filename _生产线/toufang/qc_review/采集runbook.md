# 千川投流复盘 · 采集与脚本 Runbook（本项目专用，2026-12-14 建）

> 定位：不用 douyin-qianchuan 原 skill 脚本（压缩包缺 scripts/），按本机环境重建。
> 本目录 `qc_review/` = 脚本套件；`.data_qc/` = 数据正本；报告输出到项目 `_交付报告/`。
> 口径铁律（承 skill）：判断一律 **1h净成交/净ROI**；乘方≠全域分开不相加；缺口写「未取到」不补零；
> 素材级 T+1（最晚到前日）；罗盘支付为区间串不取点值；花钱参数不代定、暂停先确认；涨=红跌=绿。

## 0. 本机环境（已验证）

- Python：`C:\Users\root\AppData\Local\Programs\Python\Python311\python.exe`
- 依赖：openpyxl 3.1.5、pandas 3.0.3、playwright（chromium-1208/1217/1223）
- 登录态：用户 Chrome 已登录（browser_id=2），走 **mcp__browser__* 扩展浏览器**操作真实页面。
- ❌ 不可行路线（留档勿重试）：拷贝 Chrome profile 给 playwright——Chrome 运行锁 Cookies，`PermissionError`。
- Chrome 下载目录＝ **`F:\Chrome下载`**（读 Preferences `download.default_directory` 得知，不是默认 Downloads）。

## 1. 采集路线（四页分工）

| 页面 | 取什么 | 方法 |
|---|---|---|
| qianchuan.jinritemai.com 素材分析（aavid=1848390232182019） | 素材级 26条×49列真值（消耗/1h/24h净成交/退款/CTR/CVR） | **导出Excel**：选日期窗→导出→`F:\Chrome下载` 落盘（未 rename 的 `.tmp` 即完整文件，直接复制） |
| 同上·内容分析抽屉 | 逐字脚本/内容公式/同行Top元素/点击峰值秒 | DOM 快照**不暴露表格行**但**暴露抽屉全文**→点开每条素材抽屉读 DOM 存 `content_*.json` |
| 乘方 overall-prom（uniVideoTab=2 商品 / =1 计划） | 乘方期间实时 ROI/净成交/订单/券（含今日） | DOM 读数存 `context_cf_compass.json`；readonly 日期控件+翻译气泡干扰→**接受双窗口独立标注**不纠缠 |
| compass.jinritemai.com 视频榜 | 单视频级成交归因（唯一）、播放/支付区间、赞转 | DOM 读数；fxg 短视频运营页辅助核对自营发布 |

### 关键坑（已踩，勿重复）
1. 日期选择器坐标点击连错 → 改 **DOM 定位可编辑输入框 + Ctrl+A + 键入**，锁定窗口后再导出。
2. openpyxl `read_only=True` 只读到 1 行（导出表 dimension 缺陷）→ **普通模式 load**。
3. 导出后 Downloads 找不到文件 → 去 `F:\Chrome下载`；`.tmp` 后缀＝下载完成未改名，字节数一致即完整。
4. stale node_id / tabs_claim timeout → 重读 DOM、重试 claim、tab_focus 后再截图。
5. 1h净成交随退款滚动更新（21:25→21:39 曾 5.06→5.04）→ 跨期对比必须同批采集并标注快照时点。
6. 千川/云图部分视图只能截图；scroll 报 timeout 实际已滚，勿盲目重试。

## 2. 脚本用法

```bash
cd _生产线/toufang/qc_review
PY="C:/Users/root/AppData/Local/Programs/Python/Python311/python.exe"

# ① 导出表 → 规范化JSON＋逐条诊断（verdict/action/priority）；位置参数：xlsx out.json
"$PY" qc_parse.py .data_qc/raw/material_1129_1213.xlsx .data_qc/materials_1129_1213.json \
  --begin 2026-11-29 --end 2026-12-13

# ② 渲染复盘HTML（红黄绿灯→KPI→逐条→TOP10→乘方/全域→罗盘→脚本对照→爆款→译法表→反推→执行清单）
"$PY" qc_report.py --dir .data_qc \
  --out "../../../_交付报告/Walulu毛绒旗舰店_抖音千川投流复盘_<begin>_<end>.html"
```

- `qc_parse.py`：`num()/pct()/dur_sec()/verdict(m)/parse(xlsx)`；复核 roi_1h=net_1h/cost；'-'→None。
  诊断阈值：消耗≥¥10且净成交0→烧钱零成交(紧急)；1h退款率≥30%→退款偏高；净ROI≥3→优质(订单<3标小样本)；1~1.5→低效；消耗≈0→未起量。
- `qc_report.py`：`load(dirp)` 读 materials_*.json（取最新）＋content_*.json＋context_cf_compass.json；
  BENCH/TRANS/ADJUST 三个常量块＝爆款对照、场景化译法、制作反推，**每次复盘按新数据更新这三块**。
- 内容抽屉存证命名：`content_<素材标识>.json`，字段含 script_verbatim/content_formula/click_peak_sec/scenario_rule_audit。

## 3. 复盘节奏建议

- 素材级窗口取最近 14~15 天（T+1 截止前日）；乘方取页面默认 7 天实时窗；罗盘取最近完整周。三窗口分开标注。
- 每次复盘闭环：导出→parse→抽屉逐字→report→执行清单回填（状态/执行结果两列由火娃维护）→下次带上一轮回填对比。
- 冻结千川库 269 条（12-08 快照）只作历史参照，不与实时数据混算（12-10 裁定：采集/筛选暂停，本复盘为火娃指令的专项恢复取数）。
