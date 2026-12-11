# 千川投流爆款素材库 × Walulu 模仿分镜（qianchuan/）

> 2026-12-08 新增。方向变更：放弃「带货内容设计-LibTV方案」（`../v07_libtv/` 封存不再扩展），
> 以「带货内容设计-MinimaxH3」生产线（`../.comfy/`）为基础，转向千川投流素材对标。
> 前期策略＝模仿：照搬对标视频叙事结构/镜头段落/时长分配，产品替换为 Walulu。

## 一、在既有项目中的位置

```
video-breakdown/                    ← 带货内容设计-MinimaxH3 项目根
├── .comfy/                         ← 既有：H3 生成线（不改动）
│   ├── comfy_driver.py             ComfyUI 驱动（probe/unit/all/status/collect）
│   ├── prompts.py                  提示词模块库 build()/WALULU_GUARD/REFS
│   ├── assemble.py                 ffmpeg 合成/字幕/切镜验收/冻帧/证书叠加
│   └── asr_v04.py / asr_v05.py     whisper 逐单元校准
├── make_storyboard_integrated_v06/v07.py  ← 既有：分镜表生成器（样式被复用）
├── rhythm-method.md / breakdown-report.md / remake-playbook.md  ← 既有方法论
├── usmile-a/b.mp4 + rhythm-align.txt      ← 既有对标素材与逐句对齐缓存
└── qianchuan/                      ← ★新增模块（本目录）
    ├── lexicon.py                  词池（照录《AI带货视频关键词.md》）＋Walulu口径/红线
    ├── filters.py                  三重机制判定（规则A/B/C）＋负向剔除＋红线扫描
    ├── store.py                    SQLite 素材库：去重/合并/热度排序/导出/失败登记
    ├── collector.py                采集 CLI：import/enrich/fetch-meta/rank/export/show/failures
    ├── breakdown.py                对标拆解 CLI：切镜+ASR/对齐缓存 → 七段报告 json+md
    ├── storyboard.py               模仿分镜 CLI：xlsx(5sheet)+md+h3_handoff(+提示词草稿)
    ├── pipeline.py                 全链路编排（--dry-run 支持）
    ├── ae_billboard.py             ★抖音热门榜(AE)适配器：噪声规则＋人工判定KEEP表
    ├── chanmama.py                 ★蝉妈妈适配器：中文键映射/真实dy_id提取/三批判定表
    ├── qianchuan_nature.py         ★v3 千川爆款内容榜(nature)适配器：5关键词23条＋归一化分口径
    ├── yuntu.py                    ★v3 巨量云图适配器：35条卖点公式(聚合级)＋18条参考视频
    ├── jichuang_v2.py              ★v3 即创抽屉层适配器：互动真值＋平台原生5镜台词
    ├── compass.py                  ★v3 抖音罗盘适配器：商品榜＋单视频级成交归因(区间解析)
    ├── fetch_media.py              ★原片下载（蝉妈妈播放地址→media/<id>.mp4）
    ├── select_schedule.py          ★筛选与15天排期 v3：六套口径/策略通道/五高门槛/13sheet报表
    ├── links.py                    ★原始链接补全与可确认性分级（permalink/后台/父页面/入口/本地/无法确认）
    ├── report_html.py              ★Walulu 对标总结 HTML 重点页（S/A/B 策展＋全量链接索引，响应式）
    ├── samples/qianchuan_export_sample.json  离线验证样本（含真实回填2条+虚构演示3条+负向1条）
    ├── samples/jichuang_inspiration_*.json   即创·创意灵感采集批
    ├── samples/chanmama_{commerce,plush2,yagao,zaojiao}_*.json  蝉妈妈采集批
    ├── samples/{qianchuan_nature,yuntu_idea,jichuang_v2,compass_rank}_20261208.json  ★v3四平台采集批
    ├── tests/test_qianchuan.py     60 项单元测试（含 v3 口径治理＋链接分级＋HTML 完整性回归）
    ├── materials.db                素材库（运行后生成）
    ├── exports/                    素材库 JSON/XLSX 快照
    ├── breakdowns/                 拆解产物（asr/ 为转写缓存）
    └── storyboards/                分镜产物（<键>_h3/ 为逐单元提示词草稿）
```

## 二、可复用能力清单（既有 → 新模块如何复用）

| 既有能力 | 位置 | 新模块复用点 |
|---|---|---|
| ffmpeg 切镜检测 `select=gt(scene,阈值)` | assemble.py / rhythm-method.md | breakdown.detect_cuts（对标片 0.36，生成片验收 0.20） |
| ffmpeg 抽音轨 + whisper small 中文转写 | .comfy/asr_v05.py | breakdown.whisper_transcribe（同参数，缓存复用） |
| 逐句对齐缓存 rhythm-align.txt | 项目根 | breakdown.parse_align_txt（免重跑 ASR，含说话人） |
| openpyxl 多 sheet 分镜表样式 | make_storyboard_integrated_v07.py | storyboard.write_xlsx（同款表头/冻结/ wrap /色块） |
| H3 提示词组装 build()/共用模块/WALULU_GUARD | .comfy/prompts.py | storyboard.emit_h3_drafts（直接 import 复用） |
| 10s 单元档/尾帧0.125s/62字预算/8路参考图 | prompts.py + comfy_driver.py | storyboard.group_units（单元划分与预算标记） |
| 节奏硬指标（均镜2.0-2.4s/每句跨刀≥2/每刀10-13字） | rhythm-method.md | 分镜表「节奏对照」sheet |
| Walulu 口径与红线（不价格战/尊重普通毛绒/无孩子/无嘴独白） | remake-playbook.md | lexicon.WALULU/REDLINES + filters.redline_check |
| 缺失留空不填0、失败不阻塞 | weekly-workbench 数据规则 | store（NULL语义）＋ failures 表 |

**能力边界（如实）**：千川无公开免登录 API，榜单需广告主登录态 → 采集走后台导出/浏览器抓包 JSON/CSV；
抖音链接互动数据可由助手经 MoliData 提取后 `enrich --file` 合并；whisper 为本地 CPU（长视频较慢，
优先用对齐缓存）；H3 草稿的英文视觉段需按 prompts.py 惯例精修后才提交 comfy_driver；生成需局域网
ComfyUI（192.168.6.246:8188）在线。

## 三、接口定义与数据流转

```
千川后台导出/浏览器抓包(JSON/CSV) ─┐
MoliData 链接提取结果(JSON) ───────┤→ collector.import/enrich
公开链接 fetch-meta(重试+限流) ────┘        │ normalize(别名/万/%归一)
                                           │ filters.classify(规则A/B/C打标,负向硬剔除)
                                           ▼
                                   store.upsert(去重键=抖音视频id>素材id>sha1(标题+作者))
                                           │ rescore(全库统一热度分)
                                           ▼
                              materials.db ──→ exports/*.json/xlsx（爆款素材库快照）
                                           │
                              breakdown --material-id [--video|--align-txt]
                                           │ 切镜+转写 → shots/segments/metrics/hook/selling/cta/redlines
                                           ▼
                              breakdowns/<键>.json + .md（七段拆解报告）
                                           │
                              storyboard --material-id [--target-duration] [--emit-h3]
                                           │ 照搬时码×缩放 → 改写三档(照搬/替换/需改写)
                                           ▼
                    storyboards/<键>_模仿分镜.xlsx（主分镜/对标来源与可复用要素/节奏对照/红线口径/H3单元）
                    storyboards/<键>_h3_handoff.json（单元/台词/参考图建议）
                    storyboards/<键>_h3/UXX_prompt_draft.txt（build() 草稿，待精修）
                                           │ 人工/助手精修台词与英文视觉段
                                           ▼
                    .comfy/prompts.py 定稿 → comfy_driver.py unit UXX → assemble.py 合成验收
```

统一素材 schema（缺失=NULL）：`material_id/title/url/author/category/duration_sec/likes/comments/
shares/play_cnt/ctr/cvr/roi/cost/show_cnt/click_cnt/pay_cnt/rank_pos/rank_heat/source/publish_time/
has_goods/tags/hit_reason/local_video/data_quality/heat_score`。

热度分＝互动0.35＋传播0.15＋转化0.30（CTR封顶10%/CVR封顶5%/ROI封顶5）＋榜单0.20，
缺失分量权重自动归一；全库 log 归一横向可比（store.rescore）。

## 三之二、多平台采集通道与五高筛选（v3 · 2026-12-08 四平台重点重采，269 条真实素材）

火娃先反馈「样本太少」扩到四平台（174条），再指定**四个重点平台 URL 要求重采一次**，
库内 174→**269 条真实素材**（另 3 条 sample_mock 排除），来源 7 个通道：

| 通道 | 适配器 | 条数 | 能拿到什么 | 拿不到什么 |
|---|---|---|---|---|
| 即创·创意灵感热门素材 | 浏览器接管读卡＋**详情抽屉** / `jichuang_v2.py` | 70 | 卡片层 ctr/cvr **真百分比**、消耗区间、3s完播、画像；**抽屉层互动累计真值＋平台原生逐镜画面/台词/说话人/时长** | 原抖音链接；多数卡片未展开抽屉→生态缺失 |
| 蝉妈妈·带货视频搜索 | `chanmama.py`（AE MCP） | 63 | **真实销售额/销量区间＋连续指数**、累计互动、收藏、预估曝光、小蓝词、is_ai | 精确金额（只给区间） |
| 巨量云图·行业内容创意锦囊 | `yuntu.py` | 53 | **卖点黄金公式35条**(单素材平均消耗元＋CTR真值＋八大人群)＋参考视频18条(曝光区间) | 成交/播放/赞/评/转；参考视频无视频级CTR |
| 抖音热门视频榜(AE) | `ae_billboard.py` | 40 | 播放/赞/评/转、榜单排名 | 转化数据；且是**陈旧入榜快照**非累计 |
| 巨量千川·爆款内容榜(nature) | `qianchuan_nature.py` | 28 | 播放/赞/评/转**真值**、点击率/成交金额/热度飙升**归一化分**(25~99) | 分数不是百分比也不是金额；成交额是投流归因 |
| 抖音电商罗盘·商品榜 | `compass.py` | 13 | 商品榜4＋商品详情1＋**单视频级成交归因8**(支付金额区间/投放贡献/人数点击率) | 播放/赞/评/转；金额件数全区间；行业竞对视角 |
| MinimaxH3 已拆解基准 | 本地切镜＋ASR | 2 | 逐镜节奏实测（均镜/语速/跨刀） | 生态与转化数据 |

### 六套口径不可混算（硬规则）

转化类**各源内部先归一到 0-1** 再进同一权重；计数类跨源 log 归一可比。
**时间窗也不同**：即创近3天／千川近30天／蝉妈妈近30天／云图近一周(11-30~12-06)／罗盘近7天(12/01~12/07)／AE入榜快照。

| 源 | 转化口径 | 陷阱 |
|---|---|---|
| 即创 | cvr 真百分比 / 8% 封顶 | **v2「互动0是真实值」已撤回**：抽屉层有真值但异步加载，0 一律按待复核处理 |
| 千川 | 成交归一化分 / 100 | 分数非金额；成交额＝「由广告带来的」投流归因；**标题搜索会把时间窗重置为昨天** |
| 蝉妈妈 | GMV指数0.6＋销量指数0.4 | dy_id 要从播放地址 `/share/(video\|note)/(\d+)/` 提取；**转发数恒0，真实传播在分享数**；play_cnt 实为预估曝光 |
| 云图 | **无成交**（CTR 绝不冒充转化） | 公式是**聚合级**非单片；参考视频曝光区间**不折算精确 play_cnt** |
| 罗盘 | 单视频支付金额**下限**在罗盘源内 log 归一 | 「商品点击率(人数)」是人数口径非素材ctr；**罗盘也有支付金额指数但量纲不同，已排除出蝉妈妈归一基准** |
| AE | 无转化 | 陈旧快照整源×0.70；关键词无匹配回落通用热榜(`total=1000` 判别) |

### 策略通道隔离（v3 新增）

「爆款视频清单」只能收**单条视频**。云图卖点公式是卖点组合的聚合统计、罗盘商品级是一个商品
（含112条视频）的汇总，二者若混进五高清单会凭聚合口径压过真实单片 → 整体隔离，单独出表。
**罗盘单视频级**(`record_kind=video`)才进五高。判定见 `is_strategy()` / `STRATEGY_KINDS`。

### 五高评分、门槛与降权（`select_schedule.py`）

```
总分 = 五高加权原始分 × 来源可信度系数 × 覆盖率系数 × 冲突系数
       权重：高转化30 高播放20 高点赞20 高评论15 高转发15（缺失分量权重归一）
       可信度：蝉妈妈1.00 即创0.95 千川0.90 罗盘0.90 云图0.85 AE0.70 基准1.00
       覆盖率 = 0.70 + 0.30 × 可得项/5     ← 抑制少维度记录凭单项高分虚高
       冲突   = 转化可得且<0.25 而生态均值>0.65 → ×0.75（只作取舍样本不占主推）

入选门槛 = 可得项 ≥ 4/5  且  转化项源内归一值 ≥ 0.25      ← 达标才占15天主对标位
转化水平 = 转化项 ≥ 源内中位 → 「高转化」；否则「合格非高」（橙色标注）
清单排序 = 品类优先级 → 门槛达标优先 → 五高分 → 已拆解类型 → 点赞
```

- **零成交 ≠ 缺失**：蝉妈妈销售额 `"0"` 是平台确认零成交的**真实值** → 转化维度计 **0 分**；
  `"-"/""` 才是缺失 → 退出权重归一。门槛的 0.25 线进一步挡掉极低尾部（`0~250`→0.161 不达标）。
- **达标 ≠ 转化顶尖**：log 归一压缩量级（GMV 1w~2.5w→0.54、100w+→0.86~1.00），
  故另用**源内中位**二次标注。源内中位：蝉妈妈0.711／罗盘0.685／即创0.556(cvr≈6.35%)／千川0.500(成交50分)。
- **ctr 离群**：只在即创源内比，≥源内中位 3 倍判离群。离群且消耗低/cvr缺失 → 只作钩子线索不投产。
- **清单排序 ≠ 排期选片**：15天排期另按**可拆解资产**选片。Day7 选 JC-V2-01（cvr2.31% 低于即创中位，
  属「合格非高」）是因为它是唯一带平台原生5镜台词的同品类对标＝**产能资产型选片**，
  高转化依据由 Day1(GMV100w+) 与 Day14(GMV50w~100w) 承担，报表如实标注不包装。
- **相关 ≠ 因果（v3 自我撤回）**：`formula_analysis()` 对云图公式做①边际均值②**天然对照对**
  （两条公式只差一个段）双重检验。结论：『适用场景』是唯一强证据承重墙（TOY-05 无 0.69% vs
  TOY-01 有 5.52%，**8.00倍**）；边际最强段是『使用过程』(+1.00pp)；
  **v2『使用效果是另一道承重墙』撤回**（唯一干净对照仅1.13倍）。

产物：`exports/筛选排期_最新.xlsx`（**13 sheet**：已拆解基准／已拆解类型对标24条前置／内容清单209条／
五高评分明细／15天排期(含当日产出·门槛判定·转化水平·副对标)／**云图卖点公式(策略)**／
**卖点段边际分析**／**罗盘成交归因(策略)**／**即创逐镜台词(产能)**／缺口建议／平台台账口径／数据标准取舍／
**链接台账(全量269条)**）＋同名 `.md`（含五高门槛专章、**链接可确认性专章**、三个策略/产能专章、
15条生产线结论、降权审计表、待复核清单）。内容清单/排期/已拆解类型/基准四表均带**可点击超链接列**。
若『最新.xlsx』正被 Excel/WPS 打开（存在 `~$` 锁文件），`safe_save()` 不强行覆盖、不删锁文件，
改写到 `筛选排期_最新_副本HHMMSS.xlsx` 并打印提示。

### 三之三、原始链接补全（`links.py`）与 HTML 重点页（`report_html.py`）

火娃要求：每条素材都要有可点击原始链接、与素材一一对应；缺失或无法确认的明确标注，
**不留空、不填无效地址**；另因 Excel 看不习惯、没有重点，要一页 HTML 提炼最适合 Walulu 的对标。

**链接分级（第七个口径治理点）**：只有抖音公开视频有单条永久链接；即创/千川/云图/罗盘是登录态
后台榜单，DOM 不暴露公开视频ID，编造 `douyin.com/video/xxx` 是数据造假。故 `links.resolve()` 分级：

| status | 含义 | 一一对应 | 需登录 |
|---|---|---|---|
| permalink | 抖音公开单视频永久链接（ID 与去重键一致才认） | ✓ | ✗ |
| backend_permalink | 罗盘商品详情 product_id（商品级；同商品标题精确匹配可传递ID） | ✓(商品级) | ✓ |
| parent_page | 罗盘单视频→所属商品详情页，需页内按标题＋发布时间定位 | ✗ | ✓ |
| entry_only | 即创工作台/千川爆款内容榜/云图锦囊入口＋定位路径 | ✗ | ✓ |
| local_file | 已拆解基准本地原片 file:// | ✓ | ✗ |
| unverified | ID 不一致/格式不符/无地址 → 明确标注，url 留空但**不填无效地址** | ✗ | — |

实测 269 条：permalink 104＋backend_permalink 2＋local_file 1＝**107 条一一对应**；
parent_page 8＋entry_only 154＝162 条后台/父页面（逐条给定位路径）；**0 条空链接、0 条无效地址**。
补链接直接 `UPDATE url/extra_json`，**不走 upsert**（不虚增 seen_count/last_seen_at）。
本轮曾打开即创工作台复核，登录态已失效跳登录页 → 后台条目无法升级，未伪造地址；
重新登录后重跑 `python links.py` 可重判。

**HTML 重点页**：`python report_html.py` → `exports/Walulu对标总结.html`（响应式，桌面/移动均可读，
无外部 CDN）。策展两层：先过 select_schedule 硬门槛，再按 Walulu 契合度六维度人工策展分
**S(立即对标6)/A(结构迁移6)/B(证据与策略参照6)**；逐条给可点击链接＋状态标注、核心内容说明、
「为什么最适合 Walulu」理由、迁移红线；另含 15天排期速览、6条取舍逻辑、链接可确认性台账、
**全量269条可搜索/可过滤链接索引**、缺口与下一步。原 Excel 保留不变。

### 三之四、［已撤回］第二阶段开局包：≤30s「产品直接替换」唯一选定（mono22）

> **⚠ 本节结论已于 2026-12-08 20:30 复核后撤回，仅作过程留档，勿据此开机。**
> 撤回依据与重筛清单见「三之五」与 `exports/复核报告_对标口径与重筛清单.html`。
> 核心错误：把 v05 `WALULU_GUARD`（H3 生成妥协：无嘴／不动肢体／静止如普通毛绒）当成 Walulu 产品本体，
> 据此判「三项同构」；官方卖点实为头尾舵机摇头摆尾＋触摸/指令/语音三大交互，
> skill 明令 *Avoid reducing it to a generic plush*。该素材 **0 项官方卖点被演示**。
> 下文「关键接线（勿回退）」的 ComfyUI 技术点仍然有效，可复用于后续任何单元。

火娃要求「筛一个时长 30 秒内、Walulu 更容易直接替换视频中产品的素材，直接开启第二阶段」。
裁决漏斗：**≤30s 且参与五高 45 条 → 门槛达标 23 条 → 照搬档 7 条 → 三项同构 1 条**。

选定 `dy:7712730226115708992`「霉豆腐猫：你依靠我的时候有没有想过我会被压扁……」
（Kkivi，22.3s，蝉妈妈·毛绒，GMV 1w~2.5w／预估曝光120万／赞12757／评161／转5038／藏3399，
五高分 61.15 排 13/209，转化「合格非高」0.54<源内中位0.71，`_redlines=[]`、`_warn=[]`）。
**选它不是因分数最高，而是替换改动最少**：①形态同构——R3 参考图本身就是白绒猫脸毛绒
（灰眼斑＋灰尾＋粉鼻＋无嘴），原片是猫形抱枕；②交互同构——被动依靠/抱持；
③发声同构——第一人称内心独白不张嘴＝v05 `WALULU_GUARD`，**全片 0 口型镜**，
结构上消除 H3 丢台词最大风险；④天然不触红线。
排除对照（7 条照搬候选）：米狗怪叫鸭 87.97 分但依赖真狗实拍＋「扔旧玩具」触尊重红线；
猫咪毛绒帽转化 0.82 最高但形态是帽子＋「孩子太喜欢」代言断言；铭创团子「可飞/不是ai」与
Walulu 相反；捏捏苹果卖慢回弹手感；RosyPosy 是挂件尺寸；永远的大姐流量来自社会话题非商品。

产出（复用而非重写）：
- `../.comfy/prompts_mono22.py`：2 单元完整 H3 提示词，复用 v05 `STYLE/GUARD/WALULU_GUARD/
  SOUND_BASE/MUSIC_DEFAULT`；刻意不复用 `CHARS`(含外星人)/`EMOTE`(快嘴)/`FRAME`(双人)/`SPEAKERS`(三声部)。
  自带字数/语速/口型违禁词/未喂图标号自检（`python prompts_mono22.py`，违规则 exit 1）。
- `../.comfy/mono22_run.py`：复用 `comfy_driver.run_unit()` 与 `assemble.py` 的 run/probe/ts；
  命令 check/all/unit/collect/assemble/status，支持 `--dry-run --offline`。
- `../ai-preview/assets/R3_face_clean.jpg`：由 `R3_nomouth_face_ref.jpg` 裁掉底部旧字幕带
  （ffmpeg crop 848×504）生成，防 H3 把参考图里的字幕画进成片。
- `exports/对标开局_霉豆腐猫22s.html`：选定依据/候选取舍/替换映射/11刀分镜/独白全文/红线核对/执行命令。

**关键接线（勿回退）**：`comfy_driver` 模板预接 `ref_image_1=R1(妈妈)`、`ref_image_2=R2(外星人)`，
`build_graph` 只增不删；若直接传 `refs=["R1","R3"]`，外星人仍会被接进 slot2 并被参考图吸引进画面。
故 `mono22_run.py` 包装 `build_graph`，把 node 365 文件覆盖为 `R3_face_clean.jpg`，
使 slot2/slot3 同为 Walulu 本体，文本声明「R2 与 R3 是同一只玩具」＋`exactly one` 纯正向计数。
图内断言：3 路参考图、无 R4–R9 接线、slot2 非外星人文件。

成片规格：**2×10.125s＝20.25s**（≤30s），11 刀／均镜 1.84s／79 字／整体 3.90 字/s
（慢速独白口径，纯口播段约 5.3 字/s；单元 37/42 字均低于 62 字预算）。
字幕 11 条为设计时码初版，生成后须逐单元 ASR 校准。**本轮未提交任何生成、未跑 whisper**；
原片未本地化，逐镜时码是按钩子文案＋类型推定的复刻骨架，非实测对齐（如需精确对齐先下载原片）。

### 三之五、对标口径复核与重筛（2026-12-08 20:30，现行结论）

交付：`exports/复核报告_对标口径与重筛清单.html`（六章）。总结页 `report_html.py` 已同步：
每张策展卡附「复核」块（剔除/降级/须改写/保留），被剔除卡片置灰虚线；Day2/6/8/9 标「待重排」＋替补。

**首次读齐的三个 walulu skill 包（此前只依赖 MEMORY 摘要，是本次误判的根因）**
| 包 | 路径 | 关键硬规则 |
|---|---|---|
| commerce-benchmark | `~/.workbuddy/skills/walulu-commerce-benchmark` | 证据分级、缺失留空；**公开互动不能推导成交/曝光/ROI/榜单排名**；分开记录台词开始·声画切换·产品露出·商品卡；**迁移机制不照搬台词**；竞品功效/促销/SKU 不可假定同款 |
| script-review | `~/.workbuddy/skills/walulu-script-review` | 线A＝外包实拍投放：9:16≥1080×1920、孩子互动实拍≥3类、真人出镜口播为主体、痛点实景→放大共情→产品解决→亲子治愈对比；⛔C4 前3秒禁产品平铺/礼盒/品牌/纯口播开场；⛔G1 功效夸大；D1 镜头≥15（30s以上）；D4 单镜≤3s(信息流)；T1–T8 已验证模板；A–F 人群×01–08 隐性欲望 |
| product-play | `C:/Users/root/Desktop/skills/Walulu产品知识skills/walulu-product-play/walulu-product-play` | 官方卖点＝头尾各2组金属舵机（摇头/摆尾、尾巴多自由度）＋触摸(头/脸/背，背部顺摸逆摸差异)/指令/语音三大交互＋60余种行为＋情绪感知＋长期记忆＋智能降噪＋家长中心APP＋云养宠小程序＋亲密度10级；**5个灵魂1个大脑**（Walulu白猫＝贱萌戏精嘴欠心软；Tofu黑猫＝内向治愈）；`real-shooting-playbook` 6行「不能用什么替代」画面证据表；`benchmark-video-index`：**无播放/完播/转化数据不称已验证爆款** |

**两条素材线不可混用（此前混淆）**：线A＝外包实拍投放（孩子互动≥3类、9:16）；
线B＝AI 生成片（`.comfy` v05/v07，16:9、无孩子出镜、妈妈被科普者＋外星人科普者、无嘴独白＝H3 能力约束）。
**孩子出镜规则相反**。千川投流素材属线A。

**口径纠正（DB 实测，勿回退）**
- 整库称「千川投流爆款」**口径夸大**：269 条中 **0 条有单素材级千川消耗真值**；
  `cost` 仅云图 35 条有值且 `record_kind=formula`（卖点公式聚合级平均消耗）；
  即创只有 `spend_bin` 档位；千川榜 `link_locate` 原文写明「爆款内容榜（**自然流量**）」＋归一化分。
- **`duration_sec>0 AND <=30` 静默排除 168/269 条**（即创66/千川28/云图53/罗盘13/AE7/蝉妈妈1），
  含全部真投流 ctr/cvr 通道 → 「45 条 ≤30s 候选」不是全库 ≤30s 全集。
  **今后时长缺失只标注待补，不作排除条件。**
- 五高评分把蝉妈妈**估算 GMV 区间＋预估曝光**与真值互动混算，违反证据分级 → 评分只作源内序数参照，
  不得据此称「爆款」。即创小样本高 cvr 四条（消耗<500，库内 note 已标置信度低）不作入选依据。
- `gear_hint`／「照搬档」是采集启发式标签，**不是验收结论**；原片 `local_video=None` 且未跑 ASR 时，
  不得给出逐镜时码并判「照搬」。

**重筛清单（10 条保留）**：第一梯队＝JC-V2-01 飞飞兔（唯一 ctr+cvr+3s完播+消耗档位+精致妈妈+原生5镜）／
CP-V-01 罗盘冠军（唯一单视频级成交归因）／名校堂省妈 88.5s／叶子一家三重否定 64.8s；
第二梯队＝千川省妈三条 QC-NT-06/01/21／JC-EX-27 华贝小智／JC-EX-28 代际对比／
暹罗猫会动耳朵帽 10.3s（舵机动作同镜实证）／猫咪毛绒帽 12.0s（触摸顺逆摸）／JC-AI-15＋JC-EX-31 妈妈视角。
每条标注：可迁移玩法卖点／Walulu 落地（T模板×人群×欲望）／不确定性与需确认项。
**10 条没有一条具备「已验证爆款」完整证据链**，只作结构与钩子参照；落地前须按 `remake-playbook` 三.2
**先用当前样机验证触摸反应、语音交流、记忆召回**再定演示镜头。

**剔除/降级 7 条**：霉豆腐猫（剔除，降情绪钩子参照）／铭创团子（剔除，「可飞」无此能力＋「不是ai」相反）／
米狗怪叫鸭（剔除出对标，留传播≠成交反证）／捏捏苹果（降级话题佐证）／RosyPosy 挂件（降级情感寓意）／
永远的大姐（剔除，流量来自社会话题非商品）／贴贴小猪＋CP-V-05（保留为反面取舍样本）。

**排期连带影响**：Day2/6/8/9 对标素材被剔除或降级（含 3 个完整产能日）→ 总结页标「待重排」＋替补
（Day2→CP-V-01／Day6→千川省妈三条／Day8→JC-EX-27／Day9→JC-EX-28）；
Day12/13 不在复核 18 条范围内须补核。**Excel 排期表本轮未改**，待用户确认替补后重跑 `select_schedule.py`。

**7 项阻塞待确认**：①走线A还是线B ②当前样机能力核验 ③版本敏感主张（`source-updates-and-claims.md` 尚未读）
④当期价格与权益 ⑤是否允许 ≤35s 压缩版＋长版双版本 ⑥即创重新登录补 66 条时长与抽屉台词 ⑦童模与监护人授权。

## 四、容错处理

| 情况 | 行为 |
|---|---|
| 抓取失败（网络/403/404） | http_get 重试3次指数退避；401/403/404 不重试；失败登记 failures，不阻塞批次 |
| 接口限流（429/503） | 相邻请求≥1.5s；429 双倍退避（2/4/8s×2） |
| 素材信息缺失 | 一律 NULL 留空不填0；data_quality 列缺失清单；热度分缺失分量重新归一，全缺排最后 |
| 记录无标题/链接/ID | 跳过并登记 failures |
| 负向词（金融炒作/黑灰产） | 硬剔除并登记 |
| 本地视频缺失（千川需登录态下载） | breakdown 登记 failures 并提示 --video/--align-txt 补救；pipeline 跳过下游 |
| whisper 不可用/转写失败 | 降级纯切镜结构分析，登记 failures |
| 重复素材 | 同键合并（非空覆盖、旧值保留、seen_count+1） |
| 单元台词超62字预算 | xlsx/H3单元 sheet ★橙标记，提示改写时压缩 |

## 五、运行与验证

```bash
cd video-breakdown/qianchuan

# 1) 单元测试（60项，离线；含 v3 口径治理＋排期完整性＋链接分级＋HTML 完整性回归）
python -m unittest discover -s tests -v

# 2) 全链路离线验证（样本入库→排序导出→B片拆解→141.75s模仿分镜→H3草稿）
python pipeline.py --import samples/qianchuan_export_sample.json \
    --material-id LOCAL-USMILE-B --align-txt ../rhythm-align.txt --part B \
    --target-duration 141.75 --emit-h3

# 3) 查看素材库/失败登记
python collector.py rank --top 20
python collector.py failures

# 4) 真实采集（千川后台导出或浏览器抓包 JSON/CSV）
python collector.py import 千川导出.json
python collector.py enrich --file molidata_result.json     # 助手提取的链接数据合并
python breakdown.py --material-id <素材键> --video 素材.mp4  # 新素材走 whisper
python storyboard.py --material-id <素材键> --emit-h3

# 5) 多平台扩采批入库 → 五高筛选 → 15天排期
python chanmama.py                                   # 重生成蝉妈妈三批样本(判定表在脚本内)
python collector.py import samples/chanmama_plush2_20261208.json --source chanmama_commerce
python collector.py import samples/chanmama_yagao_20261208.json   --source chanmama_commerce
python collector.py import samples/chanmama_zaojiao_20261208.json --source chanmama_commerce

# 5b) v3 四平台重点重采批（判定表在各适配器脚本内，重跑即重生成样本）
python qianchuan_nature.py                           # 千川 nature：5关键词23条＋关键词覆盖审计
python yuntu.py                                      # 云图：35公式＋18参考视频
python jichuang_v2.py                                # 即创抽屉层：互动真值＋5镜台词
python compass.py                                    # 罗盘：商品榜＋单视频成交归因
python collector.py import samples/qianchuan_nature_20261208.json --source qianchuan_backend
python collector.py import samples/yuntu_idea_20261208.json       --source yuntu_idea
python collector.py import samples/jichuang_v2_20261208.json      --source jichuang_inspiration
python collector.py import samples/compass_rank_20261208.json     --source compass_rank

python select_schedule.py                            # → exports/筛选排期_最新.{xlsx,md}（13 sheet）
python select_schedule.py --top 60                   # 只输出前60条
# 注意：collector import 的文件是**位置参数**，不是 --file
# select_schedule 会自检并打印：主对标/副对标未命中、主对标门槛不达标、千川关键词覆盖、公式对照对数、链接台账

# 5c) 原始链接补全 ＋ HTML 重点页（火娃 2026-12-08 补充要求）
python links.py                                      # 全库补链接回写 materials.db＋分级审计
python links.py --dry-run                            # 只审计不写库
python report_html.py                                # → exports/Walulu对标总结.html（S/A/B策展＋269条索引）
python report_html.py --out 自定义.html

# 5d) ［已撤回·仅过程留档，勿执行提交］原第二阶段开局包 mono22
#     原选定 dy:7712730226115708992 霉豆腐猫 22.3s —— 2026-12-08 20:30 复核后剔除
#     撤回理由与重筛清单：exports/复核报告_对标口径与重筛清单.html
#     下面两条只读命令仍可跑（离线自检/存档），unit/collect/assemble 不得执行
cd ../.comfy
python mono22_run.py check                    # 离线自检（留档用）
python mono22_run.py all --dry-run --offline  # 离线出 prompt+graph 存档，不联网不提交
# python mono22_run.py unit MONO01            # ⛔ 已撤回，禁止提交生成
# python mono22_run.py collect && python mono22_run.py assemble   # ⛔ 同上

# 5e) 复核与重筛（2026-12-08 20:30，按项目内三个 walulu skill 包标准）
#     阅读页 exports/复核报告_对标口径与重筛清单.html（10条保留／7条剔除降级／7项待确认）
#     总结页已同步：每张策展卡附「复核」块，Day2/6/8/9 标「待重排」＋替补
python report_html.py                         # 重生成总结页（含复核结论与排期影响标注）

# 6) 与原有生成线串联（台词精修定稿后）
cd ../.comfy
python comfy_driver.py status          # ComfyUI 在线检查
python comfy_driver.py unit U01        # 逐单元生成
python assemble.py --cert              # 合成+字幕+切镜验收
```

验收基准（已验证）：B 片拆解复现 rhythm-method.md 实测（73刀/均镜2.18s/31句/语速5.32字/s）；
缩放 141.75s 后 14 单元对齐既有 14×10s 结构；时间轴连续无缺口；**60 项测试全过**。
链接补全审计：269 条 0 空链接，107 条一一对应（permalink104/后台商品级2/本地1），162 条后台入口/父页面逐条给定位路径。
HTML 重点页：18 条策展（S6/A6/B6）全命中素材库，全量索引 269 条全有可点击地址，标签闭合校验通过，无外部 CDN。

v3 报表自检输出（`python select_schedule.py`）：
```
真实素材 269 条｜基准 2｜参与五高排序 209｜策略通道 58｜五高齐全 80｜门槛达标 76｜排期 15 天
品类：AI玩具95(带成交26)／牙膏69(带成交24)／母婴22(明显优质5)
千川关键词覆盖：{机器人2, 全类目播放榜3, 玩具6, 毛绒6, 牙膏6, 早教5}（AI玩具仅1条）
云图公式边际分析：26段／8组天然对照对
排期总量：对标赛道 AI玩具8天／牙膏5天／母婴2天；完整9＋轻量3＋裂变3；15天共产出Walulu片24条
链接台账：{local_file 1, permalink 104, entry_only 154, backend_permalink 2, parent_page 8}｜空链接 0 条
```
无 `⚠` 行即表示：15天主对标全部命中素材库、全部通过五高门槛、副对标全部命中。

## 六、浏览器采集注意事项（v3 实测踩坑，复采时必读）

| 平台 | 坑 | 对策 |
|---|---|---|
| 千川 | DOM 快照不暴露表格（仅20节点）；**标题搜索会把时间窗重置为「昨天」** | 只能截图读数；搜索后**必须再点近30天**；搜索与切时间窗分两次调用，连点会触发接口错误 toast |
| 千川 | 近30天数值偶发反常 | 用关键词搜索复核；本轮 QC-BK-01/02 六项与上轮完全一致，判定为瞬时加载态 |
| 云图 | DOM 仅3节点；「下载」走异步导出任务中心，本地无文件 | 翻页截图（6页×5行）读全30条公式；品类搜「牙膏」无数据→改搜「口腔」 |
| 即创 | **抽屉刚打开互动四项显示0，数秒后才加载真值**；抽屉内滚动失效；镜头下拉切换不生效 | 必须等待加载完成再读；0 按待复核处理；镜头1/4 未读到的如实标 `read_status`，不猜测填充 |
| 即创 | Ctrl+A 在输入框外会全选页面文本 | 先点进输入框再全选 |
| 罗盘 | 「查看详情」**新开标签页**；坐标点击易落到邻近 tab | 用 DOM node 点击＋`tabs_claim`；本轮截图管道对 tab66 卡死，冠军视频标题两个读数都保留并标 `title_alt` 待复核 |
| 通用 | `cua_execute` 的 scroll 常报 `provider invocation timed out` | **实际已滚动**，补一次 screenshot 即可读到新内容，不要重复重试 |

**本轮明确不做**：火娃指示「先不急跑 whisper」，故未启动任何 ASR 节奏复核；
`media/` 已下载5条原片保持原状。即创抽屉层的原生逐镜台词可**直接喂 `storyboard.py`**，省掉切镜+ASR环节。
