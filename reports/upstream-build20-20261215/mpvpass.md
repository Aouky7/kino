# 音频直通固定化 + 渲染方式改名（UI 1.0.32 / MPV 1.1.3）

更新于 2026-12-20。

## 1. 渲染方式改名

- 依据：渲染方式由 core 的 `PlayerHelper.updateCfg` 按 `play_render` 选 `SurfaceRenderViewFactory` / `TextureRenderViewFactory`，作用在播放器共用的 `VideoView` 上，EXO、IJK、MPV 都走它，不是 EXO 专属。
- 仅改 UI 文案：`PlaybackSettingScreenKt` 中 `SettingsBlock` 标题 `"Exo 渲染方式"` → `"渲染方式"`；选项卡片 SurfaceView / TextureView 不变。

## 2. 音频直通（固定，无开关）

- **MPV 插件 1.1.3**：`Session.start()` 固定设置 `option("audio-spdif", "ac3,eac3,dts,dts-hd,truehd")`。按 mpv 文档，Android `audiotrack` 会先把原始压缩帧送给平台，被拒后尝试 IEC61937 封装，再退回 PCM 解码；所以支持直通的路由自动直通，不支持时行为不变。
- **EXO / Media3 插件**：Media3 `DefaultAudioSink` / `AudioTrackAudioOutputProvider` 依据 `AudioCapabilities.isPassthroughPlaybackSupported` 自动决定编码直通，没有开关；本插件未改。
- 两者都不新增 UI 选项。

## 3. 构建与封包

- 适配器：`adapter_check.py` **ADAPTER_CHECK_PASS checks=160**；DEX 89,312 → **89,380** 字节，SHA-256 `7b7d9b68646ceac5c60a72973efaf98ad1ffc55878f3826e6cf89984d48007d5`。
- UI DEX：9,760,656 → **9,760,652** 字节，SHA-256 `02a70d10ce1346f40c76e805d79b11702f07a78b8eeef962f90c12f7a8035ff6`。
- 封包脚本 `native-d/package_mpvpass.py`；产物在 `out/upstream-build20-20261217/mpvpass/`。

| 插件 | 版本 | 文件 SHA-256 | 字节 | contentSha256 |
| --- | --- | --- | ---: | --- |
| UI | **1.0.32** | `322a0829bc8af210…` | 6,407,465 | 见 package-record.json |
| MPV | **1.1.3** | `c17e7248acfcc75c…` | 20,806,975 | 见 package-record.json |

- 两件已复制到 `/sdcard/Download/DSH-Go/`，并移除旧的 1.0.31 / 1.1.2。
- 未做实机验证。直通需要 HDMI/光纤接功放或回音壁才会实际生效；手机外放/蓝牙一般仍走 PCM 解码。
