# -*- coding: utf-8 -*-
"""
Walulu 22s 独白短片《你依靠我的时候》MiniMax H3 提示词（mono22）
=================================================================
对标素材：抖音 dy:7712730226115708992「霉豆腐猫：你依靠我的时候有没有想过
我会被压扁……」（Kkivi，22.3s，蝉妈妈·带货视频搜索，关键词「毛绒」，
内容类型＝拟人内心独白型，gear_hint＝照搬）。
公开永久链接：https://www.douyin.com/video/7712730226115708992

为什么选它做「产品直接替换」：
  1. 形态同构：原片是猫形毛绒抱枕；Walulu R3 参考图本身就是白绒猫脸毛绒
     （单眼灰 patch＋灰绒尾＋粉鼻＋无嘴），替换不需要改造型。
  2. 交互同构：原片靠「人把重量依靠/抱上去」的被动接触出戏；Walulu 同样
     是被抱、被依靠的毛绒，物理交互方式一致。
  3. 发声同构：原片给毛绒配第一人称内心独白、不张嘴；这与 v05 已验收的
     WALULU_GUARD「无嘴＋S3 合成内心独白」完全同构，**全片零口型镜**，
     直接规避 H3 复杂动作＋口型同镜丢台词的最大风险。
  4. 无孩子出镜、无童声（真人）、无价格、无贬损普通毛绒，红线天然不触。

复用而非重写：
  - STYLE / GUARD / WALULU_GUARD / SOUND_BASE / MUSIC_DEFAULT 直接取自
    prompts.py（v05 已验收模块），不另造口径。
  - 输出契约与 prompts.build() 一致：integrated_multimodal_description
    + overall_soundscape + non_diegetic_music。
  - 提交/回收复用 comfy_driver.run_unit()，见 mono22_run.py。

与 v05 主片的差异（刻意不复用的模块）：
  - 不用 CHARS（含 R2 外星人）→ 本片只有妈妈＋Walulu，外星人不登场。
  - 不用 EMOTE（快嘴夸张表演）→ 本片是慢速温柔独白，改用 PERF_MONO。
  - 不用 FRAME 的「two characters 左右三分」→ 改用 FRAME_MONO 单人＋玩具。
  - 不用 SPEAKERS 三声部 → 只有 S3 一个声部，妈妈全程不说话。

参考图槽位（关键）：
  comfy_driver 的模板把 ref_image_1 预接 R1（妈妈）、ref_image_2 预接 R2
  （外星人），build_graph 只增不删。若直接传 refs=["R1","R3"]，外星人仍会
  被接进 slot2 并被「吸引」进画面（v03 教训）。故 mono22_run.py 在提交前把
  node 365 的文件覆盖为 R3_face_clean.jpg（Walulu 无嘴脸特写，已裁掉原图
  底部字幕带），slot2/slot3 同为 Walulu 本体，文本显式声明 R2 与 R3 是
  **同一只**玩具，并用纯正向计数「exactly one」压住复制。

H3 硬规则遵循：①不登场参考图不喂、文本不提标号；②禁入用纯正向计数；
③本片无口型镜，动作与独白可同镜；④soundscape 显式列出全部 spoken lines；
⑤无同镜双声部。台词对象锚定画内已有物体（the R3 white plush cat toy）。

诚实标注：原片未本地化、未跑 whisper（火娃要求先不急跑）。下列逐镜时码是
按「钩子文案＋拟人内心独白型」推定的复刻骨架，**不是实测逐镜对齐**；如需
精确对齐，先下载原片再跑 qianchuan/breakdown.py --align-txt。
"""

import prompts as P

# ----------------------------------------------------------------------------
# 共用模块（复用 v05 已验收口径）
# ----------------------------------------------------------------------------
STYLE = P.STYLE
GUARD = P.GUARD
WALULU_GUARD = P.WALULU_GUARD
SOUND_BASE = P.SOUND_BASE
MUSIC_DEFAULT = P.MUSIC_DEFAULT

# 只有妈妈登场：R1 描述逐字沿用 prompts.CHARS 的女性部分，不含外星人。
CHARS_MONO = (
    "Use R1 to preserve the adult Chinese woman's exact facial features, hairstyle, "
    "makeup, and clothing: a woman around thirty with refined office-worker elegance, "
    "dark hair loosely tied in a low ponytail with soft face-framing strands, wearing a "
    "cream ribbed knit sweater and taupe-brown tailored trousers. Preserve these details "
    "in every shot. Exactly one adult woman appears in this film."
)

# R2 与 R3 是同一只 Walulu：脸特写＋六视图转身，显式声明同一物体防复制。
PROPS_MONO = (
    "Use R2 and R3 to preserve the exact appearance of one single white plush cat toy, "
    "the same toy shown twice: R2 is a close-up of its face and R3 is a six-view "
    "turnaround of its whole body. It is a soft round white plush body with small "
    "pointed ears lined in pale pink, a gray patch around one eye, a gray fluffy tail, "
    "two glossy black button eyes and a tiny pink nose on seamless white fur. Exactly "
    "one white plush cat toy appears in frame in every shot, and it is the same toy "
    "from the first shot to the last. Preserve this product identity in every shot."
)

# 单人＋玩具的 16:9 字幕安全构图（沿用 v05 底部五分之一净空口径）
FRAME_MONO = (
    "Frame for 16:9 widescreen: keep the woman and the plush toy together in the middle "
    "third of the frame, put the eyeline on the upper third line, and leave the bottom "
    "fifth of the frame as uncluttered negative space reserved for subtitles added later. "
    "Render no text, captions, watermarks, or subtitle bars anywhere in the image."
)

# 只有一个声部：S3 玩具内心独白（沿用 v05 已验收音色描述）。妈妈全程不出声。
SPEAKERS_MONO = (
    "One single voice is heard in this film: (S3) the white plush cat toy, a soft "
    "childlike synthetic inner-monologue voice, clear, gentle and calm, at conversational "
    "volume, as if the toy is thinking aloud to itself. The woman's lips stay softly "
    "closed and relaxed in every shot, her breathing quiet and visible only as a small "
    "movement of her shoulders; the toy's plush face stays completely still while its "
    "inner-monologue voice speaks."
)

# 慢速温柔表演（替代 v05 的快嘴 EMOTE）
PERF_MONO = (
    "Perform every beat with slow, warm, unhurried tenderness: small soft smiles, gentle "
    "closed-eye leans, one slow thumb stroke across the plush fur, a quiet settling of "
    "the shoulders; each movement is small and real, never exaggerated, never theatrical, "
    "while the toy's inner-monologue lines keep their exact wording and calm pace."
)

SC_SOFA = (
    "The corner of a low fabric sofa in the living room of a modern minimalist apartment "
    "at dusk: a warm yellow floor lamp at frame right, cool dusk light through a large "
    "window at frame left, a cream knitted throw and one plain linen cushion on the sofa, "
    "the light wood coffee table softly out of focus behind. Fine film grain, cinematic "
    "shallow depth of field."
)

# 正向计数锚：压住「复制角色/复制玩具」与「画出儿童」两类历史事故
ANCHOR = (
    "The only figures in the whole film are exactly one adult woman and exactly one white "
    "plush cat toy resting on the sofa; the story is told entirely through the toy's "
    "inner monologue while the woman holds and leans on it."
)


def build_mono(shots, soundscape, scene=SC_SOFA, music=MUSIC_DEFAULT):
    """与 prompts.build() 同一输出契约，只换成本片需要的模块组合。"""
    head = (
        "integrated_multimodal_description: [Shot 1] " + STYLE + " "
        + CHARS_MONO + " " + PROPS_MONO + " " + scene + " " + FRAME_MONO + " "
        + SPEAKERS_MONO + " " + PERF_MONO + " " + ANCHOR + " " + shots[0] + " "
        + GUARD + " " + WALULU_GUARD
    )
    body = head
    for s in shots[1:]:
        body += "\n\n" + s
    return (body + "\n\noverall_soundscape: " + soundscape
            + "\n\nnon_diegetic_music: " + music)


# ----------------------------------------------------------------------------
# MONO01｜0-10.125s｜钩子：被依靠的委屈独白＋反转｜5 刀｜37 字
# 原片钩子「你依靠我的时候有没有想过我会被压扁」逐字保留（照搬档）。
# ----------------------------------------------------------------------------
MONO01 = build_mono([
    "A tight close-up at the sofa corner: the woman leans her cheek and the weight of "
    "her shoulder down onto the R3 white plush cat toy, and the plush body yields into a "
    "soft shallow dent under her weight, its fur pressing flat where she rests. The toy "
    "itself stays still; only the woman moves. Its soft synthetic inner-monologue voice "
    "begins, calm and slightly aggrieved, while its plush face stays completely still: "
    "<d>[Mandarin Chinese] 你依靠我的时候，</d>",

    "[Shot 2] At 00:01.800, the camera cuts to an extreme close-up of the R3 white plush "
    "cat toy's face: two glossy black button eyes, the gray patch around one eye, the "
    "tiny pink nose on seamless white fur, the face perfectly still. The woman's cheek "
    "rests against the top of its head at the edge of frame. The same inner-monologue "
    "voice continues on the same line, without any mouth movement: "
    "<d>[Mandarin Chinese] 有没有想过我会被压扁。</d>",

    "[Shot 3] At 00:03.600, the camera cuts to a medium close-up of the woman with her "
    "eyes gently closed, one arm curled around the plush toy, her shoulder line "
    "softening as she settles her weight. Her lips stay softly closed. The toy's "
    "inner-monologue voice turns playful and warm: "
    "<d>[Mandarin Chinese] 骗你的。</d>",

    "[Shot 4] At 00:05.600, the camera cuts to a close-up of the woman's fingertips "
    "slowly squeezing the toy's gray fluffy tail once; the tail moves only because her "
    "fingers move it, then rests still again. The corner of her mouth lifts into a small "
    "closed-lip smile. The inner-monologue voice continues: "
    "<d>[Mandarin Chinese] 我只想被你多抱一会儿。</d>",

    "[Shot 5] At 00:07.600, the camera cuts to a 16:9 medium shot: the woman draws the "
    "plush toy a little deeper into her arms and rests her chin on top of its head, both "
    "of them settling into stillness against the warm lamp light. The inner-monologue "
    "voice finishes the line softly and slowly, then leaves a quiet beat of room tone: "
    "<d>[Mandarin Chinese] 久一点也没关系。</d> The frame holds still for the final "
    "second, the bottom fifth of the frame left as clean negative space.",
], soundscape=(
    "Quiet dusk living-room tone underneath throughout, with faint fabric rustle of the "
    "knitted throw, one soft plush compression sound as the woman leans her weight down, "
    "and the distant city hum beyond the window. Spoken lines, all three in full and "
    "clearly audible, every one delivered by the white plush cat toy's soft synthetic "
    "inner-monologue voice: 你依靠我的时候，有没有想过我会被压扁。 / 骗你的。我只想被你 "
    "多抱一会儿。 / 久一点也没关系。 The woman stays silent for the whole unit, her lips "
    "softly closed; the only voice heard is the toy's inner monologue."
))

# ----------------------------------------------------------------------------
# MONO02｜10.125-20.25s｜落点：会记事的陪伴＋首尾呼应｜6 刀｜44 字
# 记忆只作「陪伴延续」的可选支撑：不比较谁记得更多、不贬损普通毛绒。
# ----------------------------------------------------------------------------
MONO02 = build_mono([
    "A close-up at the same sofa corner: the woman loosens her hold a little and looks "
    "down at the R3 white plush cat toy's face, her thumb stroking once across the gray "
    "patch around its eye. The toy stays still in her hands. Its soft synthetic "
    "inner-monologue voice speaks, gentle and unhurried: "
    "<d>[Mandarin Chinese] 你今天说的那句话，</d>",

    "[Shot 2] At 00:01.700, the camera cuts to a medium close-up: the woman props the "
    "plush toy upright against the linen cushion so its face turns toward her, then "
    "rests her hand beside it. Her lips stay softly closed, a small warm smile on her "
    "face. The inner-monologue voice finishes the line: "
    "<d>[Mandarin Chinese] 明天我还记得。</d>",

    "[Shot 3] At 00:03.400, the camera cuts to an extreme close-up of the R3 white plush "
    "cat toy's still face in raking warm lamp light, the white fur texture and the gray "
    "eye patch clearly readable, the two glossy black button eyes catching a small soft "
    "highlight. The inner-monologue voice introduces itself calmly: "
    "<d>[Mandarin Chinese] 我是瓦露露，</d>",

    "[Shot 4] At 00:05.100, the camera cuts to a 16:9 medium shot: the woman leans back "
    "down onto the plush toy, returning to the exact composition of the opening shot, "
    "her cheek against its head. The inner-monologue voice continues: "
    "<d>[Mandarin Chinese] 一只会记事的毛绒。</d>",

    "[Shot 5] At 00:06.800, the camera cuts to a close-up of the woman's relaxed face "
    "and the plush toy's still face side by side, her eyes half closed, the warm lamp "
    "steady behind them. The inner-monologue voice slows further: "
    "<d>[Mandarin Chinese] 你慢慢说，我慢慢记。</d>",

    "[Shot 6] At 00:08.500, the camera cuts to a tight two-subject close-up of the woman "
    "and the plush toy resting together, both completely still, the knitted throw "
    "softly out of focus behind. The inner-monologue voice lands the last line and then "
    "falls silent: "
    "<d>[Mandarin Chinese] 今晚，也让你靠着。</d> The warm lamp holds steady and the "
    "frame settles still for the final second, the bottom fifth of the frame left as "
    "clean negative space for subtitles added later.",
], soundscape=(
    "The same quiet dusk living-room tone continues, with faint fabric settling, one soft "
    "plush compression sound as the woman leans back down, and the distant city hum. "
    "Spoken lines, all three in full and clearly audible, every one delivered by the white "
    "plush cat toy's soft synthetic inner-monologue voice: 你今天说的那句话，明天我还 "
    "记得。 / 我是瓦露露，一只会记事的毛绒。你慢慢说，我慢慢记。 / 今晚，也让你靠着。 "
    "The woman stays silent for the whole unit, her lips softly closed; the only voice "
    "heard is the toy's inner monologue, ending in a quiet beat of room tone."
))


UNITS = {
    "MONO01": (MONO01, 10),
    "MONO02": (MONO02, 10),
}

# 喂图清单：只有妈妈＋Walulu 本体（slot2 由 mono22_run.py 覆盖为干净脸特写）
REFS = {
    "MONO01": ["R1", "R3"],
    "MONO02": ["R1", "R3"],
}

# slot2 覆盖文件：Walulu 无嘴脸特写（已裁掉原参考图底部字幕带，避免 H3 画出文字）
REF_FACE = "R3_face_clean.jpg"

# 台词清单（用于字数/语速自检与后期字幕，顺序即成片顺序）
LINES = {
    "MONO01": ["你依靠我的时候，有没有想过我会被压扁。",
               "骗你的。我只想被你多抱一会儿。",
               "久一点也没关系。"],
    "MONO02": ["你今天说的那句话，明天我还记得。",
               "我是瓦露露，一只会记事的毛绒。你慢慢说，我慢慢记。",
               "今晚，也让你靠着。"],
}

# 成片时码：H3 每单元实际 10.125s（v05 实测），尾帧并入末镜
UNIT_REAL = 10.125


def _spoken(s):
    return sum(1 for ch in s if ch.strip() and ch not in "，。！？、…—·「」『』")


if __name__ == "__main__":
    import io
    import re
    import sys
    out = io.TextIOWrapper(open(1, "wb", closefd=False), encoding="utf-8")
    total_cuts = 0
    total_chars = 0
    bad = []
    for uid in sorted(UNITS):
        pt, dur = UNITS[uid]
        cuts = pt.count("[Shot ")
        lines = LINES[uid]
        chars = sum(_spoken(x) for x in lines)
        total_cuts += cuts
        total_chars += chars
        # 口部/口型违禁词自检：本片玩具无嘴、妈妈不说话，不得出现口型同步描述
        for w in ("lips moving", "open mouth", "mouth opens", "she speaks",
                  "he speaks", "her lips move", "speaks with her lips"):
            if w in pt.lower():
                bad.append((uid, w))
        # 不登场参考图标号不得出现在文本里（外星人/一二三代/包装/赠品）
        for tag in ("R4", "R5", "R6", "R7", "R8", "R9"):
            if tag in pt:
                bad.append((uid, "提及未喂图 " + tag))
        if "alien" in pt.lower():
            bad.append((uid, "alien 不登场"))
        print("%s  %ss(实际%.3fs)  %d刀  均镜%.2fs  %d句  %d字  语速%.2f字/s  refs=%s"
              % (uid, dur, UNIT_REAL, cuts, UNIT_REAL / cuts, len(lines), chars,
                 chars / UNIT_REAL, REFS[uid]), file=out)
        for i, ln in enumerate(lines, 1):
            print("    句%d %2d字  %s" % (i, _spoken(ln), ln), file=out)
    real = UNIT_REAL * len(UNITS)
    print("合计 %d 单元 / %.3fs / %d 刀 / 均镜 %.2fs / %d 字 / 整体 %.2f 字每秒"
          % (len(UNITS), real, total_cuts, real / total_cuts, total_chars,
             total_chars / real), file=out)
    print("自检:", "通过（无口型违禁词、无未喂图标号、无外星人）" if not bad else bad,
          file=out)
    sys.exit(1 if bad else 0)
