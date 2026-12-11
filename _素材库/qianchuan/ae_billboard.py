# -*- coding: utf-8 -*-
"""
千川爆款素材库 · 第三方榜单适配器（AgentEarth 抖音热门视频榜）
================================================================
数据源：AE `ae_douyin_billboard_fetch_hot_total_video_list`
        （tikhub /api/v1/douyin/billboard/fetch_hot_total_video_list，2.07 credits/次）
通道：  MCP mcp__agent-earth__ExecuteTool → 原始返回落盘 → 本模块适配 → collector.py import

与即创的互补关系（这是扩平台的核心价值）：
  即创·创意灵感  = 投放侧：转化率/点击率/消耗区间/3s完播率/镜头片段解析，但无生态互动数、无原链接。
  AE 抖音热榜    = 生态侧：播放量/点赞/点赞率/涨粉率/榜单score/原视频id/时长/作者粉丝数，
                   但无转化率、无评论、无转发。
  → 两边合并后，「五高」里 高转化(即创) + 高播放/高点赞(AE) 首次同时可得；
    高评论/高转发 仍缺，需 MoliData 按原链接补全（见 task #9）。

硬规则（与项目一致）：
  · 缺失留空不填 0：comments/shares/ctr/cvr/roi 一律 None。
  · 图文(media_type=2) duration=0 → duration_sec=None，并标 content_form=图文，
    只作叙事/钩子参考，不可用于切镜与 ASR 复核。
  · item_url 是 CDN 直链不是作品页，统一构造 https://www.douyin.com/video/{item_id}，
    以便 store.dedup_key() 走 dy:视频id 优先级，与既有慕狮王基准天然去重。
  · 榜单 score → rank_heat；关键词批内序号 → rank_pos。
  · 噪声硬剔除并留痕（dropped 清单含原因），不静默丢弃。

用法:
  python ae_billboard.py --raw samples/_ae_raw_recovered.json \
                         --out samples/douyin_billboard_ae_20261208.json
  python ae_billboard.py --raw … --out … --import     # 适配后直接入库
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import filters as F          # noqa: E402
import lexicon as L          # noqa: E402

SOURCE = "douyin_billboard_ae"
MIN_PLAY = 20000            # 生态侧「爆款」播放门槛（低于此值除非人工标注战略价值）
LOW_FANS = 10000            # 低粉爆款判定：粉丝<1万
LOW_FANS_PLAY = 100000      # 且播放>10万

# ---------------------------------------------------------------------------
# 噪声硬剔除规则（顺序命中即丢，理由入库留痕）
# ---------------------------------------------------------------------------
NOISE_RULES = [
    ("政治/润人/海外话题", ["润人", "崇洋媚外", "种族", "绿卡", "王伟恒", "甜甜圈",
                            "乡土中国", "马斯克", "美国人", "美国生活", "美国流浪汉",
                            "感恩节", "海外生活"]),
    ("展会/工业/军事/汽车", ["展会", "广交会", "航展", "科技日", "小鹏", "枪口", "机器战士",
                             "巴雷特", "挡子弹", "武器", "军迷", "收银员", "灵巧手", "机械臂",
                             "球形机器人", "维修培训", "内卷", "二手车", "nomi", "智驾",
                             "乒乓球人工智能", "无人科技", "机器人时代"]),
    ("DIY/开源硬件/技术部署", ["esp32", "单片机", "手搓", "开源", "diy", "材料包", "复刻成功",
                               "纸壳", "deepseek部署", "双足机器人", "灵巧手"]),
    ("美妆/cos/解压/生活技巧", ["牙膏妆", "黑人牙膏cos", "解压视频", "牙膏新技能", "绘画教程",
                                "手绘", "牙膏笑脸", "牙膏盒", "吹大象", "妆教", "直播产物",
                                "切开牙膏"]),
    ("非玩具杂项", ["拖鞋", "棉拖鞋", "新生儿包裹", "浴巾", "续火花", "上岸", "鼠鼠",
                    "弹珠", "异世界清洁用品夜市", "抽奖", "真人假扮"]),
    ("虚拟主播/变装/真宠新闻", ["电子宠物酷吉吉", "解压游戏直播间", "你的电子宠物已上线",
                                "赛博鱼缸", "每日分享"]),
]

# ---------------------------------------------------------------------------
# 人工判定表：item_id → 品类/子赛道/内容类型/带货信号/迁移备注
# 只收录与 Walulu（AI 毛绒陪伴玩具）相关、且具备带货或叙事对标价值的条目。
# gear = 建议模仿档位（照搬/替换/需改写），与 storyboard.py 三档一致。
# ---------------------------------------------------------------------------
KEEP = {
    # ---- AI玩具·摇一摇互动整活（同账号系列，低门槛互动钩子） ----
    "7714636552831388954": dict(cat="AI玩具", sub="AI互动整活", ct="摇一摇互动整活型",
        commerce="达人种草(养了10个机器人)", gear="替换",
        note="12.9s/点赞率9.88%；『摇一摇 摇到啦』随机互动钩子，Walulu触摸回应可替换摇一摇动作"),
    "7707213131810147620": dict(cat="AI玩具", sub="AI互动整活", ct="摇一摇互动整活型",
        commerce="达人种草(养了10个机器人)", gear="替换",
        note="18.1s同系列；『摇到这个的！给你这个！』赠予式互动，可迁移为送礼入口"),
    "7714621860268231955": dict(cat="AI玩具", sub="AI互动整活", ct="摇一摇互动整活型",
        commerce="达人种草(养了10个机器人)", gear="替换",
        note="12.9s/点赞率9.11%同系列第三条，验证该钩子可复制裂变"),
    "7709714024153287951": dict(cat="AI玩具", sub="AI互动整活", ct="摇一摇互动整活型",
        commerce="达人种草(机器人课代表)", gear="替换",
        note="15.0s『摇啊摇～两个一起摇』双产品同框互动，可迁移为Walulu与普通毛绒对照同框"),
    # ---- 电子宠物·情感陪伴对照（真实萌宠被当电子宠物消费） ----
    "7715076956454394219": dict(cat="AI玩具", sub="电子宠物·陪伴对照", ct="悬念盘点型",
        commerce="非带货(真实柴犬账号)", gear="需改写",
        note="★生态标杆：播放108.7万/点赞15.1万/点赞率13.9%。真实柴犬被网友当『电子宠物』消费，"
             "『千万人看过的博主小狗到底有多少帽子』悬念盘点结构可迁移为Walulu记忆盘点"),
    "7712020477266855146": dict(cat="AI玩具", sub="电子宠物·陪伴对照", ct="悬念反问揭秘型",
        commerce="非带货(真实柴犬账号)", gear="需改写",
        note="播放40.8万/点赞率12.86%；『惊！千万人看过的小狗耳朵竟然长这样』揭秘反问，"
             "可迁移为Walulu外观/能力揭秘；真宠内容不可照搬为玩具实测"),
    # ---- AI玩具·妈妈视角陪伴实测（最高价值） ----
    "7713425740121772795": dict(cat="AI玩具", sub="妈妈视角陪伴", ct="妈妈视角情感陪伴实测型",
        commerce="品牌种草(ebo一宝机器人)", gear="照搬",
        note="★★本轮最高价值：播放93.4万/点赞6.94万/点赞率7.43%/40.8s。"
             "『闺女已经闹腾一个月啦…这跟闺女在我身边没啥区别』妈妈第一人称长期使用感受，"
             "与Walulu『妈妈=被科普者＋亲手试用者』口径完全对齐，情感陪伴延续叙事可直接照搬"),
    "7710495046797118755": dict(cat="AI玩具", sub="妈妈视角陪伴", ct="妈妈痛点长口播种草型",
        commerce="品牌种草(zeroth元点机器人M1)", gear="替换",
        note="★★叙事骨架可直接迁移：『外教花几万，不如家里有它』→课堂效果回家忘干净→自己发音没把握→"
             "孩子冷不丁问单词忐忑→遇上M1主动练口语纠音→卸下焦虑。播放2.5万偏低但痛点链条完整，"
             "Walulu替换为『陪伴缺口→有人接住→跨次记忆』；孩子只存在于大人口述"),
    # ---- AI玩具·剧情整活 / 双声部对话（已拆解类型同源） ----
    "7712418767728364842": dict(cat="AI玩具", sub="剧情整活", ct="二次配音整活剧情型",
        commerce="达人IP(我系二白363万粉)", gear="替换",
        note="★已拆解类型同源(慕狮王整活剧情)：播放117.5万/188.1s。"
             "『让朋友去家里取电脑，看机器人怎么招待她』第三方视角验证机器人拟人反应，"
             "可压缩为Walulu 60-90s版；长片只借结构不借时长"),
    "7653088023194260713": dict(cat="AI玩具", sub="双声部对话", ct="外星人科普快切对话型",
        commerce="非带货(具身智能博士)", gear="替换",
        note="★★已拆解类型同源(usmile B快切对话＋慕狮王抢接)：『看机器人吵架，可太有意思了』"
             "104.2s/点赞率7.03%。双机对话抢接＝天然问答乒乓球，"
             "可迁移为Walulu内心独白×妈妈质疑的双声部；无嘴版须用S3合成音"),
    "7709359302972795259": dict(cat="AI玩具", sub="亲子互动整活", ct="亲子互动整活型",
        commerce="达人种草(microduck机器鸭)", gear="需改写",
        note="播放20.1万/19.8s；『我是不是有点为难孩子了』家长自嘲式钩子。"
             "红线：孩子出镜→改为妈妈亲手试用＋大人口述孩子反应"),
    # ---- AI记忆话题 / AI创作×毛绒 ----
    "7715851425302392305": dict(cat="AI玩具", sub="AI记忆话题", ct="AI记忆情感话题型",
        commerce="非带货(图文话题)", gear="需改写",
        note="★AI记忆热度验证：图文/播放213.4万/点赞4.5万/114粉。"
             "『把ai记忆库和机器人结合，有血有肉的情感未必只有人类拥有』＝Walulu跨次AI记忆的同题热点；"
             "红线：机器人女友成人向→必须改写为亲子/自我陪伴；图文仅叙事参考不可切镜"),
    "7714651064012980089": dict(cat="AI玩具", sub="AI创作×毛绒", ct="AI视觉/数字人型",
        commerce="开箱测评(三福咕咕鸡)", gear="替换",
        note="★已拆解类型同源(AI视觉)＋低粉爆款：92粉/播放38.6万/20.1s。"
             "『当我拥有一只三福咕咕鸡』#抖音ai创作 #毛绒玩具开箱测评，"
             "AI生成叙事×真实毛绒开箱，与H3生产线能力最匹配"),
    # ---- 毛绒对照（Walulu 本体外观同形，拟人化叙事直接可迁移） ----
    "7713897842876945728": dict(cat="AI玩具", sub="毛绒对照", ct="拟人驯服整活型",
        commerce="品牌号(铭创优趣66.9万粉)", gear="替换",
        note="★播放216.3万/点赞12.1万/点赞率5.59%/16.1s。『已驯服 #超大号团子』"
             "把毛绒当活物『驯服』的拟人整活，Walulu可替换为『它记住我了』"),
    "7705301719797940921": dict(cat="AI玩具", sub="毛绒对照", ct="拟人吐槽型",
        commerce="非带货(1304粉小号)", gear="替换",
        note="★低粉爆款：1304粉/播放162.6万/点赞5.15万/9.9s。"
             "『真让我哭笑不得🥲 我的噜噜～』主人吐槽宠物口吻，极短情绪钩子"),
    "7713447420122914788": dict(cat="AI玩具", sub="毛绒对照", ct="电动玩偶整活型",
        commerce="非带货(6324粉)", gear="替换",
        note="播放279.3万/14.0s；『沙雕闺蜜/兄弟，笑噶 #会跳舞的毛绒玩具 #魔性玩偶』"
             "电动毛绒×社交梗；红线：Walulu不动肢体，须改为触摸回应/语音反应"),
    "7715353604659383593": dict(cat="AI玩具", sub="毛绒对照", ct="触感种草型",
        commerce="达人种草(三福大公鸡)", gear="照搬",
        note="★播放278.0万/点赞8.08万/30.8s。『软绵绵暖洋洋』纯触感描述种草，"
             "与Walulu『尊重普通毛绒好抱与情感价值』口径一致，触感话术可直接照搬"),
    "7713616749245507731": dict(cat="AI玩具", sub="毛绒对照", ct="拟人委屈叙事型",
        commerce="非带货(100粉)", gear="替换",
        note="★★低粉爆款之王：100粉/播放38.6万/点赞2.54万/点赞率6.58%/7.45s。"
             "『老师，为什么我家子涵看起来好委屈』拟人委屈＋第三方告状口吻，"
             "7.45s极短钩子＝黄金前3秒范本；Walulu无嘴版用S3内心独白承接"),
    "7712434514547208357": dict(cat="AI玩具", sub="毛绒对照", ct="极简重复钩子型",
        commerce="非带货(123粉)", gear="需改写",
        note="低粉爆款：123粉/播放23.9万/点赞率10.28%/4.92s。纯emoji重复×产品名，"
             "极简钩子；信息量过低，只借『4-5s内建立情绪』的节奏不借内容"),
    "7713067417366529275": dict(cat="AI玩具", sub="毛绒对照", ct="拟人悬念图文型",
        commerce="非带货(jellycat·图文)", gear="需改写",
        note="图文/播放113.3万/点赞11.39万/点赞率10.05%。『奇怪 明明昨天还在我的收藏夹里』"
             "拟人失踪悬念；图文仅叙事参考，不可切镜/ASR"),
    "7713527820035257331": dict(cat="AI玩具", sub="毛绒对照", ct="萌系直陈图文型",
        commerce="非带货(三福·图文)", gear="照搬",
        note="图文/播放128.9万/点赞7.32万/点赞率5.68%。『小鸡宝宝呀🥺你怎么这么萌』"
             "第二人称直接对玩具说话＝拟人化基础句式，Walulu内心独白可承接"),
    "7709163967943399163": dict(cat="AI玩具", sub="毛绒对照", ct="明星同款用料测评型",
        commerce="带货种草(rddpets/赵露思同款)", gear="替换",
        note="播放46.7万/25.4s；『这用料也太扎实了』明星同款＋用料实证，"
             "可迁移为Walulu材质/安全实证（CCC 2025152202058294），不承诺功效"),
    "7704288789729422490": dict(cat="AI玩具", sub="毛绒对照", ct="情绪治愈图文型",
        commerce="非带货(轻松熊/鼻孔鸡·图文)", gear="照搬",
        note="★全批点赞率最高15.78%：图文/播放9.48万/点赞1.50万。"
             "『世界太吵 我们悄悄幸福就好』情绪治愈句＝Walulu陪伴情绪价值话术范本"),
    "7715720507643829161": dict(cat="AI玩具", sub="毛绒对照", ct="IP萌系图文型",
        commerce="非带货(小马宝莉·图文)", gear="需改写",
        note="图文/播放14.6万/点赞率8.01%。IP角色萌系展示；Walulu无IP授权，只借萌系句式"),
    # ---- 牙膏（次级重点） ----
    "7714963276203688522": dict(cat="牙膏", sub="usmile同品牌", ct="外星人科普快切对话型",
        commerce="品牌种草(usmile色修牙膏)", gear="需改写",
        note="★★与已拆解usmile A/B片同品牌同型：播放156.9万/153.5s。"
             "『牙黄口臭，要用什么牙膏才管用』痛点反问→科普→产品；"
             "跨品类专业内容只迁移结构给Walulu方向，不自动编口腔专业台词"),
    "7713881674002281082": dict(cat="牙膏", sub="剧情植入", ct="二次配音整活剧情型",
        commerce="品牌植入(两面针溶菌酶牙膏)", gear="需改写",
        note="★点赞率8.20%：播放60.4万/点赞4.95万/150.1s。"
             "『情侣间都有哪些思维差异』情感共鸣剧情→品牌植入，"
             "高点赞率证明情绪剧情带得动日化；结构可迁移为妈妈×Walulu日常"),
    "7715369161728772347": dict(cat="牙膏", sub="命令式钩子", ct="配料表恐惧钩子型",
        commerce="带货种草(觅处牙膏·图文)", gear="需改写",
        note="★434粉/播放77.8万/图文。『现在！马上！翻一下你家牙膏配料表』"
             "命令式＋即时行动钩子＝黄金前3秒范本；红线：恐惧诉求/贬损同类→改中性自查"),
    "7714224380326940659": dict(cat="牙膏", sub="测评打假", ct="测评打假型",
        commerce="测评带货(阿纯1106万粉)", gear="需改写",
        note="★传播标杆：播放480.4万/点赞15.95万/涨粉率0.93%/374.7s。"
             "『打假7年，为老百姓发声』权威人设＋长期主义；红线：贬损/功效指控→"
             "Walulu只做自证(CCC/实测)不指控同类；超长片只借人设与结构"),
    "7711270058168814863": dict(cat="牙膏", sub="权威背书", ct="权威背书科普型",
        commerce="媒体非带货(央视新闻)", gear="需改写",
        note="★播放598.2万/41.6s。『我国首个牙膏强制性国家标准即将出台』"
             "国标权威背书结构＝Walulu CCC证书插页(118.9-121.5s窗口)的对标范本；"
             "媒体内容不可冒充品牌自述"),
    "7708051450249777649": dict(cat="牙膏", sub="儿童牙膏", ct="萌系短种草型",
        commerce="带货种草(伢牙乐)", gear="替换",
        note="★低粉爆款：3742粉/播放153.1万/点赞4.08万/28.5s。标题即品牌名极简种草，"
             "28.5s轻量片长适配H3 4单元产能"),
    "7715711215817772721": dict(cat="牙膏", sub="横评测评", ct="横评测评型",
        commerce="带货横评(兔头妈妈/因适萌·图文)", gear="需改写",
        note="★涨粉率1.18%全批最高：图文/播放18.3万。『防蛀的牙膏都用了一遍，留下的都是好用款』"
             "多品牌横评＋逐个点评；红线：贬损未测竞品→Walulu只做三类体验对照(触感型/预设反馈型/对话型)"),
    "7715410416050920114": dict(cat="牙膏", sub="恐惧曝光", ct="恐惧曝光型",
        commerce="带货种草(248粉)", gear="需改写",
        note="248粉/播放26.2万/21.0s。『最新曝光，大量毒童牙膏千万别再乱用了』"
             "恐惧曝光钩子传播强；红线：efficacy功效指控＋belittle贬损→必须整句重写，只留『自查』动作"),
    "7714274071562833193": dict(cat="牙膏", sub="AI视觉整活", ct="AI视觉/数字人型",
        commerce="非带货(AI创作浪潮计划)", gear="替换",
        note="★已拆解类型同源(AI视觉)：播放277.8万/点赞6.06万/120.8s。"
             "『异世界清洁用品夜市：牙膏一挤全是蟹膏』AI生成抽象整活，"
             "验证AI视觉×日化品的传播力；H3可复刻该视觉路线但产品换Walulu"),
    # ---- 母婴交叉（牙膏×母婴 / 母婴×AI玩具） ----
    "7714198034023730447": dict(cat="牙膏", sub="母婴交叉", ct="母婴交叉痛点科普型",
        commerce="品牌种草(usmile儿童牙膏)", gear="需改写",
        note="★★1万粉/播放114.3万/162.2s。『孩子天天刷牙还蛀牙？原因都在这里』"
             "妈妈痛点反问→科普→品牌，与usmile已拆解片同品牌同叙事；母婴×牙膏交叉覆盖妈妈人群"),
    "7715306614208018394": dict(cat="牙膏", sub="母婴交叉", ct="母婴交叉分龄痛点型",
        commerce="明星妈妈种草(elmex艾美适)", gear="需改写",
        note="张杨果而186.9万粉/播放27.6万/137.8s。『两个娃年龄差大，牙膏真不能乱用』"
             "二胎分龄痛点；红线：孩子出镜→妈妈口述；专业分龄内容只给方向"),
    "7713859578715401907": dict(cat="母婴", sub="长vlog软植入", ct="长vlog软植入型",
        commerce="品牌植入(舒客宝贝爱心锁钙儿童牙膏)", gear="需改写",
        note="播放301.4万/点赞4.20万/293.0s。海外生活长vlog中自然植入儿童牙膏，"
             "『产品出现在真实生活动线里』的软植入结构；超长片只借植入位置不借时长"),
    # ---- 母婴（仅明显优质纳入） ----
    "7693024997048143154": dict(cat="母婴", sub="旗舰店投流", ct="旗舰店卖点快切型",
        commerce="旗舰店投流(DOU+上热门/小助手)", gear="替换",
        note="★明确投流素材：贝琦童童车旗舰店18.6万粉/播放41.2万/19.3s。"
             "『可折叠…一键轻松收纳，出门携带超省心』卖点三连快切，19.3s＝H3 2单元轻量产能"),
    "7699722789695065394": dict(cat="母婴", sub="旗舰店投流", ct="痛点反问型",
        commerce="旗舰店投流(DOU+上热门/小助手)", gear="替换",
        note="★明确投流素材：贝琦童官方旗舰店46.7万粉/播放15.6万/23.3s。"
             "『孩子骑车总费劲？』痛点反问→镁合金轻量/双碟刹卖点应答，问答乒乓球雏形"),
    "7706495949342514403": dict(cat="母婴", sub="橱窗玩具", ct="橱窗玩具种草型",
        commerce="橱窗带货(同款在橱窗)", gear="替换",
        note="播放62.7万/27.9s但点赞率仅0.26%＝高播放低互动（投放推量典型）。"
             "『儿子爱不释手的合金弹射大炮车』家长见证式种草；取舍：播放高但互动弱，钩子需优化"),
    "7432697668914154804": dict(cat="母婴", sub="旗舰店反问", ct="反问种草型",
        commerce="旗舰店(班贝思母婴玩具)", gear="替换",
        note="播放3.55万/21.6s。『男孩子都这么喜欢飞机玩具吗？玩一整天不带撒手的』"
             "反问＋沉浸时长见证；播放量级偏低，作结构参考"),
    "7713589111722949862": dict(cat="母婴", sub="益智卖点", ct="益智玩具卖点型",
        commerce="带货种草(一只象)", gear="需改写",
        note="播放6.02万/34.7s。『不用电池就能运转…既打发时间，又能锻炼动手能力』"
             "免电池卖点＋能力收益双段；红线：锻炼动手能力属功效承诺→改体验描述"),
}


def _tags(title):
    return [t.strip() for t in re.findall(r"#([^#\s]+)", title or "") if t.strip()]


def _noise(text):
    low = text.lower()
    for reason, pats in NOISE_RULES:
        hit = [p for p in pats if p.lower() in low]
        if hit:
            return reason, hit
    return None, None


def _commerce_signal(title, author):
    """带货信号（元数据不可得，用文案/账号名触点判定，对应 filters 规则B思路）。"""
    sig = []
    for w in ("旗舰店", "官方旗舰", "同款在橱窗", "橱窗", "DOU+", "推荐", "同款"):
        if w.lower() in (author or "").lower() or w in (title or ""):
            sig.append(w)
    for w in L.EC_TOUCH:
        if w in (title or ""):
            sig.append(w)
    return sig


def adapt_obj(o, keyword, pos):
    """单条 AE obj → store schema record（缺失一律 None）。"""
    iid = str(o.get("item_id"))
    title = o.get("item_title") or ""
    mt = o.get("media_type")
    dur_ms = o.get("item_duration") or 0
    dur = round(dur_ms / 1000.0, 3) if dur_ms > 0 else None
    fans = o.get("fans_cnt")
    play = o.get("play_cnt")
    k = KEEP.get(iid, {})
    sig = _commerce_signal(title, o.get("nick_name"))
    pt = o.get("publish_time")
    rec = {
        "material_id": iid,
        "title": title,
        "url": "https://www.douyin.com/video/%s" % iid,
        "author": o.get("nick_name"),
        "category": k.get("cat"),
        "duration_sec": dur,
        "likes": o.get("like_cnt"),
        "comments": None,          # AE 榜不提供，留空不填0
        "shares": None,            # 同上
        "play_cnt": play,
        "ctr": None, "cvr": None, "roi": None, "cost": None,
        "rank_pos": pos,
        "rank_heat": o.get("score"),
        "source": SOURCE,
        "publish_time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(pt)) if pt else None,
        "has_goods": bool(sig) or bool(k.get("commerce", "").startswith(("带货", "品牌", "旗舰店", "橱窗", "开箱", "测评"))),
        "tags": _tags(title),
        # --- extra（非 FIELDS 字段自动进 extra_json）---
        "platform": "douyin",
        "search_keyword": keyword,
        "content_form": "图文" if mt == 2 else "视频",
        "media_type": mt,
        "sub_track": k.get("sub"),
        "content_type": k.get("ct"),
        "commerce_signal": k.get("commerce") or ("／".join(sig) if sig else "无明确带货信号"),
        "gear_hint": k.get("gear"),
        "note": k.get("note"),
        "like_rate": o.get("like_rate"),
        "follow_cnt": o.get("follow_cnt"),
        "follow_rate": o.get("follow_rate"),
        "fans_cnt": fans,
        "low_fans_hit": bool(fans is not None and fans < LOW_FANS
                             and play is not None and play > LOW_FANS_PLAY),
        "billboard_total": None,
        "cdn_url": o.get("item_url"),
    }
    return rec


def judge(o, keyword):
    """返回 (keep: bool, reason: str)。人工判定表优先，其次噪声规则，其次播放门槛。"""
    iid = str(o.get("item_id"))
    title = o.get("item_title") or ""
    if iid in KEEP:
        return True, "人工判定:Walulu相关＋对标价值"
    reason, hit = _noise(title + " " + (o.get("nick_name") or ""))
    if reason:
        return False, "噪声剔除:%s[%s]" % (reason, "/".join(hit[:3]))
    play = o.get("play_cnt") or 0
    if play < MIN_PLAY:
        return False, "播放%d<门槛%d" % (play, MIN_PLAY)
    return False, "未通过相关性判定(无AI玩具/毛绒/牙膏/母婴带货或叙事对标价值)"


def adapt(raw_path, keywords=None):
    raw = json.loads(Path(raw_path).read_text(encoding="utf-8"))
    # batch key = 首条 item_id；用 KEEP/标题反查关键词，缺省标 unknown
    kw_map = keywords or {}
    seen, records, dropped = set(), [], []
    for bkey, batch in raw.items():
        objs = batch.get("objs") or []
        kw = kw_map.get(bkey)
        if kw is None:
            kw = _guess_keyword(objs)
        for pos, o in enumerate(objs, 1):
            iid = str(o.get("item_id"))
            keep, reason = judge(o, kw)
            if iid in seen:
                if keep:      # 跨关键词重复命中：累计出现，不重复入库
                    for r in records:
                        if r["material_id"] == iid:
                            r.setdefault("also_matched", []).append(kw)
                continue
            seen.add(iid)
            if not keep:
                dropped.append({"item_id": iid, "title": (o.get("item_title") or "")[:60],
                                "keyword": kw, "play_cnt": o.get("play_cnt"),
                                "reason": reason})
                continue
            rec = adapt_obj(o, kw, pos)
            rec["billboard_total"] = batch.get("total")
            # 复用既有判定层补 hit_reason / 红线，保持与即创素材同一口径
            cls = F.classify({"title": rec["title"], "tags": rec["tags"],
                              "has_goods": rec["has_goods"]})
            rec["hit_reason"] = cls["hit_reason"] or "生态侧榜单:人工判定Walulu相关"
            rec["redlines"] = [h["key"] for h in F.redline_check(
                rec["title"] + " " + (rec.get("note") or ""))]
            records.append(rec)
    records.sort(key=lambda r: -(r.get("play_cnt") or 0))
    return records, dropped


def _guess_keyword(objs):
    text = " ".join((o.get("item_title") or "") for o in objs)
    for kw, pats in [("儿童牙膏", ["儿童牙膏", "usmile儿童"]),
                     ("牙膏", ["牙膏"]),
                     ("陪伴机器人", ["陪伴机器人"]),
                     ("毛绒玩具", ["毛绒玩具"]),
                     ("儿童礼物", ["儿童礼物"]),
                     ("早教机", ["早教机"]),
                     ("电子宠物", ["电子宠物"]),
                     ("智能机器人", ["智能机器人", "具身智能"]),
                     ("AI玩具", ["ai玩具", "AI玩具"])]:
        if any(p in text for p in pats):
            return kw
    return "unknown"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(BASE / "samples" / "_ae_raw_recovered.json"))
    ap.add_argument("--out", default=str(BASE / "samples" / "douyin_billboard_ae_20261208.json"))
    ap.add_argument("--import", dest="do_import", action="store_true")
    ap.add_argument("--dropped", default=None)
    a = ap.parse_args()

    records, dropped = adapt(a.raw)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    dp = Path(a.dropped) if a.dropped else out.with_name(out.stem + "_dropped.json")
    dp.write_text(json.dumps(dropped, ensure_ascii=False, indent=1), encoding="utf-8")

    cats = {}
    for r in records:
        cats[r["category"]] = cats.get(r["category"], 0) + 1
    print("AE 抖音榜适配：保留 %d 条／剔除 %d 条" % (len(records), len(dropped)))
    print("  品类分布:", cats)
    print("  低粉爆款(粉丝<1万且播放>10万): %d 条" % sum(1 for r in records if r["low_fans_hit"]))
    print("  图文(仅叙事参考): %d 条" % sum(1 for r in records if r["content_form"] == "图文"))
    print("  命中红线: %d 条" % sum(1 for r in records if r["redlines"]))
    print("  -> %s" % out)
    print("  -> %s" % dp)

    if a.do_import:
        from store import Store
        st = Store()
        for r in records:
            st.upsert(r)
        n = st.rescore()
        st.close()
        print("已入库并全库重算热度分：%d 条" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
