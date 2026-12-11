# -*- coding: utf-8 -*-
"""三条 Walulu AI 投流素材：分镜数据 + 形态A提示词 + 形态B JSON + H3 单元提示词。

结构来源全部是本轮真实拆解证据（见 out/对标拆解结论.md）：
  片1《瞒着老公买的》30s ← 名校堂省妈(7706368654794837929) + QC-NT-06 反问钩子
  片2《它接得住》30s     ← JC-V2-01 飞飞兔原生5镜（悬念反问→卖点验证→轻剧情→效果验证→转化）
  片3《毛绒凭什么》60s   ← usmile-A(7708668339043749147) + usmile-B(7706186190520601891) 问答乒乓球

写作基线（爆款视频提示师）：单镜 5–15s；语速 ≥10 字/s；单句 ≤20 字；
台词纯净两行制；不写字幕/贴片/价格贴/AI字样；不写模型参数。

H3 工程口径：每个 5s 分镜＝一个生成单元（50–53字，低于项目已验证的 62字/单元预算），
单元内按台词拆 3 个 [Shot]（约 1.67s/刀，接近 v07 已验收的 1.84s 均镜），一镜一人一句。
"""
import json
from pathlib import Path

import asset_lib as AL          # 角色/产品/场景资产库：一致性锁 + 参考图槽位

BASE = Path(__file__).resolve().parent
import paths as P  # noqa: E402  目录重排：脚本归各项目 01-脚本与分镜
OUT = P.SEL
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- 一致性锁
MOM = ("三十出头中国女性，鹅蛋脸、内双、肤色偏白有真实毛孔细纹、几乎素颜，黑发低马尾带两缕碎发，"
       "米白罗纹针织衫＋灰棕西装裤＋棕色平底鞋，无配饰，坐姿略前倾、肩放松，"
       "气质温和克制，此刻眼神认真带一点疲惫")
ALIEN = ("银灰色人形外星人，瘦高、中性成年男性体态，头顶鳍状冠、大而深的黑眼睛、"
         "银灰皮肤、贴身浅灰连体服，站姿笔直、手势幅度大，气质冷静好奇，"
         "此刻眉头微抬、掌心朝上")
WALULU = ("白色毛绒 AI 伙伴「瓦露露」：圆软白色绒体、小尖耳、左眼一圈灰色眼斑、"
          "灰色蓬松尾巴、黑色纽扣眼、粉色小鼻头，面部柔软闭合，"
          "头与尾由体内舵机驱动，绒体尺寸约一个成人前臂长")
SCENE1 = ("内景·城市公寓客厅·工作日下午四点。浅木茶几、米灰布艺沙发、落地窗在画面左侧，"
          "暖白侧光斜入，主色米白＋浅木，点缀灰粉；茶几上一杯冒热气的水、一台合上的笔记本电脑；"
          "背景虚化留白，竖屏9:16，人物在画面上三分之一，产品在中下三分之一，画面四色以内")
SCENE23 = ("内景·同一间公寓客厅·工作日下午四点。浅木茶几、米灰布艺沙发、落地窗在画面左侧，"
           "暖白侧光斜入，主色米白＋浅木，点缀灰粉与银灰；茶几上一杯冒热气的水；"
           "背景虚化留白，竖屏9:16，妈妈在画面右侧、外星人在左侧，产品在中下三分之一，画面四色以内")

LOCK_M = "（同一人：鹅蛋脸低马尾米白针织衫；同一份：白色绒体灰眼斑灰尾粉鼻黑纽扣眼；同一张浅木茶几，左侧窗光）"
LOCK_MA = ("（同一人：鹅蛋脸低马尾米白针织衫；同一人：银灰瘦高鳍冠大黑眼；"
           "同一份：白色绒体灰眼斑灰尾粉鼻黑纽扣眼；同一张浅木茶几，左侧窗光）")

VM = "音色 温和偏哑的成年女声"
VA = "音色 清亮平稳的中性声"
VT = "音色 软糯童声合成器音色（从绒体扬声器传出）"


def L(sid, spk, addr, mood, text):
    return dict(id=sid, speaker=spk, address=addr, mood=mood, text=text)


def SH(no, dur, size, size_en, visual, camera, ids, sfx, gaze):
    return dict(no=no, duration_sec=dur, shot_size=size, shot_size_en=size_en,
                visual=visual, camera=camera, voiceover_ids=ids, sfx=sfx,
                transition="硬切", gaze=gaze)


# ================================================================ 片1 30s
P1_LINES = [
    L("S1", "C1", "camera", "压低声音的得意", "瞒着老公，我给女儿买了只会说话的猫。"),
    L("S2", "C1", "camera", "松一口气", "现在她放学回家，先跟它说上半小时。"),
    L("S3", "C1", "camera", "自嘲的笑", "我居然能坐下来，喝完一杯热水。"),
    L("S4", "C1", "camera", "回忆的疲惫", "以前她一进门就喊妈妈，我在开会。"),
    L("S5", "C1", "camera", "愧疚", "我说等五分钟，她足足等了四十分钟。"),
    L("S6", "C1", "camera", "坦白", "不是她不懂事，是我真的接不住她的话。"),
    L("S7", "C1", "camera", "演示的专注", "你看，我摸它的头，它就抬头看我。"),
    L("S8", "C1", "camera", "轻缓转意外", "顺着摸背尾巴慢慢摇，逆着摸它扭头。"),
    L("S9", "C1", "camera", "笃定", "同一只手两种反应，这不是装出来的。"),
    L("S10", "C1", "C3", "试探的提问", "你说，恐龙到底为什么会灭绝了？"),
    L("S11", "C3", "C1", "软糯童声的反问", "我先反问你，想不想先听火山的故事？"),
    L("S12", "C1", "camera", "感慨", "就这样一来一回二十分钟，我在厨房没被喊。"),
    L("S13", "C1", "camera", "柔软", "上周她说怕黑，它记住了，今晚自己提起。"),
    L("S14", "C1", "camera", "清楚的边界", "不联网也能摸能动，但聊天要联网。"),
    L("S15", "C1", "camera", "坦诚", "这点我先跟你说清楚，不藏着掖着。"),
    L("S16", "C1", "camera", "郑重", "它不是替我当妈，是我不在的那时候。"),
    L("S17", "C1", "camera", "释然", "有人接她的话，这半小时我心里踏实。"),
    L("S18", "C1", "camera", "平和引导", "想让孩子有人接话的，点下面看看。"),
]
P1_SHOTS = [
    SH(1, 5, "近景", "a medium close view", LOCK_M + "L3 中景平视，妈妈坐在沙发沿，双手把白色毛绒猫托在胸前，脸在画面上三分之一，猫脸正对镜头", "固定转缓慢推近", ["S1", "S2", "S3"], "室内底噪、轻快钢琴", "camera"),
    SH(2, 5, "近景", "a medium close view", LOCK_M + "L3 中景平视，妈妈把猫放到膝上，右手食指轻点自己太阳穴，眉头微皱，视线短暂离开镜头再回来", "固定", ["S4", "S5", "S6"], "室内底噪、钢琴转弱", "camera"),
    SH(3, 5, "近景→特写→近景", "a medium close view", LOCK_M + "刀1 L3 中景平视，妈妈脸在画面上三分之一正对镜头说话、嘴部完整入画，右手搭在猫头顶；刀2 切 L2 裸手微距（妈妈脸不入画、画外音），掌心顺摸猫头→猫头由体内舵机抬起朝向她，手背逆着毛流刮背→猫头扭向另一侧、灰尾慢摆；刀3 切回妈妈近景正对镜头收句", "固定→俯拍环绕四分之一圈→固定", ["S7", "S8", "S9"], "绒毛摩擦声、轻微舵机声、一声软喵", "camera"),
    SH(4, 5, "近景", "a medium close view", LOCK_M + "L3 中景平视，妈妈双手捧猫放在茶几上，猫头朝向她，她侧耳做倾听状，随后嘴角上扬", "固定转轻微左移", ["S10", "S11", "S12"], "童声合成器音色从猫体内传出、厨房水声远景", "camera"),
    SH(5, 5, "近景", "a medium close view", LOCK_M + "L3 中景平视，妈妈左手扶猫背、右手竖起一根手指，随后摊开双掌做说明状，猫尾在画面下缘慢摆", "固定", ["S13", "S14", "S15"], "室内底噪、钢琴回升", "camera"),
    SH(6, 5, "中景", "a medium view", LOCK_M + "L3 中景平视，妈妈把猫抱回胸前，右手端起茶几上那杯热水举到齐胸，热气可见，脸在画面上三分之一", "缓慢拉远", ["S16", "S17", "S18"], "杯底轻碰木面、钢琴收束", "camera"),
]

# ================================================================ 片2 30s
P2_LINES = [
    L("S1", "C2", "C1", "提问", "能接住孩子每句话的毛绒，你见过吗？"),
    L("S2", "C1", "C2", "不以为然", "毛绒不就是抱着睡的吗，还能接话？"),
    L("S3", "C2", "C1", "不急着反驳", "先别急着下结论，你伸手摸一下再说。"),
    L("S4", "C2", "C1", "点破", "它头上和尾巴里，各有两组金属舵机。"),
    L("S5", "C1", "C2", "惊讶", "我顺着摸背，它尾巴真的慢慢摇起来。"),
    L("S6", "C2", "C1", "引导", "那你逆着摸一下试试，它会扭头躲开。"),
    L("S7", "C1", "C3", "试探的提问", "你说说，恐龙到底为什么会灭绝呀？"),
    L("S8", "C3", "C1", "软糯童声的反问", "我先反问你，想不想先听火山的故事？"),
    L("S9", "C1", "C2", "服气", "它不照着念答案，它会反过来问孩子。"),
    L("S10", "C1", "C2", "感慨", "那天她们一来一回说了二十分钟，我在厨房。"),
    L("S11", "C2", "C1", "追问", "这二十分钟里，你被喊过几次妈妈？"),
    L("S12", "C1", "C2", "松一口气", "一次都没有，我喝完了一整杯热水。"),
    L("S13", "C2", "C1", "说边界", "不联网也能摸能动，只有聊天要联网。"),
    L("S14", "C1", "C2", "认可后举证", "它还记得孩子上周说过自己怕黑。"),
    L("S15", "C2", "C1", "补证", "今晚它自己提起来，问她要不要开小灯。"),
    L("S16", "C1", "C2", "自己命名", "所以它不替我当妈，是我不在时接话。"),
    L("S17", "C2", "C1", "确认", "对，你要的就是有人接住她那句。"),
    L("S18", "C1", "camera", "平和引导", "想让孩子有人接话的，点下面自己看看。"),
]
P2_SHOTS = [
    SH(1, 5, "中景", "a medium view", LOCK_MA + "L3 中景平视，外星人在画面左侧站定、右手掌心朝上指向茶几上的白色毛绒猫，妈妈在右侧沙发沿坐着侧头看它", "固定", ["S1", "S2", "S3"], "室内底噪、轻快拨弦", "C2"),
    SH(2, 5, "近景→特写→近景", "a medium close view", LOCK_MA + "刀1 L3 中景平视，外星人在左侧、妈妈在右侧，嘴部完整入画；刀2 切 L2 裸手微距（妈妈脸不入画、画外音），掌心顺摸猫头→猫头舵机抬起，手移到背部顺摸→灰尾慢摆，手背逆毛流一刮→猫头扭开；刀3 切回两人近景，外星人说话嘴部完整入画", "固定→俯拍环绕四分之一圈→固定", ["S4", "S5", "S6"], "绒毛摩擦、轻微舵机声、一声软喵", "C1"),
    SH(3, 5, "近景", "a medium close view", LOCK_MA + "L3 中景平视，妈妈双手捧猫放在茶几上、猫头朝向她，外星人左侧抱臂倾听，妈妈嘴角上扬", "固定转轻微左移", ["S7", "S8", "S9"], "童声合成器音色从猫体内传出", "C2"),
    SH(4, 5, "近景", "a medium close view", LOCK_MA + "L3 中景平视，妈妈右手端起热水杯举到齐胸、热气可见，外星人左侧微微点头，两人同框", "固定", ["S10", "S11", "S12"], "杯底轻碰木面、拨弦回升", "C2"),
    SH(5, 5, "近景", "a medium close view", LOCK_MA + "L3 中景平视，外星人左侧摊开双掌做说明状，妈妈右手扶猫背、左手竖一根手指，猫尾在画面下缘慢摆", "固定", ["S13", "S14", "S15"], "室内底噪、拨弦", "C2"),
    SH(6, 5, "中景", "a medium view", LOCK_MA + "L3 中景平视，妈妈把猫抱回胸前站起身，外星人左侧侧身让出画面中线，妈妈脸在画面上三分之一", "缓慢拉远", ["S16", "S17", "S18"], "拨弦收束", "C2"),
]

# ================================================================ 片3 60s
P3_LINES = [
    L("S1", "C1", "C2", "不服气", "我买过七只毛绒，最后全在墙角吃灰。"),
    L("S2", "C2", "C1", "点破", "不是毛绒不好，是它接不住孩子的话。"),
    L("S3", "C1", "C2", "质问", "孩子说三句，它一句都回不上来啊。"),
    L("S4", "C1", "C2", "反驳", "可毛绒抱着舒服啊，这点我从来没否认。"),
    L("S5", "C2", "C1", "先认可再推进", "软的东西她愿意靠近，这才是入口。"),
    L("S6", "C1", "C2", "不耐", "那你到底想说什么，别跟我绕圈子。"),
    L("S7", "C2", "C1", "分类", "第一类是触感型，摸着舒服抱着软。"),
    L("S8", "C1", "C2", "举证", "她抱了两天就不撒手，可它不会回话。"),
    L("S9", "C2", "C1", "分类", "第二类是预设反馈型，按一下响一声。"),
    L("S10", "C1", "C2", "恍然", "按多了她就不按了，每次都是同一句话。"),
    L("S11", "C2", "C1", "接住", "她早就知道下一句，惊喜用完就没了。"),
    L("S12", "C1", "C2", "追问", "那第三类呢，你说的是会聊天的那种？"),
    L("S13", "C1", "C2", "升级质疑", "那又怎么样，会说话的玩具多了去了。"),
    L("S14", "C2", "C1", "不急", "你先别急着下结论，先伸手摸一下。"),
    L("S15", "C1", "C2", "怀疑转意外", "头脸背三个地方，反应还真不一样啊。"),
    L("S16", "C1", "C2", "边做边说", "顺着摸它尾巴慢慢摇，逆着摸它扭头。"),
    L("S17", "C2", "C1", "点题", "同一只手两种反应，这不是装出来的。"),
    L("S18", "C1", "C2", "给依据", "它头和尾巴里，各有两组金属舵机。"),
    L("S19", "C1", "C2", "再质疑", "会动就够了吗，能聊天才算真本事吧。"),
    L("S20", "C2", "C1", "出题", "那你问它一句，看它怎么接你的话。"),
    L("S21", "C1", "C2", "抬杠", "它又没长脑子，能接出什么新花样来。"),
    L("S22", "C1", "C3", "试探", "你说说，恐龙到底为什么会灭绝呀？"),
    L("S23", "C3", "C1", "软糯童声的反问", "我先反问你，想不想先听火山的故事？"),
    L("S24", "C1", "C2", "服气", "它不照念答案，它反过来问，话就接上了。"),
    L("S25", "C1", "C2", "转变", "行，这一轮我认，它确实接得住话。"),
    L("S26", "C2", "C1", "确认", "它叫瓦露露，白色那只，它不替代你。"),
    L("S27", "C1", "C2", "认了", "是你不在的那十分钟有人接话，这句我认。"),
    L("S28", "C1", "C2", "惊讶", "它还记事，女儿说过怕黑它真记住了。"),
    L("S29", "C2", "C1", "补证", "第二天它自己提起，说讲个星星的事。"),
    L("S30", "C1", "C2", "柔软", "她愣了一下说你还记得啊，就这一下。"),
    L("S31", "C1", "C2", "问边界", "那它一直都能聊吗，不联网行不行。"),
    L("S32", "C2", "C1", "说清楚", "不联网摸和动都在，只有聊天要联网。"),
    L("S33", "C1", "C2", "认可", "这点你倒是说清楚了，边界不说清才失望。"),
    L("S34", "C1", "camera", "决定并引导", "想让孩子有人接话的，点下面自己看看。"),
    L("S35", "C2", "C1", "提醒", "她还在跟它讲月亮上的事，就让她讲完。"),
    L("S36", "C1", "camera", "释然收尾", "我先去喝杯热水，这次我没打断她。"),
]
P3_SHOTS = [
    SH(1, 5, "中景", "a medium view", LOCK_MA + "L3 中景平视，妈妈在右侧沙发沿坐着、右手朝画面左后方的墙角一摊，外星人左侧站定抱臂", "固定", ["S1", "S2", "S3"], "室内底噪、低频拨弦", "C2"),
    SH(2, 5, "近景", "a medium close view", LOCK_MA + "L3 中景平视，妈妈双手把白色毛绒猫抱到胸前压了一下，外星人左侧掌心朝上摊开", "固定转轻微推近", ["S4", "S5", "S6"], "绒毛挤压声、拨弦", "C2"),
    SH(3, 5, "近景→特写→近景", "a medium close view", LOCK_MA + "刀1 L3 中景平视，外星人左侧、妈妈右侧，嘴部完整入画；刀2 切 L2 裸手微距（妈妈脸不入画、画外音），掌心顺摸猫头→猫头抬起，灰尾在画面下缘慢摆；刀3 切回两人近景，外星人说话嘴部完整入画", "固定→俯拍→固定", ["S7", "S8", "S9"], "绒毛摩擦、轻微舵机声", "C1"),
    SH(4, 5, "近景", "a medium close view", LOCK_MA + "L3 中景平视，妈妈右手食指在猫背上轻点两下再收回，外星人左侧摇头，两人同框", "固定", ["S10", "S11", "S12"], "一声软喵、拨弦", "C2"),
    SH(5, 5, "近景", "a medium close view", LOCK_MA + "L3 中景平视，妈妈把猫往茶几上一放、双手抱臂往后靠，外星人左侧右手掌心贴住猫头顶", "固定转轻微右移", ["S13", "S14", "S15"], "绒面轻碰木面、拨弦转弱", "C2"),
    SH(6, 5, "近景→特写→近景", "a medium close view", LOCK_MA + "刀1 L3 中景平视，妈妈右侧、外星人左侧，嘴部完整入画；刀2 切 L2 裸手微距（妈妈脸不入画、画外音），右手顺毛流摸猫背→灰尾慢摆，手背逆毛流一刮→猫头由舵机扭向另一侧；刀3 切回两人近景，妈妈说话嘴部完整入画", "固定→俯拍环绕四分之一圈→固定", ["S16", "S17", "S18"], "绒毛摩擦、舵机声、一声软喵", "C2"),
    SH(7, 5, "近景", "a medium close view", LOCK_MA + "L3 中景平视，妈妈右手扶猫背、左手摊开做质问状，外星人左侧竖一根手指", "固定", ["S19", "S20", "S21"], "室内底噪、拨弦", "C2"),
    SH(8, 5, "近景", "a medium close view", LOCK_MA + "L3 中景平视，妈妈双手捧猫放在茶几上、猫头朝向她，她侧耳倾听后嘴角上扬，外星人左侧抱臂", "固定转轻微左移", ["S22", "S23", "S24"], "童声合成器音色从猫体内传出", "C1"),
    SH(9, 5, "近景", "a medium close view", LOCK_MA + "L5 容器转成品，妈妈把猫从茶几托起抱到胸前、约占画面四成，猫头由舵机抬起朝向她，外星人左侧点头", "缓慢推近", ["S25", "S26", "S27"], "拨弦回升、一声软喵", "C2"),
    SH(10, 5, "近景", "a medium close view", LOCK_MA + "L3 中景平视，妈妈左手扶猫背、右手竖一根手指，猫尾在画面下缘慢摆，外星人左侧摊掌", "固定", ["S28", "S29", "S30"], "室内底噪、拨弦", "C2"),
    SH(11, 5, "近景", "a medium close view", LOCK_MA + "L3 中景平视，外星人左侧摊开双掌做说明状，妈妈右手扶猫背、左手点头，两人同框", "固定", ["S31", "S32", "S33"], "拨弦", "C2"),
    SH(12, 5, "中景", "a medium view", LOCK_MA + "L3 中景平视，妈妈把猫抱回胸前、右手端起热水杯举到齐胸、热气可见，外星人左侧侧身让出中线", "缓慢拉远", ["S34", "S35", "S36"], "杯底轻碰木面、拨弦收束", "C2"),
]

FILMS = [
    dict(key="P1", name="瞒着老公买的", dur=30, ratio="9:16", platform="douyin",
         model="minimax-h3", chars=[("C1", "妈妈", MOM), ("C3", "瓦露露", WALULU)], scene=SCENE1,
         lines=P1_LINES, shots=P1_SHOTS, lock=LOCK_M,
         bench=["7706368654794837929", "QC-NT-06", "QC-NT-01"],
         formula="妈妈自主决策钩子 → 痛点具体化 → 触摸实证 → 对话实证 → 记忆与边界 → 关系型CTA",
         hook="瞒着老公，我给女儿买了只会说话的猫。",
         cta="想让孩子有人接话的，点下面看看。",
         anchors="妈妈右手掌心贴猫头顶，手背逆毛流刮背；猫头与灰尾的动作跟着手的接触点走；热水杯始终在浅木茶几右侧，热气随左侧窗光偏右；影子落在茶几右下方。",
         refs=["R1_mom_turnaround.jpg", "R3_walulu_turnaround.jpg"],
         perf="妈妈全程对镜头说话，像在跟另一个妈妈分享；情绪走向＝压低声音的得意→愧疚→亲手验证的专注→惊喜→坦诚→释然；摸猫的手部接触点与猫头/灰尾动作同一镜完成。"),
    dict(key="P2", name="它接得住", dur=30, ratio="9:16", platform="douyin",
         model="minimax-h3", chars=[("C1", "妈妈", MOM), ("C2", "外星人科普者", ALIEN), ("C3", "瓦露露", WALULU)],
         scene=SCENE23, lines=P2_LINES, shots=P2_SHOTS, lock=LOCK_MA,
         bench=["JC-V2-01", "JC-AI-03"],
         formula="悬念反问钩子 → 卖点验证 → 轻剧情互动 → 效果验证 → 边界与记忆 → 转化引导",
         hook="能接住孩子每一句话的毛绒，你见过吗？",
         cta="点下面自己看看，我先去陪她听火山。",
         anchors="妈妈在画面右侧、外星人在左侧，白色毛绒猫始终在两人之间的浅木茶几上；猫头朝向说话的人；热水杯在茶几右侧，热气随左侧窗光偏右。",
         refs=["R1_mom_turnaround.jpg", "R2_alien_turnaround.jpg", "R3_walulu_turnaround.jpg"],
         perf="外星人提问与点破时掌心朝上、眉头微抬；妈妈从将信将疑到亲手验证再到服气；两人说话时看向对方，嘴部完整入画；情绪走向＝质疑→验证→惊讶→认可→释然。"),
    dict(key="P3", name="毛绒凭什么", dur=60, ratio="9:16", platform="douyin",
         model="minimax-h3", chars=[("C1", "妈妈", MOM), ("C2", "外星人科普者", ALIEN), ("C3", "瓦露露", WALULU)],
         scene=SCENE23, lines=P3_LINES, shots=P3_SHOTS, lock=LOCK_MA,
         bench=["7708668339043749147", "7706186190520601891"],
         formula="类比反差炸钩子 → 归因 → 三类对照 → 质疑升级 → 触摸实证 → 对话实证 → 产品介入反转 → 记忆 → 边界 → 关系型CTA",
         hook="我买过七只毛绒，最后全在墙角吃灰。",
         cta="那我要一只，点下面我自己去看看。",
         anchors="妈妈在画面右侧、外星人在左侧，白色毛绒猫始终在两人之间的浅木茶几上；顺摸与逆摸的手部接触点必须与猫头/灰尾动作同镜；热水杯在茶几右侧，热气随左侧窗光偏右。",
         refs=["R1_mom_turnaround.jpg", "R2_alien_turnaround.jpg", "R3_walulu_turnaround.jpg"],
         perf="妈妈是怀疑者，情绪弧线七档＝不服气→反驳→不耐→升级质疑→抬杠→愣住→认了→释然；外星人是科普者，先认可再推进，不贬损普通毛绒；两人说话时看向对方，嘴部完整入画。"),
]


def cn_len(s):
    return len([c for c in s if not c.isspace()])


def stats(f):
    total = sum(cn_len(l["text"]) for l in f["lines"])
    return dict(lines=len(f["lines"]), chars=total, dur=f["dur"],
                speed=round(total / f["dur"], 2),
                min_chars=f["dur"] * 10, suggest=f["dur"] * 11,
                max_line=max(cn_len(l["text"]) for l in f["lines"]),
                shots=len(f["shots"]),
                shot_durs=[s["duration_sec"] for s in f["shots"]],
                per_shot_chars=[sum(cn_len(next(x["text"] for x in f["lines"] if x["id"] == i))
                                    for i in s["voiceover_ids"]) for s in f["shots"]])


# ---------------------------------------------------------------- 形态A
def form_a(f):
    st = stats(f)
    who = "、".join("%s %s" % (cid, nm) for cid, nm, _ap in f["chars"])
    lines = []
    for l in f["lines"]:
        v = {"C1": VM, "C2": VA, "C3": VT}[l["speaker"]]
        addr = "→ 镜头" if l["address"] == "camera" else "→ " + l["address"]
        lines.append("%s｜%s %s｜%s｜语气 %s" % (l["id"], l["speaker"], addr, v, l["mood"]))
        lines.append('口播文案："%s"' % l["text"])
    shots = []
    for s in f["shots"]:
        shots.append("镜%d｜%ds｜%s｜画面：%s｜运镜：%s，主体始终清晰、画面连贯｜口播：%s｜音效：%s｜转场：%s｜视线：%s" % (
            s["no"], s["duration_sec"], s["shot_size"], s["visual"], s["camera"],
            "、".join(s["voiceover_ids"]), s["sfx"], s["transition"],
            "→ 镜头" if s["gaze"] == "camera" else ("→ " + s["gaze"] if s["gaze"] != "none" else "无人物视线")))
    lock = ("人物：%s。产品：%s。场景与光：%s。每镜画面开头带一句锁定串。" % (
        "；".join(nm + "＝" + ap for _, nm, ap in f["chars"]), WALULU, f["scene"]))
    return "\n".join([
        "【任务】生成一条 %d 秒竖屏 9:16 带货短视频，投放抖音千川，目标模型 MiniMax H3。" % f["dur"],
        "【场景/背景】" + f["scene"],
        "【人物角色】" + who + "。" + "；".join(ap for _, _, ap in f["chars"]),
        "【口播文案】共 %d 句，只有引号内的字要念，\"口播文案：\"是标签不发音" % st["lines"],
        *lines,
        "【分镜拆解】",
        *shots,
        "【节奏】语速 10 字/秒以上（约 %s 字/秒）；本片 %d 秒至少 %d 字，实际 %d 字；句子一口气能读完，句间留半拍。" % (
            st["speed"], f["dur"], st["min_chars"], st["chars"]),
        "【表演】" + f["perf"],
        "【口齿与发声】每个字的字头字尾都发全，不吞尾音、不连读成团、不含糊带过；唇形完整——说话时脸正对镜头或对话对象，嘴部完整入画，不被手、产品、头发遮挡；音量与语速前后一致，句尾不收小；标点处真的停，句子之间留半拍；不用垫字。整片保持 10 字/秒以上的推进速度，气口只留半拍，不拖长。",
        "【一致性锁定｜全片不变】" + lock,
        "【物理支点】" + f["anchors"],
        "【CTA】口播落到「%s」，结尾回到这句。" % f["cta"],
        "【画面文字】画面只有人与物，干净。",
        "【负面提示词】画面撕裂、人物变形、多手多指、文字乱码。",
    ])


# ---------------------------------------------------------------- 形态B
def form_b(f):
    st = stats(f)
    return {
        "title": "Walulu《%s》｜%s" % (f["name"], f["formula"]),
        "platform": f["platform"],
        "video_model": f["model"],
        "total_duration_sec": f["dur"],
        "aspect_ratio": f["ratio"],
        "chars_per_sec": st["speed"],
        "voiceover_chars": st["chars"],
        "speech_clarity": "字字发全、唇形完整不被遮挡、句尾不收小、句间留半拍",
        "consistency_lock": {
            "character": "；".join(nm + "＝" + ap for _, nm, ap in f["chars"]),
            "wardrobe": "妈妈米白罗纹针织衫＋灰棕西装裤＋棕色平底鞋，无配饰；外星人贴身浅灰连体服，全片同一套",
            "product": WALULU,
            "scene_light": f["scene"],
        },
        "scene": {
            "setting": "内景·城市公寓客厅",
            "time": "工作日下午四点",
            "environment": "浅木茶几、米灰布艺沙发、落地窗、合上的笔记本电脑、一杯冒热气的水",
            "lighting": "落地窗在画面左侧，暖白侧光斜入",
            "palette": "米白＋浅木主色，灰粉与银灰点缀，画面四色以内",
            "props": ["白色毛绒AI伙伴瓦露露", "浅木茶几", "热水杯", "米灰布艺沙发"],
            "composition": "竖屏9:16，人物在画面上三分之一，产品在中下三分之一，背景虚化",
        },
        "characters": [
            {"id": cid, "name": nm, "appearance": ap,
             "continuity": "同一张脸、同一发型、同一套衣服、同一侧光、同一只瓦露露"}
            for cid, nm, ap in f["chars"]
        ],
        "voiceover": [
            {"id": l["id"], "speaker": l["speaker"],
             "address": "camera" if l["address"] == "camera" else l["address"],
             "text": l["text"],
             "tone": {"C1": "温和偏哑的成年女声", "C2": "清亮平稳的中性声",
                      "C3": "软糯童声合成器音色（从绒体扬声器传出）"}[l["speaker"]],
             "mood": l["mood"], "speed": "10_chars_per_sec"}
            for l in f["lines"]
        ],
        "shots": [
            {"no": s["no"], "duration_sec": s["duration_sec"], "shot_size": s["shot_size"],
             "visual": s["visual"], "camera": s["camera"] + "，主体始终清晰、画面连贯",
             "voiceover_ids": s["voiceover_ids"], "sfx": s["sfx"],
             "transition": "cut", "gaze": s["gaze"]}
            for s in f["shots"]
        ],
        "physical_anchors": f["anchors"],
        "negative_prompt": "画面撕裂、人物变形、多手多指、文字乱码",
    }


# ---------------------------------------------------------------- H3 单元
GUARD_BASE = ("The white plush toy keeps a soft closed face with black button eyes and a tiny pink "
              "nose; its head and gray fluffy tail move only through small smooth internal servo "
              "motion; the plush body stays soft and settled; its voice comes from a body speaker "
              "as a soft childlike synthetic tone. ")
GUARD = {
    # P1 v2：交互形态锁换成 asset_lib.MOTION_LOCK（只允许头小幅抬/转＋尾慢摆，
    # 身体保持 loaf、面部永远闭合、产品不自行位移）
    "P1": (AL.MOTION_LOCK +
           " Exactly one white plush toy and exactly one woman in frame."),
    "P2": GUARD_BASE + "Exactly one white plush toy, exactly one woman and exactly one "
                       "silver-gray alien in frame.",
    "P3": GUARD_BASE + "Exactly one white plush toy, exactly one woman and exactly one "
                       "silver-gray alien in frame.",
}

# 复杂动作镜（顺摸/逆摸两种反应）按 H3 硬规则③不与在画口型同镜：
# 该镜改为项目 U08-Shot5 同款「画外音，唇不可见」写法。
VO_SHOTS = {("P1", 3), ("P2", 2), ("P3", 3), ("P3", 6)}
# 刀2（微距画外音镜）的实际动作描述；刀1 只留人物说话构图
VO_ACTION = {
    ("P1", 3): "her right palm strokes down over the cat's head and the head lifts toward her "
               "through internal servo motion; the back of her hand brushes against the fur "
               "grain on its back and the head turns away, the gray tail swaying slowly",
    ("P2", 2): "her right palm strokes the cat's head and the head lifts toward her through "
               "servo motion; her hand moves to its back and the gray tail sways slowly; the "
               "back of her hand brushes against the fur grain and the head turns away",
    ("P3", 3): "her right palm strokes the cat's head and the head lifts through servo motion, "
               "the gray tail swaying slowly at the lower edge of frame",
    ("P3", 6): "her right hand strokes along the fur grain on the cat's back and the gray tail "
               "sways slowly; the back of her hand brushes against the grain and the head turns "
               "away through servo motion",
}
VO_HEAD = {
    ("P1", 3): "L3 medium eye-level shot, the woman's face in the upper third facing the camera, "
               "her right hand resting on the cat's head on her lap",
    ("P2", 2): "L3 medium eye-level shot, the alien at the left and the woman at the right, her "
               "right hand resting on the cat's head on the coffee table",
    ("P3", 3): "L3 medium eye-level shot, the alien at the left and the woman at the right, her "
               "right hand resting on the cat's head on the coffee table",
    ("P3", 6): "L3 medium eye-level shot, the alien at the left and the woman at the right, her "
               "right hand resting on the cat's back on the coffee table",
}

# ---- 2026-12-09 P1 v2：接入 asset_lib 的四把锁（真实感／角色／产品形态／交互形态）
#      替换掉首轮造成 AI 感的四处根因：
#        ① STYLE 的 "Cinematic" → 手机随手拍
#        ② EMOTE 的夸张小品表演 → 克制对话表演＋真实皮肤纹理
#        ③ PROPS 只写 "soft round body" → 锁四肢/眼径材质/灰斑面积/绒长
#        ④ SCENE 样板间 → 真实住家生活痕迹
STYLE_EN = AL.REALISM_STYLE
CHARS_EN = {
    # 2026-12-10：B 版撤掉妈妈侧面参考图（产品权重稀释根因），改用单图人物锁
    "P1": AL.ASSETS_DEF["ROLE-MOM-30"]["lock_solo"],
    "P2": ("Use R1 to preserve the adult Chinese woman's exact facial features, hairstyle, makeup "
           "and clothing: a woman around thirty-four with an oval face, inner-double eyelids, fair "
           "skin, light makeup, dark hair in a low ponytail with two soft face-framing strands, "
           "wearing a cream ribbed knit sweater, taupe-brown tailored trousers and brown flat shoes. "
           "Use R2 to preserve the silver-gray humanoid alien's exact body proportions, skin tone, "
           "head-fin shape, large dark eyes and clothing: tall, slender, androgynous adult male "
           "presence, fitted pale-gray one-piece suit. Preserve these details in every shot."),
}
CHARS_EN["P3"] = CHARS_EN["P2"]
# H3 规则①：不登场的参考图不喂、文本也不提标号。P2/P3 只喂 R1/R2/R3，
# 所以这里不能出现 R4/R5；场景图只在 P1B 真正喂进来（R4），由 h3_units 现加前缀。
PROPS_EN = AL.PRODUCT_LOCK
SCENE_EN = ("the same ordinary lived-in apartment living room in every shot: "
            "a light wood coffee table, a gray fabric sofa, a window on the left side of the frame, "
            "a low wood TV cabinet with a trailing potted plant. " + AL.REALISM_SCENE)
FRAME_EN = ("Frame for vertical 9:16 portrait the way a person actually holds a phone: keep the "
            "speaking person's eyeline near the upper third, the plush toy in the lower middle "
            "third, the background stays readable rather than melted away, the horizon may sit a "
            "degree or two off level, and leave the bottom fifth of the frame as uncluttered "
            "negative space reserved for subtitles added later. Render no text, captions, "
            "watermarks, or subtitle bars anywhere in the image.")

# ---- 以下模块顺序与措辞严格对齐 .comfy/prompts.py 的 build()：
#      integrated_multimodal_description: [Shot 1] STYLE CHARS PROPS SCENE FRAME
#      SPEAKERS EMOTE shot1 GUARD  →  [Shot N] …  →  overall_soundscape  →  non_diegetic_music
SPEAKERS_EN = {
    "P1": ("Two voices appear: (S1) the woman, an adult Chinese female voice around thirty-two, "
           "warm and slightly husky, with audible tiredness in the opening confession and a "
           "relieved softness later, natural conversational delivery, never declamatory; "
           "(S3) the white plush toy, a soft childlike synthetic voice from a body speaker, "
           "clear, gentle and calm, at conversational volume."),
    "P2": ("Three voices appear: (S1) the woman, an adult Chinese female voice around thirty-four, "
           "warm and slightly husky, doubtful at first and convinced later, natural conversational "
           "delivery, never declamatory; (S2) the alien, a clear steady androgynous adult voice "
           "with a sharp provocative edge in his challenges and a deadpan playfulness in his "
           "teases, no reverb; (S3) the white plush toy, a soft childlike synthetic voice from a "
           "body speaker, clear, gentle and calm, at conversational volume."),
}
SPEAKERS_EN["P3"] = SPEAKERS_EN["P2"]

EMOTE_EN = (AL.REALISM_SKIN +
            " Her gestures stay small and everyday: a hand resting on the toy, one finger raised, "
            "palms opened halfway; she shifts her weight, glances down at the toy and back to the "
            "lens, swallows between sentences. The spoken Mandarin lines keep their exact wording.")

# 通用禁入（沿用项目 GUARD：孩子只存在于大人口中；旧毛绒受尊重）
GUARD_COMMON = (
    "No children, no child figures, no child voices, and no child-product interaction appear at "
    "any point; the child exists only through what the adults say. No on-screen text, no screens, "
    "no app interfaces. Ordinary plush toys are treated with respect: they are good to hold and "
    "emotionally valuable, never mocked, never shown as forgotten or inferior. ")


# ================================================================ P1 双版本
# 火娃 2026-12-09 21:11 裁定：两版都要，各自改各自的问题。
#   P1A＝首轮基线（电影感／34岁妈妈／样板间／夸张表演），**只修 U01/U06 抱姿镜的产品形象**。
#        宫格标注框住 t=0/2/4 与 t=26/28/30，其余四个单元原样复用首轮输出。
#   P1B＝真实感基线（手机随手拍／30出头／真实住家／克制表演），**产品形态回退到首轮**。
#        宫格标注框住 t=0–8/12/20/22/24/28/30，六单元全重做。
#
# 关键教训（勿回退）：首轮产品形态本来是好的，基准图就是 R3_walulu_turnaround.jpg。
# 我上一轮加的 PRODUCT_LOCK（seamless loaf / flat underside / 眼径1/6 / 哑光）
# 再叠一张 PROD-WALULU_face_macro.jpg 垫图，把猫压成了无脸白团 —— 这是**过度约束**。
# 因此 P1B 的 PROPS 直接用首轮原文，微距垫图从链路彻底移除。
V1_STYLE = ("Cinematic live-action, vertical 9:16 portrait, photorealistic, warm-cool contrast, "
            "soft window light from the left.")
V1_CHARS_P1 = (
    "Use R1 to preserve the adult Chinese woman's exact facial features, hairstyle, makeup "
    "and clothing: a woman around thirty-four with an oval face, inner-double eyelids, fair "
    "skin, light makeup, dark hair in a low ponytail with two soft face-framing strands, "
    "wearing a cream ribbed knit sweater, taupe-brown tailored trousers and brown flat shoes. "
    "Preserve these details in every shot.")
V1_PROPS = ("Use R3 to preserve the exact appearance of the white plush AI companion toy: a soft "
            "round white plush body with small pointed ears, a gray patch around one eye, a gray "
            "fluffy tail, black button eyes and a tiny pink nose. Preserve this product identity "
            "in every shot.")
V1_SCENE = ("Interior, a city apartment living room on a weekday at four in the afternoon: a pale "
            "wood coffee table, a gray-beige fabric sofa, a floor-to-ceiling window on the left "
            "side of the frame, warm white side light slanting in, cream and pale wood palette "
            "with gray-pink accents; a cup of hot water with visible steam on the table; "
            "background softly blurred.")
V1_FRAME = ("Frame for vertical 9:16 portrait: keep the speaking person's eyeline on the upper "
            "third line, the plush toy in the lower middle third, shallow depth of field, no more "
            "than four colors in frame, and leave the bottom fifth of the frame as uncluttered "
            "negative space reserved for subtitles added later. Render no text, captions, "
            "watermarks, or subtitle bars anywhere in the image.")
V1_EMOTE = ("Perform every beat with exaggerated sketch-comedy energy: raised brows, widened "
            "eyes, open-mouthed gasps, sharp drawn-in breaths, big shrugs, sweeping palm "
            "gestures, finger counting, sudden freeze-frame leans toward the other character; "
            "each reaction lands hard and fast in one beat, never subtle, never flat, while the "
            "spoken Mandarin lines keep their exact wording.")
V1_GUARD_P1 = GUARD_BASE + "Exactly one white plush toy and exactly one woman in frame."

# 抱姿修正：纯正向计数（H3 硬规则②，否定句名词会被画出，不能写 "no legs"）。
# 只声明「唯一凸起物是两只耳朵和一条尾巴」，并让猫脸朝向镜头。
HELD_FIX = (" The plush body is one continuous rounded shape whose only protrusions are exactly "
            "two small pointed ears and one gray fluffy tail; it is cradled lying across her "
            "forearms with its face turned toward the camera, the gray eye patch and both black "
            "button eyes clearly readable.")
# 抱姿镜号（P1）：U01 托在胸前、U02 放到膝上、U06 抱回胸前
HELD_SHOTS = {1, 2, 6}

# 膝上趴姿修正（P1B-U05）：首轮英文写「the gray tail swaying at the lower edge of
# frame」且没指定猫的位置，H3 就把猫竖抱、把灰尾画成垂到画面下缘的长条（读成一条腿）。
# 改成纯正向计数：猫平趴膝上成 loaf，尾巴短且贴在自己身体后侧。A 版不动。
LAP_FIX = (" The cat rests as one continuous rounded loaf on her lap, its only protrusions "
           "are exactly two small pointed ears and one short gray fluffy tail lying along "
           "its own body, its face turned toward the camera with the gray eye patch and "
           "both black button eyes clearly readable.")
LAP_SHOTS = {5}
# B 版台词措辞修正（2026-12-10）：U03 第二句跨 seed 被 H3 连读压字
# （whisper small/medium＋第三引擎一致听缺「背」、把「慢慢摇」压成「妈摇」；
#  加停顿标点无效，H3 忽略句中标点）。改用不易压字的「尾巴摇起来」，
# 卖点（顺摸尾摇／逆摸扭头）与汉字数不变；A 版保持首轮原文不动。
B_SPOKEN = {("P1", 3): {"S8": "顺着摸背，尾巴摇起来；逆着摸，它扭头。"}}


def line_text(fkey, no, l):
    """B 版对个别句做停顿标点覆盖；其余一律原文。"""
    if VARIANT == "B" and fkey == "P1":
        return B_SPOKEN.get((fkey, no), {}).get(l["id"], l["text"])
    return l["text"]

# P1B 的触摸微距改为侧向机位：首轮俯拍只拍到背，成片是一团无脸白绒（火娃标注 t=12）。
B_MACRO_SIZE = ("a side-angle macro close-up of the woman's right hand and the white plush toy, "
                "her face out of frame but the cat's face staying fully visible in the same "
                "frame, its gray eye patch, both black button eyes and pink nose readable: ")
B_MACRO_CAM = "static side-angle macro at the toy's eye level"

# B 版 U06：首轮收尾动作是「端起热水杯」，杯子正是火娃框掉的不合理物件。
# 改成纯抱姿收尾（与 HELD_FIX 同口径），音效里的杯底磕桌声一并去掉。
# A 版保持首轮原样，不受影响。
B_ACTION = {
    ("P1", 6): (
        "L3 medium eye-level shot, the woman gathers the white plush cat back across "
        "her forearms and holds it against her chest, the cat's face turned toward the "
        "camera, her face in the upper third, she glances down at it then back to the lens",
        "faint room tone, the piano resolving"),
    ("P1", 5): (
        "L3 medium eye-level shot, the white plush cat rests as a rounded loaf on the "
        "woman's lap while her left hand rests on its back and her right index finger "
        "rises, then both palms open in explanation, her face in the upper third facing "
        "the camera, the cat's face turned toward the lens",
        "faint room tone, the piano returning"),
}
# 中文分镜同口径覆盖（报告页用）。A 版仍渲染首轮原文，B 版渲染这里。
B_ZH = {
    ("P1", 6): dict(
        visual=LOCK_M + "L3 中景平视，妈妈把白猫横托回前臂抱在胸前，猫脸正对镜头，"
                        "脸在画面上三分之一，她低头看猫一眼再回到镜头",
        sfx="室内底噪、钢琴收束"),
    ("P1", 5): dict(
        visual=LOCK_M + "L3 中景平视，白猫平趴在妈妈膝上成面包状，左手扶猫背、右手竖起一根手指，"
                        "随后摊开双掌做说明状，脸在画面上三分之一正对镜头；"
                        "灰尾短且贴在猫自己身体后侧，猫脸朝向镜头",
        sfx="室内底噪、钢琴回归"),
}
# B 版场景道具清单：热水杯已按火娃裁定移除，台面只留遥控器与信件。
B_SCENE_PROPS = ["白色毛绒AI伙伴瓦露露", "浅木茶几", "米灰布艺沙发",
                 "黑色遥控器", "一叠白色信件", "叠毯", "绿植电视柜", "墙上儿童画"]
B_SCENE_ENV = ("浅木茶几（台面只有黑色遥控器与一叠白色信件，其余是裸木）、米灰布艺沙发、"
               "左侧落地窗、矮木电视柜上一盆垂吊绿植、墙上贴着儿童画；"
               "沙发背后是素色奶油乳胶漆墙面，地面是裸木地板")

PACKS = {
    "A": dict(style=V1_STYLE, chars=V1_CHARS_P1, props=V1_PROPS, scene=V1_SCENE,
              frame=V1_FRAME, emote=V1_EMOTE, guard=V1_GUARD_P1),
    # 2026-12-10：B 版不再喂场景照片（产品权重稀释根因），场景靠正向计数文字成立，
    # 与 A 版同口径；R4 槽位留给抱姿实拍图，故 SCENE 不得点名 R4。
    "B": dict(style=STYLE_EN, chars=CHARS_EN["P1"], props=V1_PROPS,
              scene=SCENE_EN, frame=FRAME_EN, emote=EMOTE_EN,
              guard=GUARD_BASE + "Exactly one white plush toy and exactly one woman in frame."),
}
VARIANT = "B"


def set_variant(v):
    global VARIANT
    VARIANT = v.upper()
    assert VARIANT in PACKS, "未知版本 %s" % v
    return VARIANT


def h3_units(f):
    """每个 5s 分镜＝一个 H3 生成单元；单元内按台词拆 3 个 [Shot]，一镜一人一句。"""
    units = []
    t = 0.0
    # P1 走双版本；P2/P3 仍用原模块（不受 variant 影响）
    is_p1 = f["key"] == "P1"
    P = PACKS[VARIANT] if is_p1 else dict(
        style=STYLE_EN, chars=CHARS_EN[f["key"]], props=PROPS_EN, scene=SCENE_EN,
        frame=FRAME_EN, emote=EMOTE_EN, guard=GUARD[f["key"]])
    suffix = VARIANT if is_p1 else ""
    for s in f["shots"]:
        ids = s["voiceover_ids"]
        n = len(ids)
        seg = s["duration_sec"] / n
        shots = []
        for k, sid in enumerate(ids):
            l = next(x for x in f["lines"] if x["id"] == sid)
            if l["speaker"] == "C1":
                spk = "the woman in the cream ribbed knit sweater"
                addr = ("to the camera" if l["address"] == "camera"
                        else ("to the white plush toy on the table"
                              if l["address"] == "C3" else "to the silver-gray alien beside her"))
            elif l["speaker"] == "C3":
                spk = "the white plush toy on the table, its voice from a body speaker"
                addr = "to the woman in the cream ribbed knit sweater"
            else:
                spk = "the silver-gray alien"
                addr = "to the woman in the cream ribbed knit sweater"
            ts = k * seg          # 单元内相对时码，H3 每个单元从 00:00.000 起算
            size_en = s["shot_size_en"]
            cam_en = s["camera_en"]
            vo_mode = (f["key"], s["no"]) in VO_SHOTS and k == 1

            # 说话动作措辞：严格沿用项目 prompts.py 的三种写法
            if l["speaker"] == "C3":
                size_en = ("a close-up of the white plush toy's soft closed face alone on the "
                           "pale wood table")
                cam_en = "static, the toy's head lifting slightly toward the woman off-frame"
                act = ("The white plush toy on the table answers %s in its soft childlike "
                       "synthetic voice from a body speaker, its plush face staying soft and "
                       "closed exactly as in R3, without any mouth movement: " % addr)
            elif vo_mode:
                # 复杂动作镜：画外音，唇不可见（项目 U08-Shot5 写法）
                if is_p1 and VARIANT == "B":
                    size_en = B_MACRO_SIZE + VO_ACTION[(f["key"], s["no"])]
                    cam_en = B_MACRO_CAM
                else:
                    size_en = ("a bare-hand macro close-up of the woman's hand and the white plush "
                               "toy, her face out of frame: " + VO_ACTION[(f["key"], s["no"])])
                    cam_en = "top-down then a quarter-circle orbit"
                act = ("The woman (S1) says %s in an off-screen voiceover, her lips not "
                       "visible: " % addr)
            elif l["speaker"] == "C1":
                act = ("The woman in the cream ribbed knit sweater speaks %s in her own adult "
                       "voice, her lips moving in sync with the Mandarin, mouth fully "
                       "visible and unobstructed: " % addr)
            else:
                act = ("The silver-gray alien speaks %s with his lips moving clearly in sync "
                       "with the Mandarin, mouth fully visible and unobstructed: " % addr)

            visual_en = s["visual_en"]
            if is_p1 and VARIANT == "B" and (f["key"], s["no"]) in B_ACTION:
                visual_en = B_ACTION[(f["key"], s["no"])][0]
            if (f["key"], s["no"]) in VO_HEAD and k == 0:
                visual_en = VO_HEAD[(f["key"], s["no"])]
                cam_en = "static"
            elif (f["key"], s["no"]) in VO_HEAD and k == n - 1:
                visual_en = VO_HEAD[(f["key"], s["no"])]
                cam_en = "static"

            line = "<d>[Mandarin Chinese] %s</d>" % line_text(f["key"], s["no"], l)
            # 抱姿产品修正：A 版只打在 U01/U06（火娃标注的两个镜），B 版打全部抱姿镜
            held = is_p1 and (s["no"] in ({1, 6} if VARIANT == "A" else HELD_SHOTS))
            props = P["props"] + (HELD_FIX if held else "")
            # B 版 U05：膝上趴姿正向计数（修「灰尾垂成一条腿」）
            if is_p1 and VARIANT == "B" and s["no"] in LAP_SHOTS:
                props += LAP_FIX
            # B 版抱姿镜喂了 R4＝抱姿实拍图，按 H3 规则①点名它（A 版保持首轮原文不动）
            if held and is_p1 and VARIANT == "B":
                props += (" Use R4 as the reference for this same toy cradled lying across "
                          "her forearms, its short gray fluffy tail resting along its own body.")
            if k == 0:
                body = ("integrated_multimodal_description: [Shot 1] %s %s %s %s %s %s %s "
                        "%s %s, %s. %s%s %s" % (
                            P["style"], P["chars"], props, P["scene"], P["frame"],
                            SPEAKERS_EN[f["key"]], P["emote"],
                            visual_en, size_en, cam_en, act, line,
                            GUARD_COMMON + P["guard"]))
            else:
                body = ("[Shot %d] At 00:%06.3f, the camera cuts to %s, %s. %s%s" % (
                    k + 1, ts, size_en, cam_en, act, line))
                if s["no"] == f["shots"][-1]["no"] and k == n - 1:
                    body += " The camera holds a static shot for the final second."
            shots.append(body)
        spoken = [line_text(f["key"], s["no"], next(x for x in f["lines"] if x["id"] == i))
                  for i in ids]
        sfx_en = s["sfx_en"]
        if is_p1 and VARIANT == "B" and (f["key"], s["no"]) in B_ACTION:
            sfx_en = B_ACTION[(f["key"], s["no"])][1]
        soundscape = ("Quiet room tone of an apartment continues underneath throughout, faint "
                      "street hum beyond the window, " + sfx_en + ". Spoken Mandarin lines "
                      "in order, each delivered complete and clear by the character named in "
                      "that shot, with a half-beat pause between lines: "
                      + " | ".join('"%s"' % x for x in spoken)
                      + ". No voices other than those %d lines." % len(spoken))
        # 按本镜产品实际姿态装配参考图槽位（P1 v2）；其余片沿用原 refs
        rk, rf = AL.unit_refs(f["key"], s["no"], VARIANT if is_p1 else None)
        units.append(dict(unit_id="%s%s-U%02d" % (f["key"], suffix, s["no"]),
                          duration=s["duration_sec"], start=round(t, 3),
                          end=round(t + s["duration_sec"], 3),
                          chars=sum(cn_len(x) for x in spoken),
                          prompt="\n\n".join(shots) + "\n\noverall_soundscape: " + soundscape
                                 + "\n\nnon_diegetic_music: " + s["music_en"],
                          spoken=spoken,
                          refs=(list(rf.values()) if rf else f["refs"]),
                          ref_keys=rk, ref_files=rf))
        t += s["duration_sec"]
    return units


# 英文画面/运镜/音效/配乐（H3 提示词用）
EN = {
    "P1": [
        ("L3 medium eye-level shot, the woman sits on the sofa edge holding the white plush cat against her chest with both hands, her face in the upper third, the cat's face toward the camera",
         "static then a slow push-in", "a soft piano motif, faint room tone", "warm gentle piano, light and unhurried"),
        ("L3 medium eye-level shot, the woman rests the cat on her lap and taps her own temple with her right index finger, brow slightly furrowed, gaze briefly leaving the camera then returning",
         "static", "faint room tone, the piano thinning out", "warm gentle piano, softer"),
        ("L3 medium eye-level shot tilted slightly down, the woman's face stays in the upper third facing the camera with her mouth fully visible, while in the lower half of the same frame her right palm strokes down over the cat's head and the head lifts toward her through internal servo motion; the back of her hand brushes against the fur grain on its back and the head turns away, the gray tail swaying slowly",
         "static slight high angle then a slow push-in", "fur brushing, a faint servo whir, one soft synthetic meow", "warm gentle piano, sparse"),
        ("L3 medium eye-level shot, the woman sets the cat on the coffee table with both hands, its head toward her, she tilts her ear as if listening then the corner of her mouth lifts",
         "static then a slight left drift", "a soft childlike synthetic voice from the toy's body speaker, distant kitchen water sound", "warm gentle piano, lifting"),
        ("L3 medium eye-level shot, the woman's left hand rests on the cat's back while her right index finger rises, then both palms open in explanation, the gray tail swaying at the lower edge of frame",
         "static", "faint room tone, the piano returning", "warm gentle piano, steady"),
        ("L3 medium eye-level shot, the woman gathers the cat back to her chest and lifts the cup of hot water from the table to chest height with her right hand, steam visible, her face in the upper third",
         "a slow pull-back", "the cup base touching wood lightly, the piano resolving", "warm gentle piano, resolving"),
    ],
    "P2": [
        ("L3 medium eye-level shot, the silver-gray alien stands on the left of frame with its right palm upturned pointing at the white plush cat on the coffee table, the woman sits on the sofa edge at the right turning her head toward it",
         "static", "a light plucked-string motif, faint room tone", "light plucked strings, curious"),
        ("L3 medium eye-level shot tilted slightly down, the woman's face in the upper third and the alien half-body at the left, both mouths fully visible while speaking, while in the lower half of the same frame the woman's right palm strokes the cat's head and the head lifts toward her through servo motion; her hand moves to its back and the gray tail sways slowly; the back of her hand brushes against the fur grain and the head turns away",
         "static slight high angle then a slow push-in", "fur brushing, a faint servo whir, one soft synthetic meow", "light plucked strings, sparse"),
        ("L3 medium eye-level shot, the woman sets the cat on the coffee table with both hands, its head toward her, the alien at the left listens with folded arms, the corner of the woman's mouth lifts",
         "static then a slight left drift", "a soft childlike synthetic voice from the toy's body speaker", "light plucked strings, warm"),
        ("L3 medium eye-level shot, the woman lifts the cup of hot water to chest height with her right hand, steam visible, the alien at the left nods slightly, both in frame",
         "static", "the cup base touching wood lightly, the strings lifting", "light plucked strings, lifting"),
        ("L3 medium eye-level shot, the alien at the left opens both palms in explanation, the woman's right hand rests on the cat's back and her left index finger rises, the gray tail swaying at the lower edge of frame",
         "static", "faint room tone, plucked strings", "light plucked strings, steady"),
        ("L3 medium eye-level shot, the woman gathers the cat to her chest and stands, the alien at the left turns aside to clear the center line, the woman's face in the upper third",
         "a slow pull-back", "plucked strings resolving", "light plucked strings, resolving"),
    ],
}
EN["P3"] = [
    ("L3 medium eye-level shot, the woman sits on the sofa edge at the right and gestures with her right hand toward the back-left corner of the room, the silver-gray alien stands at the left with folded arms",
     "static", "a low plucked-string motif, faint room tone", "low plucked strings, tense"),
    ("L3 medium eye-level shot, the woman presses the white plush cat to her chest with both hands, the alien at the left opens its palm upturned",
     "static then a slight push-in", "fur compressing softly, plucked strings", "low plucked strings, softening"),
    ("L3 medium eye-level shot tilted slightly down, the woman's face in the upper third and the alien half-body at the left, mouths fully visible while speaking, while in the lower half of the same frame her right palm strokes the cat's head and the head lifts, the gray tail swaying slowly at the lower edge of frame",
     "static slight high angle", "fur brushing, a faint servo whir", "low plucked strings, sparse"),
    ("L3 medium eye-level shot, the woman taps the cat's back twice with her right index finger then withdraws her hand, the alien at the left shakes its head, both in frame",
     "static", "one soft synthetic meow, plucked strings", "low plucked strings, steady"),
    ("L3 medium eye-level shot, the woman sets the cat on the coffee table and leans back with folded arms, the alien at the left rests its right palm on the cat's head",
     "static then a slight right drift", "plush touching wood lightly, the strings thinning", "low plucked strings, thinning"),
    ("L3 medium eye-level shot tilted slightly down, the woman's face in the upper third and the alien half-body at the left, mouths fully visible while speaking, while in the lower half of the same frame her right hand strokes along the fur grain on the cat's back and the gray tail sways slowly; the back of her hand brushes against the grain and the head turns away through servo motion",
     "static slight high angle then a slow push-in", "fur brushing, a servo whir, one soft synthetic meow", "low plucked strings, sparse"),
    ("L3 medium eye-level shot, the woman's right hand rests on the cat's back while her left palm opens in challenge, the alien at the left raises one finger",
     "static", "faint room tone, plucked strings", "low plucked strings, steady"),
    ("L3 medium eye-level shot, the woman sets the cat on the coffee table with both hands, its head toward her, she tilts her ear as if listening then the corner of her mouth lifts, the alien at the left with folded arms",
     "static then a slight left drift", "a soft childlike synthetic voice from the toy's body speaker", "low plucked strings, warming"),
    ("L3 medium eye-level shot, the woman lifts the cat from the table to her chest, it fills about forty percent of the frame, its head lifts toward her through servo motion, the alien at the left nods",
     "a slow push-in", "plucked strings lifting, one soft synthetic meow", "low plucked strings, lifting"),
    ("L3 medium eye-level shot, the woman's left hand rests on the cat's back and her right index finger rises, the gray tail swaying at the lower edge of frame, the alien at the left opens its palm",
     "static", "faint room tone, plucked strings", "low plucked strings, warm"),
    ("L3 medium eye-level shot, the alien at the left opens both palms in explanation, the woman's right hand rests on the cat's back and her left palm opens, both in frame",
     "static", "plucked strings", "low plucked strings, steady"),
    ("L3 medium eye-level shot, the woman gathers the cat to her chest and lifts the cup of hot water to chest height with her right hand, steam visible, the alien at the left turns aside to clear the center line",
     "a slow pull-back", "the cup base touching wood lightly, the strings resolving", "low plucked strings, resolving"),
]
for f in FILMS:
    for s, en in zip(f["shots"], EN[f["key"]]):
        s["visual_en"], s["camera_en"], s["sfx_en"], s["music_en"] = en


def main():
    report = []
    for f in FILMS:
        # 钩子/CTA 直接取首末句，避免与改稿后的台词脱节
        f["hook"] = f["lines"][0]["text"]
        f["cta"] = f["lines"][-1]["text"]
        for s in f["shots"]:
            last = next(x for x in f["lines"] if x["id"] == s["voiceover_ids"][-1])
            if last["address"] == "camera":
                s["gaze"] = "→ 镜头"
        st = stats(f)
        _sd = P.project_dirs(f["key"])["script"]
        _sd.mkdir(parents=True, exist_ok=True)
        (_sd / ("%s_形态A.txt" % f["key"])).write_text(form_a(f), encoding="utf-8")
        (_sd / ("%s_形态B.json" % f["key"])).write_text(
            json.dumps(form_b(f), ensure_ascii=False, indent=1), encoding="utf-8")
        us = h3_units(f)
        (_sd / ("%s_H3单元.json" % f["key"])).write_text(
            json.dumps(us, ensure_ascii=False, indent=1), encoding="utf-8")
        report.append((f, st))
        print("%s《%s》 %ds / %d镜 / %d句 / %d字 / %.2f字每秒 / 最长句%d字 / 下限%d字 / 单元字数%s" % (
            f["key"], f["name"], st["dur"], st["shots"], st["lines"], st["chars"],
            st["speed"], st["max_line"], st["min_chars"], st["per_shot_chars"]))
        assert st["speed"] >= 10, "语速低于10"
        assert st["speed"] <= 15, "语速高于15"
        assert st["max_line"] <= 20, "单句超20字"
        assert all(5 <= d <= 15 for d in st["shot_durs"]), "单镜越界"
        assert sum(st["shot_durs"]) == st["dur"], "时长不齐"
        assert all(c <= 62 for c in st["per_shot_chars"]), "单元字数超H3已验证预算"
        assert all(c >= d * 10 for c, d in zip(st["per_shot_chars"], st["shot_durs"])), \
            "单镜字数低于 T×10 下限"
    (OUT / "films_stats.json").write_text(
        json.dumps([dict(key=f["key"], name=f["name"], **st) for f, st in report],
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print("全部基线断言通过")


if __name__ == "__main__":
    main()
