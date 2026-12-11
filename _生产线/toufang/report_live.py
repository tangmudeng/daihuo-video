# -*- coding: utf-8 -*-
"""实拍素材库整理报告生成器。

读 索引.json / 标签.json / 音频分析.json / 去背景音_QC.json / 三片选片单，
产出 `_实拍素材/实拍库整理报告.md`。

2026-12-10 21:10 火娃裁定后，报告主线改为**使用分类**（画面用途 × 音频方案 × 外部闸门），
不再设「待火娃抽听 / hold」闸门：明显的非 Walulu 音一律干掉，声音由 AI 后期或分镜旁白/自白兜底，
**素材画面皆可用**；唯一外部依赖＝儿童出镜的监护人授权（法律项）＋屏幕/标识的局部裁切。

用法：python report_live.py
"""
import collections
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
import live_lib as L  # noqa: E402

LIVE = L.LIVE
PLAYS = {
    "P1": "头部触摸感应", "P2": "脸部触摸感应", "P3": "背部触摸·顺摸",
    "P4": "背部触摸·逆摸", "P5": "头部舵机动作", "P6": "尾部舵机动作",
    "P7": "触摸触发情绪动作", "P8": "喵星语反馈(同期声)", "P9": "基础语音指令",
    "P10": "高级指令(亲密度解锁)", "P11": "离线物理互动", "P12": "联网语音聊天",
    "P13": "情绪识别·无唤醒词·可打断", "P14": "长记忆·跨天回扣",
    "P15": "亲密度10级养成", "P16": "小程序玩法(只口播)", "P17": "送礼仪式感",
    "P18": "撸猫式互动·无负担",
}
GAP_NEED = {
    "P4": "手背逆毛流刮背＋与顺摸**不同的反应**同镜；不得用顺摸素材冒充",
    "P7": "触摸触发**具体一种**情绪动作（得意/害怕/惊喜/委屈等），同期声保留",
    "P9": "说「摇头/抬头/摇尾巴」→产品执行，完整一条不剪断，指令原声保留",
    "P10": "卖萌/皮一下/逗逗我/放个大招，需亲密度前提口播说明",
    "P11": "**不联网**状态下摸/动仍有效（机身开关/断网动作入画作证据）",
    "P12": "一次完整联网问答/故事/笑话，保留真实回复与等待节奏",
    "P13": "直接说话即响应、中途打断能接住，不剪掉等待与失败",
    "P14": "录入当天一段＋隔日产品主动提起一段；衣着/光线/桌面物件变化作时间证据，**不得给屏幕**",
    "P15": "等级变化/解锁内容以产品行为体现，**屏幕界面不得入画**",
    "P18": "真实撸猫手感互动；不贬损真猫或普通毛绒",
}
PLAN_TXT = {
    "A": "同期声直用（整条可作实机发声实证）",
    "B": "去非产品音·留产品音（取干净秒段，可作实证）",
    "C": "画面用＋声音替换（AI 后期／分镜旁白·自白）",
    "D": "无声画面＋声音替换（同上）",
}


def main():
    idx = L.load(L.IDX, {})
    tags = L.load(L.TAGS, {})
    ana = L.load(LIVE / "音频分析.json", {})
    qc = {r["id"]: r for r in L.load(LIVE / "去背景音_QC.json", [])}
    ok = lambda t: t.get("verdict") in ("pass", "conditional")

    out = ["# Walulu 实拍素材库整理报告", "",
           "> 2026-12-10 · 157 条全部登记＋抽帧＋逐条对照产品玩法资料验收。",
           "> **21:10 火娃裁定（本报告主线）**：火娃不做听验验收；明显的非 Walulu 动作音一律干掉，",
           "> 用 AI 合成后期配置、或分镜脚本补旁白/自白的方式运用；**这些素材画面都可以使用**。",
           "> → 画面与声音解耦，取消「待抽听/hold」闸门，改为**使用分类**：画面用途 × 音频方案 × 外部闸门。",
           "> 21:42 火娃确认儿童出镜 3 条监护人授权已解决 → 授权闸门撤销，**外部依赖清零**。",
           "> 判据正本：`_产品知识/实拍素材验收基准.md`（玩法 P1–P18 / 形态锁 / 红线 R1–R6 / 音频 A–D）。", ""]

    # 一 库清单
    out += ["## 一、库清单", "",
            "| 组 | 条数 | 总时长 | 竖屏 | 横屏 | 有音轨 | 数字静音 | 无音轨 |",
            "|---|---|---|---|---|---|---|---|"]
    for g in ("主库", "动作", "带背景音"):
        ks = [k for k, v in tags.items() if v.get("group") == g]
        dur = sum(idx[k].get("duration", 0) for k in ks)
        vert = sum(1 for k in ks if idx[k].get("height", 0) > idx[k].get("width", 0))
        ha = sum(1 for k in ks if idx[k].get("has_audio"))
        sil = sum(1 for k in ks if ana.get(k, {}).get("rms_db", 0) < -100)
        out.append("| %s | %d | %.1fs | %d | %d | %d | %d | %d |" % (
            g, len(ks), dur, vert, len(ks) - vert, ha, sil, len(ks) - ha))
    out += ["",
            "- **动作组 15 条全部竖屏 1080×1920 棚拍**（白桌＋百叶窗、固定机位、产品独处），"
            "是头/尾舵机幅度校准的最佳来源；音轨为**数字静音**（astats Peak/RMS = -inf）→ 音频方案 D，"
            "画面照用，声音由后期铺。",
            "- **主库 75 条横屏 1280×720**：按 736×1280 裁切会切掉产品（户外系列产品偏左），"
            "这类条只在能重新构图或取局部时用，选片单已按竖屏优先排序。",
            "- 全库 56 条无可用声音（33 无音轨＋23 数字静音）→ 按新裁定**全部仍可用**，只是声音走替换。", ""]

    # 二 使用分类
    pc = collections.Counter(t.get("audio_plan") for t in tags.values())
    gc = collections.Counter(t.get("gate") for t in tags.values())
    vc = collections.Counter(t.get("verdict") for t in tags.values())
    mat = collections.Counter((t.get("use_role"), t.get("audio_plan")) for t in tags.values())
    out += ["## 二、使用分类（21:10 裁定落地，157 条全覆盖）", "",
            "**音频方案分布**：A %d ／ B %d ／ C %d ／ D %d。"
            % (pc.get("A", 0), pc.get("B", 0), pc.get("C", 0), pc.get("D", 0)),
            "**外部闸门分布**：可直接用 %d ／ 需局部裁切 %d ／ 待监护人授权 %d。"
            % (gc.get("none", 0), gc.get("crop", 0), gc.get("authorization", 0)),
            "**验收档（重算后）**：pass %d ／ conditional %d ／ reject %d。"
            "conditional 只来自「需裁切」「待授权」「形态 partial（贴纸/配饰遮挡）」，**不再来自音频**。"
            % (vc.get("pass", 0), vc.get("conditional", 0), vc.get("reject", 0)), "",
            "### 2.1 画面用途 × 音频方案", "",
            "| 画面用途 | A 同期声 | B 留产品音 | C 声音替换 | D 无声画面 | 合计 |",
            "|---|---|---|---|---|---|"]
    roles = sorted({r for r, _p in mat})
    for role in roles:
        row = [mat.get((role, p), 0) for p in ("A", "B", "C", "D")]
        out.append("| %s | %d | %d | %d | %d | %d |" % (role, *row, sum(row)))
    out += ["",
            "**读法**：",
            "- **产品发声实证插入镜 6 条（A1＋B5）**＝全库唯一能证明「Walulu 真的会发声」的素材，"
            "全部来自带背景音组的去背景音/仅降噪版。这 6 条是**不可替代**的，其余 151 条都不能顶替实证。",
            "- 触摸互动镜 55 条、抱姿/形态校准 26 条、舵机动作 9 条＋幅度校准 15 条、"
            "场景/空镜 42 条、送礼/开箱 4 条 → 画面供给充足，声音全部可由旁白/AI 后期铺。",
            "- **合规线（R3）保留**：AI 合成音不得冒充实机发声。C/D 素材配旁白时，"
            "该镜是「妈妈口述/旁白＋产品画面」，**不计作实机发声实证**；全片至少要有 1 条 A/B 真发声镜。", ""]

    cropks = [k for k, t in tags.items() if t.get("gate") == "crop"]
    r1 = sum(1 for k in cropks if "R1" in tags[k].get("forbidden", []))
    r6 = sum(1 for k in cropks if "R6" in tags[k].get("forbidden", [])
             and "R1" not in tags[k].get("forbidden", []))
    fitc = collections.Counter(tags[k].get("crop_fit") for k in cropks)
    out += ["### 2.2 需局部裁切的 %d 条（R1 背景屏幕 %d ／ R6 标识·水印·书页文字 %d）"
            % (len(cropks), r1, r6), "",
            "裁定后**不再 hold**：裁掉屏幕/标识、取产品＋手的局部特写即可用。"
            "裁切矩形由 agent 逐帧目视复核后给出（`裁切方案.json`），用 iw/ih 分数表达、与分辨率无关，"
            "在安全区内取最大的 736:1280 画幅并对准产品中心。",
            "**裁切后产品完整度：全产品 %d ／ 局部特写 %d**。局部特写＝9:16 画幅内无法同时避开红线与保住全猫，"
            "只作脸/头部特写插入镜，**不作形态校准**。" % (fitc.get("全产品", 0), fitc.get("局部特写", 0)), "",
            "| 素材 | 红线 | 画面用途 | 音频 | 时长 | 裁切后 | 裁切/取用方案 |", "|---|---|---|---|---|---|---|"]
    for k, t in tags.items():
        if t.get("gate") != "crop":
            continue
        info = idx.get(k, {})
        out.append("| %s | %s | %s | %s | %ss | %s | %s |" % (
            k, "、".join(t.get("forbidden", [])), t.get("use_role", ""),
            t.get("audio_plan", ""), info.get("duration"), t.get("crop_fit", ""),
            (t.get("crop_plan") or t.get("crop", "")) +
            ("；风险：" + t["crop_risk"] if t.get("crop_risk") else "")))
    out += ["", "### 2.3 全库水印/第三方文字复核（20 张底部条带宫格，157 条逐条目视）", "",
            "方法：每条取中段帧的**底部 16% 条带**放大拼宫格（`宫格/水印_sheet_01..20.jpg`），逐条读文字。",
            "结果：**平台水印全库仅 1 条**＝6565656（左下「@多多ai小乐园 | 小红书」）；"
            "商场 GOGO 字样 2 条＝102631/102635；第三方出版物印刷文字 1 条＝20251112-160840（打开的书页）。"
            "其余 153 条底部干净。",
            "**方法局限（如实写）**：只扫了中段帧的底部条带；片头/片尾或顶部的水印未扫。"
            "混剪取用某条时仍要逐帧看一眼首尾帧——这一步在我这边做，不需要火娃听验或看片。", ""]
    authks = [k for k, t in tags.items() if t.get("gate") == "authorization"]
    doneks = [k for k, t in tags.items() if t.get("child_authorized")]
    if doneks:
        out += ["### 2.4 儿童出镜 %d 条：监护人授权已解决（火娃 2026-12-10 21:42 确认），解禁入候选"
                % len(doneks), "",
                "| 素材 | 画面 | 说明 |", "|---|---|---|"]
        for k in doneks:
            t = tags[k]
            out.append("| %s | %s | %s |" % (k, t.get("use_role", ""), t.get("note", "")))
        out += ["", "授权闸门撤销，**外部依赖清零**；剩余待办只有补拍 A（实证缺口）。", ""]
    if authks:
        out += ["### 2.4b 仍待监护人授权（%d 条）" % len(authks), "",
                "| 素材 | 画面 | 说明 |", "|---|---|---|"]
        for k in authks:
            t = tags[k]
            out.append("| %s | %s | %s |" % (k, t.get("use_role", ""), t.get("note", "")))
        out += ["", "法律/合同硬项，授权前不启用；不授权也不阻塞出片。", ""]

    # 三 形态与红线
    fc = collections.Counter(t.get("form") for t in tags.values())
    out += ["## 三、形态锁与红线复核", "",
            "- 形态：ok %d ／ partial %d ／ bad %d。**157 条全部是 Walulu 白猫本体**，无其他角色混入。"
            % (fc.get("ok", 0), fc.get("partial", 0), fc.get("bad", 0)),
            "- partial 主因＝后期贴纸（樱桃/蝴蝶结/星星）或实体配饰（钩针花/桃子/棒棒糖/蕾丝帽/墨镜）"
            "遮挡关键特征 → 作形态校准时要避开这些条，作场景/互动画面仍可用。",
            "- 红线：R1 背景屏幕 %d（裁切后可用）／R2 儿童 3（**授权已解决，解禁**）／R6 标识·水印·书页文字 %d（裁切后可用）；"
            "R3 配音冒充实机、R4 未验证断言、R5 剪辑暗示因果 → 由分镜与混剪环节守住，不在素材层否决。"
            % (r1, r6),
            "- 形态 partial 的条（贴纸/配饰）**不作形态校准基准**，但互动画面照用；"
            "形态校准只用 form=ok 且裁切后全产品的条。", ""]

    # 四 玩法覆盖
    cov = collections.defaultdict(list)
    for k, t in tags.items():
        if ok(t):
            for p in t.get("plays", []):
                cov[p].append(k)
    out += ["## 四、官方玩法覆盖矩阵", "",
            "| 玩法 | 可用条数 | 代表素材 | 状态 |", "|---|---|---|---|"]
    gaps = []
    for n in range(1, 19):
        p = "P%d" % n
        ks = cov.get(p, [])
        if ks:
            st = "有素材"
            if p == "P8":
                st = "有素材，但**整条干净的只有 094843**，其余为局部秒段"
            if p == "P16":
                st = "仅口播提及可用，画面不得出现屏幕"
        else:
            st = "**缺口 → 补拍 A**"
            gaps.append(p)
        out.append("| %s %s | %d | %s | %s |" % (
            p, PLAYS[p], len(ks), "、".join(ks[:3]) or "—", st))
    out += ["",
            "**读法**：触摸（P1/P2/P3）与舵机（P5/P6）素材充足；**逆摸 P4、情绪动作 P7、指令 P9/P10、"
            "离线 P11、联网聊天 P12/P13、长记忆 P14、亲密度 P15、撸猫无负担 P18 全库 0 条**。",
            "这些是产品核心卖点的**实证镜**：按新裁定画面可以借用、声音可以替换，"
            "但**「产品真的做到了」这件事不能靠 AI 生成或旁白冒充**（R3/R4）→ 仍列补拍 A。",
            "不阻塞出片的降级路：该镜画面用已有实拍＋妈妈口述带过，**不宣称已验证**，补拍到真演示再换回实证版。", ""]

    # 五 音频处理
    out += ["## 五、带背景音组：去非产品音 ＋ 产品音保留", "",
            "**背景音真实性质（实测纠正）**：不是 BGM，而是**现场指导人声＋餐厅/商场环境宽带噪声**。"
            "人声与产品音同频段，传统滤波分不开 → ASR 人声时码做**时间避让静音**＋稳态降噪（afftdn）。",
            "**产品音保险双版本**：`去背景音/<id>.mp4`（降噪＋避让静音）与 `去背景音/仅降噪/<id>.mp4`"
            "（只降噪、不静音任何窗）。人声与产品音重叠的秒段一律改取仅降噪版，"
            "保证 **Walulu 动作音不被连带删除**。原片全部不动。", "",
            "| 素材 | 时长 | 静音占比 | 产品音签名窗 | 被连带删除 | 处理后音频 | 取用版本 |",
            "|---|---|---|---|---|---|---|"]
    for k, r in qc.items():
        sig = "；".join("%.1f–%.1fs %s" % (a, b, d) for a, b, d in r.get("product_sig", [])) or "无清晰签名"
        gone = "；".join("%.1f–%.1fs" % (a, b) for a, b in r.get("deleted_sig", [])) or "无"
        t = tags.get(k, {})
        out.append("| %s | %.1fs | %.0f%% | %s | %s | %s | %s |" % (
            k.replace("带背景音_20260512-", ""), r["dur"], 100 * r["muted_ratio"],
            sig, gone, t.get("audio_plan", ""), t.get("variant", "")))
    out += ["",
            "**取用结论（已定，不再要求听验）**：",
            "- **094843＝A**：产品滑音 0.6–7.3s 连发全部保留，人声 7.4–8.9s 已除 → 去背景音版整条可作发声实证，三片发声镜首选。",
            "- **104932／102624／105115／094856／104936＝B**：按 `audio_use` 给的精确秒段取用；"
            "与产品音重叠的秒段改取仅降噪版（104932 的 6.5–9.7s、102624 的 0.8–1.2s 与 8–9s、105115 的 3.2–4.2s）。",
            "- **094852＝B（整条走仅降噪版）**：去背景音版静音占 80% 且删掉 2.9–3.4s 强瞬态 → 不用静音版。",
            "- **094839／094848／102631／102635＝C**：处理后无清晰产品音签名 → 画面照用，声音替换，不作实证。",
            "- ASR 时码不可靠的 094856（4字/6.18s）、104936（1字/15.8s）**未做静音、只降噪**，"
            "避免按错误时码误删产品音；这一判断由字数/时长比校验＋频谱目视得出，不依赖听验。", ""]

    # 六 三片选片摘要
    out += ["## 六、三片选片单摘要（刀级）", ""]
    for f in ("P1", "P2", "P3"):
        p = LIVE / "选片单" / ("%s_选片单.md" % f)
        if not p.exists():
            continue
        s = p.read_text(encoding="utf-8")
        out += ["### %s" % f, "", "| 镜 | 类别 | 首选候选 | 音频方案 | 缺口 |", "|---|---|---|---|---|"]
        for b in re.split(r"\n## ", s):
            h = b.split("\n")[0]
            if "建议实拍混剪" not in h:
                continue
            no = h.split("（")[0]
            cats = next((l.replace("需要类别：", "") for l in b.split("\n")
                         if l.startswith("需要类别")), "")
            rows = [l for l in b.split("\n") if l.startswith("| ")
                    and not l.startswith("| 候选") and not l.startswith("|---")]
            if rows:
                cells = [c.strip() for c in rows[0].split("|")]
                top, plan = cells[1], cells[3]
            else:
                top, plan = "**无→补拍/降级**", "—"
            miss = "部分缺口：" + "、".join(
                re.findall(r"\*\*本镜部分缺口\*\*：(.+?) 类库内", b)) if "部分缺口" in b else "—"
            if not rows:
                miss = "整镜缺口"
            out.append("| %s | %s | %s | %s | %s |" % (no, cats, top, plan, miss))
        out.append("")
    out += ["- 选片门槛按**刀长**不按整镜长：5s 单元内 3 刀时，只需实拍命中的那一刀（≥1.67s）。",
            "- 发声实证镜首选统一为 **094843（A，去背景音版整条）**；舵机幅度校准首选动作组竖屏棚拍条（D，声音后期铺）。",
            "- 三片共同缺口＝**跨天记忆召回**（P1 镜5／P2 镜5／P3 镜10），库内 0 条 → 补拍 A；"
            "不补也能出片（降级为妈妈口述＋产品画面，不宣称已验证）。",
            "- 每份选片单末尾附**通用插入镜池**（空镜/场景/产品特写/舵机校准）与**授权待办 3 条**。", ""]

    # 七 补拍清单
    out += ["## 七、补拍清单", "", "### A｜必补（产品实证镜，库内没有）", ""]
    seen = set()
    for f in ("P1", "P2", "P3"):
        p = LIVE / "选片单" / ("%s_选片单.md" % f)
        if not p.exists():
            continue
        s = p.read_text(encoding="utf-8")
        m = re.search(r"## 补拍清单 A.*?\n\n(.*?)\n\n缺口镜号", s, re.S)
        if m:
            for line in m.group(1).split("\n"):
                key = line.split("：")[0]
                if line.startswith("- [ ]") and key not in seen:
                    seen.add(key)
                    out.append(line)
    for p in gaps:
        key = "玩法%s" % p
        if key not in seen:
            seen.add(key)
            out.append("- [ ] %s %s：%s" % (p, PLAYS[p], GAP_NEED.get(p, "按验收基准 §1 证据列补拍")))
    out += ["",
            "> 补拍 A 的性质变了：**不是「素材不够」，而是「实证不够」**。画面库里都有，"
            "缺的是「产品真的做到这件事」的可验证演示。补拍时**声音不必干净**——"
            "现场有人说话、有环境噪声都没关系，我这边去非产品音；只要产品自己的动作音/喵星语在就行。", "",
            "### B｜可选（仅形态校准，不补也能出片）", "",
            "- 抱姿/姿态变化镜：AI 已能稳定生成，实拍只用来核对产品形态基准（库内已有 26 条）。",
            "- 横屏 75 条若要用：重新构图或取局部特写，避免裁切切掉产品。", ""]

    # 八 产物与复跑
    out += ["## 八、产物与复跑命令", "",
            "| 产物 | 路径 |", "|---|---|",
            "| 登记＋probe | `_实拍素材/索引.json`（157 条） |",
            "| 验收＋使用分类标签 | `_实拍素材/标签.json`（157 条，重扫不丢） |",
            "| 抽帧 | `_实拍素材/抽帧/`（516 帧） |",
            "| 目视宫格 | `_实拍素材/宫格/`（主库/动作/带背景音 27 张＋红线裁切 3 张＋水印复核 20 张） |",
            "| 裁切方案 | `_实拍素材/裁切方案.json`（15 条 R1/R6 的安全区＋产品框＋风险） |",
            "| 音轨＋统计 | `_实拍素材/音频/`（124 wav）、`音频分析.json` |",
            "| 频谱＋前后对比 | `_实拍素材/频谱图/`（含 对比_*.png 11 张） |",
            "| 人声时码 | `_实拍素材/人声时码.json`（含可靠性校验） |",
            "| 去背景音版 | `_实拍素材/去背景音/<id>.mp4`（11 条，视频流 copy） |",
            "| 仅降噪保险版 | `_实拍素材/去背景音/仅降噪/<id>.mp4`（11 条） |",
            "| 音频QC | `_实拍素材/去背景音_QC.json`、`去背景音_复核.json`、`去背景音_log.json` |",
            "| 三片选片单 | `_实拍素材/选片单/P1|P2|P3_选片单.md` |", "",
            "```bash",
            "cd _生产线/toufang",
            "python live_lib.py scan            # 火娃新丢文件后重登记（标签不丢）",
            "python live_lib.py sheets          # 重出宫格供目视",
            "python label_live.py               # 逐条验收标签",
            "python live_audio.py extract && python live_audio.py stats",
            "python live_audio.py clean         # 去背景音（降噪＋人声避让静音）",
            "python live_audio.py denoise       # 仅降噪保险版",
            "python live_audio.py verify && python live_audio.py qc && python live_audio.py apply",
            "python live_use.py                 # 使用分类（用途×音频×闸门）",
            "python live_lib.py match P1        # P2/P3 同",
            "python report_live.py              # 本报告",
            "```", ""]

    # 附录
    out += ["## 附录｜逐条使用分类表（157 条）", "",
            "| 素材 | 组 | 玩法 | 类别 | 画面用途 | 音频方案 | 闸门 | 形态 | 验收 | 说明 |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for k in sorted(tags, key=lambda x: (tags[x].get("group", ""), x)):
        t = tags[k]
        out.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            k, t.get("group", ""), "、".join(t.get("plays", [])) or "—",
            "、".join(t.get("cats", [])) or "—", t.get("use_role", ""),
            t.get("audio_plan", ""), t.get("gate", ""), t.get("form", ""),
            t.get("verdict", ""), t.get("note", "")))
    out.append("")
    dst = LIVE / "实拍库整理报告.md"
    dst.write_text("\n".join(out), encoding="utf-8")
    print("报告 -> %s（%d 行）" % (dst, len(out)))


if __name__ == "__main__":
    main()
