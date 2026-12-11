# -*- coding: utf-8 -*-
"""四问诊断与流程改造方案（2026-12-09 讨论稿）。

证据来源：
  ai-preview/qc_p1/*.jpg      P1 成片抽帧（1/6/18/22/27s）
  out/换皮可行性评级.json      swap_gate.py 实跑
  out/资产库审计.json          asset_lib.py 实跑
  films.py                    P1 现行提示词原文
"""
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
import paths as P  # noqa: E402
OUT = P.REPORT
SWAP = json.loads((P.SEL / "换皮可行性评级.json").read_text(encoding="utf-8"))
AUDIT = json.loads((P.REPORT / "资产库审计.json").read_text(encoding="utf-8"))
NA = sum(1 for x in SWAP if x["swap_level"] == "A")
NC = sum(1 for x in SWAP if x["swap_level"] == "C")
NOVID = sum(1 for x in SWAP if not x["local_video"])
LACKN = sum(1 for x in SWAP if any("不具备的能力" in b for b in x["blockers"]))
CATN = sum(1 for x in SWAP if any("品类不可" in b for b in x["blockers"]))


def esc(x):
    return html.escape(str(x))


CSS = """
:root{--bg:#f6f7f9;--card:#fff;--ink:#1a1d21;--sub:#5b6570;--line:#e3e7ec;
--accent:#c0392b;--accent2:#2f5597;--ok:#1e8e5a;--warn:#b7791f}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
font:15px/1.75 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:1200px;margin:0 auto;padding:24px 16px 80px}
h1{font-size:26px;margin:0 0 6px}
h2{font-size:20px;margin:34px 0 12px;padding-left:10px;border-left:4px solid var(--accent)}
h3{font-size:16px;margin:20px 0 8px}
.lead{color:var(--sub);margin:0 0 18px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;
padding:16px 18px;margin:12px 0}
.grid{display:grid;gap:12px}.g3{grid-template-columns:repeat(3,1fr)}
.g2{grid-template-columns:repeat(2,1fr)}.g4{grid-template-columns:repeat(4,1fr)}
.kpi{font-size:26px;font-weight:700;color:var(--accent)}
.kpl{color:var(--sub);font-size:13px}
table{width:100%;border-collapse:collapse;font-size:13.5px;background:var(--card)}
th,td{border:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top}
th{background:#eef2f7;font-weight:600}
.scroll{overflow:auto;border:1px solid var(--line);border-radius:10px}
.chip{display:inline-block;background:#eef2f7;border-radius:999px;
padding:1px 10px;font-size:12px;margin:2px 4px 2px 0;color:var(--sub)}
.ok{background:#e6f4ec;color:#1e8e5a}.no{background:#fdecea;color:#c0392b}
.wa{background:#fdf3e0;color:#b7791f}
.star{border-left:4px solid var(--accent)}
a{color:var(--accent2);word-break:break-all}
.small{font-size:12.5px;color:var(--sub)}
ul{margin:6px 0 6px 18px;padding:0}li{margin:4px 0}
pre{background:#f2f4f7;border:1px solid var(--line);border-radius:8px;
padding:12px;font-size:12.5px;overflow:auto;line-height:1.65;white-space:pre-wrap}
.bad{color:var(--accent);font-weight:600}
.nav{position:sticky;top:0;background:var(--bg);padding:10px 0;z-index:9;
border-bottom:1px solid var(--line);margin-bottom:8px}
.nav a{margin-right:14px;font-size:13.5px;text-decoration:none}
img{max-width:100%;border-radius:10px;border:1px solid var(--line)}
@media(max-width:820px){.g3,.g2,.g4{grid-template-columns:1fr}
.wrap{padding:16px 10px 60px}h1{font-size:21px}}
"""

OLD_PROPS = ("Use R3 to preserve the exact appearance of the white plush AI companion toy: "
             "a soft round white plush body with small pointed ears, a gray patch around "
             "one eye, a gray fluffy tail, black button eyes and a tiny pink nose. "
             "Preserve this product identity in every shot.")
OLD_STYLE = ("Cinematic live-action, vertical 9:16 portrait, photorealistic, "
             "warm-cool contrast, soft window light from the left.")
OLD_EMOTE = ("Perform every beat with exaggerated sketch-comedy energy: raised brows, "
             "widened eyes, open-mouthed gasps, ... while the spoken Mandarin lines "
             "keep their exact wording.")

import asset_lib as AL  # noqa: E402


def build():
    P = []
    A = P.append
    A("<div class='wrap'>")
    A("<h1>Walulu 投流素材 · 四问诊断与流程改造方案</h1>")
    A("<p class='lead'>2026-12-09 讨论稿。所有诊断基于 P1 成片抽帧与实跑数据，"
      "不凭印象判断。已落地的模块直接给出文件名与运行方式。</p>")
    A("<div class='nav'><a href='#q1'>①换皮流程</a><a href='#q2'>②角色资产</a>"
      "<a href='#q3'>③产品形态</a><a href='#q4'>④真实感</a>"
      "<a href='#next'>落地顺序</a></div>")

    A("<div class='grid g4'>")
    for v, l in [("%d / %d" % (NA, len(SWAP)), "可直接换皮 / 主清单总数"),
                 (NOVID, "无本地原片（换皮最大瓶颈）"),
                 (LACKN, "含 Walulu 没有的能力"),
                 (8, "资产库缺失参考图张数")]:
        A("<div class='card'><div class='kpi'>%s</div><div class='kpl'>%s</div></div>"
          % (esc(v), esc(l)))
    A("</div>")

    A("<div class='card star'><p><b>一句话结论</b>：四个问题里，③产品变异与④AI 感"
      "是<span class='bad'>提示词写法问题</span>，改锁即可；②角色资产是"
      "<span class='bad'>工程结构问题</span>，已建库；①换皮流程是"
      "<span class='bad'>选片标准问题</span>——改动大小必须在筛选阶段控制，"
      "而不是在创作阶段控制。而当前最大瓶颈不是创作，是<b>没有原片</b>。</p></div>")

    # ---------------- Q1 ----------------
    A("<h2 id='q1'>① 换皮流程：把「不做大改动」前移到选片环节</h2>")
    A("<div class='card'><h3>先承认 P1 的偏离</h3>"
      "<p>P1 做的是<b>结构借鉴＋重写</b>，八处改动含整段删除功能、改钩子措辞、改 CTA、"
      "改人物配置。按老板「只换产品形象与旁白叙事」的口径，<b>P1 不合格</b>。</p>"
      "<p>但根因不是创作时想改，而是<b>选片时选错了</b>：主对标名校堂含"
      "「打电话／开视频／看定位／1~9年级同步单词」，Walulu 一条都没有。"
      "这类素材只要选中，换皮就必然变成重写——<b>删段是合规必需，不是可选项</b>。</p>")
    A("<h3>闸门实跑结果（swap_gate.py）</h3>"
      "<p>对主清单 %d 条设五道闸门，任何一项触红即判不可换皮：</p>"
      "<table><tr><th>闸门</th><th>判据</th><th>触红条数</th></tr>"
      "<tr><td>①品类可替换</td><td>产品能否被一只毛绒猫整体替代</td><td>%d</td></tr>"
      "<tr><td>②功能重合</td><td>标题含 Walulu 不具备的能力即触红</td><td>%d</td></tr>"
      "<tr><td>③原片可得</td><td>无本地原片无法逐镜复刻</td><td><b>%d</b></td></tr>"
      "<tr><td>④时长匹配</td><td>&gt;45s 压缩超 1/3 即改结构</td><td>17</td></tr>"
      "<tr><td>⑤人物配置</td><td>孩子主出镜须改为大人述说</td><td>—</td></tr></table>"
      % (len(SWAP), CATN, LACKN, NOVID))
    A("<p class='bad'>结果：A 级可直接换皮仅 %d 条，C 级不可换皮 %d 条。"
      "最大触红项是「无本地原片」%d 条——占主清单 %d%%。</p>"
      % (NA, NC, NOVID, round(NOVID * 100 / len(SWAP))))
    A("<h3>当前唯一可直接换皮的三条</h3><table>"
      "<tr><th>素材</th><th>时长</th><th>标题</th><th>链接</th></tr>")
    for x in SWAP:
        if x["swap_level"] == "A":
            A("<tr><td>%s</td><td>%ss</td><td>%s</td>"
              "<td><a href='%s' target='_blank'>打开</a></td></tr>"
              % (esc(x["material_id"]), esc(x["duration_sec"]),
                 esc(x["title"][:60]), esc(x["url"])))
    A("</table>")
    A("<p class='small'>其中 <b>7713616749245507731</b>（三福子涵·7s）与 "
      "<b>7713897842876945728</b>（团子·16s）是纯毛绒玩具、无电子功能主张，"
      "产品可整体替换、台词只需换指代，是最干净的换皮起点。</p>")

    A("<h3>建议的日更流程（五步）</h3><pre>"
      "每日 09:00  ① 采集：千川/即创/蝉妈妈/罗盘 增量抓取\n"
      "            ↓\n"
      "        ② 换皮闸门 swap_gate.py：五道硬门槛，只放行 A 级\n"
      "            ↓  ★ 新增：A 级素材必须当天下载原片\n"
      "        ③ 逐镜复刻拆解：ffmpeg 切镜 + whisper 逐句 → 得到\n"
      "           「镜号/时长/景别/运镜/台词/音效」原样表，不改结构\n"
      "            ↓\n"
      "        ④ 1:1 换皮：只动两列\n"
      "           · 产品列 → Walulu（按镜头姿态取对应参考图）\n"
      "           · 台词列 → 同句式同字数同语气，只换指代与卖点词\n"
      "           镜号/时长/景别/运镜/音效/节奏 全部原样保留\n"
      "            ↓\n"
      "        ⑤ 生成 + 三查：产品形态逐镜比对 / 台词 ASR / 真实感抽帧</pre>")
    A("<p><b>关键改动</b>：第②步是新增的硬闸门，第③步的「下载原片」是新增的硬前提。"
      "没有原片就没有 1:1 复刻，只能凭标题重构——那正是 P1 走过的弯路。</p>")
    A("<p class='small'><b>换皮的量化定义（建议写进验收）</b>：镜数一致、"
      "每镜时长偏差 ≤0.3s、景别与运镜一致、台词句数一致、每句字数偏差 ≤2 字、"
      "结构链路一致。<b>只允许产品名与卖点词不同</b>。超出即判为「改写」而非「换皮」，"
      "退回第②步重选。</p></div>")

    # ---------------- Q2 ----------------
    A("<h2 id='q2'>② 角色资产：应成体系维护，已建库</h2>")
    A("<div class='card'><p>你的判断是对的。P1 直接挪用了 H3 项目的 R1 妈妈参考图，"
      "那套资产是为<b>外星人科普喜剧</b>设计的——年龄感偏大、棚拍渲染质感、"
      "配套的表演模块要求夸张小品式演出。<b>资产与片子类型不匹配，是 ④AI 感的直接来源之一。</b></p>")
    A("<p><b>结论：不单独出，成体系维护。</b>理由是换皮线每天要匹配不同对标的人物配置，"
      "一片一套资产无法复用也无法保证跨片一致性。已落地 "
      "<code>toufang/asset_lib.py</code>。</p>")
    A("<h3>资产结构</h3><p>每个资产 = <b>参考图组（多姿态）＋ 一致性提示词锁 ＋ 适用条件 ＋ 状态</b>。"
      "调用时 <code>bundle([角色, 产品, 场景])</code> 一次返回参考图清单与拼好的锁文本，"
      "<b>两者必须同时使用，缺一不可</b>。</p>")
    A("<div class='scroll'><table><tr><th>资产ID</th><th>类型</th><th>名称</th>"
      "<th>状态</th><th>适用条件</th><th>缺图</th></tr>")
    for r in AUDIT:
        cls = "ok" if r["status"] == "可用" else ("no" if "禁用" in r["status"] else "wa")
        A("<tr><td><code>%s</code></td><td>%s</td><td>%s</td>"
          "<td><span class='chip %s'>%s</span></td><td class='small'>%s</td>"
          "<td class='small'>%s</td></tr>"
          % (esc(r["id"]), esc(r["kind"]), esc(r["name"]), cls, esc(r["status"]),
             esc(r["fit"]), esc("、".join(r["missing"]) or "—")))
    A("</table></div>")
    A("<p class='small'>审计结果：<b>缺 8 张参考图</b>。其中最关键的是产品的"
      "「被抱 / 桌面 / 触摸 / 面部微距」四张姿态图——只有 turnaround 一张图，"
      "是③形态变异的第二个原因。</p>")
    A("<h3>选角规则（写进流程）</h3><ul>"
      "<li>对标是<b>单人成年女性口播</b> → ROLE-MOM-30</li>"
      "<li>对标出现<b>祖辈/代际对比</b> → ROLE-MOM-40（待建）</li>"
      "<li>对标是<b>外星人科普叙事</b> → ROLE-ALIEN（仅原 H3 线，千川线默认不用）</li>"
      "<li>对标有<b>孩子出镜</b> → AI 线一律改为大人述说，ROLE-KID 仅限实拍线且需监护人授权</li>"
      "<li>产品按人群选灵魂：白猫 Walulu 贱萌／黑猫 Tofu 治愈／灰猫 Mochi 减压</li></ul></div>")

    # ---------------- Q3 ----------------
    A("<h2 id='q3'>③ 产品形态：变异已定位，锁要重写</h2>")
    A("<div class='card'><h3>抽帧实证</h3>"
      "<img src='../../ai-preview/qc_p1/compare_form.jpg' alt='形态对比'>"
      "<p class='small'>左起：第 1s（抱姿）／第 18s（特写）／第 22s（桌面）／第 27s（抱姿）</p>")
    A("<table><tr><th>时点</th><th>姿态</th><th>实际形态</th><th>判定</th></tr>"
      "<tr><td>1s</td><td>抱在怀里</td><td>身体竖立、<b>长出前爪与腿</b>，"
      "偏离参考图的趴卧圆面包状</td><td><span class='chip no'>变异</span></td></tr>"
      "<tr><td>6s</td><td>托在手上</td><td>圆饼状保持，但眼睛偏大、有前爪痕迹</td>"
      "<td><span class='chip wa'>轻微</span></td></tr>"
      "<tr><td>18s</td><td>桌面特写</td><td><b>眼睛放大成反光玻璃球</b>，"
      "绒毛变长变蓬，灰斑面积扩大</td><td><span class='chip no'>变异</span></td></tr>"
      "<tr><td>22s</td><td>桌面中景</td><td>圆饼趴卧、小哑光眼、灰斑适度</td>"
      "<td><span class='chip ok'>合格</span></td></tr>"
      "<tr><td>27s</td><td>抱在怀里</td><td>再次竖立、出现前爪</td>"
      "<td><span class='chip no'>变异</span></td></tr></table>")
    A("<p class='bad'>规律很清楚：<b>放在桌面时形态稳定，一旦被抱起来就长腿；"
      "一旦给特写就放大眼睛加高光。</b></p>")
    A("<h3>根因（提示词原文对照）</h3>"
      "<p>现行产品锁只有这一句：</p><pre>%s</pre>" % esc(OLD_PROPS))
    A("<p>它写了「圆软身体、小尖耳、灰斑、灰尾、黑纽扣眼、粉鼻」，但<b>四个最关键的量没锁</b>：</p>"
      "<ul><li><b>有没有四肢</b>——没写。模型在「被抱起」语境下按真实猫的先验补出了腿。</li>"
      "<li><b>眼睛直径与材质</b>——只写 black button eyes，没写尺寸比例与哑光无反射。"
      "特写时模型按「可爱玩偶」先验放大并加高光。</li>"
      "<li><b>灰斑面积与边界</b>——只写 a gray patch，没写占脸比例。</li>"
      "<li><b>绒毛长度</b>——完全没写，特写时自动变长绒。</li></ul>")
    A("<h3>新产品形态锁（已写入 asset_lib.PRODUCT_LOCK）</h3><pre>%s</pre>"
      % esc(AL.PRODUCT_LOCK))
    A("<p class='small'>写法要点：全部<b>正向可测量</b>——"
      "「one continuous soft oval with a flat underside」正面描述无肢轮廓；"
      "「each eye about one sixth of the face width, flat and non-reflective」锁眼径与材质；"
      "「covering about one fifth of the face」锁灰斑面积；"
      "「about three millimeters long」锁绒长。"
      "末句显式覆盖「桌面 or 抱在怀里」两种姿态。</p>")
    A("<h3>交互形态锁（asset_lib.MOTION_LOCK）</h3><pre>%s</pre>" % esc(AL.MOTION_LOCK))
    A("<p class='small'>只允许产品真实具备的两种舵机动作（头小幅抬/转、尾慢摆），"
      "身体保持settled，面部永远闭合，声音来自体内扬声器，产品不自行位移。"
      "这样既对齐 skills 事实，又杜绝模型让它站立行走。</p>")
    A("<h3>配套工程动作（缺一不可）</h3><ul>"
      "<li><b>补四张姿态参考图</b>：桌面／被抱／触摸／面部微距。"
      "turnaround 是灰底棚拍六宫格，模型只取其一理解，且没有「被抱」这个姿态样本。</li>"
      "<li><b>按镜头姿态喂图</b>：抱姿镜喂 held 图，桌面镜喂 table 图，"
      "触摸镜喂 touch 图。不要全片只喂一张 turnaround。</li>"
      "<li><b>特写镜额外加材质约束</b>：matte、no specular highlight in the eyes。</li>"
      "<li><b>逐镜产品 QC</b>：成片后按上表五列逐镜比对，任一镜出现肢体或大眼即重跑该单元。</li>"
      "</ul></div>")

    # ---------------- Q4 ----------------
    A("<h2 id='q4'>④ 真实感：三处提示词直接把画面推向 AI 感</h2>")
    A("<div class='card'><h3>抽帧观察</h3><div class='grid g2'>"
      "<div><img src='../../ai-preview/qc_p1/f_6.0.jpg' alt='第6秒'>"
      "<p class='small'>第 6s：表情夸张、背景样板间感</p></div>"
      "<div><img src='../../ai-preview/qc_p1/f_22.0.jpg' alt='第22秒'>"
      "<p class='small'>第 22s：光线过于均匀完美、景深过浅</p></div></div>")
    A("<ul><li><b>年龄感偏大</b>：设定 34 岁，成片读起来 40+（法令纹、眼周、颈部纹理）。</li>"
      "<li><b>表情失真</b>：挑眉、瞪眼、张嘴惊讶，是舞台式表演不是日常说话。</li>"
      "<li><b>背景样板间化</b>：装饰画对称摆位、干花、抱枕配色完美、<b>没有任何生活杂物</b>。</li>"
      "<li><b>光线过于完美</b>：窗光柔和均匀，无真实室内的混合色温与杂光。</li>"
      "<li><b>景深过浅</b>：背景糊成一片，像渲染而非手机镜头。</li>"
      "<li><b>皮肤蜡感</b>：有纹理但过渡不自然，缺毛孔与油光。</li></ul>")
    A("<h3>根因：三处提示词原文</h3><table>"
      "<tr><th>出处</th><th>现行原文</th><th>为什么导致 AI 感</th></tr>"
      "<tr><td><code>STYLE_EN</code></td><td><pre>%s</pre></td>"
      "<td><b>「Cinematic」是元凶</b>。它把模型推向电影级完美打光、"
      "浅景深、精致构图——这正是「不像真人随手拍」的来源。</td></tr>"
      "<tr><td><code>EMOTE_EN</code></td><td><pre>%s</pre></td>"
      "<td>夸张小品表演模块。它本为<b>外星人喜剧</b>设计，"
      "搬到真实妈妈口播片上就是表情失真。</td></tr>"
      "<tr><td>参考图本身</td><td>R1/R3 均为灰底棚拍 turnaround 渲染图</td>"
      "<td>模型继承参考图的渲染质感，输出自然偏「渲染」而非「拍摄」。</td></tr></table>"
      % (esc(OLD_STYLE), esc(OLD_EMOTE)))
    A("<h3>新真实感锁（已写入 asset_lib）</h3>"
      "<p><b>① 风格锁 REALISM_STYLE</b>——把 cinematic 换成手机实拍语言：</p><pre>%s</pre>"
      % esc(AL.REALISM_STYLE))
    A("<p><b>② 皮肤与表演锁 REALISM_SKIN</b>——替代 EMOTE 夸张模块：</p><pre>%s</pre>"
      % esc(AL.REALISM_SKIN))
    A("<p><b>③ 场景锁 REALISM_SCENE</b>——强制生活痕迹与不均匀光：</p><pre>%s</pre>"
      % esc(AL.REALISM_SCENE))
    A("<p class='small'>写法遵循 H3 硬规则：<b>全部正向描述</b>。"
      "不写「no studio lighting」（否定句名词会被画出），"
      "改写「natural available window light mixed with a warm ceiling lamp」；"
      "不写「not perfect」，改写「slightly imperfect focus, mild sensor grain」。</p>")
    A("<h3>配套动作</h3><ul>"
      "<li><b>参考图重做</b>：用实拍质感的人物图替代棚拍渲染图，"
      "年龄锁写死「thirty to thirty-four, reads clearly as early thirties, not forties」。</li>"
      "<li><b>删除 EMOTE 夸张模块</b>，千川换皮线一律用 REALISM_SKIN。</li>"
      "<li><b>加入不完美</b>：手持微晃、轻微噪点、焦点略软、构图偏心、皮肤毛孔与油光。</li>"
      "<li><b>验收方式</b>：抽 3 帧问「这像不像家人用手机随手拍的」，"
      "而不是问「画质好不好」。</li></ul></div>")

    # ---------------- next ----------------
    A("<h2 id='next'>落地顺序建议</h2>")
    A("<div class='card'><table>"
      "<tr><th>优先级</th><th>动作</th><th>产出</th><th>状态</th></tr>"
      "<tr><td>P0</td><td>补 8 张参考图（产品四姿态 + 妈妈三视角 + 场景一张），"
      "全部用实拍质感重做</td><td>资产库齐备</td>"
      "<td><span class='chip wa'>待做，需生图</span></td></tr>"
      "<tr><td>P0</td><td>把新四锁接进 films.py，替换 STYLE/EMOTE/PROPS/GUARD</td>"
      "<td>提示词规范 v2</td><td><span class='chip ok'>锁文本已就绪</span></td></tr>"
      "<tr><td>P1</td><td>用 7s 三福子涵或 16s 团子做<b>首条真换皮</b>，"
      "验证四锁效果与换皮流程</td><td>换皮样片</td>"
      "<td><span class='chip wa'>待做</span></td></tr>"
      "<tr><td>P1</td><td>建立每日原片下载环节，把 A 级池从 3 条扩到 ≥20 条</td>"
      "<td>可换皮素材池</td><td><span class='chip no'>当前最大瓶颈</span></td></tr>"
      "<tr><td>P2</td><td>P1 是否重做：建议<b>不重做</b>，"
      "它作为「结构借鉴线」样本留档，换皮线另起</td><td>—</td>"
      "<td><span class='chip'>待你定</span></td></tr></table>")
    A("<p class='small'><b>已落地文件</b>：<code>toufang/asset_lib.py</code>（资产库＋四把锁）、"
      "<code>toufang/swap_gate.py</code>（换皮五闸门）；"
      "产出 <code>out/资产库审计.json</code>、<code>out/换皮可行性评级.json</code>。"
      "运行：<code>python asset_lib.py --check</code> / <code>python swap_gate.py</code>。</p>")
    A("</div>")
    A("</div>")
    return ("<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>四问诊断与流程改造方案</title><style>%s</style></head>"
            "<body>%s</body></html>" % (CSS, "".join(P)))


if __name__ == "__main__":
    d = OUT / "四问诊断与流程改造方案.html"
    d.write_text(build(), encoding="utf-8")
    print("HTML -> %s（%.1f KB）" % (d.name, d.stat().st_size / 1024))