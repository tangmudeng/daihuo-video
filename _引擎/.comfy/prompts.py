# -*- coding: utf-8 -*-
"""
Walulu《它接得住孩子那句话》MiniMax H3 提示词（16:9 快切版 v05）
=================================================================
v05 相对 v04 的变更（火娃 2026-12-07 六条反馈）：
  1. 表演强度：新增 EMOTE 模块——挑眉/瞪眼/张嘴惊呼/倒吸气/大耸肩/大幅度
     手势/突入定格倾身，只加表演强度，不改叙事与台词含义（对标快嘴夸张感）。
  2. U01 钩子重做：二代玩具装进**普通牛皮纸礼盒＋红缎带**（不喂 R6、文本不提
     R6）；妈妈纠结自白；外星人窗外突现拍窗；"住手。／干嘛？我正在包礼物呢。"
     吃灰质问链移到 U02 开头（"你送了七八个玩具，个个吃灰。／是玩具的问题，
     还是你的问题？"），U01 尾刀外星人定格逼视留悬念。
  3. 互动顺序：所有唤醒交互改为**妈妈先问、玩具后答**（U07 "瓦露露，在吗？"
     →"我在。"），问与答拆独立镜头，杜绝跳帧跳词。
  4. 玩具对白完整说完、妈妈不接话：U10/U11/U12 逐句加静音子句
     （her lips close completely and she utters no word at all while...）。
  5. WALULU_GUARD v05 无嘴版：脸上只有两颗亮黑纽扣眼＋单眼灰 patch＋粉鼻、
     无缝白绒，不张嘴不动唇；台词全部以内心独白式柔和合成音发出（image#1 基准）。
  6. 结尾冲突重做：U07 外星人从身后**拿出** R3 并介绍第三代核心卖点
     （"接得住话，还都记得住"）；U13 尾刀两手按玩具的冲突引子；U14
     "你这台给我吧。／想得美。"＋外星人耸肩放下 R6/R7（想要自己订）＋
     赠品按实物参考图呈现（头套/发卡占 U14 闲置的 R4/R5 槽位——conditioning 后端
     实测只接受 8 路参考图）。

格式依据: F:/夸克下载/minmax/H3提示词.md；配方依据 history 记录6（已验收）。
节奏依据: rhythm-method.md（B 片 2.18s/镜、每句跨 2.19 刀、每刀 11 字）。
H3 硬规则：①不登场的产品/包装/赠品参考图不喂、文本不提标号；②禁入用纯正向
计数；③复杂动作与口型台词分镜；④soundscape 显式列出全部 spoken lines；
⑤同镜双声部两句必拆独立口型镜。
"""

# ----------------------------------------------------------------------------
# 共用模块
# ----------------------------------------------------------------------------
STYLE = "Cinematic live-action, 16:9 widescreen, photorealistic, warm-cool contrast."

CHARS = (
    "Use R1 to preserve the adult Chinese woman's exact facial features, hairstyle, "
    "makeup, and clothing: a woman around thirty with refined office-worker elegance, "
    "dark hair loosely tied in a low ponytail with soft face-framing strands, wearing a "
    "cream ribbed knit sweater, taupe-brown tailored trousers and brown flat shoes. "
    "Use R2 to preserve the silver-gray humanoid alien's exact body proportions, skin "
    "tone, head-fin shape, large dark eyes, and clothing: tall, slender, with an "
    "androgynous adult male presence. Preserve these details in every shot."
)

# v05 夸张表演模块：只加表演强度，不改叙事与台词
EMOTE = (
    "Perform every beat with exaggerated sketch-comedy energy: raised brows, widened "
    "eyes, open-mouthed gasps, sharp drawn-in breaths, big shrugs, sweeping palm "
    "gestures, finger counting, sudden freeze-frame leans toward the other character; "
    "each reaction lands hard and fast in one beat, never subtle, never flat, while the "
    "spoken Mandarin lines keep their exact wording."
)

PROPS_ALL = (
    "Use R3 to preserve the exact appearance of the third-generation white plush AI "
    "companion toy: a soft round white plush body with small pointed ears, a gray patch "
    "around one eye, a gray fluffy tail, black button eyes and a tiny pink nose. "
    "Use R4 to preserve the exact appearance of the first-generation classic honey-brown "
    "teddy bear with softened collapsed ears and no electronics at all. "
    "Use R5 to preserve the exact appearance of the second-generation mint-green plush "
    "toy with one round pale-yellow speaker button on its belly and a taped battery "
    "cover on its back. Preserve these three product identities in every shot."
)

PROPS_WALULU = (
    "Use R3 to preserve the exact appearance of the third-generation white plush AI "
    "companion toy: a soft round white plush body with small pointed ears, a gray patch "
    "around one eye, a gray fluffy tail, black button eyes and a tiny pink nose. "
    "Preserve this product identity in every shot."
)

PROPS_GEN2 = (
    "Use R5 to preserve the exact appearance of the second-generation mint-green plush "
    "toy with one round pale-yellow speaker button on its belly and a taped battery "
    "cover on its back: it is the toy the woman handles in this unit. Preserve this "
    "product identity in every shot."
)

PROPS_GEN12 = (
    "Use R4 to preserve the exact appearance of the first-generation classic honey-brown "
    "teddy bear with softened collapsed ears and no electronics at all. Use R5 to "
    "preserve the exact appearance of the second-generation mint-green plush toy with "
    "one round pale-yellow speaker button on its belly and a taped battery cover on its "
    "back. Preserve these two product identities in every shot."
)

PROPS_PACK = (
    "Use R6 to preserve the exact appearance of the brand gift box: a turquoise rigid "
    "box with a lift-off lid and a silver foil cat-head logo with the word Walulu on "
    "the lid. Use R7 to preserve the exact appearance of the brand paper bag: a "
    "turquoise shopping bag with twisted rope handles and the same silver foil cat-head "
    "logo. Preserve these packagings in every shot they appear."
)

# v05 双12 赠品实物参考图（仅 U14 喂图与提及）。
# 注意：conditioning 后端实测只接受 ref_image_1..8 八路（object_info 标 max=9 但
# 传第 9 路报 TypeError），故赠品占用 U14 闲置的 R4/R5 槽位（本单元无一二代玩具）。
PROPS_GIFTS = (
    "Use R4 to preserve the exact appearance of the blue monster plush hood: a soft "
    "blue plush hood with two large pointed ears lined in pale pink, embroidered blue "
    "eyes and a big blue plush nose on its crown, and a row of white felt triangular "
    "teeth along the rim that frames the toy's face like an open mouth. Use R5 to "
    "preserve the exact appearance of the gift hair-clip set of five small fabric "
    "clips: a magenta knit bow with a gold thread center, a pink plush star, a pink "
    "plush flower, a pale pink bow with white lace trim, and a pink plush strawberry "
    "with green leaves. Preserve these gift items in every shot they appear."
)

# Walulu 无嘴内心独白硬约束（v05，image#1 基准）
WALULU_GUARD = (
    "The R3 white plush toy has no mouth at all: its face shows only two glossy black "
    "button eyes, a gray patch around one eye and a tiny pink nose on seamless white "
    "fur, exactly as in R3. It never opens a mouth, never moves lips, never glows or "
    "emits light, never blinks, and never moves its limbs, head, ears or tail; its body "
    "stays still like a normal plush. Every line of the toy is delivered as a soft "
    "childlike synthetic inner-monologue voice, as if thinking aloud, while its plush "
    "face stays completely still."
)

# 16:9 字幕安全构图
FRAME = (
    "Frame for 16:9 widescreen: place the two characters in the left and right thirds "
    "of the frame, keep the eyeline on the upper third line, and leave the bottom fifth "
    "of the frame as uncluttered negative space reserved for subtitles added later. "
    "Render no text, captions, watermarks, or subtitle bars anywhere in the image, "
    "except the silver foil Walulu logo printed on the brand packaging."
)

SPEAKERS = (
    "Three voices appear: (S1) the woman, an adult Chinese female voice around thirty, "
    "warm and slightly tired, with audible worry and fluster in the opening hook and a "
    "relieved softness later, natural conversational delivery, never declamatory; "
    "(S2) the alien, a low adult male voice with a sharp provocative edge in his "
    "challenges and a deadpan smug playfulness in his teases, no reverb; (S3) the white "
    "plush toy, a soft childlike synthetic inner-monologue voice, clear, gentle and "
    "calm, at conversational volume."
)

GUARD = (
    "No children, no child figures, no child voices, and no child-product interaction "
    "appear at any point; the child exists only through what the adults say. "
    "No brand logos other than the silver foil Walulu logo on the brand packaging, no "
    "on-screen text, no screens, no app interfaces. The older plush toys are treated "
    "with respect: they are good to hold and emotionally valuable, never mocked, never "
    "shown as forgotten or inferior."
)

# 逐单元场景
SC_ENTRY = (
    "The entryway of a modern apartment at night: a warm porch light above, a wooden "
    "shoe cabinet, and cool blue corridor light behind the doorway. Fine film grain, "
    "cinematic shallow depth of field."
)
SC_LIVING = (
    "The living room of a modern minimalist apartment at dusk: a warm yellow floor lamp "
    "at frame right, cool dusk light through a large window at frame left, a light wood "
    "coffee table and a low fabric sofa. Fine film grain, cinematic shallow depth of "
    "field."
)
SC_MICRO = (
    "An abstract miniature tabletop world in warm darkness: soft blurred plush-like "
    "hills, a single beam of warm light from above, floating dust motes, no readable "
    "objects. Fine film grain, cinematic shallow depth of field."
)
SC_SHELF = (
    "A quiet corner of the living room: a woven storage box with three compartments on "
    "a low wooden bench, lit by the warm floor lamp, the sofa softly out of focus "
    "behind. Fine film grain, cinematic shallow depth of field."
)
SC_TABLE = (
    "The light wood coffee table cleared for a demonstration, warm lamp light raking "
    "across its surface, the sofa and window softly out of focus behind. Fine film "
    "grain, cinematic shallow depth of field."
)
SC_CARD = (
    "The coffee table at night holding a plain brown kraft-paper gift box tied with a "
    "red satin ribbon, a small blank card and the white plush toy, the warm lamp "
    "dimming into cool dusk light from the window. Fine film grain, cinematic shallow "
    "depth of field."
)

SOUND_BASE = (
    "Quiet room tone continues underneath throughout, with faint fabric rustle, soft "
    "footsteps, and the occasional distant city hum beyond the window."
)

MUSIC_DEFAULT = (
    "A sparse warm piano motif at a slow tempo with sustained low cello underneath, "
    "kept very quiet beneath the dialogue, thinning out during fast-cut passages and "
    "returning softly at the ending."
)
MUSIC_NONE = "N/A"

# 参考图按单元清单：不登场的产品/包装/赠品不喂图（参考图会把物体吸引进画面）
REFS = {
    "U01": ["R1", "R2", "R5"],
    "U02": ["R1", "R2", "R5"],
    "U03": ["R1", "R2", "R5"],
    "U04": ["R1", "R2", "R5"],
    "U05": ["R1", "R2", "R4", "R5"],
    "U06": ["R1", "R2", "R4", "R5"],
    "U07": ["R1", "R2", "R3"],
    "U08": ["R1", "R2", "R3", "R4", "R5"],
    "U09": ["R1", "R2", "R3"],
    "U10": ["R1", "R2", "R3"],
    "U11": ["R1", "R2", "R3"],
    "U12": ["R1", "R2", "R3"],
    "U13": ["R1", "R2", "R3"],
    "U14": ["R1", "R2", "R3", "R4", "R5", "R6", "R7"],
}


def build(shots, scene, soundscape=SOUND_BASE, music=MUSIC_DEFAULT,
          props="all", pack=False, gifts=False, walulu_guard=False):
    if props == "walulu":
        p = PROPS_WALULU
    elif props == "gen2":
        p = PROPS_GEN2
    elif props == "gen12":
        p = PROPS_GEN12
    elif props == "none":
        p = ""
    else:
        p = PROPS_ALL
    if pack:
        p = (p + " " + PROPS_PACK).strip()
    if gifts:
        p = (p + " " + PROPS_GIFTS).strip()
    guard = GUARD + (" " + WALULU_GUARD if walulu_guard else "")
    head = (
        "integrated_multimodal_description: [Shot 1] " + STYLE + " "
        + CHARS + " " + p + " " + scene + " " + FRAME + " " + SPEAKERS + " "
        + EMOTE + " " + shots[0] + " " + guard
    )
    body = head
    for s in shots[1:]:
        body += "\n\n" + s
    return (
        body
        + "\n\noverall_soundscape: " + soundscape
        + "\n\nnon_diegetic_music: " + music
    )


# ----------------------------------------------------------------------------
# U01｜0-10s｜钩子：普通礼盒包歪＋纠结自白＋窗外突现＋住手｜6 刀
# ----------------------------------------------------------------------------
U01 = build([
    "A tight close-up of the woman's hands wrapping a plain brown kraft-paper gift box "
    "with a red satin ribbon on the shoe cabinet; the bow comes out crooked and she "
    "fumbles the ribbon ends, frustrated. Only her hands and forearms are in frame. No "
    "dialogue.",

    "[Shot 2] At 00:01.600, the camera cuts to a close-up of the woman's face: brows "
    "knitted, lower lip caught between her teeth, eyes full of worry as she murmurs to "
    "herself in her own adult voice, lips moving in sync with the Mandarin: "
    "<d>[Mandarin Chinese] 也不知道孩子会不会喜欢。</d>",

    "[Shot 3] At 00:04.200, the camera cuts to a medium shot from behind her shoulder: "
    "through the window glass behind the doorway the alien SUDDENLY appears outside in "
    "the cool blue night, one slender palm slapped flat against the glass, eyes wide; a "
    "sharp tap sounds on the glass and the woman's head snaps up with a drawn-in breath. "
    "No dialogue.",

    "[Shot 4] At 00:05.400, the camera cuts to a close-up of the alien now inside the "
    "room in a sudden freeze-frame lean over the cabinet, his silver-gray hand resting "
    "flat on the red satin ribbon, stopping the wrapping. He speaks with his lips "
    "moving in sync with the Mandarin, sharply and low: "
    "<d>[Mandarin Chinese] 住手。</d>",

    "[Shot 5] At 00:06.800, the camera cuts to a close-up of the woman jerking back, "
    "eyes wide, clutching the kraft-paper box to her chest in defiance. She speaks with "
    "her lips moving in sync with the Mandarin: "
    "<d>[Mandarin Chinese] 干嘛？我正在包礼物呢。</d>",

    "[Shot 6] At 00:08.800, the camera cuts to a 16:9 medium two-shot in the entryway: "
    "the alien on the left third leans in with one raised brow and unblinking stare, one "
    "long finger pointed at the box; the woman on the right third holds the box tighter, "
    "chin lifted. He says nothing yet; the silence is the challenge. Hold the stare for "
    "the final second.",
], scene=SC_ENTRY, props="gen2",
    soundscape="Entryway room tone with the crinkle of kraft paper and satin ribbon, one "
               "sharp tap on window glass, a caught breath, the woman's one worried "
               "murmur, the alien's one sharp spoken Mandarin line and the woman's one "
               "defiant spoken Mandarin line; no other voices.")

# ----------------------------------------------------------------------------
# U02｜10-20s｜吃灰质问链＋光球科普｜4 刀
# ----------------------------------------------------------------------------
U02 = build([
    "A 16:9 medium two-shot in the living room: the alien on the left third counts off "
    "on his fingers with exaggerated precision, one raised brow, while the woman on the "
    "right third still clutches the R5 mint-green toy. He speaks with his lips moving "
    "in sync with the Mandarin: <d>[Mandarin Chinese] 你送了七八个玩具，个个吃灰。</d>",

    "[Shot 2] At 00:02.400, the camera cuts to a close-up of the alien leaning in with "
    "a sudden freeze-frame tilt of his head as he presses the question, lips moving in "
    "sync with the Mandarin: <d>[Mandarin Chinese] 是玩具的问题，还是你的问题？</d> The "
    "woman's mouth falls open in a silent gasp, no sound from her.",

    "[Shot 3] At 00:05.000, the camera cuts to a medium shot as the alien opens his palm "
    "with a sweeping gesture and a single fist-sized warm-white orb of light coalesces "
    "above it, soft and restrained, no neon, no beams. He speaks with his lips moving in "
    "sync with the Mandarin: <d>[Mandarin Chinese] 凭这个。孩子每问一句，</d>",

    "[Shot 4] At 00:07.400, the camera cuts to a high-angle macro shot of the abstract "
    "miniature tabletop world as the orb lifts free of his palm, hovers at frame center "
    "and drifts across it; a second smaller light answers from the other side and a "
    "single thin warm line illuminates between them. The miniature surface is only "
    "smooth warm sand dunes under the single beam of light, holding nothing but dunes "
    "and floating dust motes, matching the dune-only miniature of the previous unit. "
    "The alien (S2) says in an off-screen voiceover: "
    "<d>[Mandarin Chinese] 大脑里就亮起一小簇光。</d> The orb stays one intact sphere "
    "and never bursts or scatters.",
], scene=SC_LIVING, props="gen2",
    soundscape="Quiet living-room tone underneath, one gentle chime as the orb rises and "
               "a faint second chime as the line of light forms. The spoken lines are "
               "the alien's four spoken Mandarin lines and no other voice; the woman "
               "gasps silently.")

# ----------------------------------------------------------------------------
# U03｜20-30s｜发球回球＋掉球＋科普示意声明｜4 刀
# ----------------------------------------------------------------------------
U03 = build([
    "A high-angle macro shot across the abstract miniature tabletop world, warm and "
    "dark. The alien (S2) says in an off-screen voiceover, plain and matter-of-fact: "
    "<d>[Mandarin Chinese] 科普示意，不是医学图像。</d>",

    "[Shot 2] At 00:02.600, the camera cuts to a macro shot as a warm-white orb is "
    "released from frame left and travels right, where a second hand of light catches "
    "it and a thin warm line glows between them. The alien (S2) says in an off-screen "
    "voiceover: <d>[Mandarin Chinese] 指给你看、问出口，是发球；</d>",

    "[Shot 3] At 00:05.000, the camera cuts to a close-up of the joined lights as the "
    "line brightens by one degree while his voice continues across the cut: "
    "<d>[Mandarin Chinese] 接住、回应，是回球。</d>",

    "[Shot 4] At 00:07.000, the camera cuts to a macro shot as a new orb is released and "
    "no hand appears; it dims by one degree, drops, and settles leaving a faint shallow "
    "mark on the surface, then the camera cuts within the same shot to a 16:9 medium "
    "two-shot in the living room where the alien opens both hands palm-up, offering the "
    "question back with a big shrug, while the woman on the right third holds the R5 "
    "mint-green toy with her mouth still open. He speaks with his lips moving in sync "
    "with the Mandarin: <d>[Mandarin Chinese] 球总掉地上，掉的是再问的意愿。</d> Hold "
    "the composition for the final second.",
], scene=SC_MICRO, props="gen2",
    soundscape="Warm quiet ambience with a soft dull tap as the orb settles and faint "
               "air movement; the living-room tone returns in the final shot. The only "
               "voice is the alien's spoken Mandarin lines.")

# ----------------------------------------------------------------------------
# U04｜30-40s｜妈妈转述＋锚点句｜3 刀｜呼吸口1｜撤音乐
# ----------------------------------------------------------------------------
U04 = build([
    "A close-up frames the woman from a slightly high angle in the living room. She "
    "thinks for a moment, her gaze dropping to the R5 mint-green toy in her arms, then "
    "lifting again toward the left of frame. Recalling, not guilty. Her two hands hold "
    "nothing but that toy. The alien (S2) says in an off-screen voiceover, low: "
    "<d>[Mandarin Chinese] 所以——他到底在问什么？</d> The light wood coffee table in "
    "front of her is completely bare.",

    "[Shot 2] At 00:02.200, the camera cuts to a medium close-up of the woman and pushes "
    "in with small amplitude at very slow speed, holding one long unbroken take. She "
    "speaks in her own adult voice with her lips moving in sync with the Mandarin, in a "
    "natural conversational tone as if remembering aloud: "
    "<d>[Mandarin Chinese] 他以前蹲在门口问我：妈妈，月亮为什么跟着我走？</d> She never "
    "sets the toy down. No flashback image appears, no child appears, no child voice is "
    "heard; the question exists only in her retelling.",

    "[Shot 3] At 00:07.600, the camera cuts to a close-up of the alien. He lowers his "
    "head slightly to listen, then raises it and meets her eyes with one raised brow. "
    "He speaks with his lips moving in sync with the Mandarin, low and even: "
    "<d>[Mandarin Chinese] 他要的不是答案，是有人在吗。</d> Hold on his face for the "
    "final second with only the movement of breathing.",
], scene=SC_LIVING, props="gen2",
    soundscape="Quiet living-room tone underneath with one slow breath from the woman "
               "before she speaks, the alien's two spoken Mandarin lines and the woman's "
               "one spoken Mandarin line, and faint fabric rustle. No music and no "
               "voices other than those three lines.",
    music=MUSIC_NONE)

# ----------------------------------------------------------------------------
# U05｜40-50s｜放回二代＋为什么软＋货架实证｜5 刀｜连续性闭合
# ----------------------------------------------------------------------------
U05 = build([
    "A 16:9 medium shot of the shelf corner: the woman lifts the lid of the woven "
    "three-compartment storage box and gently places the R5 mint-green toy she has been "
    "carrying into the second compartment; the first compartment holds the R4 "
    "honey-brown teddy bear and the third compartment stays empty, so the woven box "
    "holds exactly those two toys. The alien stands at the left third with a sweeping "
    "palm gesture toward the box. He speaks with his lips moving in sync with the "
    "Mandarin: <d>[Mandarin Chinese] 毛绒玩具，人类做了几代。</d> Exactly one R5 "
    "mint-green toy and exactly one R4 teddy bear exist in this unit.",

    "[Shot 2] At 00:02.000, the camera cuts to a close-up of the woman's open palm "
    "pressing the R4 honey-brown teddy bear lifted onto the low bench; her fingers sink "
    "into the dense plush and the fibers compress, then spring slowly back as she lifts "
    "her hand, her brows lifting in surprise. The alien (S2) says in an off-screen "
    "voiceover: <d>[Mandarin Chinese] 软，是孩子最容易靠近的材质。</d> Photographic "
    "real fiber texture, no computer graphics.",

    "[Shot 3] At 00:04.400, the camera cuts to a close-up of the woman's thumb slowly "
    "stroking the teddy bear's softened collapsed ear; her expression softens with "
    "respect. No dialogue in this shot. Fine fibers lift under her touch.",

    "[Shot 4] At 00:06.800, the camera cuts to a close-up of the first compartment "
    "holding the R4 teddy bear, lit warmly, tender and well cared for. The alien's voice "
    "continues across the cut: <d>[Mandarin Chinese] 一代，给身体。</d>",

    "[Shot 5] At 00:08.400, the camera cuts to a close-up of the second compartment "
    "holding the R5 mint-green toy just placed there, its pale-yellow belly button "
    "catching the lamp light. The alien's voice continues across the cut: "
    "<d>[Mandarin Chinese] 二代，给声音。</d> Hold for the final second.",
], scene=SC_SHELF, props="gen12",
    soundscape="Quiet room tone underneath with the light creak of the storage box lid, "
               "the soft compressed rustle of plush fibers under a palm. The only voice "
               "is the alien's spoken Mandarin lines.")

# ----------------------------------------------------------------------------
# U06｜50-60s｜自知 beat｜5 刀｜最密段｜从第二格取二代
# ----------------------------------------------------------------------------
U06 = build([
    "A close-up of the woman lifting the R5 mint-green toy out of the second compartment "
    "onto her lap and pressing its round pale-yellow belly button; the first compartment "
    "beside it holds the R4 honey-brown teddy bear and the third compartment stays empty, "
    "so the woven box holds exactly those two toys. A short pre-recorded nursery-rhyme "
    "phrase plays from its small speaker at low volume, tinny and clearly out of place "
    "in the quiet room. Her face does not brighten. The alien (S2) says in an off-screen "
    "voiceover over the end of the chime: "
    "<d>[Mandarin Chinese] 存好的歌，不听今天说的话。</d> Exactly one R5 mint-green toy "
    "and exactly one R4 teddy bear exist in this unit.",

    "[Shot 2] At 00:03.400, the camera cuts to a close-up of the toy's back as the woman "
    "turns it: the taped battery cover with one lifted corner and the empty compartment "
    "inside. The woman (S1) says in her own voice, her lips moving in sync with the "
    "Mandarin: <d>[Mandarin Chinese] 电池我去年就抠了。</d>",

    "[Shot 3] At 00:05.000, the camera cuts to a close-up of the alien as he asks "
    "quietly with one raised brow, his lips moving in sync with the Mandarin: "
    "<d>[Mandarin Chinese] 它们都没坏。</d>",

    "[Shot 4] At 00:06.400, the camera cuts to a close-up of the woman, momentarily "
    "without an answer, while the alien's voice continues across the cut: "
    "<d>[Mandarin Chinese] 那为什么都进了箱子？</d> Her lips remain completely closed "
    "and her gaze drops to the mint-green toy on her lap.",

    "[Shot 5] At 00:07.800, the camera cuts to a tight close-up of the woman's eyes as "
    "she answers in her own voice, arriving at it herself, her lips moving in sync with "
    "the Mandarin: <d>[Mandarin Chinese] ……因为它们接不住孩子说的话。</d> The alien does "
    "not speak over her. Hold for the final second.",
], scene=SC_SHELF, props="gen12",
    soundscape="Quiet room tone underneath with a short tinny pre-recorded nursery-rhyme "
               "phrase from a small toy speaker, one button click, the woman's two "
               "spoken Mandarin lines and the alien's three spoken Mandarin lines. No "
               "voices other than those.")

# ----------------------------------------------------------------------------
# U07｜60-70s｜外星人拿出三代＋卖点＋先问后答｜6 刀｜呼吸口2｜撤音乐
# ----------------------------------------------------------------------------
U07 = build([
    "A 16:9 medium shot at the coffee table: the alien steps to the table and, with a "
    "flourish and a raised brow, brings the R3 white plush toy out from behind his back "
    "and sets it gently on the cleared table, then sweeps an open palm over it; the "
    "woven storage box stays closed beside the sofa and the table holds exactly one R3 "
    "white plush toy. He speaks with his lips moving in sync with the Mandarin: "
    "<d>[Mandarin Chinese] 第三代。接得住话，</d> No unboxing ceremony, no packaging "
    "reveal.",

    "[Shot 2] At 00:02.200, the camera cuts to a close-up of the toy's mouthless white "
    "plush face, its black button eyes fixed and dark, while the alien's voice continues "
    "across the cut: <d>[Mandarin Chinese] 还都记得住。</d>",

    "[Shot 3] At 00:03.500, the camera cuts to a medium close-up of the woman leaning in "
    "toward the toy with widened eyes and asks first in her own adult voice, her lips "
    "moving in sync with the Mandarin: <d>[Mandarin Chinese] 瓦露露，在吗？</d>",

    "[Shot 4] At 00:04.900, the camera cuts to a close-up of the toy's still mouthless "
    "face as it answers in its soft synthetic inner-monologue voice without any mouth "
    "movement: <d>[Mandarin Chinese] 我在。</d>",

    "[Shot 5] At 00:05.700, the camera cuts back to the woman as her shoulders drop and "
    "she confesses in her own voice, her lips moving in sync with the Mandarin: "
    "<d>[Mandarin Chinese] 我今天有点累。</d>",

    "[Shot 6] At 00:07.400, the camera cuts to a close-up of the toy's mouthless face, "
    "perfectly still, as its inner-monologue voice answers warm and low without any "
    "mouth movement: <d>[Mandarin Chinese] 那你早点休息。我哪儿也不去。</d> Hold for "
    "the final second with only the movement of breathing.",
], scene=SC_TABLE, props="walulu", walulu_guard=True,
    soundscape="Quiet room tone is the only continuous layer, with soft plush set down on "
               "wood, the alien's two spoken Mandarin lines, the woman's two spoken "
               "Mandarin lines and the toy's two short spoken Mandarin lines. No music, "
               "no chimes, and no voices other than those six lines.", music=MUSIC_NONE)

# ----------------------------------------------------------------------------
# U08｜70-80s｜妈妈延续＋收旧｜5 刀｜问与答拆镜
# ----------------------------------------------------------------------------
U08 = build([
    "A medium close-up of the woman asking the R3 white plush toy in front of her on "
    "the coffee table in her own adult voice, her lips moving in sync with the Mandarin: "
    "<d>[Mandarin Chinese] ……那我明天带他去看月亮，好不好？</d> She is talking to the "
    "toy on the table, her question aimed at the plush. The alien stands empty-handed at "
    "the left third with his arms at his sides, watching them both.",

    "[Shot 2] At 00:02.600, the camera cuts to a close-up of the toy's still mouthless "
    "face as it answers in its soft synthetic inner-monologue voice, its seamless white "
    "face staying perfectly still and exactly as in R3: "
    "<d>[Mandarin Chinese] 好。我记下了。</d>",

    "[Shot 3] At 00:04.000, the camera cuts to a close-up of the alien facing the "
    "camera, hands empty and still at his sides, and he speaks with his lips moving "
    "clearly in sync with the Mandarin: <d>[Mandarin Chinese] 一代给身体，二代给声音。"
    "</d>",

    "[Shot 4] At 00:06.200, the camera cuts to a 16:9 medium shot of the alien closing "
    "the lid of the woven storage box with both hands, gently, never slammed; the box "
    "already holds the R4 teddy bear and the R5 mint-green toy inside. No dialogue in "
    "this shot.",

    "[Shot 5] At 00:08.200, the camera cuts to a close-up of the closed storage box lid "
    "with only the R3 white plush toy remaining on the cleared table, lit by the warm "
    "lamp. The alien (S2) says in an off-screen voiceover, his lips not visible: "
    "<d>[Mandarin Chinese] 孩子等的是第三样。</d> The camera holds a static shot for "
    "the final second.",
], scene=SC_TABLE, props="all", walulu_guard=True,
    soundscape="Quiet room tone underneath with the woman's one spoken Mandarin line, "
               "the toy's one short spoken Mandarin line, the alien's two spoken "
               "Mandarin lines and the light knock of the box lid closing. No voices "
               "other than those.")

# ----------------------------------------------------------------------------
# U09｜80-90s｜能力1 触摸回应＋能力2 语音对话｜5 刀｜问与答拆镜
# ----------------------------------------------------------------------------
U09 = build([
    "A close-up of the woman's fingertips resting on the top of the R3 white plush "
    "toy's head on the coffee table; the cleared table holds exactly one R3 white plush "
    "toy and the toy stays perfectly still like a normal plush. "
    "She asks in her own voice, lips moving in sync with the Mandarin: "
    "<d>[Mandarin Chinese] 你知道我的手在哪吗？</d>",

    "[Shot 2] At 00:02.000, the camera cuts to a close-up of the toy's mouthless face, "
    "its black button eyes fixed and dark, as it answers in its soft synthetic "
    "inner-monologue voice without any mouth movement or body motion: "
    "<d>[Mandarin Chinese] 在我头顶。再往左，是耳朵。</d>",

    "[Shot 3] At 00:04.400, the camera cuts to a close-up of the alien at the left third "
    "as he taps his own temple with one finger and states plainly, his lips moving in "
    "sync with the Mandarin: <d>[Mandarin Chinese] 不是马达震，是它知道手在哪。</d>",

    "[Shot 4] At 00:06.600, the camera cuts to a medium close-up of the woman leaning in "
    "and speaking to the toy in her own voice, her lips moving in sync with the "
    "Mandarin: <d>[Mandarin Chinese] 我们来玩猜动物吧？</d>",

    "[Shot 5] At 00:08.200, the camera cuts to a close-up of the toy's still mouthless "
    "face as it answers in its soft synthetic inner-monologue voice without any mouth "
    "movement: <d>[Mandarin Chinese] 好呀，你说特征，我来猜。</d> The woman's lips "
    "remain completely closed while it speaks. Hold for the final second.",
], scene=SC_TABLE, props="walulu", walulu_guard=True,
    soundscape="Quiet room tone underneath with soft plush compression under fingertips, "
               "the woman's two spoken Mandarin lines, the toy's two spoken Mandarin "
               "lines and the alien's one spoken Mandarin line. No chimes, no voices "
               "other than those.")

# ----------------------------------------------------------------------------
# U10｜90-100s｜能力3 跨次记忆＋边界｜5 刀｜玩具完整说完
# ----------------------------------------------------------------------------
U10 = build([
    "A close-up of the woman seated beside the coffee table speaking to the R3 white "
    "plush toy in her own voice. The cleared coffee table holds the R3 white plush toy "
    "and nothing else, and the woven storage box stays closed beside the sofa. Her lips "
    "move in sync with the Mandarin: <d>[Mandarin Chinese] 上次我们说到哪了？</d>",

    "[Shot 2] At 00:02.000, the camera cuts to a close-up of the toy's still mouthless "
    "face as it answers the whole sentence in its soft synthetic inner-monologue voice "
    "without any mouth movement or body motion: "
    "<d>[Mandarin Chinese] 月亮。你说明天带他去看月亮。</d> The woman's lips close "
    "completely and she utters no word at all while the mouthless toy speaks; she only "
    "listens.",

    "[Shot 3] At 00:05.000, the camera cuts to a close-up of the woman's face as the "
    "answer lands; her breath catches by one small degree and her eyes stay on the toy. "
    "Her lips remain closed. The camera holds a static shot. No dialogue.",

    "[Shot 4] At 00:06.400, the camera cuts to a close-up of the alien at the left third "
    "as he states the boundary plainly, his lips moving in sync with the Mandarin: "
    "<d>[Mandarin Chinese] 它记的是你们之间的小事，</d>",

    "[Shot 5] At 00:08.200, the camera cuts to a close-up of the toy's fixed dark button "
    "eyes and still white plush face while his voice continues across the cut: "
    "<d>[Mandarin Chinese] 不是你的隐私。</d> The woman nods once, slowly, accepting "
    "the boundary, her lips closed. Hold for the final second.",
], scene=SC_TABLE, props="walulu", walulu_guard=True,
    soundscape="Quiet room tone underneath with the woman's one spoken Mandarin line, "
               "the toy's one spoken Mandarin line and the alien's two spoken Mandarin "
               "lines, plus faint fabric movement from the sofa. No chimes, no voices "
               "other than those.")

# ----------------------------------------------------------------------------
# U11｜100-110s｜睡前故事由玩具讲完｜5 刀｜妈妈全程不接话
# ----------------------------------------------------------------------------
U11 = build([
    "A medium close-up of the woman asking the R3 white plush toy in her own voice, her "
    "lips moving in sync with the Mandarin: <d>[Mandarin Chinese] 讲个睡前故事吧。</d> "
    "The bare wooden coffee table surface stays completely empty apart from that one "
    "single R3 white plush toy sitting in the middle of it: just clean light wood and "
    "the plush, with the table otherwise bare around it. The alien sits empty-handed at "
    "the left third with his palms resting on his knees, and that single white R3 plush "
    "on the table is the one and only plush in the whole room.",

    "[Shot 2] At 00:01.800, the camera cuts to a close-up of the toy's still mouthless "
    "face as it answers in its soft synthetic inner-monologue voice without mouth "
    "movement or body motion: <d>[Mandarin Chinese] 好。今天讲月亮跟着谁走。</d> The "
    "woman's lips close completely and she utters no word at all while the mouthless toy "
    "speaks.",

    "[Shot 3] At 00:04.400, the camera cuts to a close-up of the toy's still white plush "
    "face, its button eyes fixed and dark, while its voice continues uninterrupted "
    "across the cut: <d>[Mandarin Chinese] 月亮不跟着谁走。</d> The woman listens with "
    "her lips remaining closed.",

    "[Shot 4] At 00:06.400, the camera cuts to a close-up of the woman listening, her "
    "face already wearing a gentle closed-mouth smile from the very first frame of the "
    "shot and holding that same quiet smile unchanged to the end, her lips softly "
    "pressed together throughout while the toy's voice continues across the cut: "
    "<d>[Mandarin Chinese] 它只是在等你抬头。</d>",

    "[Shot 5] At 00:08.400, the camera cuts to a 16:9 medium two-shot: the woman smiling "
    "faintly at the toy on the table, the alien at the left third watching them both. No "
    "dialogue in this shot. Hold for the final second.",
], scene=SC_TABLE, props="walulu", walulu_guard=True,
    soundscape="Quiet room tone underneath with the woman's one spoken Mandarin line and "
               "the toy's storytelling Mandarin lines at low volume. No chimes, no "
               "voices other than those.")

# ----------------------------------------------------------------------------
# U12｜110-120s｜品牌口播＋CCC 证书｜5 刀｜问与答拆镜
# ----------------------------------------------------------------------------
U12 = build([
    "A close-up of the woman seated beside the coffee table asking the R3 white plush "
    "toy in her own voice, her lips moving in sync with the Mandarin: "
    "<d>[Mandarin Chinese] 你叫什么名字，再说一遍。</d> The cleared table holds exactly "
    "one R3 white plush toy.",

    "[Shot 2] At 00:01.600, the camera cuts to a close-up of the toy's still mouthless "
    "face as it answers in its soft synthetic inner-monologue voice without mouth "
    "movement or body motion: <d>[Mandarin Chinese] Walulu。</d>",

    "[Shot 3] At 00:02.800, the camera cuts to a close-up of the woman's face as she "
    "repeats it warmly in her own voice, lips moving in sync with the Mandarin: "
    "<d>[Mandarin Chinese] 瓦露露。</d> Her lips remain closed after the line.",

    "[Shot 4] At 00:04.200, the camera cuts to a close-up of the toy's still white plush "
    "face, its black button eyes fixed and dark, while its inner-monologue voice answers "
    "without any mouth movement: <d>[Mandarin Chinese] 怎么叫都是我，我都会应。</d> The "
    "woman's lips remain completely closed while the toy speaks.",

    "[Shot 5] At 00:06.800, the camera cuts to an extreme macro close-up: a single flat "
    "sheet of plain off-white paper fills the entire frame edge to edge, held steady "
    "and perfectly flat, slightly out of focus so its surface reads as a smooth uniform "
    "pale cream field with only faint soft gray tonal gradients across it, evenly lit by "
    "the warm lamp with a gentle paper-grain texture, and the frame stays absolutely "
    "still and empty of detail so a real certificate page can be laid over the whole "
    "frame later. The alien (S2) says in an off-screen voiceover, his lips not visible: "
    "<d>[Mandarin Chinese] 国家3C认证，编号认监委可查。</d> Hold still for the final "
    "second.",
], scene=SC_TABLE, props="walulu", walulu_guard=True,
    soundscape="Quiet room tone underneath with the woman's two spoken Mandarin lines, "
               "the toy's two spoken Mandarin lines, the alien's one off-screen spoken "
               "Mandarin line and one light tap on folded paper. No chimes, no voices "
               "other than those.")

# ----------------------------------------------------------------------------
# U13｜120-130s｜红缎带回收＋锚点＋冲突引子｜5 刀
# ----------------------------------------------------------------------------
U13 = build([
    "A close-up of the woman's hands picking the red satin ribbon back up off the coffee "
    "table; the ribbon slips through her fingers with a soft sound. A plain brown "
    "kraft-paper gift box stands on the table, its every face completely unprinted: no "
    "word, no brand name, no logo, no label, no stamp on the box anywhere in this unit. "
    "No dialogue.",

    "[Shot 2] At 00:02.000, the camera cuts to a medium close-up as she ties the red "
    "satin ribbon around the plain unprinted kraft-paper gift box again, her movements "
    "noticeably slower and more deliberate than at the opening. She speaks with her "
    "lips moving in sync with the Mandarin: "
    "<d>[Mandarin Chinese] 礼物可以小。</d>",

    "[Shot 3] At 00:04.200, the camera cuts to a close-up of the woman as she lifts her "
    "gaze toward the camera and finishes the thought, her lips moving in sync with the "
    "Mandarin: <d>[Mandarin Chinese] 但它得接得住孩子说的话。</d> She does not smile "
    "broadly.",

    "[Shot 4] At 00:06.400, the camera cuts to a close-up of a small blank gift card "
    "resting against the satin knot on the kraft-paper box; the card surface stays "
    "completely blank and legible-free, no handwriting, no child's image, no name, no "
    "text of any kind. The camera pushes in with small amplitude at slow speed.",

    "[Shot 5] At 00:08.400, the camera cuts to a 16:9 medium shot: the alien's slender "
    "hand reaches in from the left to take the R3 white plush toy off the table and the "
    "woman's hand comes down firmly on top of his, both hands meeting on the still "
    "mouthless toy; they freeze, eyes locked, neither yielding. No dialogue. Hold the "
    "standoff for the final second.",
], scene=SC_CARD, props="walulu", walulu_guard=True,
    soundscape="Quiet room tone underneath with the soft slide of satin ribbon through "
               "fingers, the light press of a bow being tightened, the woman's two "
               "spoken Mandarin lines and one soft thud of two hands meeting on plush. "
               "No voices other than those.")

# ----------------------------------------------------------------------------
# U14｜130-140s｜你这台给我吧／想得美＋双12 赠品实物｜5 刀
# ----------------------------------------------------------------------------
U14 = build([
    "A 16:9 medium shot at the coffee table: the woman leans toward the R3 white plush "
    "toy with an exaggerated grabby face, both hands reaching slowly toward it, and "
    "says in her own adult voice, lips moving in sync with the Mandarin: "
    "<d>[Mandarin Chinese] 你这台给我吧。</d> The table holds exactly one R3 white "
    "plush toy.",

    "[Shot 2] At 00:01.800, the camera cuts to a close-up of the alien standing "
    "motionless with the R3 toy already tucked behind his back, one raised brow and a "
    "deadpan smug face; his body and hands stay perfectly still while he speaks with "
    "his lips moving clearly in sync with the Mandarin: "
    "<d>[Mandarin Chinese] 想得美。</d>",

    "[Shot 3] At 00:03.200, the camera cuts to a medium shot of the alien shrugging big "
    "and setting the R6 turquoise gift box and the R7 turquoise paper bag down on the "
    "table with a sweep of his palm, as if to say order your own. Nobody speaks on "
    "camera in this shot; the woman's voice comes as an off-screen voiceover, her lips "
    "not visible: <d>[Mandarin Chinese] 点左下角，看瓦露露怎么接话。</d>",

    "[Shot 4] At 00:05.200, the camera cuts to a static close-up of the R3 white plush "
    "toy wearing the R4 blue monster plush hood, its mouthless face framed by the row "
    "of white felt teeth, with the five R5 fabric hair clips lined up neatly beside it "
    "on the table as gift extras; nothing moves in frame. The woman's off-screen "
    "voiceover continues, her lips not visible: "
    "<d>[Mandarin Chinese] 双12下单，发卡、头套都送。</d>",

    "[Shot 5] At 00:07.600, the camera cuts to a close-up of the woman's face and "
    "shoulders only, her hands out of frame: she fake-pouts at the camera for one beat, "
    "then breaks into a small warm smile and finishes with a nod, her lips moving "
    "clearly in sync with the Mandarin: "
    "<d>[Mandarin Chinese] 今晚就给它一个接住的机会。</d> The warm lamp holds steady "
    "and the frame settles still for the final second. No on-screen text other than the "
    "foil logo on the packaging, no price tags.",
], scene=SC_CARD, props="walulu", pack=True, gifts=True, walulu_guard=True,
    soundscape="Quiet room tone underneath with faint fabric settling and one soft box "
               "tap on the table. Spoken lines, all five in full and clearly audible: "
               "the woman's on-camera line 你这台给我吧, the alien's on-camera line "
               "想得美, the woman's off-screen voiceover lines 点左下角，看瓦露露怎么接话 "
               "and 双12下单，发卡、头套都送, and the woman's final on-camera line "
               "今晚就给它一个接住的机会. No voices other than those.")


UNITS = {
    "U01": (U01, 10),
    "U02": (U02, 10),
    "U03": (U03, 10),
    "U04": (U04, 10),
    "U05": (U05, 10),
    "U06": (U06, 10),
    "U07": (U07, 10),
    "U08": (U08, 10),
    "U09": (U09, 10),
    "U10": (U10, 10),
    "U11": (U11, 10),
    "U12": (U12, 10),
    "U13": (U13, 10),
    "U14": (U14, 10),
}

if __name__ == "__main__":
    import io, sys
    sys_out = io.TextIOWrapper(open(1, "wb", closefd=False), encoding="utf-8")
    total = sum(d for _, d in UNITS.values())
    cuts = sum(p.count("[Shot ") for p, _ in UNITS.values())
    print("单元数: %d  总时长: %ds  总切点: %d  均镜: %.2fs" % (
        len(UNITS), total, cuts, total / (cuts + 1)))
    for k in sorted(UNITS):
        p, d = UNITS[k]
        print("  %s  %2ds  %d Shot  %d 字符  refs=%s" % (
            k, d, p.count("[Shot "), len(p), REFS[k]))
