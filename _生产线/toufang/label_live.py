# -*- coding: utf-8 -*-
"""把 27 张宫格的逐条人工验收结论写成 标签.json（一次性批量落盘）。

判据＝_产品知识/实拍素材验收基准.md（官方玩法 P1-P18 / 形态6特征 / 红线 R1-R6）。
未列出的 id 自动补「待复核」默认标签，保证 157 条全覆盖、无漏标。
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
import live_lib as L  # noqa: E402

TOUCH = "物理触摸"
SERVO = "舵机动作反馈"
VOICE = "产品发声对话"
HOLD = "抱姿/姿态变化"

D = {}


def add(k, plays=(), cats=(), size="近景", cam="手持", form="ok", forbid=(),
        verdict="pass", note="", sound="", role="Walulu白猫"):
    D[k] = dict(plays=list(plays), cats=list(cats), size=size, cam=cam, form=form,
                forbidden=list(forbid), verdict=verdict, note=note, sound=sound, role=role)


# ---------------- 动作组：棚拍白桌百叶窗、固定机位、产品独处、头/尾舵机演示 ----------------
for n in (128, 130, 131, 150, 170, 171, 172):
    add("动作_%d" % n, plays=["P5"], cats=[SERVO], size="中景", cam="固定",
        note="棚拍白桌+百叶窗，产品独处，头朝向逐帧变化＝头舵机；混剪作特写插入镜或裁切去背景")
for n in (135, 136, 141, 143, 145, 147, 165, 169):
    add("动作_%d" % n, plays=["P5", "P6"], cats=[SERVO], size="中景", cam="固定",
        note="棚拍白桌+百叶窗，头舵机+灰尾可见摆动；混剪作特写插入镜或裁切去背景")

# ---------------- 带背景音组：餐厅/商场，人手触摸，背景=现场人声+环境声 ----------------
add("带背景音_20260512-094839", plays=["P1", "P2"], cats=[TOUCH], size="近景",
    verdict="conditional", note="餐厅餐桌，手摸头/脸；背景纯环境宽带噪声，去背景音版可用", sound="环境声")
add("带背景音_20260512-094843", plays=["P2", "P8"], cats=[TOUCH, VOICE], size="近景",
    verdict="conditional", note="手触脸；产品拟声谐波明显(约1kHz滑音)；人声仅7.44-8.88s已避让", sound="产品拟声+环境+人声")
add("带背景音_20260512-094848", plays=["P1"], cats=[TOUCH], size="近景",
    verdict="conditional", note="手摸头；环境噪声为主；人声1.30-1.84s已避让", sound="环境声")
add("带背景音_20260512-094852", plays=["P1"], cats=[TOUCH], size="近景",
    verdict="conditional", note="手摸头；桌上有手机(屏幕未见界面)；人声1.28-5.84s已避让", sound="环境+人声")
add("带背景音_20260512-094856", plays=["P8"], cats=[VOICE], size="近景",
    verdict="hold", note="产品喵叫谐波贯穿；ASR人声时码不可靠(4字/6.18s)未静音，仅降噪，待火娃听", sound="产品喵叫+环境")
add("带背景音_20260512-102624", plays=[], cats=[HOLD], size="近景",
    verdict="conditional", note="成人双手举猫展示，身高刻度墙背景；人声两段已避让", sound="环境+人声")
add("带背景音_20260512-102631", plays=[], cats=[], size="近景", forbid=["R6"],
    verdict="hold", note="商场/游乐区货架，背景GOGO商业标识；猫独处货架上", sound="环境+人声")
add("带背景音_20260512-102635", plays=[], cats=[], size="近景", forbid=["R6"],
    verdict="hold", note="商场货架GOGO标识；猫独处；人声两段已避让", sound="环境+人声")
add("带背景音_20260512-104932", plays=["P1"], cats=[TOUCH, HOLD], size="中景",
    verdict="conditional", note="成人白裙抱猫膝上摸头，红沙发；现场指导人声5.1-12.46s已避让；商场嘈杂", sound="环境+人声")
add("带背景音_20260512-104936", plays=["P1"], cats=[TOUCH], size="中景",
    verdict="hold", note="红沙发手摸猫；ASR时码不可靠(1字/15.8s)未静音仅降噪，待火娃听", sound="环境")
add("带背景音_20260512-105115", plays=["P1"], cats=[TOUCH, HOLD], size="近景",
    verdict="conditional", note="手托猫摸头；现场配置网络对话多段已避让", sound="环境+人声")

# ---------------- 主库 ----------------
add("1", plays=[], cats=[], form="partial", verdict="conditional", note="头顶吐司道具遮挡，格子餐垫住家；道具摆拍非官方玩法")
add("10", plays=["P2"], cats=[TOUCH], note="双手触脸，粉垫，背景货架(店铺陈列)")
add("11（补充1）", plays=["P1"], cats=[TOUCH], verdict="conditional", note="手摸头；粉蝴蝶结疑似后期贴纸待确认")
add("11（补充2）", plays=[], cats=[HOLD], verdict="conditional", note="成人粉外套抱猫；蝴蝶结疑似后期贴纸")
add("11（补充3）", plays=["P3"], cats=[TOUCH], verdict="conditional", note="手摸背；蝴蝶结疑似贴纸；黄格桌布货架背景")
add("11（补充4）", plays=["P2"], cats=[TOUCH], note="双手触脸，粉垫货架背景")
add("123123", plays=["P1"], cats=[TOUCH, HOLD], note="粉蕾丝猫窝+彩虹墙贴儿童房风格，手摸/抱")
add("1232132323", plays=["P3"], cats=[TOUCH], note="猫窝内手摸背")
add("123243", plays=[], cats=[TOUCH], verdict="conditional", note="逗猫棒道具逗猫，非语音指令")
add("12435", plays=[], cats=[], form="partial", verdict="conditional", note="头顶白色卡片道具遮挡")
add("13", plays=[], cats=[TOUCH], verdict="conditional", note="紫色毛球道具逗猫")
add("1330", plays=["P2"], cats=[TOUCH, HOLD], note="双手托猫脸，蓝袖，猫窝")
add("14", plays=["P1"], cats=[TOUCH], note="手摸头，猫窝上")
add("15", plays=["P3", "P6"], cats=[TOUCH, SERVO], note="手摸背，灰尾蓬松明显")
add("16", plays=["P3"], cats=[TOUCH], note="住家沙发手摸背，泰迪熊道具")
add("17", plays=["P5"], cats=[SERVO], note="猫窝上独处朝向变化＝头舵机")
add("18", plays=["P1"], cats=[TOUCH], note="手摸/猫进窝")
add("19", plays=["P1"], cats=[TOUCH, HOLD], note="手扶猫窝上")
add("1（备选2）", plays=["P6"], cats=[SERVO], forbid=["R1"], verdict="hold", note="手机屏幕朝上入画，俯拍猫背+灰尾；需裁切掉手机")
add("2", plays=[], cats=[], form="partial", verdict="conditional", note="头顶奶油+蓝色哑铃道具")
add("20", plays=["P2"], cats=[TOUCH], verdict="conditional", note="实体粉蝴蝶结+化妆刷刷脸＝打扮玩法非官方")
add("20251023-161703", plays=[], cats=[], size="近景", cam="固定", note="品牌绿板背景猫独处近景")
add("20251023-161717", plays=["P3"], cats=[TOUCH], note="品牌绿板背景手摸背")
add("20251023-161732", plays=[], cats=[HOLD], note="人抱猫肩上，格子衬衫长黑发")
for n, pl, ct in ((161923, ["P1"], [TOUCH, HOLD]), (162022, ["P3"], [TOUCH]),
                  (162114, ["P1"], [TOUCH]), (162137, ["P1", "P5"], [TOUCH, SERVO]),
                  (162157, ["P1"], [TOUCH])):
    add("20251023-%d" % n, plays=pl, cats=ct, size="中景", verdict="conditional",
        note="户外公园木桌，手托/摸；横屏1280x720产品偏左，裁竖屏会切产品需重新构图")
add("20251023-162346", plays=[], cats=[], form="partial", verdict="conditional", note="头顶梳子→草帽道具")
add("20251024-171232", plays=["P1"], cats=[TOUCH], note="腿上摸头，格子衬衫")
add("20251024-171821", plays=[], cats=[HOLD], verdict="conditional", note="樱桃后期贴纸，办公室转椅背景")
add("20251024-171835", plays=["P3"], cats=[TOUCH], note="腿上摸背")
add("20251024-171840", plays=["P2"], cats=[TOUCH, HOLD], note="双手捧脸近景")
add("20251024-171851", plays=["P17"], cats=[], note="礼盒+卡通明信片/收养信，送礼仪式感")
add("20251024-171913", plays=[], cats=[HOLD], verdict="conditional", note="樱桃贴纸办公室")
add("20251024-171924", plays=[], cats=[HOLD], verdict="conditional", note="樱桃贴纸手托")
add("20251024-171931", plays=[], cats=[], verdict="conditional", note="樱桃贴纸品牌板背景")
add("20251024-172156", plays=[], cats=[HOLD], verdict="conditional", note="樱桃贴纸手托")
add("20251024-172226", plays=[], cats=[], forbid=["R1"], verdict="hold", note="电脑显示器屏幕内容入画，办公桌")
add("20251024-172341", plays=["P1"], cats=[TOUCH], forbid=["R2"], verdict="hold", note="疑似儿童手摸头(手小)，需监护人授权确认")
add("20251028-194456", plays=[], cats=[], size="特写", cam="固定", note="木桌猫脸特写无手，形态清楚")
add("20251028-194516", plays=[], cats=[HOLD], note="手托猫米色针织袖")
add("20251028-194530", plays=["P5"], cats=[HOLD, SERVO], note="臂弯抱猫头转向")
add("20251028-194545", plays=[], cats=[TOUCH], verdict="conditional", note="翻底露白色塑料底板(螺丝/开关/充电口)＝结构展示，破坏毛绒观感慎用")
add("20251028-194641", plays=[], cats=[], size="特写", cam="固定", note="木桌猫脸特写无手")
add("20251028-194652", plays=[], cats=[], size="特写", cam="固定", note="木桌猫脸特写无手")
add("20251028-194701", plays=[], cats=[], size="特写", verdict="conditional", note="木桌特写，背景成人+带绿灯设备")
add("20251028-194727", plays=[], cats=[HOLD], note="手托猫米色针织")
add("20251105-153707", plays=["P1"], cats=[TOUCH, HOLD], form="partial", verdict="conditional", note="黄卫衣抱猫摸头；灰斑偏淡疑似不同个体/光线")
add("20251105-153739", plays=["P3"], cats=[TOUCH], form="partial", verdict="conditional", note="黄卫衣摸背；灰斑偏淡")
add("20251105-153750", plays=[], cats=[HOLD], verdict="conditional", note="樱桃贴纸+毛绒草莓道具")
add("20251105-153808", plays=[], cats=[HOLD], verdict="conditional", note="樱桃贴纸手托白窗帘")
add("20251105-154352", plays=[], cats=[HOLD], verdict="conditional", note="樱桃贴纸手托")
add("20251112-160615", plays=["P1", "P3"], cats=[TOUCH], note="卡通熊毛毯手摸头/背")
add("20251112-160637", plays=[], cats=[HOLD], verdict="conditional", note="实体粉钩针花配饰手托")
add("20251112-160651", plays=["P1"], cats=[TOUCH, HOLD], verdict="conditional", note="粉花配饰手托摸")
add("20251112-160704", plays=["P1"], cats=[TOUCH], verdict="conditional", note="粉花配饰手摸头")
add("20251112-160716", plays=[], cats=[], verdict="conditional", note="粉花配饰猫独处")
add("20251112-160736", plays=["P6"], cats=[SERVO], size="特写", cam="固定", note="灰尾特写三帧角度变化＝尾舵机，住家床")
add("20251112-160806", plays=["P6"], cats=[SERVO], size="特写", cam="固定", note="灰尾特写抬起/摆动＝尾舵机")
add("20251112-160816", plays=[], cats=[HOLD], verdict="conditional", note="实体钩针桃子配饰手托")
add("20251112-160823", plays=[], cats=[TOUCH], verdict="conditional", note="黄色小道具逗猫")
add("20251112-160840", plays=[], cats=[], verdict="conditional", note="桃子配饰+翻开的书(阅读场景)")
add("20251112-160854", plays=[], cats=[HOLD], verdict="conditional", note="桃子配饰手放")
add("20251112-160914", plays=[], cats=[], verdict="conditional", note="桃子配饰独处")
add("20251112-160925", plays=[], cats=[HOLD], verdict="conditional", note="桃子配饰手托")
add("20251112-161031", plays=[], cats=[HOLD], verdict="conditional", note="桃子配饰+书+化妆品盒")
add("20251112-161041", plays=["P1"], cats=[TOUCH], forbid=["R1"], verdict="hold", note="平板屏幕显示彩色视频入画+星星贴纸")
add("20251112-161054", plays=[], cats=[], verdict="conditional", note="星星贴纸毛毯下")
add("20251112-161109", plays=["P1"], cats=[TOUCH], verdict="conditional", note="星星贴纸手摸头")
add("20251112-161126", plays=[], cats=[], forbid=["R1"], verdict="hold", note="平板屏幕显示视频入画+星星贴纸")
add("20251112-161140", plays=["P1"], cats=[TOUCH], forbid=["R1"], verdict="hold", note="平板屏幕显示游戏/动画入画+星星贴纸")
add("20251113-110154", plays=[], cats=[], forbid=["R1"], verdict="hold", note="平板音乐APP界面(圆形唱片UI)入画+樱桃贴纸")
add("20251113-110227", plays=[], cats=[], forbid=["R1"], verdict="hold", note="平板音乐APP界面入画+樱桃贴纸")
add("20251113-110256", plays=[], cats=[], forbid=["R1"], verdict="hold", note="平板音乐APP界面入画+樱桃贴纸")
add("20251113-110306", plays=[], cats=[], verdict="conditional", note="棒棒糖配饰梳妆台背景")
add("20251113-110400", plays=[], cats=[], verdict="conditional", note="棒棒糖配饰+黑白狗玩偶同框(他物)")
add("20251113-110405", plays=["P1"], cats=[TOUCH], verdict="conditional", note="樱桃贴纸手摸头(美甲)")
add("20251113-110422", plays=[], cats=[], size="近景", cam="俯拍固定", note="蓝毛巾窝白色托盘俯拍")
add("20251113-110428", plays=["P2"], cats=[TOUCH], verdict="conditional", note="双花配饰(粉+黄)手触脸")
add("20251113-110521", plays=["P1"], cats=[TOUCH], verdict="conditional", note="樱桃贴纸手摸")
add("20251113-110548", plays=[], cats=[TOUCH], verdict="conditional", note="樱桃贴纸手触")
add("20251113-110553", plays=[], cats=[HOLD], verdict="conditional", note="樱桃贴纸手托")
add("20251113-110558", plays=[], cats=[], verdict="conditional", note="樱桃贴纸独处")
add("20260209-142725", plays=[], cats=[], verdict="conditional", note="粉桌布+小鸭道具+瓶子")
add("21", plays=[], cats=[TOUCH], verdict="conditional", note="镊子贴假睫毛+粉蝴蝶结＝化妆打扮非官方玩法")
add("22", plays=[], cats=[TOUCH], verdict="conditional", note="镊子+假睫毛包装板入画＝化妆打扮")
add("23", plays=[], cats=[TOUCH], verdict="conditional", note="逗猫棒猫窝")
add("3", plays=[], cats=[], form="partial", verdict="conditional", note="头顶奶油道具格子餐垫")
add("3.1", plays=["P17"], cats=[], note="Walulu青绿礼盒+手提袋，送礼仪式感")
add("3.2", plays=["P17"], cats=[], note="礼盒打开内含多张明信片+一封信")
add("324444", plays=[], cats=[], forbid=["R1"], verdict="hold", note="电视柜上猫，电视屏幕画面入画")
add("343434", plays=[], cats=[], form="partial", verdict="conditional", note="头顶奶油+黄梳子道具")
add("345555", plays=[], cats=[], form="partial", verdict="conditional", note="蓝格蝴蝶结+假睫毛+腮红，眼部被改")
add("4", plays=[], cats=[HOLD], verdict="conditional", note="桃子配饰手托餐桌")
add("45465667", plays=["P16"], cats=[], verdict="conditional", note="高铁窗边+墨镜+粉色行李箱＝旅行叙事；墨镜遮眼")
add("5", plays=[], cats=[], form="partial", verdict="conditional", note="头顶吐司道具")
add("5（2）", plays=["P1"], cats=[TOUCH], forbid=["R2"], verdict="hold", note="儿童出镜趴桌摸猫，需监护人授权")
add("6", plays=["P1"], cats=[TOUCH], note="手摸头毛毯置物架背景")
add("6565653", plays=[], cats=[HOLD], note="成人斜挎包猫露头＝出行便携场景")
add("6565656", plays=["P1"], cats=[TOUCH], forbid=["R1"], verdict="hold", note="黄物触头，背景绿屏设备入画")
add("7.1", plays=[], cats=[], form="partial", verdict="conditional", note="头顶红辣椒道具")
add("7.2", plays=[], cats=[], form="partial", verdict="conditional", note="头顶红辣椒道具")
add("8", plays=[], cats=[], form="partial", verdict="conditional", note="头顶方便面饼道具")
add("9", plays=[], cats=[], form="partial", verdict="conditional", note="厨房餐桌+牛角包；灰斑缺失疑似不同个体")
add("j676", plays=["P3"], cats=[TOUCH], verdict="conditional", note="化妆刷刷背/尾，灰尾可见；刷非手")
add("开箱", plays=["P17"], cats=[], note="青绿礼盒打开猫躺盒内+卡片，开箱第一反应")
add("镜头11", plays=[], cats=[], forbid=["R2"], verdict="hold", note="儿童出镜画画(粉衣袖)，猫在桌上")
add("飞书20251027-165049", plays=[], cats=[], verdict="conditional", note="樱桃贴纸花边毛毯")
add("飞书20251027-165108", plays=["P5"], cats=[SERVO], verdict="conditional", note="樱桃贴纸毛毯，末帧抬头＝头舵机")
add("飞书20251027-165123", plays=["P5"], cats=[SERVO], verdict="conditional", note="樱桃贴纸绿床单姿态变化")
add("飞书20251027-165133", plays=[], cats=[HOLD], forbid=["R1"], verdict="hold", note="平板屏幕入画+手托+樱桃贴纸")
add("飞书20251027-165221", plays=[], cats=[HOLD], note="手托猫梳妆台背景")
add("飞书20251027-165226", plays=["P5"], cats=[SERVO], note="绿床单猫朝向变化+书")
add("飞书20251027-165230", plays=["P5"], cats=[SERVO], note="绿床单猫朝向变化")
add("飞书20251027-165235", plays=[], cats=[HOLD], note="手托白毛毯")
add("飞书20251027-165240", plays=[], cats=[HOLD], verdict="conditional", note="棕钩针花配饰手托")
add("飞书20251027-165349", plays=[], cats=[], verdict="conditional", note="棕花配饰独处")
add("飞书20251027-165353", plays=[], cats=[HOLD], verdict="conditional", note="棕花配饰手托")
add("飞书20251027-165358", plays=[], cats=[], size="近景", cam="俯拍固定", verdict="conditional", note="棕花配饰灰毛毯俯拍")
add("飞书20251027-165403", plays=[], cats=[], verdict="conditional", note="棕花配饰灰毛毯")
add("飞书20251027-165443", plays=[], cats=[], verdict="conditional", note="米色蕾丝帽绿床单")
add("飞书20251027-165448", plays=["P1"], cats=[TOUCH], verdict="conditional", note="蕾丝帽手摸头")
add("飞书20251027-165807", plays=["P1"], cats=[HOLD, TOUCH], form="partial", verdict="conditional", note="臂弯抱猫摸头；灰斑淡")
add("飞书20251027-165811", plays=["P3"], cats=[TOUCH], form="partial", verdict="conditional", note="臂弯抱猫摸背；灰斑淡")
add("飞书20251027-165815", plays=["P1"], cats=[TOUCH], forbid=["R1"], verdict="hold", note="电脑显示器+键盘入画手摸头")
add("飞书20251027-165849", plays=[], cats=[HOLD], note="手托猫办公椅背景")
add("飞书20251027-165853", plays=["P2"], cats=[TOUCH], verdict="conditional", note="绿色小工具触脸")
add("飞书20251027-165858", plays=[], cats=[TOUCH], verdict="conditional", note="换配饰(粉猪夹子/彩色夹子)＝打扮")
add("飞书20251027-165902", plays=[], cats=[HOLD], verdict="conditional", note="紫缎带蝴蝶结手托")

# ---------------- 落盘：未列出的补默认待复核 ----------------
idx = L.load(L.IDX, {})
tags = L.load(L.TAGS, {})
ana = L.load(L.LIVE / "音频分析.json", {})
miss = []
for k, v in idx.items():
    if k in D:
        t = D[k]
    else:
        miss.append(k)
        t = dict(plays=[], cats=[], size="近景", cam="手持", form="ok", forbidden=[],
                 verdict="hold", note="本轮宫格未覆盖到，待复核", sound="", role="Walulu白猫")
    t = dict(t)
    t["group"] = v.get("group")
    ana = L.load(L.LIVE / "音频分析.json", {})
    silent = ana.get(k, {}).get("rms_db", 0) < -100
    t["audio_grade"] = ("D" if (not v.get("has_audio") or silent)
                        else "B" if v.get("group") == "带背景音" else "A待听")
    # 保留已做的音频复核结论（去背景音/仅降噪/秒段/产品签名），重打标不丢
    old = tags.get(k, {})
    for f in ("audio_use", "need_listen", "product_sig", "deleted_sig", "clean_file",
              "denoise_file", "variant", "in", "out", "usable_sec", "file_use"):
        if old.get(f):
            t[f] = old[f]
    if old.get("audio_grade") in ("A", "B", "C") and v.get("group") == "带背景音":
        t["audio_grade"] = old["audio_grade"]
    if silent and "静音轨" not in t.get("note", ""):
        t["note"] = (t.get("note", "") + "；音轨为数字静音→无产品同期声，只作画面/动作幅度校准").strip("；")
        t["sound"] = "静音轨(数字静音,-inf)"
    t["labeled"] = True
    tags[k] = t
L.TAGS.write_text(json.dumps(tags, ensure_ascii=False, indent=1), encoding="utf-8")
import collections
c = collections.Counter(t["verdict"] for t in tags.values())
print("打标 %d 条（显式 %d / 默认待复核 %d）" % (len(tags), len(D), len(miss)))
print("验收档分布:", dict(c))
if miss:
    print("未覆盖:", "、".join(miss))
