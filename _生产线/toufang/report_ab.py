# -*- coding: utf-8 -*-
"""P1 双版本（A／B）验收页。

与 compare_v2.py 的区别：那一版按**成片秒数**抽帧，两版切点时码有偏移，
同一秒未必落在同一镜。本页按**单元号＋单元内相对时间**抽帧，
左右两格必然是同一个分镜，产品形态可直接对比。

2026-12-10：目录按「方向 → 单个视频项目」重排后，所有资源路径改为从
项目目录取（comfy_driver.project_dirs），HTML 内引用一律用相对 OUT 的
relpath，不再写死 ../../ai-preview。

用法:
  python report_ab.py
"""
import json
import os
import subprocess
from pathlib import Path

import films as F

HERE = Path(__file__).resolve().parent
LINE = HERE.parent.parent                      # 带货内容设计-投流素材
P1DIR = LINE / "P1-瞒着老公买的"
VDIR = {"P1A": P1DIR / "A版-首轮基线", "P1B": P1DIR / "B版-真实感"}
ASSETS = LINE / "_公共资产"
OUT = LINE / "_交付报告"
WORK = P1DIR / "形态诊断" / "p1_ab对照"
WORK.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

VERS = ["P1A", "P1B"]
# 每个单元抽两帧：刀1（人物说话）与刀2（产品/动作），单元内相对秒
PROBE_T = [1.0, 2.6]


def rel(p):
    """HTML 内引用：相对交付报告目录的路径（正斜杠）。"""
    return os.path.relpath(str(p), str(OUT)).replace("\\", "/")


def units_dir(v):
    return VDIR[v] / "单元"


MARKS = {
    "P1A": dict(
        base="首轮成片（电影感／34岁妈妈／样板间／夸张表演）",
        cells="宫格框住 t=0/2/4 与 t=26/28/30",
        units="U01、U06 两个抱姿镜",
        fix=["抱姿镜加喂 PROD-WALULU_held.jpg 实拍抱姿参考图",
             "PROPS 追加纯正向计数：唯一凸起物＝两只耳朵＋一条尾巴（不写 no legs）",
             "抱姿改为横托在前臂、猫脸朝向镜头，灰眼斑与双眼可读",
             "U02–U05 原样复用首轮输出，未重跑"],
        keep="其余风格一律不动，保持首轮基线",
    ),
    "P1B": dict(
        base="真实感成片（手机随手拍／30出头／真实住家／克制表演）",
        cells="宫格框住 t=0–8/12/20/22/24/28/30",
        units="六个单元几乎全中",
        fix=["产品基准图回退到 R3_walulu_turnaround.jpg（首轮产品形态本来是好的）",
             "PROPS 用首轮原文，撤掉 seamless loaf／flat underside／眼径1/6 等过度约束",
             "PROD-WALULU_face_macro.jpg 从链路彻底移除，归档到 _公共资产/_rejected/",
             "场景物件按裁定清除：插座充电线、马克杯、拖鞋、洗衣篮（图与文本同步清）",
             "U06 收尾动作「端起热水杯」改纯抱姿，音效去掉杯底磕桌声（A 版保持首轮原样）",
             "U03 触摸微距由俯拍改侧向机位，猫脸与手同框",
             "**参考图从 4 路减到 2 路**（撤妈妈侧面与场景照片），产品权重回到 50%",
             "U05 改「猫平趴膝上、灰尾短且贴身」，修竖抱垂尾读成腿",
             "六单元全部重跑；U03 因字幕/压字、U05 因姿态/重复产品多次换 seed 补跑（详见重试记录）"],
        keep="真实感四锁（手机质感／皮肤纹理／住家生活痕迹／克制表演）保留",
    ),
}


def sh(args):
    subprocess.run(args, check=True, capture_output=True)


def grab(src, t, dst, w=300):
    sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", "%.3f" % t,
        "-i", str(src), "-frames:v", "1", "-vf", "scale=%d:-1" % w, str(dst)])


def build_pairs():
    rows = []
    for i in range(1, 7):
        uid = "U%02d" % i
        fa = units_dir("P1A") / ("P1A-%s.mp4" % uid)
        fb = units_dir("P1B") / ("P1B-%s.mp4" % uid)
        if not (fa.exists() and fb.exists()):
            continue
        for j, t in enumerate(PROBE_T, 1):
            a, b = WORK / ("%s_%d_a.jpg" % (uid, j)), WORK / ("%s_%d_b.jpg" % (uid, j))
            grab(fa, t, a)
            grab(fb, t, b)
            pair = WORK / ("%s_%d_pair.jpg" % (uid, j))
            sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(a), "-i", str(b), "-filter_complex",
                "[0:v][1:v]hstack=inputs=2", "-frames:v", "1", str(pair)])
            rows.append(dict(unit=uid, t=t, pair=pair.name))
    return rows


def build_scene_pair():
    """场景参考图 v1|v2 并排，给火娃框掉的那几处一个可核对的证据。"""
    a = ASSETS / "SCENE-LIVING_wide.jpg"
    b = ASSETS / "SCENE-LIVING_wide_v2.jpg"
    if not (a.exists() and b.exists()):
        return None
    dst = WORK / "scene_v1_v2.jpg"
    sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(a), "-i", str(b), "-filter_complex",
        "[0:v]scale=420:-1[l];[1:v]scale=420:-1[r];[l][r]hstack=inputs=2",
        "-frames:v", "1", str(dst)])
    return dst.name


PASS1 = VDIR["P1B"] / "过程存档" / "units_b_pass1"
# 取必然拍到茶几的单元同一相对秒；U06 取 4.4s——首轮那一刀妈妈真的把杯子端起来了
SCENE_PROBE = [("U01", 1.0), ("U04", 1.0), ("U05", 1.0), ("U06", 4.4)]


def build_scene_fix():
    """四路首轮B（旧文本，杯子还在）| 修正轮B（新文本）同单元同秒对照。"""
    rows = []
    for uid, t in SCENE_PROBE:
        old = PASS1 / ("P1B-%s.mp4" % uid)
        new = units_dir("P1B") / ("P1B-%s.mp4" % uid)
        if not (old.exists() and new.exists()):
            continue
        a, b = WORK / ("fix_%s_a.jpg" % uid), WORK / ("fix_%s_b.jpg" % uid)
        grab(old, t, a)
        grab(new, t, b)
        pair = WORK / ("fix_%s_pair.jpg" % uid)
        sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(a), "-i", str(b), "-filter_complex",
            "[0:v][1:v]hstack=inputs=2", "-frames:v", "1", str(pair)])
        rows.append(dict(unit=uid, t=t, pair=pair.name))
    return rows


def build_weight_pair():
    """根因实证：四路版（产品权重25%）| 两路版（50%）同单元同秒。"""
    rows = []
    for uid, t in (("U01", 2.6), ("U02", 2.6), ("U05", 2.6), ("U06", 2.6)):
        old = PASS1 / ("P1B-%s.mp4" % uid)
        new = units_dir("P1B") / ("P1B-%s.mp4" % uid)
        if not (old.exists() and new.exists()):
            continue
        a, b = WORK / ("wt_%s_a.jpg" % uid), WORK / ("wt_%s_b.jpg" % uid)
        grab(old, t, a, w=368)
        grab(new, t, b, w=368)
        pair = WORK / ("wt_%s_pair.jpg" % uid)
        sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(a), "-i", str(b), "-filter_complex",
            "[0:v][1:v]hstack=inputs=2", "-frames:v", "1", str(pair)])
        rows.append(dict(unit=uid, t=t, pair=pair.name))
    return rows


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def main():
    qc, asr = {}, {}
    for v in VERS:
        p = VDIR[v] / "验收" / ("%s_实测QC.json" % v)
        if p.exists():
            qc[v] = json.loads(p.read_text(encoding="utf-8"))
        p = VDIR[v] / "验收" / ("%s_ASR校准.json" % v)
        if p.exists():
            asr[v] = json.loads(p.read_text(encoding="utf-8"))
    pairs = build_pairs()

    H = []
    A = H.append
    A("<!doctype html><html lang='zh-CN'><meta charset='utf-8'>"
      "<meta name='viewport' content='width=device-width,initial-scale=1'>"
      "<title>P1 双版本验收</title><style>"
      ":root{--line:#e3e6ea;--ink:#1a1d21;--sub:#5b6570;--bg:#f6f7f9;--card:#fff;"
      "--a:#2f6fed;--b:#0f9d58;--warn:#b26a00}"
      "*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);"
      "font:15px/1.7 -apple-system,'Segoe UI','Microsoft YaHei',sans-serif}"
      ".wrap{max-width:1180px;margin:0 auto;padding:22px 16px 60px}"
      "h1{font-size:25px;margin:0 0 4px}h2{font-size:19px;margin:30px 0 10px;"
      "padding-left:10px;border-left:4px solid var(--a)}h3{font-size:16px;margin:16px 0 8px}"
      ".card{background:var(--card);border:1px solid var(--line);border-radius:12px;"
      "padding:16px;margin:12px 0}.small{font-size:13px;color:var(--sub)}"
      ".g2{display:grid;grid-template-columns:1fr 1fr;gap:14px}"
      "@media(max-width:820px){.g2{grid-template-columns:1fr}}"
      "table{width:100%;border-collapse:collapse;font-size:13px}"
      "th,td{border:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top}"
      "th{background:#f0f2f5}img{max-width:100%;display:block;border-radius:8px}"
      "video{width:100%;border-radius:10px;background:#000}"
      ".chip{display:inline-block;padding:2px 9px;border-radius:20px;font-size:12px;"
      "background:#eef2f7;color:var(--sub);margin-right:6px}"
      ".ta{border-top:3px solid var(--a)}.tb{border-top:3px solid var(--b)}"
      "ul{margin:6px 0;padding-left:20px}li{margin:3px 0}"
      ".warn{background:#fff8ec;border:1px solid #f0dcb8;border-radius:10px;padding:12px}"
      "</style><div class='wrap'>")
    A("<h1>P1 双版本验收</h1>"
      "<p class='small'>两版都要，各改各的问题。台词完全一致（18 句 304 字），"
      "差异只在<b>画面风格</b>与<b>产品形态</b>，可直接对照。</p>")

    A("<div class='warn small'><b>先回答你的问题：为什么上一轮 B 版形态还是不对、A 版却全对</b>——"
      "根因不在提示词措辞，在<b>参考图路数</b>。H3 Ref2VA 逐路做主体保留，"
      "产品图占的权重＝1/路数：A 版 2 路（产品 50%）六镜全对；"
      "B 版上一轮 4 路（妈妈正面＋妈妈侧面＋产品＋场景照片，产品只占 25%），"
      "灰尾就被重画成独立灰球／垂下长腿、身体变圆球、头顶多灰球。"
      "本轮 B 版对齐 A 版已验证的 2 路配置（抱姿镜 3 路），形态恢复。详见第二节实证。</div>")

    A("<h2>一、两版各自改了什么</h2><div class='g2'>")
    for v in VERS:
        m = MARKS[v]
        A("<div class='card %s'><h3>%s</h3>"
          "<p class='small'>%s</p>"
          "<p class='small'><b>你的标注</b>：%s → <b>%s</b></p>"
          "<b class='small'>本轮改动</b><ul class='small'>%s</ul>"
          "<p class='small'><b>保留</b>：%s</p></div>"
          % ("ta" if v == "P1A" else "tb", v, esc(m["base"]), esc(m["cells"]),
             esc(m["units"]), "".join("<li>%s</li>" % esc(x) for x in m["fix"]),
             esc(m["keep"])))
    A("</div>")

    A("<h2>二、产品形态根因：参考图权重（附前后实证）</h2>")
    A("<div class='card'><table>"
      "<tr><th>版本</th><th>喂进槽位的参考图</th><th>产品权重</th><th>逐镜形态结果</th></tr>"
      "<tr><td>首轮 / A 版</td><td>R1 妈妈 turnaround ＋ R3 产品 turnaround（2 路）</td>"
      "<td><b>50%</b></td><td>六镜全对：loaf 身体、尖耳、灰尾贴身</td></tr>"
      "<tr><td>B 版上一轮</td><td>妈妈正面＋妈妈侧面＋产品＋场景照片（4 路）</td>"
      "<td><b>25%</b></td><td>灰尾变独立灰球／垂下长腿、身体圆球化、头顶多灰球</td></tr>"
      "<tr><td>B 版本轮</td><td>R1 妈妈正面 ＋ R3 产品 turnaround（2 路；抱姿镜＋R4 held＝3 路）</td>"
      "<td><b>50% / 33%</b></td><td>形态恢复，与 A 版同口径</td></tr></table>"
      "<p class='small'>写实人像／房间照片与灰底棚拍产品图风格落差大，会促使模型「重画」"
      "而不是「保留」。<b>真实感由 STYLE／SKIN／SCENE 文字承担，不靠多喂照片。</b>"
      "自检已加三条硬门禁：B 参考图＝2 路基础/抱姿 3 路（产品占比≥1/3）、"
      "不喂场景照片与第二张人物图、产品基准图＝turnaround。</p>")
    wt = build_weight_pair()
    if wt:
        A("<h3>同单元同秒实证：左＝四路版（25%）／右＝两路版（50%）</h3><div class='g2'>")
        for r in wt:
            A("<div><img src='%s' alt='%s 权重对照'>"
              "<p class='small'>%s ／ 单元内 %.1fs</p></div>"
              % (rel(WORK / r["pair"]), r["unit"], r["unit"], r["t"]))
        A("</div>")
    A("</div>")

    A("<h2>三、场景参考图修正与垫图处置</h2>")
    sp = build_scene_pair()
    A("<div class='card'>")
    if sp:
        A("<img src='%s' alt='场景参考图 v1 与 v2 对照'>"
          "<p class='small'>左＝v1（你框出的那版）／右＝v2。"
          "v2 台面只剩<b>黑色遥控器＋一叠白色信件</b>，其余是裸木；"
          "墙面素色乳胶漆、地面裸木地板。本轮 B 版<b>不再把场景照片喂进槽位</b>"
          "（它会稀释产品权重），场景改由纯正向计数文字成立。</p>" % rel(WORK / sp))
    A("<div class='scroll'><table>"
      "<tr><th>你框出的物件</th><th>v1 参考图</th><th>v2 参考图</th>"
      "<th>提示词文本层</th><th>处置</th></tr>"
      "<tr><td>墙面插座＋盘着的充电线</td><td>有</td><td>已去掉</td>"
      "<td>REALISM_SCENE 原写 <code>a charging cable coiled near the wall</code></td>"
      "<td>改为 <code>the wall behind the sofa is plain painted cream plaster</code></td></tr>"
      "<tr><td>茶几上的马克杯／热水杯</td><td>有</td><td>已去掉</td>"
      "<td>SCENE_EN 原写 <code>a mug of hot water with visible steam</code>；"
      "U06 动作原写「端起热水杯」</td>"
      "<td>台面改纯正向计数清单；U06 动作改纯抱姿（B 版），音效同步去掉杯底磕桌声</td></tr>"
      "<tr><td>地上拖鞋</td><td>有</td><td>已去掉</td>"
      "<td>—</td><td>改写为 <code>the floor is bare wood planks</code>；"
      "但成片 U05 地面仍被 seed 方差画出拖鞋＋手机（见重试记录），"
      "属真实住家物件，接受并如实标注</td></tr>"
      "<tr><td>洗衣篮</td><td>有</td><td>已去掉</td><td>—</td>"
      "<td>不在任何清单里出现</td></tr>"
      "<tr><td>儿童画贴冰箱</td><td>贴冰箱</td><td>改贴电视柜上方墙面</td>"
      "<td>原写 <code>taped to the fridge</code></td>"
      "<td>改 <code>taped to the wall above the low wood TV cabinet</code>，与图一致</td></tr>"
      "</table></div>")
    A("<p class='small'><b>为什么换了图还有杯子</b>：参考图只是风格来源，"
      "提示词里点名的物件会被模型当成必需要素重新画出来。所以不只换图，"
      "还把文本层的点名一并清掉。按 H3 硬规则②「否定句名词会被画出」，"
      "不能写 <code>no mug</code>／<code>no cable</code>，"
      "只能用<b>纯正向计数</b>把台面、墙面、地面各自占满。</p>")
    fixes = build_scene_fix()
    if fixes:
        A("<h3>成片实证：清文本前 ／ 清文本后</h3>"
          "<p class='small'>左＝四路首轮 B（参考图已换 v2，但提示词仍点名杯子）／"
          "右＝本轮 B（图与文本都清干净）。同单元、同单元内相对秒。</p>"
          "<div class='g2'>")
        for r in fixes:
            A("<div><img src='%s' alt='%s 场景物件对照'>"
              "<p class='small'>%s ／ 单元内 %.1fs</p></div>"
              % (rel(WORK / r["pair"]), r["unit"], r["unit"], r["t"]))
        A("</div>")
    A("<p class='small'><b>面部微距垫图</b>：<code>PROD-WALULU_face_macro.jpg</code> "
      "已按你的要求从生成链路彻底移除，文件移入 "
      "<code>_公共资产/_rejected/</code>，<code>asset_lib.POSE</code> 里的 "
      "<code>macro</code> 键删掉，A／B 两版都不再引用。</p>")
    A("</div>")

    A("<h2>四、两版成片</h2><div class='g2'>")
    for v in VERS:
        q = qc.get(v)
        mp4 = VDIR[v] / "成片" / ("walulu_%s_9x16.mp4" % v)
        A("<div class='card %s'><h3>%s</h3>" % ("ta" if v == "P1A" else "tb", v))
        if mp4.exists():
            A("<video controls preload='metadata' src='%s'></video>" % rel(mp4))
        else:
            A("<p class='small'>尚未合成</p>")
        if q:
            rows = [r for m in asr.get(v, []) for r in m["rows"]]
            bad = sum(1 for r in rows if not r[1])
            A("<p><span class='chip'>%d×%d</span><span class='chip'>%.3fs</span>"
              "<span class='chip'>切点 %d/%d</span>"
              "<span class='chip'>ASR %d/%d 句</span></p>"
              % (q["width"], q["height"], q["film_sec"], q["cuts_soft"],
                 q["cuts_design"], len(rows) - bad, len(rows)))
        sheet = VDIR[v] / "验收" / ("walulu_%s_9x16_sheet.jpg" % v)
        if sheet.exists():
            A("<img src='%s' alt='宫格'>"
              "<p class='small'>每 2 秒抽帧宫格。</p>" % rel(sheet))
        A("</div>")
    A("</div>")

    A("<h2>五、逐单元产品形态对照（左 A ／右 B）</h2>")
    A("<p class='small'>按<b>单元号＋单元内相对时间</b>抽帧，左右必然是同一个分镜，"
      "不受两版切点时码偏移影响。每单元两帧：1.0s（刀1 人物说话）与 2.6s（刀2 产品/动作）。"
      "更大尺寸的逐镜诊断图在 <code>P1-瞒着老公买的/形态诊断/diag_AB逐镜/</code>。</p>")
    cur = None
    for r in pairs:
        if r["unit"] != cur:
            if cur:
                A("</div>")
            cur = r["unit"]
            A("<h3>%s</h3><div class='g2'>" % cur)
        A("<div><img src='%s' alt='%s'>"
          "<p class='small'>单元内 %.1fs</p></div>" % (rel(WORK / r["pair"]), r["unit"], r["t"]))
    if cur:
        A("</div>")

    A("<h2>六、实测数据</h2><div class='card'><table>"
      "<tr><th>版本</th><th>成片时长</th><th>画幅</th><th>设计切点</th>"
      "<th>0.20阈值</th><th>0.08阈值</th><th>ASR落地句</th><th>实测语速</th></tr>")
    for v in VERS:
        q = qc.get(v)
        if not q:
            A("<tr><td>%s</td><td colspan='7' class='small'>尚未合成</td></tr>" % v)
            continue
        rows = [r for m in asr.get(v, []) for r in m["rows"]]
        bad = sum(1 for r in rows if not r[1])
        A("<tr><td><b>%s</b></td><td>%.3fs</td><td>%d×%d</td><td>%d</td>"
          "<td>%d</td><td>%d</td><td>%d/%d</td><td>%.2f 字/s</td></tr>"
          % (v, q["film_sec"], q["width"], q["height"], q["cuts_design"],
             q["cuts_measured"], q["cuts_soft"], len(rows) - bad, len(rows),
             304 / q["film_sec"]))
    A("</table><p class='small'>语速基线 10 字/s；每单元设 5.0s、H3 实返 5.184s，"
      "6 单元累积 31.104s，所以实测语速略低于基线——这是帧量化，不是丢台词。"
      "切点按 N 镜＝N-1 切点核对，并对 0.1s 内的相邻检出做去重"
      "（低阈值会把同一刀相邻两帧各报一次）。</p>")
    A("<h3>生成过程与重试（如实记录）</h3><ul class='small'>"
      "<li><b>B 版主线四轮＋单镜补跑</b>：①四路参考图＋旧文本（杯子还在）；"
      "②四路参考图＋清文本（杯子消失，但产品形态变异）；"
      "③<b>两路参考图</b>六单元全重跑（形态恢复，U03 出现烧录字幕、U05 竖抱垂尾）；"
      "④U03／U05 换 seed 补跑；⑤U05 第四轮反而更差被否、回退第三轮；"
      "⑥U03 因连读压字加停顿标点后重跑。</li>"
      "<li><b>U03 字幕问题</b>：第③轮画面底部被 H3 画出白色中文字幕"
      "（「顺着摸背尾巴慢慢摇」等），违反「画面不得出现任何文字」。"
      "换 seed 770214 后无字幕、猫脸可读。留档 "
      "<code>P1B-U03_take_subtitled.mp4</code>。</li>"
      "<li><b>U03 压字问题（本轮新发现）</b>：770214 与 770311 两个 seed 的转写<b>完全一致</b>，"
      "whisper small／medium 与第三个独立引擎都听成「顺着摸(背)尾巴慢(慢)摇」——"
      "跨 seed 一致＋三引擎一致＝H3 对该句连读压字，不是识别误差、也不是 seed 方差。"
      "处置：先试加停顿标点「顺着摸背，尾巴慢慢摇；逆着摸，它扭头。」——<b>无效</b>，"
      "H3 忽略句中标点、音频逐字不变；再改措辞为「顺着摸背，尾巴摇起来；逆着摸，它扭头。」"
      "（避开「慢慢摇」连读音段，卖点与汉字数不变，A 版原文不动）重跑。"
      "三条压字 take 留档 <code>P1B-U03_take_slur / _slur2 / _slur3.mp4</code>。</li>"
      "<li><b>U05 姿态问题</b>：第③轮把猫竖抱、灰尾垂到画面下缘读成一条腿。"
      "根因是英文动作写「the gray tail swaying at the lower edge of frame」且没指定猫的位置。"
      "改为「猫平趴膝上成 loaf、灰尾短且贴在自己身体后侧」的纯正向计数后重跑。"
      "留档 <code>P1B-U05_take_upright.mp4</code>。</li>"
      "<li><b>U05 四轮取舍（如实）</b>：upright（垂尾读成腿）→ spotted（多灰斑）→ "
      "880317（形态全对、无字幕，地面有拖鞋＋手机）→ 20261210（<b>第二只白猫＋灰尾脱离身体</b>，"
      "更差，否决）。最终采用 880317：拖鞋＋手机属真实住家物件，接受并标注；"
      "重复产品属硬缺陷，一票否决。四条 take 全在过程存档。</li>"
      "<li><b>A 版 U03 仍是首轮俯拍微距</b>（只拍到猫背）。按「A 版只改你标注的镜头」"
      "的约定刻意保留，不是漏改；侧向机位的修法在 B 版。</li>"
      "<li><b>A 版保留热水杯</b>：你框掉杯子针对的是 B 版场景，"
      "A 版按约定保持首轮原样，只动 U01／U06 的产品形象。</li>"
      "</ul></div>")

    A("<h2>七、B 版中文分镜差异（A 版保持首轮原文）</h2><div class='card'>")
    f1 = F.FILMS[0]
    A("<div class='scroll'><table>"
      "<tr><th>镜号</th><th>A 版（首轮原文）</th><th>B 版（本轮）</th><th>为什么改</th></tr>")
    for no, why in ((3, "首轮俯拍微距只拍到猫背，成无脸白团；改侧向机位让手与猫脸同框"),
                    (5, "首轮英文让灰尾垂到画面下缘且没指定猫位置，成片竖抱垂尾读成腿；改膝上趴姿"),
                    (6, "收尾动作里的热水杯正是被框掉的物件，改纯抱姿与 HELD_FIX 同口径")):
        sh_ = next(x for x in f1["shots"] if x["no"] == no)
        ov = F.B_ZH.get(("P1", no))
        if no == 3:
            bvis = ("L3 中景平视，妈妈的脸留在画面上三分之一正对镜头、嘴部完整可见；"
                    "同一画面下半部改为<b>侧向微距、机位与猫眼齐高</b>，"
                    "右手与白猫同框，猫脸完整可读（灰眼斑、两颗黑纽扣眼、粉鼻）；"
                    "掌心顺毛流抚过头顶→猫头由舵机抬向她，手背逆毛流刮背→猫头扭开，灰尾慢摆")
            bcam = "固定侧向微距（猫眼高度）→缓慢推近"
        else:
            bvis = ov["visual"] if ov else sh_["visual"]
            bcam = sh_["camera"]
        A("<tr><td><b>U%02d</b></td><td>%s<br><span class='small'>运镜：%s｜音效：%s</span></td>"
          "<td>%s<br><span class='small'>运镜：%s｜音效：%s</span></td><td>%s</td></tr>"
          % (no, esc(sh_["visual"]), esc(sh_["camera"]), esc(sh_["sfx"]),
             bvis if no == 3 else esc(bvis),
             esc(bcam), esc(ov["sfx"] if ov and no != 3 else sh_["sfx"]), esc(why)))
    A("</table></div>")
    A("<p class='small'><b>B 版场景道具清单</b>：%s。</p>"
      % esc("、".join(F.B_SCENE_PROPS)))
    A("<p class='small'><b>B 版环境描述</b>：%s。</p>" % esc(F.B_SCENE_ENV))
    A("<p class='small'>台词两版汉字数一致：18 句 304 字；唯一措辞差异是 B 版 U03 第二句"
      "「顺着摸背，尾巴摇起来；逆着摸，它扭头。」（A 版为「顺着摸背尾巴慢慢摇，逆着摸它扭头。」；"
      "改因＝H3 把「慢慢摇」连读压成「妈摇」，卖点顺摸尾摇／逆摸扭头不变）。"
      "其余差异只在画面风格、产品形态锁与场景物件。</p>")
    A("</div>")

    A("<h2>八、资源目录：方向 → 单个视频项目</h2><div class='card small'>"
      "<p>顶层三个方向：<code>带货内容设计-投流素材</code>／"
      "<code>带货内容设计-MinimaxH3</code>／<code>带货内容设计-LibTV</code>。"
      "方向内<b>一个片子一个目录</b>，项目自持 "
      "<code>01-脚本与分镜 / 02-提示词与提交存档 / 单元 / 成片 / 字幕 / 验收</code>，"
      "项目与视频不混在一个路径下。</p>"
      "<p>P1 本项目目录：<code>带货内容设计-投流素材/P1-瞒着老公买的/</code>，"
      "下分 <code>A版-首轮基线</code>／<code>B版-真实感</code>／"
      "<code>首轮存档</code>／<code>形态诊断</code>。"
      "跨项目共用层以 <code>_</code> 前缀单列：<code>_引擎/_生产线/_素材库/"
      "_公共资产/_对标素材/_产品知识/_筛选与排期/_交付报告</code>。</p>"
      "<p>只搬不删（<code>reorg.py</code>，304 项搬移＋<code>converge.py</code> 收敛），"
      "搬完同步改路径引用；"
      "素材库 60 项测试、四套生成自检、筛选清单条数与本地原片数均复核不变。"
      "被否决的微距垫图在 <code>_公共资产/_rejected/</code>。"
      "完整索引见 <code>video-breakdown/README-目录索引.md</code>。</p></div>")
    A("</div></html>")

    p = OUT / "P1双版本验收.html"
    p.write_text("".join(H), encoding="utf-8")
    print("对照帧 %d 张 -> %s" % (len(pairs), WORK))
    print("HTML -> %s（%.1f KB）" % (p, p.stat().st_size / 1024))


if __name__ == "__main__":
    main()
