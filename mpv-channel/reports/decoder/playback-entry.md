# 播放中的“播放与解码”固定入口：v5 验收记录

日期：2026-12-04（Asia/Shanghai）。候选 APK：`Kore-Own-MPV-arm64-20261204-140533.apk`，SHA-256 `29d24bc505bd9bca4484b2bc9289efb923e8c5764732c801b539293d100be529`。UI 插件 1.0.16，MPV 插件 1.0.3；宿主插件种子仍为 `own-mpv-decoder-v4`。

## 入口与内核分流

播放器“更多设置”中的“播放与解码”作为固定功能行显示，不再受当前内核或 `mpv` capability 条件隐藏。点击后仍走现有播放设置分流：EXO 保持原有设置内容；MPV 显示 MPV 解码选项。因此这是播放器更多设置里的通用功能入口，具体内容按当前播放器内核提供。

MPV 分支复用现有 Compose `SettingsBlock` / `SettingsChoices`，提供“自动”“硬件”“FFmpeg 软件”三档。偏好独立保存在 `kore_mpv_decoder/video_mode`，整型值分别为 0/1/2，缺省自动；不写 EXO 的 Hawk/PlaybackPrefs。模式在下一次起播时生效，当前 MPV 会话不因点选而被强制重建。

| 请求 | MPV 选项 | 回退参数 |
|---|---|---|
| 自动 | `hwdec=auto` | `hwdec-software-fallback=yes` |
| 硬件 | `hwdec=mediacodec` | `hwdec-software-fallback=no` |
| FFmpeg 软件 | `hwdec=no` | `hwdec-software-fallback=yes` |

## 播放器信息

MPV 会话缓存并观测 `hwdec-current`、`video-codec-name`、`current-vo`。播放器信息行展示请求模式、实际 `hwdec-current` 推导出的硬件/FFmpeg 软件状态、视频编码名和当前视频输出；诊断文本复用同一实例缓存。查询先检查 engine、capability 和实际 `MpvPlayer` 实例，宿主 UI 不轮询 JNI。

当硬件请求与实际状态不一致时，信息行显示实际的软件解码状态；`current-vo` 显示 GPU 视频输出路径。静态检查证明这些状态接入了 UI，不证明特定设备或视频实际使用硬解，也不证明回退原因、帧率或 GPU 性能。

## 旧版迁移

宿主种子沿用 v4。v4 已加入对已知 UI 1.0.14 / MPV 1.0.2 容器摘要的精确迁移；v5 在此基础上调整播放器入口的可见条件，未扩大迁移白名单。只替换精确命中的已知旧插件，未知插件与其他插件保持原样。

## 回归与构建

- `HOST_DECODER_CHECK_PASS checks=983`：固定入口可见性、EXO 原路由、MPV 解码面板、三档选择与重开读回、状态和信息文本。
- `HOST_TRACKS_CHECK_PASS checks=24`；适配器双测 `ADAPTER_CHECK_PASS checks=151`，32 次 create/destroy 均走完释放屏障；轨道生命周期双测 58 项；三模式播放器双测 37 项。
- `DECODER_SEED_CHECK_PASS checks=76`：精确哈希迁移、旧 UI / MPV 候选配对升级、v3 标记重迁移、只替换已知插件、保留未知安装、DEX 汇编/反汇编一致性。
- `NATIVE_UPDATE_CHECK_PASS` 与 instrumentation decoder 检查通过。
- 独立静态验包通过：同签名 APK v2/v3、809 个宿主保护文件、10 个插件、110 个载荷成员、13 个 DEX 文件及 MPV ABI 均核验通过；篡改 manifest、GCM tag 和 AAD 的负向检查均通过。
- 详细记录：`ui-patch.json`、`seed-check.json`、`native-aliases.json`、`build-record.json`、`static-verification.json`、`apk-signature.txt` 和 `ui-in-player-checks.json`。

## 实机验收状态

- 设备上此前已原位安装 v4，安装返回 `Success`。用户提供的画面显示当前播放器为 MPV，更多设置列表的可见区域到达“信息”分组；该截图没有覆盖“播放与解码”行所在的后续区域。
- v5 尚未安装到设备。代码回归与静态验包通过，实机 Compose 显示、入口点击后的 EXO/MPV 分流、MPV 三档持久化、实际 `hwdec-current` / 编码 / GPU 输出及 seek 稳定性仍待设备验收。
