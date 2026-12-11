# Walulu 外形稳定提示词规范（v1.0 · 2026-12-10 定稿）

> 适用范围：所有用 MiniMax H3 / ComfyUI 生成的 Walulu 出镜素材（9:16 投流片、16:9 科普片均可复用产品锁部分）。
> 定稿依据：P1《瞒着老公买的》A/B 双版本各 6 单元 18 镜逐帧比对 ＋ 18 句逐句 ASR 复核，两版产品形态全部合格。
> 源文件（唯一事实源，改锁必须改这里，不要另起副本）：
> - `_生产线/toufang/films.py`
> - `_生产线/toufang/asset_lib.py`
> 本文所有英文段落均为**逐字原文**，可直接复制进提示词；行号便于回溯。

---

## 0. 一句话结论

**产品保真度由「参考图路数」和「纯正向计数文字」决定，不由约束条数决定。**
约束堆得越多、垫图喂得越多，产品越容易被压成无脸白团。首轮 2 路参考图 ＋ 一段简短 PROPS 就是六镜全对的配方；后来加的 `PRODUCT_LOCK`（seamless loaf / flat underside / 眼径 1/6 / 哑光）＋ 微距垫图反而把猫画坏了。

---

## 1. 参考图路数规则（最高优先级，勿回退）

产品权重 ≈ 1 / 参考图路数。

| 配置 | 路数 | 产品权重 | 实测结果 |
|---|---|---|---|
| 妈妈 1 张 ＋ 产品基准 1 张 | 2 | 50% | **六镜全对**（A 版、B 版终版、首轮） |
| 上者 ＋ 抱姿实拍图（仅抱姿镜） | 3 | 33% | 抱姿镜合格，其余镜不喂 |
| 妈妈正面＋妈妈侧面＋产品＋场景照片 | 4 | 25% | **失败**：灰尾被重画成独立灰球／垂下长腿、身体变圆球、头顶多出灰球 |

裁定（2026-12-10 火娃复核）：
- **非产品主体每多一个，产品保真度就掉一档。** 撤掉妈妈侧面图与场景照片。
- **真实感靠 STYLE / SKIN / SCENE 文字承担，不靠喂照片。** A 版从来没有场景图，场景照样成立。
- 抱姿镜才补喂抱姿实拍图（`PROD-WALULU_held.jpg`），因为「被抱起」是模型最容易按真猫先验补出四肢的语境。
- 槽位映射见 `asset_lib.unit_refs()`（L219）：A 版 R1=`R1_mom_turnaround.jpg`、R3=`R3_walulu_turnaround.jpg`，U01/U06 加 R4=held；B 版 R1=`ROLE-MOM-30_front.jpg`、R3 同上，U01/U02/U06 加 R4=held。
- **产品基准图永远是 `R3_walulu_turnaround.jpg`**，不要换成微距图、不要换成渲染图。
- H3 后端硬上限 8 路（`object_info` 标 max=9，但第 9 路 TypeError）；`build_graph` 只增不删，改图必须覆盖对应节点。
- 参考图**自带字幕会被画进成片**，喂图前先 ffmpeg crop 裁掉。

---

## 2. 核心产品锁（PROPS，逐字原文）

`films.py` L442 `V1_PROPS` —— A/B 两版共用，**这就是让形态稳定的那一段**：

```text
Use R3 to preserve the exact appearance of the white plush AI companion toy: a soft round white plush body with small pointed ears, a gray patch around one eye, a gray fluffy tail, black button eyes and a tiny pink nose. Preserve this product identity in every shot.
```

要点：只声明 6 个可见特征（圆软白绒体／小尖耳／单眼灰斑／灰蓬松尾／黑纽扣眼／粉小鼻），不写尺寸比例、不写材质光学属性、不写「无缝」「平底」。**短即是稳。**

中文侧对应描述（`films.py` L32 `WALULU`，用于分镜表与报告，不进 H3 提示词）：

```text
白色毛绒 AI 伙伴「瓦露露」：圆软白色绒体、小尖耳、左眼一圈灰色眼斑、灰色蓬松尾巴、黑色纽扣眼、粉色小鼻头，面部柔软闭合，头与尾由体内舵机驱动，绒体尺寸约一个成人前臂长
```

---

## 3. 姿态锁（按镜追加，纯正向计数）

H3 硬规则②：**否定句里的名词会被画出来**。不能写 `no legs` / `no extra tail`，只能声明「唯一凸起物是什么」。

### 3.1 抱姿镜 `HELD_FIX`（`films.py` L465，适用 P1 镜号 {1,2,6}）

```text
 The plush body is one continuous rounded shape whose only protrusions are exactly two small pointed ears and one gray fluffy tail; it is cradled lying across her forearms with its face turned toward the camera, the gray eye patch and both black button eyes clearly readable.
```

三件事同时锁：①唯一凸起＝两耳＋一灰尾（杜绝长腿长爪）②横托前臂（杜绝竖抱坐姿）③脸朝镜头且灰斑与双黑眼可读（杜绝无脸白团）。

### 3.2 膝上趴姿镜 `LAP_FIX`（`films.py` L475，适用 P1 镜号 {5}）

```text
 The cat rests as one continuous rounded loaf on her lap, its only protrusions are exactly two small pointed ears and one short gray fluffy tail lying along its own body, its face turned toward the camera with the gray eye patch and both black button eyes clearly readable.
```

根因记录：首轮英文写 `the gray tail swaying at the lower edge of frame` 且没指定猫的位置 → H3 把猫竖抱、把灰尾画成垂到画面下缘的长条（读成一条腿）。修法＝**尾巴短 ＋ 贴在猫自己身体后侧 ＋ 猫平趴成 loaf**。

### 3.3 触摸微距镜 `B_MACRO_SIZE` / `B_MACRO_CAM`（`films.py` L494/L497）

```text
a side-angle macro close-up of the woman's right hand and the white plush toy, her face out of frame but the cat's face staying fully visible in the same frame, its gray eye patch, both black button eyes and pink nose readable:
```
```text
static side-angle macro at the toy's eye level
```

根因记录：首轮俯拍微距只拍到背，成片是一团无脸白绒。修法＝**侧向机位 ＋ 猫眼高度 ＋ 猫脸必须同框可读**。微距镜不得配在画口型（见 §5）。

---

## 4. 交互形态锁（MOTION_LOCK，逐字原文）

`asset_lib.py` L48 —— 只允许产品**真实具备**的动作，幅度受限。这是「不是普通毛绒」的证据，也是形态不跑飞的护栏：

```text
The toy expresses itself only through two small smooth servo motions: the head tilts up or turns aside by a small angle, and the gray tail sways slowly from side to side. The plush body itself stays settled and keeps its loaf shape; the face stays soft and closed at all times. Its voice comes from a speaker inside the body as a soft childlike synthetic tone. The toy stays in place on the surface or in the hands that hold it.
```

配套 `GUARD_BASE`（`films.py` L317，P2/P3 及 B 版使用）：

```text
The white plush toy keeps a soft closed face with black button eyes and a tiny pink nose; its head and gray fluffy tail move only through small smooth internal servo motion; the plush body stays soft and settled; its voice comes from a body speaker as a soft childlike synthetic tone.
```

计数句（P1，接在锁后）：

```text
Exactly one white plush toy and exactly one woman in frame.
```

> ⚠ 历史误判纠正：旧 `WALULU_GUARD`（H3 生成妥协版：无嘴／不动肢体／静止如普通毛绒）**是生成约束，不是产品事实**。现行锁允许头/尾小幅平滑舵机运动，对齐官方卖点（头尾各 2 组金属舵机、摇头摆尾、尾巴多自由度）；保留面部柔软闭合、黑纽扣眼、粉鼻、不发光、不眨眼。

---

## 5. 通用禁入与镜头分工（GUARD_COMMON，逐字原文）

`films.py` L416：

```text
No children, no child figures, no child voices, and no child-product interaction appear at any point; the child exists only through what the adults say. No on-screen text, no screens, no app interfaces. Ordinary plush toys are treated with respect: they are good to hold and emotionally valuable, never mocked, never shown as forgotten or inferior.
```

三条来自产品口径与合同红线，不可删：
1. **孩子只存在于大人口中**（AI 生成片无儿童出镜；未成年人实拍需监护人授权，属另一条线）。
2. **不写屏幕/文字/APP 界面**，且 `FRAME` 里明写 `Render no text, captions, watermarks, or subtitle bars anywhere in the image.`（字幕后期加，画面底部五分之一留白）。
3. **尊重普通毛绒**：好抱、有情感价值，不嘲笑、不写成「被遗忘／ inferior」。禁止「谁记得更多」「抱完就忘」式对战（火娃 2026-11-19 口径）。

镜头分工硬规则（H3 ③）：**复杂动作与在画口型不同镜**。顺摸/逆摸两种反应镜一律写成画外音、唇不可见（`VO_SHOTS` / `VO_ACTION`）；口型镜一律静态或结果态。玩具答句独占一镜且 `without any mouth movement`（它没有嘴，声音来自机身喇叭）。

---

## 6. 真实感三件套（去 AI 感，逐字原文）

AI 感四个来源逐项对应：①STYLE 写 Cinematic → 电影级完美打光＋样板间；②EMOTE 写夸张 sketch-comedy → 表情失真；③参考图是灰底棚拍渲染图 → 继承渲染质感；④没写皮肤纹理/年龄/生活痕迹。

### 6.1 `REALISM_STYLE`（`asset_lib.py` L64）

```text
Handheld smartphone footage shot by a family member at home, vertical 9:16, natural available window light mixed with a warm ceiling lamp, ordinary domestic interior with lived-in clutter, the image has mild sensor grain, slightly imperfect focus and natural handheld micro-movement, colors are ordinary and slightly muted, the framing is casual and off-center the way a real person holds a phone.
```

### 6.2 `REALISM_SKIN`（`asset_lib.py` L73，拼在 EMOTE 开头）

```text
The woman's skin shows real texture: visible pores on the cheeks and nose, fine lines at the outer eyes, natural uneven skin tone with slight redness around the nose, a little shine on the forehead, no smoothing and no beauty filter. Her expression stays conversational and restrained, the way a person talks to a friend across a table: small natural mouth movements, relaxed brows, occasional blink, subtle asymmetry between the two sides of the face.
```

配套 EMOTE 尾句（`films.py` L410）：

```text
Her gestures stay small and everyday: a hand resting on the toy, one finger raised, palms opened halfway; she shifts her weight, glances down at the toy and back to the lens, swallows between sentences. The spoken Mandarin lines keep their exact wording.
```

### 6.3 `REALISM_SCENE`（`asset_lib.py` L86，纯正向计数占满台面/墙面/地面）

```text
The room looks genuinely lived in, and the surfaces are inventoried exactly: the coffee table top holds exactly one black remote control and one small stack of white mail envelopes, and the rest of the table top is bare light wood; a folded blanket lies over the sofa arm and the cushions are slightly dented from use; the wall behind the sofa is plain painted cream plaster; the floor is bare wood planks; a child's drawing is taped to the wall above the low wood TV cabinet, which carries exactly one trailing potted plant. Daylight from the window is uneven and slightly overexposed on one side, the ceiling lamp adds a warmer patch on the other side, shadows have soft but visible direction.
```

> 关键教训：换掉场景参考图但**文本还在点名要那些物件**＝白换。不写 `no mug / no cable / no slippers`，而是把每个表面用「exactly one …」占满。

### 6.4 `FRAME_EN`（`films.py` L385，手机随手拍构图）

```text
Frame for vertical 9:16 portrait the way a person actually holds a phone: keep the speaking person's eyeline near the upper third, the plush toy in the lower middle third, the background stays readable rather than melted away, the horizon may sit a degree or two off level, and leave the bottom fifth of the frame as uncluttered negative space reserved for subtitles added later. Render no text, captions, watermarks, or subtitle bars anywhere in the image.
```

### 6.5 中文一致性尾注 `LOCK_M`（`films.py` L42，每镜中文分镜末尾追加）

```text
（同一人：鹅蛋脸低马尾米白针织衫；同一份：白色绒体灰眼斑灰尾粉鼻黑纽扣眼；同一张浅木茶几，左侧窗光）
```

---

## 7. 勿回退清单（踩过坑的，别再走一遍）

| # | 错误做法 | 后果 | 正确做法 |
|---|---|---|---|
| 1 | 叠 `PRODUCT_LOCK`（seamless loaf／flat underside／眼径 1/6／哑光无反光／绒毛 3mm） | 过度约束，猫被压成无脸白团 | 用 §2 的短 `V1_PROPS` |
| 2 | 恒喂 `PROD-WALULU_face_macro.jpg` 作 R4 垫图 | 同上；文件已移入 `assets/_rejected/` | 微距图**不得再作垫图**，产品基准只用 turnaround |
| 3 | 4 路参考图（妈妈正＋侧＋产品＋场景照片） | 产品权重 25%，灰尾独立灰球／垂腿／圆球身／头顶多灰球 | 2 路；抱姿镜 3 路 |
| 4 | 写 `no legs` / `no extra tail` / `no mug` | 否定句名词被画出 | 纯正向计数「唯一凸起是…」「台面只有…」 |
| 5 | 微距镜配在画口型 / 俯拍只拍到背 | 丢台词 ＋ 无脸白绒 | 画外音唇不可见 ＋ 侧向猫眼高度机位 |
| 6 | 抱姿镜只喂桌面 turnaround | 模型按真猫先验补出前爪与腿、变竖立坐姿 | 补喂 `PROD-WALULU_held.jpg` ＋ `HELD_FIX` |
| 7 | 膝上镜写「灰尾在画面下缘摆动」 | 灰尾被读成一条垂下的腿 | `LAP_FIX`：短尾贴自身身体后侧 |
| 8 | 收尾动作「端起热水杯」 | 杯子是不合理物件（火娃框掉） | 纯抱姿收尾，音效去掉杯底磕桌声 |
| 9 | 不登场资产的参考图仍喂 / 文本仍提标号 | 幽灵角色被画出来 | H3 规则①：不喂且文本不提 R 标号 |
| 10 | 参考图带字幕直接喂 | 字幕被画进成片 | 先 crop 裁掉 |

---

## 8. 验收 checklist（逐帧 ＋ 逐句双验，两条独立 seed 方差轴）

**画面轴（逐帧）**
- [ ] 抽帧覆盖每单元 t=0/2/4s，抱姿镜与微距镜必查。
- [ ] 唯一凸起＝两耳＋一灰尾；无腿、无爪、无第二只猫、无头顶多余灰球。
- [ ] 灰斑在单眼、双黑纽扣眼可读、粉鼻居中；面部柔软闭合、不发光。
- [ ] 灰尾贴在猫自己身上，不是独立灰球、不是垂下长条。
- [ ] 抱姿＝横托前臂、脸朝镜头；膝上＝平趴 loaf。
- [ ] 微距镜猫脸同框可读（不是只有背）。
- [ ] 画面无烧录字幕/水印/文字条；底部五分之一留白。
- [ ] 场景物件与正向计数清单一致（台面只有遥控器＋信件）。
- [ ] 切点：N 镜＝N−1 切点；双阈值 0.20/0.08 检出合并 ＋ 0.25s 去重后与设计切点 ±0.35s 逐一对齐。

**声音轴（逐句）**
- [ ] ASR 句数＝设计句数，0 丢句（P1 双版本均 18/18）。
- [ ] 相似度 ≥0.72 为过线；**踩线必须第二模型复核**。
- [ ] 双模型同错＝真丢字；**跨 seed 转写完全一致＝发音层问题，换 seed 无效**。
- [ ] H3 忽略句中标点，加停顿无效 → **改措辞避开压读音段**（实例：「慢慢摇」→「摇起来」，卖点与汉字数不变）。
- [ ] 字幕用字符级时间轴 ＋ SequenceMatcher 对齐，**不能按 whisper 分段下标一一对应**。
- [ ] 取时长直接 ffprobe `format=duration`（`A.probe()` 不含 `Duration:`，正则猜会静默回退 5.0s）。

**实测基线（P1 双版本，2026-12-10）**
- 736×1280，6 单元各 5.184s，成片 31.104s（设计 30s）。
- A 版：18 镜／设计 17 切点／实测 17（双阈值均 17）；18 句全命中，最低相似度 0.778。
- B 版：18 镜／设计 17 切点／0.20 阈值 16、0.08 阈值 19 → 合并去重 17/17 对齐；18 句全命中，最低相似度 0.812，字符覆盖 U04 0.978／U05 0.977（个别字转写差异，非丢句）。

---

## 9. 在新片里复用的最短路径

1. 参考图：只准备**妈妈 1 张 ＋ `R3_walulu_turnaround.jpg`**；有抱姿镜再加 `PROD-WALULU_held.jpg`。
2. PROPS：原样贴 §2 `V1_PROPS`。
3. 按镜追加姿态锁：抱姿 §3.1／膝上 §3.2／微距 §3.3。
4. GUARD：§4 `MOTION_LOCK`（或 `GUARD_BASE`）＋ `Exactly one white plush toy and exactly one woman in frame.` ＋ §5 `GUARD_COMMON`。
5. 要真实感：STYLE/SKIN/SCENE/FRAME 换成 §6 四段；要电影感：保留 `V1_STYLE`，但**产品锁与路数规则不变**。
6. 模块顺序严格对齐 `_引擎/.comfy/prompts.py` 的 `build()`：
   `[Shot 1] STYLE → CHARS → PROPS → SCENE → FRAME → SPEAKERS → EMOTE → shot1 → GUARD`，
   后续 `[Shot N] At 00:XX.XXX, the camera cuts to … <d>[Mandarin Chinese] 台词</d>`，
   末尾 `overall_soundscape` ＋ `non_diegetic_music`。**[Shot 1] 不带时码。**
7. `overall_soundscape` 必须显式列出全部 spoken lines（写 "No other voices" 会压掉对白）。
8. 台词对象锚定画内已有物体（`asking the R3 white plush toy`），否则模型自补听众并复制角色。
9. 生成后跑 §8 双轴验收，不合格按 §7 对照排查，**不要靠加约束条数救**。

---

## 10. 版本记录

| 日期 | 变更 | 依据 |
|---|---|---|
| 2026-12-09 | 定位抱姿长肢/微距无脸根因；移除 face_macro 垫图；A 版只修 U01/U06 | 火娃宫格标注 |
| 2026-12-10 | 定位 B 版形态变异根因＝4 路稀释；B 对齐 2 路；撤妈妈侧面与场景照片 | 火娃复核裁定 |
| 2026-12-10 | U05 回退 take 880317（新 seed 出现第二只白猫＋灰尾脱体＋棕皮鞋，一票否决）；U03 改措辞后定稿 seed 770412 | 逐帧＋三引擎 ASR 裁决 |
| 2026-12-10 | 本规范 v1.0 定稿，双版本 18 镜形态全合格、18 句 0 丢句 | 实测 QC ＋ ASR 校准 JSON |
