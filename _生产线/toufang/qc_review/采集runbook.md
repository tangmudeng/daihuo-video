# 千川投流复盘 · 采集与脚本 Runbook（本项目专用，2026-12-14 建）

> 定位：不用 douyin-qianchuan 原 skill 脚本（压缩包缺 scripts/），按本机环境重建。
> 本目录 `qc_review/` = 脚本套件；`.data_qc/` = 数据正本；报告输出到项目 `_交付报告/`。
> 口径铁律（承 skill）：判断一律 **1h净成交/净ROI**；乘方≠全域分开不相加；缺口写「未取到」不补零；
> 素材级 T+1（最晚到前日）；罗盘支付为区间串不取点值；花钱参数不代定、暂停先确认；涨=红跌=绿。

## 0. 本机环境（已验证）

- Python：`C:\Users\root\AppData\Local\Programs\Python\Python311\python.exe`
- 依赖：openpyxl 3.1.5、pandas 3.0.3、playwright（chromium-1208/1217/1223）
- 登录态：用户 Chrome 已登录，走 **mcp__browser__* 扩展浏览器**操作真实页面。**browser_id 会变**（2→断线重连3→再重连4）；每次先 `browsers_list` 再 `user_open_tabs` 再 `tabs_claim`，勿硬编码 id。
- **视口宽度因窗口而异**：同一浏览器不同 tab 可能属不同窗口（曾遇 959px 窄窗 vs 1920px 宽窗）。窄窗会把日期/导出控件裁到屏外、表格渲染异常；**优先认领宽视口 tab** 再做素材分析操作。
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
7. **素材分析页(/dataV2/material-analysis) T+1 且"整窗空"规则**：窗口含未出数日期(如当日/昨日未出)→整窗"暂无数据"，不是过滤问题。12-15 上午该页对 12-07~12-13 / 12-08~12-14 均空（出数只到 12-13 且页面状态易坏）→ **素材级周窗改走"计划视图·素材抽屉"实时路线**（见下）。
8. **实时抽屉路线（含今日、含新建素材）**：overall-prom 计划视图→点某计划"素材"→抽屉"视频"子 tab→右上"当前周期"日历点"最近7天"(=前7完整日,如12-08~12-14)或点格自定义→**横向右滚**露出 综合成本/1h净ROI/24h净ROI/订单成本/净金额/订单数/退款率 列→截图+DOM 读表头。逐计划重复(本账户商品自选3计划)。深链=该计划 overall-prom URL 带 adId+adDrawerDateRange，可直接回填素材 link 字段。
9. 实时抽屉**不提供 CTR/CVR/时长**→这些字段 None(未取到)；时长可从历史导出同 material_id 复用(静态属性与窗口无关)。
10. 实时抽屉"1h净成交综合营销ROI"列数值可能极大(如54.64)=ROI 而非金额；用户截图口述的"净54.64"实为 ROI，勿误当净成交金额。净金额另列(559)。
11. 乘方大盘(含全店托管/直播)消耗 ≠ 商品自选短视频明细消耗，**禁止互推/相加**；01表只列商品自选3计划，scope_note 写明。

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

- **窗口（火娃12-15裁定）：素材级收窄最近1周**。优先实时抽屉"最近7天"(含新建素材、含昨日)；乘方大盘取含今日上午的实时窗(=截止今天10点口径)；罗盘取最近完整周。三窗口分开标注不相加。素材分析导出(T+1,15天)仅作历史参照/时长来源，不作主窗口。
- 每次复盘闭环：导出→parse→抽屉逐字→report→执行清单回填（状态/执行结果两列由火娃维护）→下次带上一轮回填对比。
- 冻结千川库 269 条（12-08 快照）只作历史参照，不与实时数据混算（12-10 裁定：采集/筛选暂停，本复盘为火娃指令的专项恢复取数）。
