# MPV 三档解码宿主 UI 补丁

任务：task-14。仅新增 `host/patch_decoder.py`、`tests/host_decoder_check.py` 和本目录 `ui-*` 报告；未改播放器、封包、宿主其他补丁或设备。本次没有 git commit/push。

## 输入与输出身份

用户指定 v4 材料包：`/sdcard/Download/DSH-Go/kore-own-mpv/tracks-candidate-20261204/Kore-Own-MPV-tracks-source-materials-v4.zip`。

- ZIP SHA-256：`9bd2c03c522bfaf01d02a21751dd3af986a58d086058258c12ffd522aed6e2c8`。
- MATERIALS.json SHA-256：`98166c0cdac24c719247baec93a6579ec55c06fd10d3f43ec0612bbb1797a58b`。
- 清单 110 项文件均核验大小及 SHA-256。
- 输入 `build-inputs/ui/classes.dex`：8,730,964 B；SHA-256 `71fa5c9afdeb8861f773637cc9b4e7342e9b53fc7d90b6e430318596799959d4`；已含轨道补丁。
- 最终输出 `/tmp/rev-kore-mpv-decoder-ui/ui-candidate-v2.dex`：8,732,412 B；SHA-256 `ef7124ba0adbbf919c1608af40a19b8bb33f315d66298328858d4e228bb04ff8`。
- 原 DEX 76,179 个类/字段/方法声明及访问标志逐一保留；类数 8,302 → 8,304。DEX 头部大小、SHA-1 和 Adler-32 已核验。
- 旧 `345552ce…` 初版被替代，不用于集成。

## 设置与信息接线

`PlaybackSettingScreenKt.PlaybackSettingScreen$lambda$44$1` 的 engine=3 分支先检查 `hasCapability("mpv")`，再调用新 helper。沿用 EXO 的 `SettingsKitKt.SettingsBlock` / `SettingsChoices`、同样的标志和默认参数，不手造另一套按钮。

标题为“MPV 视频解码”，选项为自动(0)、硬件(1)、FFmpeg 软件(2)。说明：“下次起播生效；当前实际状态见播放器信息”。未引入主动重载或当前实例参数切换。

helper 首次出现或重新进入时通过已约定的静态 getter 读偏好；remember 的键含 Context 和读回模式。选择 0..2 后调用 setter，再以 getter 的读回值更新 MutableIntState；控件直接观察该状态。因此重开和选择后都有读回，读回覆盖可能被接纳/修正后的值。EXO 的 PlaybackPrefs/Hawk 和用户当前解码会话不在此路径写入。

内容类只实现 Function3，单独的 `$OnSelected` 只实现 Function1。避免 Kotlin 函数元数识别优先看 Function1 而让 Compose 内容转型失败；测试明确检查两个对象的接口。

`PlayerSession.playerInfo()` 增加一行“MPV 视频解码”；`diagnosticReport()` 增加同名文本段。两者调用私有 `mpvDecoderInfo()`，依次检查 engine=3、MPV capability、实际播放器 `instance-of MpvPlayer`，最后读取实例 `getDecoderInfo()`。Compose/宿主新代码不读 JNI，不执行选项命令，不访问全局 native session。信息在既有信息文本刷新路径读缓存，未新增状态推送监听器或定时器。

## MPV 插件导入（恰好三个新增符号）

```text
Lcom/koreplay/player/mpv/MpvPlayer;->getVideoDecodeMode(Landroid/content/Context;)I
Lcom/koreplay/player/mpv/MpvPlayer;->setVideoDecodeMode(Landroid/content/Context;I)V
Lcom/koreplay/player/mpv/MpvPlayer;->getDecoderInfo()Ljava/lang/String;
```

getter/setter 的持久化合同由 Lead 提供：`context.getSharedPreferences("kore_mpv_decoder",0)`，int 键 `video_mode`，默认 0，范围 0..2。本补丁通过上述 ABI 访问，未重复实现原生库或偏好层。

## 预检和回归

全部目标文件及三个锚点先在内存中检查，之后写临时文件并逐文件原子替换。每个锚点缺失/重复、任何 helper 已存在和第二次应用都在写前失败。这个保证针对预检失败和重复应用；不把多文件文件系统写入称作事务。

- `HOST_DECODER_CHECK_PASS checks=641`：执行候选实际 smali，使用有限 Compose、Context/偏好、播放器 boundary double；未知指令/调用立即失败。
- `HOST_TRACKS_CHECK_PASS checks=24`：既有宿主轨道检查通过。
- `smali assemble`：exit 0。
- 原有未指定修改的方法逐个全文相等；包含 EXO/IJK、轨道绑定/解绑/列表/选轨、prepared 回调等。原有全树除两个目标类外哈希相等。
- 测试覆盖显示分支、缺 capability、三个模式、默认/异常偏好、重开、同 composition 外部值变化、写后读回、无 capability 的迟到点击、非 MPV/空实例和信息文本寄存器片段。

实际编译命令：

```bash
smali assemble /tmp/rev-kore-mpv-decoder-ui/ui-candidate-v2 \
  -o /tmp/rev-kore-mpv-decoder-ui/ui-candidate-v2.dex
```

核验命令（目录须保留；测试 fixture 全在专属 tmp）：

```bash
python3 mpv-channel/tests/host_decoder_check.py \
  --baseline /tmp/rev-kore-mpv-decoder-ui/ui-original \
  --candidate /tmp/rev-kore-mpv-decoder-ui/ui-candidate-v2
python3 mpv-channel/tests/host_tracks_check.py \
  /tmp/rev-kore-mpv-decoder-ui/ui-candidate-v2
```

重建时先用默认 baksmali 反汇编上述固定输入为新目录，保留调试信息，然后执行：

```bash
python3 mpv-channel/host/patch_decoder.py --ui-smali NEW_TREE --check
python3 mpv-channel/host/patch_decoder.py --ui-smali NEW_TREE \
  --report /tmp/rev-kore-mpv-decoder-ui/rebuilt-patch.json
smali assemble NEW_TREE -o NEW_UI_DEX
```

## 证据与边界

REA 原始 UI 身份和入口：`ev_506532c8038dab7e2a83302cd371c59d255b326cfdc90ae7f1959b484ab18f6d`、`ev_182f3c5a2364958ab1b91a1848221682139b6d2dad5e9779979d5631ea25b8aa`、`ev_531f12c5a08d173e9a1057c21938e7990c36860f689819a78a87f7291b3b8ae5`。

最终回调 DEX 声明证据：`ev_a6801b890d6689ecac8859e0bc0039376d5f2974530d89d272e73a64cc890417`。逐项编译身份及测试输出见 `ui-dex-check.json`、`ui-checks.json`；材料清单见 `ui-materials.json`，补丁文件摘要见 `ui-patch.json`。

本文件记录初版设置卡与状态信息补丁的离线回归。随后补入的播放内“更多设置”路由、UI 1.0.16、v3 宿主迁移、完整签名 APK 与最新回归结果见 [播放内入口验收记录](playback-entry.md)。本设备上的 Compose/ART、三档持久化和实际解码器/GPU 状态仍待用户手测。
