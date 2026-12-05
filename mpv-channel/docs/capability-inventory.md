# MPV 内核能力清单（v8 基线）

以下 A–D 分组保留 **v8 原始宿主/适配器的历史基线**，不代表当前字幕候选代码。基线 APK SHA-256 为 `8de5f5173426f5d7fee7ca82c3bcd0d540219d89583b0661f7f7bd1dd9ece405`；2026-12-05 补充了该安装包的选项运行探测。清单是排期依据：**`libHits` 只证明命中字符串；未命中也不证明选项不存在**。下方旧源码行号属于 v8，当前文件可能已经移动；候选状态单列。

复跑：`python3 mpv-channel/tests/capability_scan.py`，输出 [capability-scan.json](../reports/capability-scan.json)。

- 扫描结果：壳已用 30 个名字；内核独有 64 个。内核 `libmpv.so` 18,323,960 B、`libplayer.so` 60,232 B，哈希与 v8 一致。
- 选项名以**本构建的运行探测**为准。[runtime-options-v8.json](../reports/subtitles/runtime-options-v8.json) 已确认 `sub-font-size`、`sub-font-size-em`、`sub-color`、`sub-border-size`、`sub-outline-size` 均可读取，原值 `setOptionString` 返回 `0`。此前由字符串扫描推断“没有 `sub-border-size`/`sub-color`”的结论已撤回。这证明选项被接受，尚不等于候选字幕的视觉效果通过。

## 当前字幕候选（2026-12-05，v9 待设备验收）

- **适配器与 host/UI 已实现**：kind=3 字幕轨、关闭/选择、外挂 HTTP(S)/file/content URI、延时、字号/颜色/描边/位置、第二字幕和错误状态。MPV 渲染独占，宿主两种字幕覆盖层在 MPV 分支隐藏；切集/换播放器使旧外挂操作失效。默认保留 ASS 原样式，显式样式操作才覆盖。
- 复用现有字幕控件，新增 MPV 专用“外挂与双字幕”行进入原生对话框；系统文件选择器及直链输入可达。字体入口仅设置 **字体族名称**，本轮没有字幕字体文件导入器，也未复用弹幕字体偏好。
- host 的 javac/D8/smali 汇编、6 项结构与 JVM 桥接回归已通过；**候选包设备播放、视觉与文件选择器验收尚未完成**。v8 原值选项探测与这些静态/JVM 检查分别记账。
- 字幕 `content://` 通过有界复制加载，与视频数据源的 `AssetFileDescriptor` / `content://` 流桥是两条路径；字幕导入接通不代表下方 C1/C2 视频输入限制已解决。

## 读法

| 组 | 含义 | 证据强度 |
| --- | --- | --- |
| A 已释放 | 壳有入口、代码可达 | 代码行 |
| B 内核具备·壳未接 | 二进制有名字，壳无调用 | 字符串 + 代码反证 |
| C 受输入/架构限制 | 不是没写，是这条路走不通 | 代码/结构 |
| D 已接·待实测 | 代码通了，没有设备数据 | 仅代码 |

“改动层”取 `壳`（Java 适配器）、`UI`（UI 插件 Compose）、`宿主`（宿主 DEX 补丁）、`native`（需重编）、`验证`（只测不改）。

## A 已释放（14）

| ID | 能力 | 壳现状 | 优先级 |
| --- | --- | --- | --- |
| A1 | 三通道路由与切换 | 宿主 `PlayerHelper` + 工厂补丁，见 [host-routing.md](host-routing.md) | — |
| A2 | 播放/暂停/EOF 重播 | [MpvPlayer.java:184](../src/com/koreplay/player/mpv/MpvPlayer.java):184、`:193`、`:624` | — |
| A3 | seek 与续播 | `absolute+exact`，`:648`；起点只应用一次，`:641` | — |
| A4 | 倍速 | `set speed`，`:210` | — |
| A5 | 音量 | 左右取均值映射 0–100，`:214` | — |
| A6 | 循环 | `loop-file inf/no`，`:222` | — |
| A7 | Surface 借用与替换 | attach/replace/detach，`:533`；不释放调用方 Surface | — |
| A8 | headers 注入 | 转义 + 校验 + 64 KiB 上限，`:309`；`http-header-fields`，`:495` | — |
| A9 | 音/视轨枚举与选择 | `track-list` 观测 `:505`，`aid`/`vid` `:662`，选择 `:122` | — |
| A10 | 三档解码偏好 | `hwdec` + `hwdec-software-fallback`，`:489` | — |
| A11 | 播放器信息 | `hwdec-current`/`video-codec-name`/`current-vo`，`:469`、`:506` | — |
| A12 | 缓冲/尺寸/旋转/渲染开始 | 701/702 `:785`，尺寸旋转 `:754`，渲染开始 `:634` | — |
| A13 | 单会话串行释放 | `event(1)` 屏障、8 秒超时，`:549` | — |
| A14 | 属性缓存（getter 不进 native） | `:500`–`:508` | — |

## B 内核具备·壳未接（23）

| ID | 能力 | 内核证据（token / libHits） | 壳现状 | 改动层 | 优先级 |
| --- | --- | --- | --- | --- | --- |
| B1 | 内封字幕轨枚举与选择 | `sid` 6、`sub-tracks` | `getTrackInfo` 只收 1/2，`:114`；`selectTrack` 拒绝 kind=3，`:122`；UI 对 MPV 的字幕查询直接 `emptyList`（[patch_tracks.py](../host/patch_tracks.py) `nativeSubtitlesEnabled=false`） | 壳+UI | P0 |
| B2 | 外挂字幕加载（mpv 路径） | `sub-add` 3、`sub-remove`、`sub-reload`、`sub-file` | 无命令调用 | 壳 | P1 |
| B3 | 字幕样式与定位 | `sub-font-size-em`、`sub-outline-size`、`sub-margin-y`、`sub-pos` 5、`sub-ass-override` 3、`sub-ass-style-overrides` | 无 | 壳+UI | P0 |
| B4 | 副字幕 | `secondary-sid` 4、`secondary-sub-*` 系列 | 无 | 壳 | P2 |
| B5 | 字幕/音频延时 | `sub-delay` 7、`audio-delay` 9 | 无 | 壳 | P1 |
| B6 | 音调保持 | `pitch` 13 | 只设 `speed` | 壳 | P1 |
| B7 | 章节/edition | `chapter` 51、`edition` 27 | 无 | 壳 | P2 |
| B8 | AB 循环 | `ab-loop-a`/`ab-loop-b` | 只有整段循环 | 壳 | P2 |
| B9 | 截图 | `screenshot` 23、`screenshot-raw` | 无 | 壳 | P2 |
| B10 | 视频滤镜/去隔行 | `vf` 19、`lavfi` 12、`deinterlace` 5 | 无 | 壳 | P2 |
| B11 | 同步/插帧 | `video-sync` 3、`interpolation` 36、`tscale` | 无 | 壳 | P2 |
| B12 | 缓存策略 | `demuxer-max-bytes`、`demuxer-max-back-bytes`、`cache-secs`、`cache-pause` | 只读 `demuxer-cache-time`/`cache-speed` | 壳 | P1 |
| B13 | 网络选项 | `ytdl` 29、`http-proxy` 3、`cookies` 29、`demuxer-lavf-buffersize` | 只有 headers | 壳 | P1 |
| B14 | 音频输出/独占 | `audio-device` 6、`audio-exclusive`、`audio-spdif`、`audio-channels` | 固定 `ao=audiotrack` | 壳 | P1 |
| B15 | 第二 OSD Surface | `attachOsdSurface` 已在 facade；`osd-dimensions` 15 | 适配器从不调用 | 壳 | P2 |
| B16 | DRM | `drm` 2（`clearKey`/`widevine` 不在二进制） | 无 | 壳+native | P2 |
| B17 | ISO/蓝光/EDL 自定义流 | `media3iso` 2、`dvdnav` 4、`bluray` 23、`edl` 14 | `openStream` 返回 null，[MPVLib.java:119](../src/is/xyz/mpv/MPVLib.java):119 | 壳 | P2 |
| B18 | 画面比例/缩放/平移 | `video-aspect-override` 10、`video-zoom` 17、`video-pan-x` 13、`video-rotate` 6 | 未设置；宿主比例设置是否作用于 MPV 待实测 | 壳+验证 | P0 |
| B19 | 诊断日志 | `onLog` 已在 facade；`msg-level` 已设 | Session 未实现 `onLog`，日志被丢弃 | 壳 | P1 |
| B20 | 丢帧/同步统计 | `decoder-frame-drop-count`、`frame-drop-count`、`avsync`、`mistimed-frame-count` | 未观测 | 壳 | P1 |
| B21 | 元数据/封面 | `metadata`、`albumart`（`track-list` 内已过滤） | 未展示 | 壳 | P2 |
| B22 | 首帧/几何握手 | `android-surface-frame` | 未接 | native+壳 | P2 |
| B23 | gpu-next / libplacebo | `gpu-next` 2、`libplacebo` 15 | 固定 `vo=gpu`+opengl | 验证 | P2 |

> v8 的 `SubtitleSheetContent` 已有轨道、字号、位置、描边、颜色、延时与关闭控件；`MobileSubtitleView` / `SimpleSubtitleView` 是宿主输出层。该字幕面板没有外挂文件入口，也没有字体文件导入器；既有字体导入属于 `DanmakuFontStore` 弹幕模块。v9 候选补上 MPV 分支与外挂/第二字幕入口，并让 MPV 独占字幕渲染。

## C 受输入/架构限制（4）

| ID | 能力 | 现状 | 改动层 | 优先级 |
| --- | --- | --- | --- | --- |
| C1 | 本地文件（AssetFileDescriptor） | 直接报错“需要单独的有界流适配器”，[MpvPlayer.java:143](../src/com/koreplay/player/mpv/MpvPlayer.java):143 | 壳 | P0 |
| C2 | 视频数据源 `content://`（SAF/相册/文件选择器） | v8 视频只接受 URL/路径；无 `Stream` 桥。v9 有界字幕 URI 复制不改变此项 | 壳 | P0 |
| C3 | 双播放会话 | 单 worker 单 owner，[:36](../src/com/koreplay/player/mpv/MpvPlayer.java):36 | 结构 | 不计划 |
| C4 | 32 位设备 | 插件只带 arm64-v8a | native | 不计划 |

## D 已接·待实测（7）

| ID | 项 | 为什么要先测 |
| --- | --- | --- |
| D1 | 硬解是否真的生效、何时回退 | 三档已接通，但 `hwdec-current` 没有设备数据，`mediacodec` 回退原因未知 |
| D2 | 高码率/4K 的丢帧与温度 | 只有 640×360 样片结论，不能外推 |
| D3 | 直播 `seekable` / `media-live` | 现按 `duration<=0` 推 live，未观测 `media-live` |
| D4 | EXO→MPV→IJK 切换后轨道/解码面板状态 | 面板读回和旧会话隔离只在测试桩里验证过 |
| D5 | 长时间播放/后台/锁屏 | 释放屏障只在 32 次模拟里跑过 |
| D6 | 宿主自绘字幕在 MPV 下是否显示 | `SimpleSubtitleView.bindToMediaPlayer(AbstractPlayer)` 是通用接口，理论上能用；没实测 |
| D7 | 画面比例六档是否生效 | 设置页有默认/16:9/4:3/填充/原始/裁剪，MPV 侧未设 `video-aspect-override` |

## v8 原排期（历史记录，字幕候选以顶部状态为准）

1. **D6 / D7 / D1**：不改代码，先拿到“已经能用”和“已经坏了”的分界。没有这一步，后面每条都可能重复劳动。
2. **B1 + B3**：内封字幕轨 + 字幕样式。壳里加 `sid` 上报与选择，UI 去掉对 MPV 早退，复用现成字幕面板。
3. **C1 + C2**：视频 AFD 与 `content://` 输入桥；`Stream` 五方法已有合同。外挂字幕可采用单独的有界复制路径，不必等待视频流桥。
4. **B19**：把 `onLog` 接上。后面所有“为什么回退/为什么黑屏”的排查都靠它。

B2 与 D6 是 v8 时的待选架构；当前字幕候选统一由 MPV 输出内封与外挂字幕，避免两套渲染重叠。D6 保留为历史未测项，不作为候选的渲染方案。

## 不承诺

- 不把 `libHits` 当运行证据；B16/B22/B23 尤其如此。
- 不假设上游 mpv 的选项名和默认值与本构建一致。
- DRM 与 ISO 蓝光不排期，除非有明确片源需求。
