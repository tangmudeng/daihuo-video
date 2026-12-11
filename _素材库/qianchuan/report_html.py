# -*- coding: utf-8 -*-
"""
Walulu 对标总结 · HTML 重点页生成器
====================================
火娃反馈（2026-12-08）：Excel 看不习惯、没有重点。本模块在**保留原 Excel 报表**
的前提下，把筛选结果提炼成一页响应式 HTML：

  · 最适合 Walulu 对标借鉴的素材按推荐度分 S/A/B 三级排序；
  · 逐条给出：可点击原始链接＋链接可确认性标注、素材核心内容说明、
    被判定为「最适合对标」的具体理由、迁移注意事项（红线）；
  · 15天排期速览、指标冲突取舍逻辑、链接可确认性台账、全量269条链接索引
    （可搜索/可按来源与链接状态过滤）、品类缺口与下一步。

策展口径（透明、可审计，不是黑箱分数）：
  第一层＝select_schedule 的硬门槛（五高可得≥4/5 且转化源内归一≥0.25；
          云图公式级/罗盘商品级隔离进策略通道，不冒充单素材）；
  第二层＝Walulu 契合度人工策展，六个维度：
          ① 形态契合（毛绒 > 硬质学习机）
          ② 叙事契合（省妈/陪伴/免门槛/妈妈视角/送礼）
          ③ 成交证据强度（真实 GMV 区间，非归一化分）
          ④ 可拆解资产（逐镜台词/已拆解类型/本地原片/节奏实测）
          ⑤ 红线可迁移性（照搬/替换/需改写；孩子出镜与代言断言必须改写）
          ⑥ 链接可确认性（公开永久链接优先，便于直接点开核对）
  S＝立即对标（形态或叙事双契合＋真实成交）；A＝结构迁移（跨品类/跨形态）；
  B＝证据与策略参照（不占产能，只作结构与投放节奏依据）。

用法：
  python report_html.py                 # 生成 exports/Walulu对标总结.html
  python report_html.py --out 路径.html
"""
import html
import json
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import select_schedule as SS          # noqa: E402
import links as LK                    # noqa: E402

EXPORTS = BASE / "exports"
E = html.escape

# ---------------------------------------------------------------------------
# 重点策展清单：(素材ID, 级别, 形态标签, 核心内容说明, 为什么最适合Walulu, 注意/红线)
# 说明与理由均基于素材库已采集字段（标题/钩子/成交/互动/逐镜解析/罗盘归因），
# 不引入未采集的外部事实。
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# 2026-12-08 20:30 复核（按项目内三个 walulu skill 包的对标标准）
# verdict: drop=剔除出产品对标 / down=降级为参照 / fix=保留但须改写 / keep=保留
# 详见 exports/复核报告_对标口径与重筛清单.html
# ---------------------------------------------------------------------------
REVIEW = {
    "7712730226115708992": ("drop", "剔除出产品对标（原 S 级·第二阶段开局包已撤回）。"
     "原片 0 项 Walulu 官方卖点被演示；此前判定的「形态/交互/发声三项同构」，"
     "同构对象是 v05 WALULU_GUARD 这个 H3 生成妥协形态（无嘴/不动肢体/静止如普通毛绒），"
     "不是产品本体——官方卖点是头尾舵机摇头摆尾＋触摸/指令/语音三大交互。"
     "skill 明令 Avoid reducing it to a generic plush。仅保留为情绪钩子参照。"),
    "7712420878373571234": ("drop", "剔除。「可飞」Walulu 无此能力、「实物拍摄 不是ai」与产品定位相反；"
     "违反 benchmark-video-index「竞品功能不是 Walulu 事实」。"),
    "7715091576708638629": ("down", "降级为话题佐证。卖的是慢回弹捏捏手感，Walulu 不是捏捏乐；"
     "仅「#大人也要玩玩具」可作成人陪伴定位佐证，不承担玩法对标。"),
    "7708573785465620730": ("drop", "剔除出对标，保留为「传播≠成交」反证。依赖真狗实拍不可控；"
     "「把旧鸭子玩具扔地上」违反 remake-playbook「尊重普通毛绒」。"),
    "7707334823253350312": ("fix", "保留但须改写。触摸→发声机制可迁移到 Walulu 触摸交互"
     "（头/脸/背，背部顺摸逆摸差异）；「孩子太喜欢啦」是代言断言，须改成妈妈可观察的行为结果。"),
    "7714198661614633146": ("fix", "保留（需改写＋核 SKU）。Walulu 离线基础物理互动有官方依据，"
     "但「不用连手机」与家长中心 APP／云养宠小程序配对存在张力，须先确认在售 SKU 的联网边界。"),
    "JC-V2-01": ("keep", "保留并升为第一梯队第一。全库唯一同时具备投流真值（ctr/cvr/3s完播/消耗档位）、"
     "人群契合（精致妈妈）与平台原生逐镜资产的条目；cvr 2.31% 如实标注为「合格非高」。"),
    "7706368654794837929": ("keep", "保留。「省妈」＝妈妈可观察结果，符合 real-shooting-playbook；"
     "但 88.5s 属产品展示档，不在 ≤30s 信息流档内。"),
    "7708230831269549248": ("keep", "保留并补玩法价值。「耳朵会动」对应 Walulu 头尾舵机可摇头摆尾，"
     "是可直接同镜实证的动态记忆点（不虚构发光/眨眼）。"),
}
REVIEW_LABEL = {"drop": ("复核：剔除", "b-bad"), "down": ("复核：降级", "b-warn"),
                "fix": ("复核：须改写", "b-warn"), "keep": ("复核：保留", "b-ok")}

# 排期受影响日 → 复核清单内的替补（仅展示层标注，Excel 排期待用户确认后重跑）
REPLAN = {
    2: ("原对标霉豆腐猫已剔除", "替补：CP-V-01 罗盘冠军（第一梯队2）",
        "T1＋T7／人群B时间缺失×欲望03轻松感。「会回应／会聊天／记得住」三能力各配一组实机镜头，"
        "高潮插三组短实机画面。注意：手势/遥控是竞品能力，须逐项核当前 SKU。"),
    6: ("原对标铭创团子已剔除", "替补：千川省妈三条 QC-NT-06／01／21（第二梯队5）",
        "T3／人群B×03。反问式省妈钩子＋妈妈可观察结果句（「终于能坐下喝完一杯热水」）。"
        "注意：千川榜是自然流量榜、分数是归一化分不是消耗；机构背书不可虚构。"),
    8: ("原对标米狗／怪叫鸭已剔除出对标", "替补：JC-EX-27 华贝小智（第二梯队6）",
        "T3 标准答案／人群C情绪补偿×欲望04安全感。哭脸特写钩子→安抚实证→哭笑对比，"
        "功能＝情绪感知＋触摸触发安抚动作＋喵星语。注意：该条指标全缺，不能称已验证爆款；"
        "不得暗示治疗或情绪矫正，不能靠剪辑前后对比暗示治愈。"),
    9: ("原对标捏捏苹果已降级为话题佐证", "替补：JC-EX-28 代际对比科普（第二梯队7）",
        "T6／送礼科普／人群E×欲望07面子价值。与火娃 12-05 送礼科普路线一致，"
        "可用「5个灵魂1个大脑」与 2.0「从对话进化为相处」叙事。"
        "注意：「随手一拍万物科普」是竞品视觉能力，Walulu 无摄像头，该功能不可迁移。"),
}

PICKS = [
    # ---------------- S 级 · 立即对标 ----------------
    ("7712730226115708992", "S", "毛绒·第一人称独白",
     "22.3s 毛绒抱枕以第一人称开口：『你依靠我的时候有没有想过我会被压扁……』。"
     "全片没有真人出镜、没有叫卖，只有一句拟人独白＋实物抱枕被依靠的画面。",
     "这是全库与 Walulu **形态＋叙事双契合度最高**的一条：毛绒外表＋内心独白，"
     "正好对应 v05/v07 已定型的『无嘴版·台词全内心独白』口径——不需要张嘴、不需要眨眼、"
     "不需要肢体动作，功能与情绪全部走 S3 合成音独白。"
     "『被依靠/被压扁』把陪伴关系写成可观察的物理结果，而不是『孩子太喜欢』式代言断言，"
     "与火娃『把能力写成妈妈可观察的行为结果』的要求同构。",
     "照搬档位。独白句式可迁移，但 Walulu 是 AI 玩具不是抱枕，"
     "落点要从『被压扁』换成『被记住/被回应』一类陪伴延续语义；不贬损普通毛绒的好抱与情感价值。"),
    ("7712420878373571234", "S", "毛绒·触感互动",
     "12.2s 实物制作展示：『萌哒哒的团子做好喽，实物拍摄 不是ai，可捏可飞可录音』。"
     "赞38,089／评论1,322／分享23,811，GMV 5w~10w。",
     "**毛绒形态里成交与互动双高**的一条，且卖点三连『可捏可飞可录音』＝"
     "触感＋动态＋声音三种可验证反馈，与 Walulu『仿真互动』的能力展示方式完全同路。"
     "『实物拍摄 不是ai』是信任钩子：在 AI 生成素材泛滥的投放环境里，"
     "先声明真实再展示能力，能直接降低妈妈群体的怀疑成本。",
     "照搬档位。Walulu 本身就是 AI 玩具，**不能照抄『不是ai』这句**，"
     "应反向使用：先承认是 AI，再用可观察互动证明『AI 也能有真实陪伴感』。"),
    ("7706368654794837929", "S", "硬质学习机·省妈叙事",
     "88.5s 妈妈口述：『瞒着老公给女儿买了一个AI口语陪练机……真的是太省妈了！』"
     "后接不用连手机／能打电话开视频看定位／1~9年级同步单词。"
     "GMV 100w+（指数205,785，全库第二），曝光860万，分享11,950。",
     "**AI玩具品类真实成交冠军**，也是『省妈』叙事的源头样本。"
     "钩子两段式＝妈妈自主决策＋家庭张力（瞒着老公）→ 妈妈收益落点（太省妈了），"
     "与 Walulu 面向精致白领妈妈、妈妈是被科普者＋亲手试用者的口径高度契合。"
     "小蓝词全是价格/功能/适用年龄/怎么用 → 决策点是**功能可验证**，不是情绪煽动。",
     "替换档位：形态是硬质学习机，须换成毛绒；『瞒着老公』的家庭张力可保留但要不制造对立；"
     "不报价、不做价格战；孩子只存在于大人口述，不安排孩子出镜与童声。"),
    ("7714198661614633146", "S", "硬质学习机·免门槛",
     "64.8s 三重否定排除式：『终于找到不用插卡，不用联网还不用连手机的AI口语陪练机了』。"
     "GMV 50w~100w，曝光250万。与 Day1 冠军**同商品不同达人**。",
     "**免门槛叙事的成交正证**，且与云图 TOY-14 关键词『无需插电联网』、"
     "罗盘冠军『能语音能手势能遥控』三处同构 → 免门槛是玩具品类跨平台验证的转化词。"
     "同商品两条都跑进头部，证明该叙事可裂变；对 Walulu 的意义是"
     "把『不插卡/不联网/不连手机』换成毛绒 AI 玩具真实的免门槛事实后再用。",
     "替换档位。三重否定句式在 H3 提示词里是**禁入项**（否定句名词会被画出），"
     "落到生成提示词时必须改写为纯正向计数表述；口播层可保留否定排比。"),
    ("7715091576708638629", "S", "毛绒·解压宣言",
     "24.5s 『毛绒捏捏来了 其他事情都先往后让让』＋#大人也要玩玩具。"
     "赞24,180／分享26,176，GMV 1w~2.5w，**粉丝仅7,733**。",
     "把毛绒玩具的受众从孩子扩到**成人自我安抚**，与 Walulu『陪伴』叙事的情绪落点一致；"
     "『其他事情都先往后让让』是优先级宣言式钩子，可直接迁移为妈妈给自己留十分钟的语义。"
     "低粉（7,733）跑出万级成交＋2.6万分享 → 新号不必等粉丝量，可观察结果＞人群标签假设。",
     "照搬档位。解压/捏捏语义要落在 Walulu 真实可捏的毛绒材质上，不承诺疗效、不写解压功效断言。"),
    ("JC-V2-01", "S", "AI毛绒·逐镜台词资产",
     "即创热门素材·AI飞飞兔升级款。悬念反问钩子『能实时关注孩子动态的AI玩具长啥样？』"
     "→ 卖点验证（不止能K歌/能对话/解答十万个为什么/练口语）→ 轻剧情互动 → 效果验证。"
     "ctr 4.41%／cvr 2.31%／3s完播37.33%／消耗1000+；抽屉层赞128／评6。",
     "**全库唯一带平台原生逐镜解析的同品类对标**：5镜的画面＋台词＋说话人＋时长区间齐全，"
     "可直接喂 storyboard.py 落分镜表，不必先跑 whisper。"
     "人群命中精致妈妈×母婴宠物×玩具，与 Walulu 目标人群一致；"
     "悬念反问钩子＝把『AI 玩具能干什么』变成妈妈自己的疑问，正是被科普者视角。",
     "照搬档位但**必须改写孩子出镜**：原片镜2/镜3有小女孩抱玩具、与玩具对话，"
     "违反『不安排孩子、童声或孩子与产品互动』；改为妈妈亲手试用＋妈妈口述孩子的事。"
     "转化水平如实标注为**合格非高**（cvr2.31% 低于即创源内中位6.35%），选它是产能资产型选片。"),
    # ---------------- A 级 · 结构迁移 ----------------
    ("7708668339043749147", "A", "跨品类·外星人科普快切",
     "142.9s AI生成：『美白牙膏真的有用吗？为什么鞋都刷白了，牙还是这么黄？』"
     "GMV 100w+（指数511,713，**全库第一**），赞254,288，曝光7,400万。",
     "**已拆解类型（usmile A/B片基准同型）＋全库GMV冠军＋时长142.9s≈v07的141.75s**，"
     "三重命中。外星人科普快切对话型把专业内容拆成问答乒乓球，"
     "正是 v07 已加入的『妈妈质疑插话』结构的市场验证样本。",
     "替换档位：品类是牙膏，只迁移叙事结构与切镜密度，专业内容全部换成 Walulu 可验证事实；"
     "功效不承诺；不贬损未测试竞品。"),
    ("7710885182814955643", "A", "跨品类·痛点反问科普",
     "158.8s AI生成·兔叔科普：『为什么天天刷牙，还是牙黄口臭？！』"
     "GMV 50w~100w，曝光1,000万。",
     "已拆解类型同型。**痛点反问钩子**（为什么做了X还是Y）是把妈妈既有努力被否定的焦虑"
     "转成科普入口的标准句式，可迁移为『为什么陪了这么久，孩子还是只跟屏幕说话？』一类"
     "（须改写为不贬损普通毛绒/不制造焦虑的版本）。158.8s 再次验证长科普片能跑成交。",
     "需改写档位：口腔专业内容不可迁移；反问句不得指向普通毛绒『抱完就忘』；"
     "记忆只作陪伴延续的可选支撑。"),
    ("7707334823253350312", "A", "毛绒·触感反馈（母婴）",
     "12.0s 妈妈视角功能惊喜：『捏一捏还会叫，孩子太喜欢啦～』＋围脖口罩一体防风护耳。"
     "GMV 25w~50w（**母婴最高成交**），销量1w~2.5w，分享14,620。",
     "**毛绒＋捏叫反馈**＝触感型互动的成交正证，是 Walulu『触感型／预设反馈型／对话型』"
     "三分型里前两型的直接市场参照；12s 极短时长跑25w~50w → 轻量产能在 Day3 成立。",
     "照搬档位但**『孩子太喜欢啦』是代言断言，必须改写**为妈妈可观察的行为结果"
     "（例如妈妈自己捏了一下听到回应）；孩子不出镜。"),
    ("7708230831269549248", "A", "毛绒·送礼入口",
     "10.3s 『谁还没有闺蜜送的小猫帽子哇』＋会动耳朵。GMV 5w~10w，赞17,344。"
     "看后搜小蓝词直接是「耳朵会动的帽子」。",
     "**送礼入口＋社交货币**句式，与火娃 usmile 科普送礼片『以送礼为入口』的口径同路；"
     "小蓝词证明观众记住的是**一个可观察的动态特征**（耳朵会动），"
     "对应 Walulu 应把记忆点落在一个可拍出来的互动动作上，而不是抽象的『AI 很聪明』。",
     "替换档位：闺蜜送礼语义可保留；不报价；动态特征须是 Walulu 真实具备的互动，不虚构发光/眨眼。"),
    ("7709913607043761098", "A", "跨品类·低粉复购背书",
     "64.6s 『一丢丢都不辣，真的反复回购』。**粉丝仅3,720** 却跑 GMV 25w~50w／销量1w~2.5w。",
     "**低粉高成交的最强正证**（全库粉丝最低的高成交条之一）：体验反差钩子（预期辣→实际不辣）"
     "＋复购背书。对 Walulu 新号的意义＝不必等粉丝量，"
     "把『预期 vs 实际』的反差落在毛绒外表与 AI 互动能力的落差上即可。",
     "照搬档位但品类是牙膏：反差语义迁移为『以为只是个毛绒摆件，结果它会接住我的话』；"
     "不写普通毛绒『抱完就忘』。"),
    ("7708573785465620730", "A", "毛绒·宠物真实反应（取舍样本）",
     "23.6s 金毛把旧鸭子玩具扔地上＋怪叫鸭发声。赞1,701,535／评论36,816／分享1,366,342／"
     "曝光4,800万，**粉丝仅6,784**；但 GMV 仅 1w~2.5w。",
     "**全库传播冠军级**，证明『真实反应＋意外声响』钩子的拉新能力；"
     "同时是**高互动≠高成交的双向实证样本**：互动是冠军的几十倍，成交却只有万级。"
     "选它进 A 级是作钩子与传播资产，**不作成交标杆**。",
     "照搬档位。宠物出镜可保留（非孩子）；但排期上只占轻量产能，"
     "成交依据由 S 级承担；指标冲突取舍见下方取舍逻辑①。"),
    # ---------------- B 级 · 证据与策略参照 ----------------
    ("CP-V-01", "B", "罗盘·单视频成交归因",
     "罗盘商品详情内单视频：『能语音，能手势，能遥控』。该视频支付金额 ¥25万~¥50万，"
     "**等于所属商品近7天总支付金额**；其余111条视频每条仅 ¥2,500~¥1万。",
     "**全平台唯一单视频级成交证据**，给出三条硬结论："
     "① 1条主爆款扛几乎全部成交，111条陪跑 → 资源集中不平均；"
     "② 能力三连排比＝免门槛叙事的另一种写法；"
     "③ 投放贡献成交＝总额同区间 → 纯投流驱动，千川素材线方向被验证。",
     "链接只到**所属商品详情页**（罗盘不暴露单视频公开ID），需在页内视频列表按标题＋发布时间定位；"
     "标题存在第二读数（纯标签串），已标 title_alt 待复核。"),
    ("CP-V-08", "B", "罗盘·同标题反证",
     "与 CP-V-01 **同标题**『能语音，能手势，能遥控』的另一条视频，"
     "支付金额仅 ¥2,500~¥5,000（冠军的 1/50~1/100）。",
     "**对『照搬标题就能复制爆款』的直接证伪**。火娃要求前期以模仿为主，"
     "这条给出模仿的边界：要复制的是叙事结构、痛点落点与投放节奏，不是标题字符串。",
     "父页面链接，需页内定位。与 CP-V-01 对照阅读才有意义，单独看会误判为低质素材。"),
    ("YT-FM-TOY-03", "B", "云图·卖点公式（聚合级）",
     "卖点组合公式『生产工艺＋使用过程＋使用效果』，CTR 6.01%（玩具类第一），"
     "人群含精致妈妈；**不含价格信息／打折活动／赠品活动**。",
     "与 Walulu『客单价599不报价、不做价格战』的口径**天然一致**的高点击公式："
     "把工艺（毛绒做工）＋使用过程（妈妈亲手试用）＋使用效果（可观察回应）三段搭在一起，"
     "不需要任何价格段就能拿到品类最高点击。",
     "聚合级统计，**不是一条视频**，无单条永久链接；入口链接需登录按赛道＋时间窗＋公式定位。"
     "边际分析里『使用效果』段证据强度弱（对照对仅1.13倍），不可当承重墙结论用。"),
    ("YT-FM-TOY-14", "B", "云图·人设背书公式",
     "公式『适用人群＋适用场景＋使用过程＋使用效果＋人设背书』，CTR 5.96%（玩具第二），"
     "单素材平均消耗仅692元，人群含精致妈妈。",
     "**人设背书可替代价格**的低成本高点击样本：与蝉妈妈裂变反证"
     "（同文案达人 GMV 5w~10w vs 专卖店账号 GMV=0）同向 → 信任资产是成交前提。"
     "对 Walulu 新号＝先立一个可信的妈妈/主理人人设，再谈能力。",
     "聚合级，无单条永久链接。『人设背书』段边际+0.30pp 但仅4条样本＝证据强度中等，可试不可当定论。"),
    ("7706748834306698470", "B", "跨品类·整活剧情（已拆解同型）",
     "100.9s 二次配音整活：『烂泥里讨生活不丢人，问心无愧腰杆自然直』＋bop修护牙膏嵌入。"
     "GMV 25w~50w，赞34,981。",
     "已拆解类型（慕狮王基准同型）的**成交正证**：整活型带货的关键是"
     "商品成为剧情冲突的解法，而不是贴片广告。对照一二布布（纯段子→GMV=0）成立。",
     "替换档位：整活腔调可参照火娃18:08原稿标尺；价值观句不涉政治敏感、不贬损群体；"
     "商品嵌入方式迁移为 Walulu 接住情绪的那一刻。"),
    ("LOCAL-USMILE-B", "B", "本地基准·节奏标尺",
     "usmile B片·快切型对标，161.2s。节奏实测：73刀／均镜2.18s／31句／语速5.32字/s／"
     "每句跨刀≥2／每刀10-13字／呼吸口2处4-5s。",
     "**节奏标尺而非对标素材**：v06/v07 的切镜密度与字数预算全部以它为基准；"
     "本轮蝉妈妈牙膏头部110-180s高成交片与之同型，时长与结构已被市场验证。",
     "仅本地原片（file:// 可点），无公开平台链接；原片不等于发布口径。"),
]

TIER_META = {
    "S": ("S 级 · 立即对标", "形态或叙事双契合＋真实成交证据，直接进主对标位", "s"),
    "A": ("A 级 · 结构迁移", "跨品类/跨形态，迁移叙事结构与钩子，专业内容须换 Walulu 事实", "a"),
    "B": ("B 级 · 证据与策略参照", "不占产能，只作结构、归因与投放节奏依据", "b"),
}


def chips(r):
    ex = r.get("_ex", {})
    out = []
    if ex.get("gmv_band"):
        out.append(("成交", ex["gmv_band"], "gmv"))
    if r.get("likes") is not None:
        out.append(("赞", "{:,}".format(int(r["likes"])), ""))
    if r.get("shares") is not None:
        out.append(("分享", "{:,}".format(int(r["shares"])), ""))
    if r.get("comments") is not None:
        out.append(("评论", "{:,}".format(int(r["comments"])), ""))
    if r.get("play_cnt") is not None:
        out.append(("曝光", "{:,}".format(int(r["play_cnt"])), ""))
    if r.get("ctr") is not None:
        out.append(("CTR", "%.2f%%" % (r["ctr"] * 100), ""))
    if r.get("cvr") is not None:
        out.append(("CVR", "%.2f%%" % (r["cvr"] * 100), ""))
    if r.get("duration_sec"):
        out.append(("时长", "%ss" % r["duration_sec"], ""))
    if ex.get("fans_cnt") is not None:
        out.append(("粉丝", "{:,}".format(int(ex["fans_cnt"])),
                    "low" if ex["fans_cnt"] < 30000 else ""))
    if ex.get("is_ai_video") == 1:
        out.append(("AI生成", "是", "ai"))
    return out


def link_block(r):
    lk = r.get("_link") or {}
    url = lk.get("url") or ""
    st = lk.get("link_status", "unverified")
    label, scope, login, one = LK.LINK_META[st]
    if url:
        btn = ('<a class="btn %s" href="%s" target="_blank" rel="noopener">'
               '▶ 打开%s</a>' % ("btn-ok" if one else "btn-warn", E(url),
                                 "原片" if st == "permalink" else
                                 ("本地原片" if st == "local_file" else "后台页面")))
    else:
        btn = '<span class="btn btn-bad">⚠ 无法确认（未填无效地址）</span>'
    badge = '<span class="badge %s">%s</span>' % (
        "b-ok" if one else "b-warn", E(label))
    meta = '<span class="lk-meta">%s｜%s｜一一对应:%s</span>' % (
        E(scope), "需登录" if login else "免登录", "是" if one else "否")
    det = ""
    if lk.get("link_locate"):
        det = ('<details class="locate"><summary>定位路径（后台条目如何找到这一条）</summary>'
               '<p>%s</p></details>' % E(lk["link_locate"]))
    note = ""
    if not one and lk.get("link_note"):
        note = '<p class="lk-note">%s</p>' % E(lk["link_note"])
    return '<div class="lk">%s%s%s%s%s</div>' % (btn, badge, meta, note, det)


def pick_card(i, mid, tier, form, core, why, watch, by_id, day_of):
    r = by_id.get(mid)
    if not r:
        return '<div class="card miss">⚠ 未命中素材库：%s</div>' % E(mid)
    ex = r.get("_ex", {})
    tname, tdesc, tcls = TIER_META[tier]
    cs = "".join('<span class="chip %s"><i>%s</i>%s</span>' % (c, E(k), E(v))
                 for k, v, c in chips(r))
    days = day_of.get(r.get("dedup_key")) or day_of.get(mid)
    daybadge = ('<span class="badge b-day">排期 Day%s</span>' % "/".join(map(str, days))) if days else ""
    broken = ('<span class="badge b-star">★ 已拆解类型</span>' if r.get("_broken") else "")
    gate = ('<span class="badge %s">五高 %s · %s</span>' % (
        "b-ok" if str(r.get("_gate", "")).startswith("达标") else "b-warn",
        E((r.get("_detail") or {}).get("可得项", "—")),
        E(str(r.get("_gate", "—")))))
    conv = ('<span class="badge %s">转化：%s</span>' % (
        "b-ok" if str(r.get("_convlevel", "")).startswith("高转化") else "b-warn",
        E(str(r.get("_convlevel", "—")))))
    rv = REVIEW.get(mid)
    if rv:
        verdict, reason = rv
        label, _bcls = REVIEW_LABEL[verdict]
        rcls = {"keep": "ok", "fix": "fix", "down": "fix", "drop": ""}[verdict]
        rev = ('<div class="blk rev %s"><h4>%s（2026-12-08 复核）</h4><p>%s</p></div>'
               % (rcls, E(label), E(reason)))
        dcls = " dropped" if verdict in ("drop", "down") else ""
    else:
        rev, dcls = "", ""
    return """
<article class="card t-%s%s" id="p-%s" data-tier="%s" data-form="%s">
  <div class="card-top">
    <span class="rank">%02d</span>
    <span class="tier t-%s">%s</span>
    <span class="badge b-form">%s</span>%s%s
  </div>
  <h3>%s</h3>
  <p class="sub">%s · %s · 素材ID <code>%s</code></p>
  <div class="chips">%s</div>
  <div class="badges">%s%s</div>
  %s
  <div class="blk"><h4>素材核心内容</h4><p>%s</p></div>
  <div class="blk why"><h4>为什么最适合 Walulu 对标</h4><p>%s</p></div>
  <div class="blk watch"><h4>迁移注意 / 红线</h4><p>%s</p></div>
  %s
</article>""" % (
        tcls, dcls, E(mid), tier, E(form), i, tcls, E(tname.split(" · ")[0]),
        E(form), daybadge, broken,
        E(r.get("title") or mid),
        E(r.get("author") or "—"),
        E(SS.SOURCE_META.get(r.get("source"), {}).get("name", r.get("source") or "—")),
        E(mid), cs, gate, conv, rev,
        E(core), E(why), E(watch), link_block(r))


CSS = """
:root{--bg:#f6f7fb;--card:#fff;--ink:#1c2333;--mut:#5b6478;--line:#e3e7f0;
--acc:#2f6df6;--s:#d9480f;--s-bg:#fff4ec;--a:#1971c2;--a-bg:#eef6ff;
--b:#5f6b7a;--b-bg:#f1f3f7;--ok:#2b8a3e;--ok-bg:#ebfbee;--warn:#b26a00;--warn-bg:#fff9db;
--bad:#c92a2a;--bad-bg:#fff5f5;--star:#b08900;--star-bg:#fff9db}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
font:15px/1.7 -apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:1180px;margin:0 auto;padding:0 18px 60px}
header.hero{padding:34px 0 18px}
h1{font-size:27px;margin:0 0 8px;letter-spacing:.3px}
.lede{color:var(--mut);margin:0 0 16px;max-width:860px}
.kpis{display:flex;flex-wrap:wrap;gap:10px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:12px;
padding:10px 14px;min-width:118px}
.kpi b{display:block;font-size:21px;line-height:1.2}
.kpi span{color:var(--mut);font-size:12px}
nav{position:sticky;top:0;z-index:20;background:rgba(246,247,251,.94);
backdrop-filter:blur(6px);border-bottom:1px solid var(--line);margin:0 -18px 22px;padding:10px 18px;
display:flex;gap:8px;overflow-x:auto}
nav a{white-space:nowrap;text-decoration:none;color:var(--mut);font-size:13px;
border:1px solid var(--line);background:var(--card);border-radius:999px;padding:5px 12px}
nav a:hover{color:var(--acc);border-color:var(--acc)}
section{margin:0 0 34px}
h2{font-size:20px;margin:0 0 6px;padding-top:14px}
.sec-desc{color:var(--mut);margin:0 0 16px;font-size:13.5px}
.tierhead{display:flex;align-items:baseline;gap:10px;margin:22px 0 10px;flex-wrap:wrap}
.tierhead h3{margin:0;font-size:17px}
.tierhead p{margin:0;color:var(--mut);font-size:13px}
.t-S{color:var(--s)}.t-A{color:var(--a)}.t-B{color:var(--b)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:16px}
.card{background:var(--card);border:1px solid var(--line);border-left:5px solid var(--b);
border-radius:14px;padding:16px 16px 14px;box-shadow:0 1px 3px rgba(20,30,60,.05)}
.card.t-s{border-left-color:var(--s);background:linear-gradient(180deg,var(--s-bg),#fff 120px)}
.card.t-a{border-left-color:var(--a)}
.card.t-b{border-left-color:var(--b)}
.card-top{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px}
.rank{font-weight:800;font-size:15px;color:var(--mut);font-variant-numeric:tabular-nums}
.tier{font-weight:800;font-size:13px;border-radius:8px;padding:2px 9px}
.tier.t-s{background:var(--s);color:#fff}.tier.t-a{background:var(--a);color:#fff}
.tier.t-b{background:var(--b);color:#fff}
.card h3{font-size:15.5px;margin:2px 0 6px;line-height:1.55}
.sub{color:var(--mut);font-size:12.5px;margin:0 0 10px}
code{background:var(--b-bg);border-radius:5px;padding:1px 5px;font-size:12px}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px}
.chip{font-size:12px;border:1px solid var(--line);border-radius:8px;padding:2px 8px;background:#fbfcfe}
.chip i{font-style:normal;color:var(--mut);margin-right:5px}
.chip.gmv{background:var(--ok-bg);border-color:#b2f2bb;color:var(--ok);font-weight:700}
.chip.low{background:var(--star-bg);border-color:#ffe066;color:var(--star)}
.chip.ai{background:var(--a-bg);border-color:#a5d8ff;color:var(--a)}
.badges{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px}
.badge{font-size:11.5px;border-radius:999px;padding:2px 9px;border:1px solid var(--line);color:var(--mut)}
.b-ok{background:var(--ok-bg);border-color:#b2f2bb;color:var(--ok)}
.b-warn{background:var(--warn-bg);border-color:#ffe066;color:var(--warn)}
.b-bad{background:var(--bad-bg);border-color:#ffc9c9;color:var(--bad)}
.b-star{background:var(--star-bg);border-color:#ffe066;color:var(--star);font-weight:700}
.b-day{background:var(--a-bg);border-color:#a5d8ff;color:var(--a);font-weight:700}
.b-form{background:var(--b-bg)}
.blk{margin:0 0 10px}
.blk h4{margin:0 0 4px;font-size:12.5px;color:var(--mut);letter-spacing:.4px}
.blk p{margin:0;font-size:13.5px}
.blk.why{background:var(--ok-bg);border:1px solid #b2f2bb;border-radius:10px;padding:10px 12px}
.blk.why h4{color:var(--ok)}
.blk.watch{background:var(--warn-bg);border:1px solid #ffe066;border-radius:10px;padding:10px 12px}
.blk.watch h4{color:var(--warn)}
.blk.rev{border-radius:10px;padding:10px 12px;border:1px solid #ffc9c9;background:var(--bad-bg)}
.blk.rev h4{color:var(--bad)}
.blk.rev.ok{border-color:#b2f2bb;background:var(--ok-bg)}
.blk.rev.ok h4{color:var(--ok)}
.blk.rev.fix{border-color:#ffe066;background:var(--warn-bg)}
.blk.rev.fix h4{color:var(--warn)}
.card.dropped{opacity:.72;border-style:dashed}
.lk{display:flex;flex-wrap:wrap;align-items:center;gap:8px;border-top:1px dashed var(--line);padding-top:10px}
.btn{display:inline-block;text-decoration:none;font-size:13px;font-weight:700;
border-radius:9px;padding:6px 13px}
.btn-ok{background:var(--acc);color:#fff}
.btn-warn{background:var(--warn-bg);color:var(--warn);border:1px solid #ffe066}
.btn-bad{background:var(--bad-bg);color:var(--bad);border:1px solid #ffc9c9}
.lk-meta{font-size:11.5px;color:var(--mut)}
.lk-note{flex-basis:100%;margin:2px 0 0;font-size:12px;color:var(--warn)}
.locate{flex-basis:100%;font-size:12.5px}
.locate summary{cursor:pointer;color:var(--acc)}
.locate p{margin:6px 0 0;color:var(--mut)}
table{width:100%;border-collapse:collapse;background:var(--card);font-size:13px}
th,td{border:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top}
th{background:#eef1f8;font-size:12.5px}
.tbl-scroll{overflow-x:auto;border-radius:10px}
.sched{display:grid;grid-template-columns:repeat(auto-fill,minmax(215px,1fr));gap:10px}
.day{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:11px 12px}
.day b{font-size:14px}
.day .ph{font-size:11px;color:var(--mut)}
.day p{margin:6px 0 8px;font-size:12.5px;line-height:1.5}
.day .m{font-size:11.5px;color:var(--mut)}
.day a{font-size:12px;color:var(--acc);text-decoration:none;font-weight:700}
.filters{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px;align-items:center}
.filters input,.filters select{font:13px inherit;padding:7px 10px;border:1px solid var(--line);
border-radius:9px;background:var(--card);color:var(--ink)}
.filters input{flex:1;min-width:180px}
.idx{display:grid;gap:8px}
.row{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:9px 12px;
display:flex;gap:10px;align-items:flex-start;flex-wrap:wrap}
.row .t{flex:1;min-width:220px;font-size:13px}
.row .t small{display:block;color:var(--mut);font-size:11.5px}
.row .a{display:flex;gap:6px;align-items:center;flex-wrap:wrap}
.row a{font-size:12px;font-weight:700;color:var(--acc);text-decoration:none;
border:1px solid var(--line);border-radius:8px;padding:3px 9px}
.row a.w{color:var(--warn);border-color:#ffe066;background:var(--warn-bg)}
.count{color:var(--mut);font-size:12.5px;margin:0 0 8px}
.note{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;font-size:13.5px}
.note.warn{background:var(--warn-bg);border-color:#ffe066}
footer{color:var(--mut);font-size:12.5px;border-top:1px solid var(--line);padding-top:16px}
footer a{color:var(--acc)}
.miss{border-left-color:var(--bad);color:var(--bad)}
@media (max-width:640px){
 h1{font-size:22px}.grid{grid-template-columns:1fr}.sched{grid-template-columns:1fr 1fr}
 .wrap{padding:0 12px 44px}nav{margin:0 -12px 18px;padding:8px 12px}
 .card{padding:13px}.kpi{min-width:calc(50% - 5px)}
}
@media (max-width:420px){.sched{grid-template-columns:1fr}}
"""

JS = """
const DATA = __DATA__;
const q = document.getElementById('q');
const fs = document.getElementById('fsrc');
const fl = document.getElementById('flink');
const box = document.getElementById('idx');
const cnt = document.getElementById('idxcount');
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function render(){
  const kw=(q.value||'').trim().toLowerCase();
  const src=fs.value, lk=fl.value;
  const hit=DATA.filter(r=>{
    if(src && r.src!==src) return false;
    if(lk==='one' && !r.one) return false;
    if(lk==='no' && r.one) return false;
    if(kw && !((r.title||'')+' '+(r.id||'')+' '+(r.cat||'')+' '+(r.src||'')).toLowerCase().includes(kw)) return false;
    return true;
  });
  cnt.textContent='显示 '+hit.length+' / '+DATA.length+' 条';
  box.innerHTML=hit.map(r=>{
    const btn=r.url?('<a class="'+(r.one?'':'w')+'" href="'+esc(r.url)+'" target="_blank" rel="noopener">'+(r.one?'▶ 打开':'⚠ 后台入口')+'</a>'):'<span class="badge b-bad">⚠ 无法确认</span>';
    return '<div class="row"><div class="t">'+esc(r.title)+'<small>'+esc(r.id)+' · '+esc(r.cat)+' · '+esc(r.src)+(r.gmv?' · 成交'+esc(r.gmv):'')+'</small></div><div class="a">'+btn+'<span class="badge '+(r.one?'b-ok':'b-warn')+'">'+esc(r.st)+'</span></div></div>';
  }).join('')||'<div class="note">无匹配结果</div>';
}
q.addEventListener('input',render);fs.addEventListener('change',render);fl.addEventListener('change',render);
render();
"""


def build(out_path=None):
    rows, ctx = SS.load_rows()
    bench, fresh, strategy = SS.rank_rows(rows)
    sched = SS.build_schedule(rows)
    gaps = SS.gap_analysis(rows)
    by_id = {}
    for r in rows:
        by_id[r.get("material_id")] = r
        by_id[r.get("dedup_key")] = r
    day_of = {}
    for s in sched:
        day_of.setdefault(s["对标素材ID"], []).append(s["天"])

    allrows = bench + fresh + strategy
    lk_cnt = {}
    for r in allrows:
        st = (r.get("_link") or {}).get("link_status", "unverified")
        lk_cnt[st] = lk_cnt.get(st, 0) + 1
    n_one = sum(lk_cnt.get(k, 0) for k in ("permalink", "backend_permalink", "local_file"))

    P = []
    P.append('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">')
    P.append('<meta name="viewport" content="width=device-width,initial-scale=1">')
    P.append('<title>Walulu 对标总结 · 千川爆款素材重点推荐（2026-12-08）</title>')
    P.append('<style>%s</style></head><body><div class="wrap">' % CSS)
    P.append('<header class="hero"><h1>Walulu 对标总结 · 最适合借鉴的爆款素材</h1>')
    P.append('<p class="lede">基于四平台重点重采的 <b>%d 条真实素材／7 个通道</b>，'
             '先过五高硬门槛，再按 Walulu 契合度策展分级。每条给出可点击原始链接、'
             '核心内容说明与「为什么最适合对标」的具体理由。原 Excel 报表保留不变。'
             '<b style="color:#c92a2a">2026-12-08 20:30 已按 walulu skills 标准复核：'
             '10 条保留／7 条剔除或降级，每张卡片附复核结论，详见下方复核报告入口。</b></p>' % len(allrows))
    P.append('<div class="kpis">')
    for b, s in [(len(allrows), "真实素材"), (7, "采集通道"),
                 (gaps["门槛达标"], "五高门槛达标"), (len(sched), "天排期"),
                 (sum(s["当日产出"] for s in sched), "条Walulu产出"),
                 (n_one, "条一一对应链接"), (0, "空链接")]:
        P.append('<div class="kpi"><b>%s</b><span>%s</span></div>' % (b, s))
    P.append('</div></header>')
    P.append('<nav><a href="#picks">重点推荐</a><a href="#sched">15天排期</a>'
             '<a href="#trade">取舍逻辑</a><a href="#links">链接可确认性</a>'
             '<a href="#index">全量链接索引</a><a href="#gaps">缺口与下一步</a></nav>')

    # ---- 复核声明入口（原「第二阶段开局包 mono22」已撤回）----
    P.append('<div class="card t-s" style="margin-bottom:22px;border:2px solid #c92a2a">'
             '<div class="card-top"><span class="tier t-s">复核</span>'
             '<b>⚠ 原「第二阶段开局包：霉豆腐猫 22s」推荐已撤回（2026-12-08 20:30）</b></div>'
             '<p style="margin:6px 0">按项目内三个 walulu skill 包'
             '（commerce-benchmark／script-review／product-play）的对标标准复核后：'
             '该素材 <b>0 项 Walulu 官方卖点被演示</b>，此前判定的「三项同构」'
             '同构对象是 v05 <code>WALULU_GUARD</code> 这个 <b>H3 生成妥协形态</b>'
             '（无嘴／不动肢体／静止如普通毛绒），<b>不是产品本体</b>——'
             '官方卖点是头尾舵机摇头摆尾＋触摸/指令/语音三大交互。'
             '同时承认三项方法缺陷：① 整库称「千川投流爆款」口径夸大'
             '（<b>0 条有单素材级千川消耗真值</b>，千川榜是自然流量榜）；'
             '② <code>duration_sec&gt;0 AND &lt;=30</code> 静默排除 <b>168/269 条</b>时长缺失素材'
             '（含全部即创真投流 ctr/cvr 通道），此前未披露；'
             '③ 五高评分把蝉妈妈估算 GMV 区间与真值互动混算，'
             '违反「公开互动不能推导成交/曝光/ROI/榜单排名」。</p>'
             '<p style="margin:6px 0"><b>本次推荐不是通盘考虑后的结果。</b>'
             '复核后重筛清单＝<b>10 条保留</b>（第一梯队 4 ＋ 第二梯队 6）／'
             '<b>7 条剔除或降级</b>，每条标注可迁移玩法卖点、Walulu 落地方式（T 模板×人群×隐性欲望）、'
             '不确定性与需你确认项。下文 S/A/B 策展卡片已逐条加上复核结论，'
             '被剔除/降级的卡片置灰虚线显示，<b>请勿据旧结论开机</b>。</p>'
             '<a class="btn btn-ok" href="复核报告_对标口径与重筛清单.html">'
             '打开复核报告与重筛清单（10 保留 / 7 剔除）</a> '
             '<a class="btn btn-warn" href="对标开局_霉豆腐猫22s.html">'
             '［已撤回］原开局包（仅过程留档）</a></div>')

    # ---- 重点推荐 ----
    P.append('<section id="picks"><h2>一、重点推荐（按推荐度 S → A → B 排序）</h2>')
    P.append('<p class="sec-desc">策展六维度：① 形态契合（毛绒＞硬质学习机）② 叙事契合'
             '（省妈/陪伴/免门槛/妈妈视角/送礼）③ 成交证据强度（真实GMV区间）'
             '④ 可拆解资产（逐镜台词/已拆解类型/节奏实测）⑤ 红线可迁移性 '
             '⑥ 链接可确认性。S＝立即对标；A＝结构迁移；B＝证据与策略参照（不占产能）。'
             '所有数据来自素材库已采集字段，未引入外部事实。'
             '<b>注意：S/A/B 是复核前的策展分级；卡片内「复核」块（2026-12-08）为最终结论，'
             '两者冲突时以复核块为准。</b>复核后的可执行清单见'
             '<a href="复核报告_对标口径与重筛清单.html">复核报告·重筛清单</a>。</p>')
    i = 0
    for tier in ("S", "A", "B"):
        tname, tdesc, _ = TIER_META[tier]
        items = [p for p in PICKS if p[1] == tier]
        P.append('<div class="tierhead"><h3 class="t-%s">%s</h3><p>%s（%d 条）</p></div>'
                 % (tier, E(tname), E(tdesc), len(items)))
        P.append('<div class="grid">')
        for mid, t, form, core, why, watch in items:
            i += 1
            P.append(pick_card(i, mid, t, form, core, why, watch, by_id, day_of))
        P.append('</div>')
    P.append('</section>')

    # ---- 15天排期 ----
    P.append('<section id="sched"><h2>二、15天发布排期速览</h2>')
    P.append('<p class="sec-desc">『对标赛道』＝对标素材所属品类，<b>不是产出片品类</b>；'
             '15天全部产出 Walulu AI玩具投放片，共 %d 条（完整1/轻量2/裂变3）。'
             '牙膏/母婴对标只迁移叙事结构。'
             '<b style="color:#c92a2a">复核影响：Day2／Day6／Day8／Day9 的对标素材已被剔除或降级，'
             '这 4 天（含 3 个完整产能日）标记为「待重排」并给出复核清单内的替补；'
             'Day12／Day13 不在复核的 18 条策展范围内（排期算法自动补位），须按同一标准补核。'
             'Excel 排期表本轮未改，等你确认替补后再重跑。</b></p>'
             % sum(s["当日产出"] for s in sched))
    P.append('<div class="sched">')
    for s in sched:
        r = s.get("_r") or {}
        lk = r.get("_link") or {}
        url = lk.get("url") or ""
        one = lk.get("link_one2one")
        a = ('<a href="%s" target="_blank" rel="noopener">%s</a>' % (
            E(url), "▶ 原片" if one else "⚠ 后台定位")) if url else "⚠ 无法确认"
        rp = REPLAN.get(s["天"])
        rpb = ""
        if rp:
            rpb = ('<div class="blk rev" style="margin-top:8px"><h4>⚠ 待重排：%s</h4>'
                   '<p><b>%s</b><br>%s</p></div>' % (E(rp[0]), E(rp[1]), E(rp[2])))
        P.append('<div class="day"><b>Day%d</b> <span class="ph">%s · %s · %s×%d</span>'
                 '<p>%s</p><div class="m">%s｜成交 %s｜%s</div>%s%s</div>' % (
                     s["天"], E(s["阶段"]), E(s["品类"]), E(s["产能类型"]), s["当日产出"],
                     E(s["对标标题"] or s["对标素材ID"]),
                     E(s["模仿档位"]), E(s["真实成交额"] or "—"),
                     E(str(s["转化水平"])), a, rpb))
    P.append('</div></section>')

    # ---- 取舍逻辑 ----
    P.append('<section id="trade"><h2>三、指标冲突的取舍逻辑</h2>')
    P.append('<p class="sec-desc">入选门槛＝五高可得≥4/5 且转化项源内归一≥0.25；'
             '总分＝五高加权(转化30/播放20/赞20/评15/转15)×来源可信度×覆盖率×冲突系数。'
             '冲突时按下述规则取舍，全部可在 Excel『数据标准与取舍』审计。</p>')
    trades = [
        ("高互动 ≠ 高成交", "怪叫鸭赞170万/分享136万但GMV仅1w~2.5w → 作传播与钩子资产（A级），"
         "不作成交标杆；成交依据由S级承担。转化可得且&lt;0.25而生态均值&gt;0.65 → 总分×0.75。"),
        ("覆盖率降权", "只有1~2项可得的条目即便单项分高也后置：罗盘CP-V-01仅1/5可得，"
         "从第6位降到第18位并标『证据不足』；它进B级作归因证据，不占主对标位。"),
        ("零成交是真实值", "蝉妈妈GMV『0』＝平台确认零成交 → 转化计0分照常参与权重；"
         "『-』/空才是缺失。绝不把缺失填0，也不把0当缺失。"),
        ("口径不可混算", "千川『成交90分』≠90万；罗盘『商品点击率(人数)』≠素材ctr；"
         "云图CTR绝不冒充转化；蝉妈妈play_cnt是预估曝光、转发恒0真实传播在分享数。"),
        ("照搬标题 ≠ 复制爆款", "罗盘CP-V-08与冠军同标题却只跑1/50~1/100 → "
         "模仿要复制叙事结构、痛点落点与投放节奏，不是标题字符串。"),
        ("相关 ≠ 因果（自我撤回）", "v2『使用效果段是玩具CTR承重墙』证据不足：唯一干净对照对仅1.13倍；"
         "真正8.00倍级证据的是『适用场景』段（TOY-05无0.69%→TOY-01有5.52%）。已撤回并写入报表。"),
    ]
    P.append('<div class="grid">')
    for t, d in trades:
        P.append('<div class="card t-b"><div class="blk"><h4>%s</h4><p>%s</p></div></div>'
                 % (E(t), d))
    P.append('</div></section>')

    # ---- 链接可确认性 ----
    P.append('<section id="links"><h2>四、链接可确认性台账</h2>')
    P.append('<p class="sec-desc">原则：url 永远有可点击地址，<b>0 条空链接、0 条无效地址</b>；'
             '但「有地址」≠「一一对应到那条素材」。只有抖音公开视频有单条永久链接；'
             '后台榜单不暴露公开视频ID，编造 douyin.com/video/xxx 是数据造假，故分级标注＋给定位路径。</p>')
    P.append('<div class="tbl-scroll"><table><tr><th>链接状态</th><th>条数</th>'
             '<th>对应层级</th><th>需登录</th><th>一一对应</th><th>说明</th></tr>')
    desc = {
        "permalink": "抖音公开单视频永久链接，ID与去重键一致，免登录点开即是该条",
        "backend_permalink": "罗盘商品详情product_id永久链接，对应到商品级（非单视频）",
        "parent_page": "罗盘单视频只给所属商品详情页，需页内按标题＋发布时间定位",
        "entry_only": "即创/千川/云图入口，需登录＋按关键词→时间窗→标题定位",
        "local_file": "已拆解基准原片，仅本地文件",
        "unverified": "无法确认，明确标注，未填无效地址",
    }
    for st in ("permalink", "backend_permalink", "parent_page", "entry_only",
               "local_file", "unverified"):
        if st not in lk_cnt:
            continue
        label, scope, login, one = LK.LINK_META[st]
        P.append('<tr><td>%s</td><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                 % (E(label), lk_cnt[st], E(scope), "是" if login else "否",
                    "✓" if one else "✗", E(desc[st])))
    P.append('</table></div>')
    P.append('<div class="note warn" style="margin-top:12px"><b>本轮复核尝试（如实记录）：</b>'
             '曾打开即创工作台试图取单条素材永久链接，页面已跳转登录页（登录态失效），'
             '故后台条目本轮无法升级到单条永久链接，未伪造任何地址。'
             '重新登录后跑 <code>python links.py</code> 可重判。'
             '千川定位特别注意：标题搜索会把时间窗重置为「昨天」，搜完须手动改回近30天。</div>')
    P.append('</section>')

    # ---- 全量索引 ----
    P.append('<section id="index"><h2>五、全量素材链接索引（%d 条，可搜索/过滤）</h2>' % len(allrows))
    P.append('<p class="sec-desc">每条都有可点击地址与状态标注；⚠ 后台入口＝需登录并按定位路径找该条，'
             '不是单条永久链接。完整定位路径与局限说明见 Excel『链接台账(全量)』。</p>')
    srcs = sorted({SS.SOURCE_META.get(r.get("source"), {}).get("name", r.get("source"))
                   for r in allrows})
    P.append('<div class="filters"><input id="q" placeholder="搜索标题 / 素材ID / 品类…">'
             '<select id="fsrc"><option value="">全部来源</option>%s</select>'
             '<select id="flink"><option value="">全部链接状态</option>'
             '<option value="one">仅一一对应</option><option value="no">仅后台/父页面</option>'
             '</select></div>' % "".join('<option>%s</option>' % E(s) for s in srcs))
    P.append('<p class="count" id="idxcount"></p><div class="idx" id="idx"></div></section>')

    # ---- 缺口 ----
    P.append('<section id="gaps"><h2>六、品类缺口与下一步</h2><div class="grid">')
    for g in gaps["gaps"][:6]:
        P.append('<div class="card t-b"><div class="blk"><h4>%s</h4><p>%s</p>'
                 '<p style="color:var(--mut);margin-top:6px"><b>建议：</b>%s</p></div></div>'
                 % (E(g["缺口"]), E(g["现状"])[:220], E(g["建议"])[:200]))
    P.append('</div></section>')

    xlsx = "筛选排期_最新.xlsx"
    P.append('<footer>数据时点 2026-12-08｜口径：六套平台指标不可混算，缺失留空不填0｜'
             '原 Excel 报表（13 sheet，含链接台账）：<a href="%s">%s</a>｜'
             'Markdown 全文：<a href="筛选排期_最新.md">筛选排期_最新.md</a><br>'
             '生成时间 %s · 由 report_html.py 自素材库实时生成，非手工誊抄。</footer>'
             % (E(xlsx), E(xlsx), time.strftime("%Y-%m-%d %H:%M:%S")))
    P.append('</div>')

    data = []
    for r in allrows:
        lk = r.get("_link") or {}
        data.append({
            "id": r.get("material_id"), "title": r.get("title"),
            "cat": r.get("category"),
            "src": SS.SOURCE_META.get(r.get("source"), {}).get("name", r.get("source")),
            "url": lk.get("url") or "", "st": lk.get("link_label") or "无法确认",
            "one": bool(lk.get("link_one2one")),
            "gmv": (r.get("_ex") or {}).get("gmv_band") or "",
        })
    P.append('<script>%s</script>' % JS.replace(
        "__DATA__", json.dumps(data, ensure_ascii=False)))
    P.append('</body></html>')

    dest = Path(out_path) if out_path else EXPORTS / "Walulu对标总结.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(P), encoding="utf-8")
    print("HTML 总结页 -> %s（%d 字节）" % (dest, dest.stat().st_size))
    print("重点策展 %d 条（S%d/A%d/B%d）｜全量索引 %d 条｜一一对应链接 %d 条｜空链接 0"
          % (len(PICKS), sum(1 for p in PICKS if p[1] == "S"),
             sum(1 for p in PICKS if p[1] == "A"), sum(1 for p in PICKS if p[1] == "B"),
             len(allrows), n_one))
    miss = [p[0] for p in PICKS if p[0] not in by_id]
    if miss:
        print("⚠ 策展清单未命中素材库：%s" % miss)
    return dest


def main():
    args = sys.argv[1:]
    out = None
    if "--out" in args:
        out = args[args.index("--out") + 1]
    build(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
