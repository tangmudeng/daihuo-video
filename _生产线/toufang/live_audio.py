# -*- coding: utf-8 -*-
"""实拍素材音频分析：区分「Walulu 产品动作音」与「其他背景音」。

火娃 2026-12-10 20:21 指令：所有视频里可能都带 Walulu 动作音，**需要保留**；
带背景音文件夹里的其他背景音**需要去除**。

方法（三路交叉，不靠猜）：
  1. 能量/频谱统计：活动率、谱平坦度、谱质心、分频带能量 → 判「持续宽带音乐」vs「瞬态产品音」
  2. 频谱图（showspectrumpic）→ 人眼看：音乐＝全程连续谐波带；产品音＝短促 bursts
  3. ASR 转写 → 判有没有人声/童声对话（产品发声镜必须同期声）

用法：
  python live_audio.py extract            # 全量抽音轨 wav（16k 单声道）
  python live_audio.py stats              # 统计并写 音频分析.json
  python live_audio.py spec [--group G]   # 出频谱图（默认带背景音组）
  python live_audio.py report             # 打印分级结论
  python live_audio.py clean              # 去背景音＝稳态降噪＋人声时码避让静音
  python live_audio.py denoise            # 仅降噪保险版（不静音，产品音100%保留）
  python live_audio.py verify             # 处理后统计＋频谱
  python live_audio.py qc                 # 静音占比/产品签名是否被误删/取用建议
"""
import json
import math
import sys
import wave
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
import paths as P  # noqa: E402
import live_lib as L  # noqa: E402

AUD = L.LIVE / "音频"
SPEC = L.LIVE / "频谱图"
OUT = L.LIVE / "音频分析.json"
SR = 16000


def extract():
    AUD.mkdir(parents=True, exist_ok=True)
    idx = L.load(L.IDX, {})
    n = 0
    for k, v in idx.items():
        if not v.get("has_audio"):
            continue
        o = AUD / (k + ".wav")
        if o.exists():
            n += 1
            continue
        r = L.sh(["ffmpeg", "-y", "-v", "error", "-i", v["file"],
                  "-vn", "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(o)])
        if o.exists():
            n += 1
            print("  [音轨] %s" % k, flush=True)
        else:
            print("  [失败] %s %s" % (k, r.stderr[:120]), flush=True)
    print("抽音轨 %d 条 -> %s" % (n, AUD))


def feats(k):
    p = AUD / (k + ".wav")
    if not p.exists():
        return None
    with wave.open(str(p), "rb") as w:
        n = w.getnframes()
        raw = w.readframes(n)
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if x.size < SR // 10:
        return None
    # 64ms 帧
    hop = 1024
    frames = np.lib.stride_tricks.sliding_window_view(x, hop)[::hop // 2]
    e = np.sqrt((frames ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(e + 1e-12)
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt((x ** 2).mean()))
    rms_db = 20 * math.log10(rms + 1e-12)
    peak_db = 20 * math.log10(peak + 1e-12)
    thr = rms_db - 18
    act = float((db > thr).mean())
    # 频谱
    win = np.hanning(hop)
    sp = np.abs(np.fft.rfft(frames * win, axis=1)) + 1e-9
    freqs = np.fft.rfftfreq(hop, 1 / SR)
    pow_ = sp ** 2
    tot = pow_.sum(axis=1) + 1e-12
    centroid = float((pow_ * freqs).sum(axis=1).mean() / tot.mean())
    geo = np.exp(np.log(sp).mean(axis=1))
    flat = float((geo / (sp.mean(axis=1) + 1e-9)).mean())
    def band(lo, hi):
        m = (freqs >= lo) & (freqs < hi)
        return float(pow_[:, m].sum() / tot.sum())
    b_low, b_mid, b_high = band(20, 300), band(300, 2000), band(2000, 8000)
    # 音乐启发式：能量持续（活动率高）＋偏 tonal（平坦度低）＋中低频占主
    music = act > 0.75 and flat < 0.25 and b_mid > 0.45
    # 瞬态产品音启发式：活动率低＋高峰均比（突发）
    crest = peak_db - rms_db
    transient = act < 0.55 and crest > 18
    return dict(
        dur=round(len(x) / SR, 3), rms_db=round(rms_db, 1), peak_db=round(peak_db, 1),
        crest=round(crest, 1), activity=round(act, 3), flatness=round(flat, 3),
        centroid=round(centroid, 0), band_low=round(b_low, 3),
        band_mid=round(b_mid, 3), band_high=round(b_high, 3),
        music_like=bool(music), transient_like=bool(transient))


def stats():
    idx = L.load(L.IDX, {})
    res = {}
    for k, v in idx.items():
        if not v.get("has_audio"):
            res[k] = dict(no_audio=True)
            continue
        f = feats(k)
        if f:
            f["group"] = v.get("group")
            res[k] = f
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("音频统计 %d 条 -> %s" % (len(res), OUT))
    return res


def spec(group=None):
    SPEC.mkdir(parents=True, exist_ok=True)
    idx = L.load(L.IDX, {})
    keys = [k for k, v in idx.items()
            if v.get("has_audio") and (not group or v.get("group") == group)]
    for k in keys:
        o = SPEC / (k + ".png")
        if o.exists():
            continue
        w = AUD / (k + ".wav")
        if not w.exists():
            continue
        L.sh(["ffmpeg", "-y", "-v", "error", "-i", str(w),
              "-lavfi", "showspectrumpic=s=1000x400:legend=1:gain=3", str(o)])
        print("  [频谱] %s" % k, flush=True)
    print("频谱图 -> %s" % SPEC)


def report():
    res = L.load(OUT, {})
    idx = L.load(L.IDX, {})
    groups = {}
    for k, f in res.items():
        g = idx.get(k, {}).get("group", "?")
        groups.setdefault(g, []).append((k, f))
    for g, items in groups.items():
        print("=" * 72)
        print("组：%s（%d 条）" % (g, len(items)))
        na = [k for k, f in items if f.get("no_audio")]
        if na:
            print("  无音轨 %d 条：%s" % (len(na), "、".join(na)))
        print("  %-26s %6s %6s %6s %6s %6s %s" % (
            "ID", "rmsdB", "crest", "活动率", "平坦度", "质心", "判读"))
        for k, f in items:
            if f.get("no_audio"):
                continue
            tag = ("疑似持续背景音" if f["music_like"]
                   else "瞬态为主(产品音/环境突发)" if f["transient_like"] else "混合/待听")
            print("  %-26s %6s %6s %6s %6s %6s %s" % (
                k, f["rms_db"], f["crest"], f["activity"], f["flatness"], f["centroid"], tag))


CLEAN = L.LIVE / "去背景音"
SPEECH = L.LIVE / "人声时码.json"
AUD2 = L.LIVE / "音频_处理后"


def clean():
    """去背景音：稳态降噪 ＋ 人声段避让静音。**视频流 copy 不动，只处理音频。**

    背景音经 ASR 确认为「现场指导人声＋环境宽带声」，不是音乐。
    人声与产品音同频段，传统滤波分不开 → 用 ASR 人声时码做时间避让；
    时码不可靠的条（字数/时长比异常）不静音，仅降噪，标待火娃听。
    """
    CLEAN.mkdir(parents=True, exist_ok=True)
    idx = L.load(L.IDX, {})
    sp = L.load(SPEECH, {})
    log = {}
    for k, v in idx.items():
        if v.get("group") != "带背景音":
            continue
        info = sp.get(k, {"spans": []})
        af = ["highpass=f=85", "afftdn=nr=14:nf=-30"]
        muted = []
        for a, b in info.get("spans", []):
            a2, b2 = max(0, a - 0.12), b + 0.12
            af.append("volume=volume=0:enable='between(t,%.2f,%.2f)'" % (a2, b2))
            muted.append([round(a2, 2), round(b2, 2)])
        o = CLEAN / (k + ".mp4")
        r = L.sh(["ffmpeg", "-y", "-v", "error", "-i", v["file"],
                  "-af", ",".join(af), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(o)])
        ok = o.exists()
        log[k] = dict(ok=ok, muted=muted, note=info.get("note", ""),
                      err="" if ok else r.stderr[:200])
        print("  [%s] %s  静音段%d" % ("OK" if ok else "FAIL", k, len(muted)), flush=True)
    (L.LIVE / "去背景音_log.json").write_text(
        json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    print("去背景音 -> %s" % CLEAN)


def verify():
    """复核：处理后音频统计＋频谱，确认背景底噪下降、产品瞬态仍在。"""
    AUD2.mkdir(parents=True, exist_ok=True)
    idx = L.load(L.IDX, {})
    before = L.load(OUT, {})
    rows = []
    for p in sorted(CLEAN.glob("*.mp4")):
        k = p.stem
        w = AUD2 / (k + ".wav")
        if not w.exists():
            L.sh(["ffmpeg", "-y", "-v", "error", "-i", str(p),
                  "-vn", "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(w)])
        # 复用 feats 需要 wav 在 AUD 目录，临时拷贝
        tmp = AUD / (k + "_clean.wav")
        tmp.write_bytes(w.read_bytes())
        f = feats(k + "_clean")
        tmp.unlink(missing_ok=True)
        b = before.get(k, {})
        sp = SPEC / (k + "_clean.png")
        if not sp.exists():
            L.sh(["ffmpeg", "-y", "-v", "error", "-i", str(w),
                  "-lavfi", "showspectrumpic=s=1000x400:legend=1:gain=3", str(sp)])
        rows.append(dict(id=k, before_rms=b.get("rms_db"), after_rms=(f or {}).get("rms_db"),
                         before_act=b.get("activity"), after_act=(f or {}).get("activity"),
                         before_crest=b.get("crest"), after_crest=(f or {}).get("crest")))
        print("  %s  rms %s→%s  活动率 %s→%s  crest %s→%s" % (
            k, b.get("rms_db"), (f or {}).get("rms_db"), b.get("activity"),
            (f or {}).get("activity"), b.get("crest"), (f or {}).get("crest")), flush=True)
    (L.LIVE / "去背景音_复核.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print("复核 -> 去背景音_复核.json")


DENOISE = CLEAN / "仅降噪"


def denoise_only():
    """产品音保险版：只稳态降噪、**不静音任何窗**。

    时间避让静音在人声与产品音重叠时会连带删掉产品音（火娃硬要求保留），
    故每条另存一份不静音版本，供重叠段取用。视频流同样 copy 不动。
    """
    DENOISE.mkdir(parents=True, exist_ok=True)
    idx = L.load(L.IDX, {})
    n = 0
    for k, v in idx.items():
        if v.get("group") != "带背景音":
            continue
        o = DENOISE / (k + ".mp4")
        if o.exists():
            n += 1
            continue
        r = L.sh(["ffmpeg", "-y", "-v", "error", "-i", v["file"],
                  "-af", "highpass=f=85,afftdn=nr=14:nf=-30",
                  "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(o)])
        if o.exists():
            n += 1
            print("  [仅降噪] %s" % k, flush=True)
        else:
            print("  [失败] %s %s" % (k, r.stderr[:120]), flush=True)
    print("仅降噪版 %d 条 -> %s" % (n, DENOISE))


# 逐条目视频谱复核结论（2026-12-10，对比_*.png 上=原始 下=处理后）。
# sig=产品音签名窗；gone=落在静音窗内被连带删除的签名窗；use=推荐取用方式。
REVIEW = {
    "带背景音_20260512-094839": dict(
        variant="去背景音版", pick=None,
        sig=[], gone=[], audio="C",
        use="画面可用；全程仅环境宽带噪声、无产品音签名 → 音频建议替换或静音",
        listen=False),
    "带背景音_20260512-094843": dict(
        variant="去背景音版", pick=None,
        sig=[[0.6, 7.3, "约800–1200Hz短滑音连发＝产品拟声"]], gone=[], audio="A",
        use="去背景音版整条可用：产品滑音0.6–7.3s全保留，人声7.4–8.9s已除",
        listen=False),
    "带背景音_20260512-094848": dict(
        variant="去背景音版", pick=None,
        sig=[], gone=[], audio="C",
        use="画面可用；无清晰产品音签名 → 不作发声镜实证",
        listen=False),
    "带背景音_20260512-094852": dict(
        variant="仅降噪版", pick=None,
        sig=[[2.9, 3.4, "800–3200Hz宽带强瞬态(性质待听)"],
             [4.0, 4.3, "400–800Hz短瞬态"]],
        gone=[[2.9, 3.4], [4.0, 4.3]], audio="B",
        use="静音占80%且删掉2.9–3.4s瞬态 → 用仅降噪版；或只取0–1.16s",
        listen=True),
    "带背景音_20260512-094856": dict(
        variant="仅降噪版", pick=None,
        sig=[[0.0, 6.8, "产品喵叫谐波贯穿"]], gone=[], audio="B",
        use="仅降噪版（ASR时码不可靠未静音）；产品音保留，待抽听确认残留人声",
        listen=True),
    "带背景音_20260512-102624": dict(
        variant="去背景音版", pick=[1.3, 7.8],
        sig=[[0.8, 1.2, "400–1600Hz滑音(疑产品)"],
             [3.2, 3.4, "800–1600Hz短瞬态"], [4.8, 5.0, "短瞬态"],
             [6.4, 6.6, "短瞬态"], [7.0, 7.2, "短瞬态"],
             [8.0, 9.0, "谐波梯(与人声重叠,性质待听)"]],
        gone=[[0.8, 1.2], [8.0, 9.0]], audio="B",
        use="去背景音版只取1.3–7.8s（4处产品瞬态保留）；需头部滑音或8–9s段时用仅降噪版",
        listen=True),
    "带背景音_20260512-102631": dict(
        variant="去背景音版", pick=[2.2, 6.5],
        sig=[[0.5, 2.1, "谐波梯＝倒计时人声(非产品,被除属预期)"]], gone=[], audio="C",
        use="去背景音版画面可用（倒计时已除）；2.2s后无产品音签名 → 不作发声镜",
        listen=False),
    "带背景音_20260512-102635": dict(
        variant="去背景音版", pick=[1.6, 6.9],
        sig=[[4.5, 4.8, "低频弱瞬态(产品音弱)"]], gone=[], audio="C",
        use="去背景音版画面可用（头尾人声已除）；产品音弱 → 发声镜实证不足",
        listen=False),
    "带背景音_20260512-104932": dict(
        variant="去背景音版", pick=[12.6, 20.3],
        sig=[[6.5, 9.7, "高次谐波梯(与指导人声重叠,性质待听)"],
             [16.3, 17.9, "3200–4800Hz离散短带＝产品音"]],
        gone=[[6.5, 9.7]], audio="B",
        use="去背景音版取12.6–20.3s（产品音16.3–17.9s保留）；需6.5–9.7s段时用仅降噪版",
        listen=True),
    "带背景音_20260512-104936": dict(
        variant="仅降噪版", pick=[8.5, 15.0],
        sig=[[8.9, 9.3, "约800Hz弯曲滑音＝产品拟声"], [10.2, 10.6, "滑音"],
             [11.0, 11.6, "滑音"], [12.2, 12.6, "滑音"], [13.8, 14.4, "滑音"]],
        gone=[], audio="B",
        use="仅降噪版可用：产品滑音8.9–14.4s保留；频谱未见持续人声结构，待抽听确认",
        listen=True),
    "带背景音_20260512-105115": dict(
        variant="去背景音版", pick=[0.0, 2.4],
        sig=[[0.5, 1.0, "约800Hz弯曲滑音＝产品拟声"],
             [3.2, 4.2, "谐波梯(与'八月份到期'人声重叠,待听)"],
             [6.5, 6.7, "短瞬态"], [7.4, 7.6, "短瞬态"]],
        gone=[[3.2, 4.2]], audio="B",
        use="去背景音版可用（0.5–1.0s产品滑音保留、配置网络人声已除）；3.2–4.2s待听",
        listen=True),
}


def qc():
    """去背景音质量闸门：静音占比＋被静音窗内是否含产品瞬态＋前后频谱对比图。

    火娃硬要求：Walulu 动作音必须保留。静音是「时间避让」，一旦人声时码
    覆盖了产品发声窗，就会误删产品音 → 必须逐窗复核，不能只看整体 rms 下降。
    """
    idx = L.load(L.IDX, {})
    log = L.load(L.LIVE / "去背景音_log.json", {})
    rows = []
    for k, info in log.items():
        w = AUD / (k + ".wav")
        if not w.exists():
            continue
        with wave.open(str(w), "rb") as fh:
            x = np.frombuffer(fh.readframes(fh.getnframes()),
                              dtype=np.int16).astype(np.float32) / 32768.0
        dur = len(x) / SR
        hop = 1024
        frames = np.lib.stride_tricks.sliding_window_view(x, hop)[::hop // 2]
        e = np.sqrt((frames ** 2).mean(axis=1) + 1e-12)
        db = 20 * np.log10(e + 1e-12)
        t = np.arange(len(db)) * (hop // 2) / SR
        win = np.hanning(hop)
        sp = np.abs(np.fft.rfft(frames * win, axis=1)) + 1e-9
        freqs = np.fft.rfftfreq(hop, 1 / SR)
        # 产品拟声候选：300–3000Hz 窄带 tonal（平坦度低）＋短促
        m = (freqs >= 300) & (freqs < 3000)
        sub = sp[:, m]
        flat = np.exp(np.log(sub).mean(axis=1)) / (sub.mean(axis=1) + 1e-9)
        tonal = (flat < 0.18) & (db > (db.max() - 22))
        muted = info.get("muted", [])
        mtot = sum(b - a for a, b in muted)
        wins = []
        for a, b in muted:
            sel = (t >= a) & (t <= b)
            if not sel.any():
                continue
            # 窗内 tonal 连续段（>=3 帧 ≈ 96ms）视为疑似产品音，需人眼复核
            runs, cur = [], 0
            for v in tonal[sel]:
                if v:
                    cur += 1
                elif cur:
                    runs.append(cur)
                    cur = 0
            if cur:
                runs.append(cur)
            long_runs = [r for r in runs if r >= 3]
            wins.append(dict(span=[a, b], sec=round(b - a, 2),
                             peak_db=round(float(db[sel].max()), 1),
                             tonal_frames=int(tonal[sel].sum()),
                             tonal_runs=len(long_runs),
                             risk=("高" if len(long_runs) >= 3 else
                                   "中" if long_runs else "低")))
        risk = ("高" if any(w["risk"] == "高" for w in wins) else
                "中" if any(w["risk"] == "中" for w in wins) else
                "低" if wins else "无静音")
        rv = REVIEW.get(k, {})
        if rv.get("gone"):
            risk = "高·产品签名窗被静音连带删除"
        rows.append(dict(id=k, dur=round(dur, 2), muted_sec=round(mtot, 2),
                         muted_ratio=round(mtot / dur, 3) if dur else 0,
                         windows=wins, risk=risk, note=info.get("note", ""),
                         product_sig=rv.get("sig", []), deleted_sig=rv.get("gone", []),
                         audio_after=rv.get("audio", ""), use=rv.get("use", ""),
                         need_listen=rv.get("listen", False),
                         has_denoise_only=(DENOISE / (k + ".mp4")).exists()))
        # 前后频谱对比图（上=原始，下=处理后）
        a_png, b_png = SPEC / (k + ".png"), SPEC / (k + "_clean.png")
        cmp_png = SPEC / ("对比_" + k + ".png")
        if a_png.exists() and b_png.exists() and not cmp_png.exists():
            L.sh(["ffmpeg", "-y", "-v", "error", "-i", str(a_png), "-i", str(b_png),
                  "-filter_complex",
                  "[0:v]scale=1000:400[a];[1:v]scale=1000:400[b];"
                  "[a][b]vstack=inputs=2", str(cmp_png)])
        print("  %s  时长%.2fs 静音%.2fs(%.0f%%) 风险%s 音频%s" % (
            k, dur, mtot, 100 * mtot / dur if dur else 0, risk,
            rv.get("audio", "?")), flush=True)
        if rv.get("use"):
            print("      取用：%s" % rv["use"], flush=True)
    (L.LIVE / "去背景音_QC.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print("QC -> 去背景音_QC.json（对比频谱图在 频谱图/对比_*.png）")


def fix_silence():
    """把「有音轨但数字静音」的条改判 D。

    实测：动作组 15 条原片 astats Peak/RMS = -inf（静音轨），主库另有 8 条同样。
    有音轨≠有声音；静音轨不能用于发声镜，也无产品音可保留。
    """
    tags = L.load(L.TAGS, {})
    ana = L.load(OUT, {})
    idx = L.load(L.IDX, {})
    n = 0
    for k, f in ana.items():
        if f.get("no_audio"):
            continue
        if f.get("rms_db", 0) < -100:
            t = tags.get(k)
            if not t:
                continue
            t["audio_grade"] = "D"
            t["sound"] = "静音轨(数字静音,-inf)"
            if "静音轨" not in t.get("note", ""):
                t["note"] = (t.get("note", "") + "；音轨为数字静音→无产品同期声，只作画面/动作幅度校准").strip("；")
            tags[k] = t
            n += 1
    L.TAGS.write_text(json.dumps(tags, ensure_ascii=False, indent=1), encoding="utf-8")
    print("静音轨改判 D：%d 条（含动作组全部）" % n)


def apply_labels():
    """把音频复核结论回写 标签.json（只改音频相关字段，不覆盖玩法/形态验收）。"""
    tags = L.load(L.TAGS, {})
    qcrows = {r["id"]: r for r in L.load(L.LIVE / "去背景音_QC.json", [])}
    n = 0
    for k, r in qcrows.items():
        t = tags.get(k)
        if not t:
            continue
        t["audio_grade"] = r.get("audio_after") or t.get("audio_grade")
        t["audio_use"] = r.get("use", "")
        t["need_listen"] = bool(r.get("need_listen"))
        t["product_sig"] = r.get("product_sig", [])
        t["deleted_sig"] = r.get("deleted_sig", [])
        t["clean_file"] = str(CLEAN / (k + ".mp4"))
        t["denoise_file"] = str(DENOISE / (k + ".mp4"))
        rv = REVIEW.get(k, {})
        t["variant"] = rv.get("variant", "去背景音版")
        pick = rv.get("pick")
        if pick:
            t["in"], t["out"] = pick
            t["usable_sec"] = round(pick[1] - pick[0], 2)
        t["file_use"] = t["denoise_file"] if t["variant"] == "仅降噪版" else t["clean_file"]
        if r.get("deleted_sig"):
            t["verdict"] = "conditional"
            t["note"] = (t.get("note", "") + "；静音窗连带删除产品签名窗→重叠段改用仅降噪版").strip("；")
        elif k.endswith("104936"):
            t["verdict"] = "conditional"
            t["note"] = (t.get("note", "") + "；频谱未见持续人声结构，产品滑音保留→仅降噪版可用待抽听").strip("；")
        tags[k] = t
        n += 1
    L.TAGS.write_text(json.dumps(tags, ensure_ascii=False, indent=1), encoding="utf-8")
    print("音频结论回写标签 %d 条" % n)


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[0] if a else "report"
    if cmd == "extract":
        extract()
    elif cmd == "stats":
        stats()
    elif cmd == "spec":
        g = a[a.index("--group") + 1] if "--group" in a else "带背景音"
        spec(g)
    elif cmd == "clean":
        clean()
    elif cmd == "verify":
        verify()
    elif cmd == "qc":
        qc()
    elif cmd == "denoise":
        denoise_only()
    elif cmd == "apply":
        apply_labels()
    else:
        report()
