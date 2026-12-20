# mpv.conf 设置接入（mpv 插件 + UI 播放设置页）

更新于 2026-12-20。在「播放设置」页的 **MPV 视频解码** 块下方加入 `mpv.conf` 块（编辑/保存/清空），并让 mpv 插件在会话创建时读取 `<files>/mpv/mpv.conf` 应用选项。

## 1. 插件侧（`mpv` 1.1.1）

`mpv-channel/src/com/koreplay/player/mpv/MpvPlayer.java`：

- 会话 `start()` 里 `MPVLib.create()` 之后、`MPVLib.init()` 之前调用 `applyConfig()`，读取 `context.getFilesDir()/mpv/mpv.conf`（≤64 KiB），逐行解析 `key=value`，调用 `MPVLib.setOptionString(name, value)`；
- 空行、`#` 注释、无 `=` 或空键值跳过；选项被 mpv 拒绝（返回负值）或抛异常只记日志，不中断会话；文件不可读同样只记日志；
- 之后适配器自己的选项（`config=no`、`vo=gpu`、`gpu-context=android`、`gpu-api=opengl`、`ao=audiotrack`、`hwdec`、`pause`、`volume`、`speed`、`loop-file`、`http-header-fields`）照常设置，**覆盖 mpv.conf 里的同名项**（与 mpv 命令行优先于配置文件的约定一致）。

适配器 DEX 88,932 字节，SHA-256 `94dbd2f3e44eca80…`；`adapter_check.py` **ADAPTER_CHECK_PASS checks=160**（新增 9 条：`volume-max`/`profile`/`deband` 生效、适配器 `pause` 覆盖、会话保持健康）。

## 2. UI 侧（`ui` 1.0.29）

- `MpvDecoderSettings.render` 在 MPV 视频解码块之后调用新块 `MpvConfSettings.render`（同一 `hasCapability("mpv")` 判断内，无 mpv 时不显示）；
- 新块标题 `mpv.conf`，说明“自定义 mpv 配置，下次起播生效”，内容为「编辑 mpv.conf」按钮；
- 按钮打开 `MpvConfDialog`（Android AlertDialog + 多行 EditText），显示当前内容，**保存** 写入同一路径、**清空** 删除文件、**取消** 关闭；
- 均为新增 smali 类（`MpvConfSettings`、`MpvConfSettings$Open`、`MpvConfDialog`、`$1`、`$2`），未改其他设置项。

UI DEX 9,752,716 → **9,755,452** 字节，SHA-256 `2004e5bd3700caa9…` → `fc0468a6f90d2608…`；反汇编往返除新增类与插入的一行调用外无差异。

## 3. 封包与交付

| 插件 | 版本 | 文件 SHA-256 | 字节 | contentSha256 |
| --- | --- | --- | ---: | --- |
| UI | 1.0.29 | `28936c9f89a7d940…` | 6,405,081 | `98ae35e3cd173552…` |
| UI | **1.0.30** | `75797e0cc13ab444…` | 6,406,997 | 见 `out/.../mpvconf/package-record-ui-1030.json` |
| MPV | 1.1.1 | `b191a21373d94f36…` | 20,806,706 | `66c146fceb8d702c…` |

- MPV 插件因适配器 DEX 重建，合成 `access$` 方法编号变化，`compatibility.exports` 按新 DEX 重算（`actual_exports`）；UI 对 mpv 的 22 个导入符号仍全部被覆盖。
- 两件已复制到 `/sdcard/Download/DSH-Go/`（`ui-arm64-v8a-own-1.0.29.koreplugin`、`mpv-arm64-v8a-own-1.1.1.koreplugin`），在 Kore Own 的插件管理里安装即可。

## 4. 复跑

```bash
KORE_ADAPTER_WORK=/tmp/rev-kore-mc/adapter KORE_ANDROID_JAR=/root/android-sdk/platforms/android-37.0/android.jar \
KORE_D8=/root/android-sdk/build-tools/37.0.0/d8 python3 -B mpv-channel/tests/adapter_check.py
# UI DEX：baksmali 反汇编 phaseB-ui/B9b3d/classes.dex，加入 MpvConfSettings 等 smali 与 MpvDecoderSettings 一行调用后
smali assemble -a 26 -j 4 -o ui-new.dex ui-smali
python3 -B native-d/package_mpvconf.py
```

## 4b. 迭代：对话框改为应用风格并加导入（UI 1.0.30）

用户反馈平台默认白色 AlertDialog 太原始。重写 `MpvConfDialog`（Java，随 UI 插件 DEX 分发）：

- 自绘深色对话框（`android.app.Dialog` + `GradientDrawable`）：背景 `#1E1F24`、20dp 圆角、1dp 浅描边，宽度为屏宽 92%；标题 `mpv.conf`（18sp 粗体），副标题“每行 key=value，保存后下次起播生效”；输入框深色圆角、等宽字体、占位示例；底部按钮文字用强调色 `#7ED6A0`（与 App 深色主题一致）。
- 按钮：**导入 / 清空**（左），**取消 / 保存**（右）。
- **导入**：通过宿主已有的 `ActivityResultRegistryOwner`（androidx.activity.result）注册 `ActivityResultContracts.OpenDocument`，拉起系统文件选择器（`*/*`），读取所选文件（≤64 KiB，UTF-8）填进输入框并提示“已载入，按保存生效”；读失败或无 ActivityResult 支持时 Toast 提示。只在编译期使用 `native-d/mpvconf/stubs` 里的 androidx 桩类，不进入插件 DEX。
- UI DEX 9,755,452 → **9,759,520** 字节（`fc0468a6…` → `b61fe417…`）；UI 插件 1.0.30 `75797e0c…`，已复制到 `/sdcard/Download/DSH-Go/`（旧 1.0.29 已从手机目录移除）。

## 5. 边界

- 未在设备上运行/目测验证；UI 改动是 Compose 页面的 smali 插入，需要安装后在「播放设置」确认显示与弹窗行为。
- mpv.conf 只在下次起播时生效；没有“从文件导入”按钮（可粘贴文本），也没有输出设置/预载/后台播放等 FongMi TV 的其它 mpv 项。
