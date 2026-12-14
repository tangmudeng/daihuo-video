# Walulu 声线锚（2026-12-14 火娃裁定）

**裁定**：不同视频内 Walulu 的发声（对话/回复/演绎旁白）**必须统一声线**；P12/P13 联网聊天与可打断改用**固定合成声音**演绎，不要求实机同期声。

## 锚样与官方语音包
- 来源：`G:/walulu/system/`（产品官方系统语音，2026-12-14 火娃提供并整包复制入本项目）。
- **锚样**：`hibernation_10_voice_zh.mp3` —— 2.847s／44.1kHz／立体声；ASR 文本「没人理我，我要去休息啦！」（0.16–2.56s）。音色＝官方中文女声/童声系系统音（以听感匹配为准，合成时以本文件为 reference）。
- 整包 8 条：guided_voice_zh／hibernation_10_voice_zh／hibernation_60_voice_zh／low_battery_zh／network_config_zh／network_conn_failed_zh／network_conn_success_zh／network_conn_zh。
- **系统提示类台词直接用官方原音**（联网中/联网成功/失败/低电/休眠引导），无需合成、天然统一。

## 合成台词规矩
1. 自定义对话/回复/记忆与亲密度演绎旁白 → 以锚样为 reference 做音色克隆/参考合成；**首次合成时选定通道并锁定 voice_id**（候选：libtv register_voice＋synthesize_speech／MiniMax speech 克隆；以克隆相似度听验定），登记于本文件下方「锁定登记」。
2. 同一 voice_id 跨所有视频复用；换通道/换音色＝换声线，须火娃裁定。
3. 喵叫/动作音等非语言发声：仍优先真同期声（P8 A/B，如 094843），不受本裁定影响。
4. 合成台词写入 soundscape 时遵守提示词铁律（显式列全部台词、一句一说话人、口型三写法）。

## 锁定登记
- （待首次合成时填写：通道／voice_id／试听对比结论／火娃确认日期）