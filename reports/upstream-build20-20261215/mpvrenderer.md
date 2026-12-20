# MPV gpu-next 渲染器选项（UI 1.0.31 + MPV 1.1.2）

更新于 2026-12-20。在「播放设置」的 MPV 视频解码块与 mpv.conf 块之间加入 **MPV 渲染器** 选项（`gpu` / `gpu-next`），MPV 插件按偏好设置 `vo`。FongMi TV 的「输出设置」页不在本 App 中，本次只补 MPV 侧这一项。

## 1. 本 App 现有输出相关能力（build.20，UI 1.0.30 / Media3 1.0.9 / MPV 1.1.1）

| 项目 | 本 App | 依据 |
| --- | --- | --- |
| 视频输出 Surface / TextureView | 有，位于「播放设置 → 渲染与解码 → Exo 渲染方式」（`play_render`，0=SurfaceView 推荐 / 1=TextureView 兼容） | UI `PlaybackSettingScreenKt` 的 `RenderCard`；core `PlayerHelper.updateCfg` 用 `play_render` 选 `SurfaceRenderViewFactory` / `TextureRenderViewFactory`，MPV 走同一 VideoView 的 Surface |
| EXO 杜比视界输出 | 有：「Dolby Vision 输出」自动检测 / 兼容输出（Hawk `mobile_exo_dv_output`，Media3 插件 `ExoPlayer` 读取并 `setDolbyVisionOutputPolicy`） | UI `PlaybackSettingScreenKt`、`PlaybackPrefs`；media3 插件 `com.github.tvbox.osc.player.ExoPlayer` |
| EXO 音频直通 | 无（UI 无此项；Media3 插件 ExoPlayer 无 offload/passthrough 代码） | UI dex 无「音频直通」；media3 插件无 `setAudioOffload`/passthrough |
| EXO AAC 优先 | 无（UI 无此项；Media3 插件无 `setPreferredAudioMimeType` 调用） | 同上 |
| EXO FFmpeg 音频解码优先 | 有（AC3/EAC3/DTS 无声时用，和 AAC 优先不是一回事） | UI `PlaybackSettingScreenKt` 的 `SettingsSwitchRow` |
| MPV gpu-next | 之前无：适配器固定 `vo=gpu` + `gpu-api=opengl` + `gpu-context=android` | `mpv-channel/src/.../MpvPlayer.java` |

## 2. MPV 插件（1.1.2）

`mpv-channel/src/com/koreplay/player/mpv/MpvPlayer.java`：

- 新偏好 `kore_mpv_decoder/renderer_mode`：0 = `vo=gpu`（默认），1 = `vo=gpu-next`；
- 新增 `getRendererMode(Context)` / `setRendererMode(Context,int)`，与现有 `getVideoDecodeMode` 同一 SharedPreferences 文件；
- `Session.start()` 中 `option("vo", getRendererMode(context)==1 ? "gpu-next" : "gpu")`；`gpu-api=opengl`、`gpu-context=android` 保持不变；
- 播放器信息里的「MPV 输出参数：输出」来自 `current-vo` 观测，切到 gpu-next 后会显示 `gpu-next`。

适配器 DEX 88,932 → **89,312** 字节，SHA-256 `94dbd2f3…` → `bb3bd0b56552f4aa…`；`adapter_check.py` **ADAPTER_CHECK_PASS checks=160**。

## 3. UI 插件（1.0.31）

- 新增 smali 类 `MpvRendererSettings`、`MpvRendererSettings$OnSelected`（结构同 `MpvDecoderSettings`）：`SettingsBlock("MPV 渲染器", "下次起播生效；gpu-next 是新渲染器，通常更快、HDR 更好")`，内容为 `SettingsChoices`：`gpu` / `gpu-next`；选择后调用 `MpvPlayer.setRendererMode` 并刷新状态；
- `MpvDecoderSettings.render` 在 `MpvConfSettings.render` 前增加一行 `MpvRendererSettings.render(p0)`（仅 MPV 内核且插件可用时显示）；
- UI DEX 9,759,520 → **9,760,656** 字节，SHA-256 `b61fe417…` → `cf7273187131ea88…`。

## 4. 封包与交付

| 插件 | 版本 | 文件 SHA-256 | 字节 | contentSha256 |
| --- | --- | --- | ---: | --- |
| UI | **1.0.31** | `817e0ebbf1f238ef…` | 6,407,523 | `00673255d23d0c26…` |
| MPV | **1.1.2** | `5560d973cb4a77bc…` | 20,806,909 | `a9792105a067d014…` |

- 两件已复制到 `/sdcard/Download/DSH-Go/`（`ui-arm64-v8a-own-1.0.31.koreplugin`、`mpv-arm64-v8a-own-1.1.2.koreplugin`），在 Kore Own 的插件管理里安装后重启即可。
- 未在设备上运行/目测验证。gpu-next + OpenGL/Android 在 mpv-android 上历史上不如 vo=gpu 成熟（个别 Qualcomm 机型曾出现 GL_OUT_OF_MEMORY，libplacebo 2026-02 才修复）；若黑屏/花屏/掉帧，切回 `gpu` 即可。

## 5. 复跑

```bash
KORE_ADAPTER_WORK=/tmp/rev-kore-mc/adapter KORE_ANDROID_JAR=/root/android-sdk/platforms/android-37.0/android.jar \
KORE_D8=/root/android-sdk/build-tools/37.0.0/d8 python3 -B mpv-channel/tests/adapter_check.py
# 在 /tmp/rev-kore-mc/ui-smali 加入 MpvRendererSettings*.smali 并在 MpvDecoderSettings.render 加一行调用后
smali assemble -a 26 -j 4 -o ui-new3.dex ui-smali
python3 -B native-d/package_mpvrenderer.py
```
