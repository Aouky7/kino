# Kino 源码工程构建说明

## 1. 构建环境

标准 x86_64 Linux（推荐 CI / 桌面机）：

- JDK 21（上游正式发布脚本指定 Temurin 21.0.13+9；本机 OpenJDK 21.0.13 验证可编译）
- Android SDK Platform 37、build-tools 36.0.0 / 37.0.0、NDK 28.2.13676358 与 29.0.14206865、CMake 3.22.1
- **Python 3.11 解释器**：Chaquopy 17.2.0 的 Android 目标是 CPython 3.11.17，保留 ARMv7。构建机主副版本须匹配，可用 `uv python install 3.11` 安装独立解释器后把路径传给 `PYTHON_EXE` 或 `-PpythonExe=`。
- `:pyramid:prepareUjsonWheels` 自动用 NDK 29 为两个 ARM 架构编译 ujson 5.11.0，首次构建需要访问 PyPI 源包与 Maven Central 目标包。构建脚本在解包前核对三个 SHA-256，再检查架构、Python 链接、模块入口和 16 KiB 对齐。
- `:pyramid:prepareXmlWheels` 在标准 Linux x86_64 构建机上，使用 NDK 29 和 `make` 从固定源码重建双 ARM 的 libxml2 2.9.8、libxslt/libexslt 1.1.32，保留 Python 3.11 与现有 `lxml`。同版 XZ 5.2.4 静态构建以保留原库的 LZMA 支持，不增加运行时共享库。首次需要 GNOME/XZ 源码和 Chaquopy 原轮子，URL/SHA-256 见 [`xml-sources.json`](../../pyramid/xml-sources.json)，后续可复用 Gradle 缓存。原轮子仅用作接口、元数据和许可证模板，三份旧 4 KiB 原生库全部替换；本地轮子使用 build `3kino1`，不改变依赖版本号。
- XML 构建与安装后校验会检查双 ABI、16 KiB 加载段、SONAME、动态依赖、旧公共符号及实际安装库摘要，拒绝静默回退旧轮子，并检查已安装 `lxml` 的原生扩展。构建成功不等于真实 16 KiB 设备验收；设备回归包含中文 XML/XPath、HTML/CSS 选择器和 XSLT，不要求连接站源。这次重建是页对齐修复，不宣称升级了 XML 库版本或修复其全部安全问题。
- `jsonpath==0.82.2` 源码包需先做成 wheel 放进 `build/pywheels`（`tools/kino/build.sh` 会自动处理）。
- Gradle 9.6.0（仓库 `gradlew`；`gradlew` 已带执行权限）。

## 2. 一键构建脚本

```bash
# 默认：契约检查 + Python CI 测试 + compileUniversalDebugKotlin + compileUniversalDebugJavaWithJavac
PYTHON_EXE=/path/to/python3.11 bash tools/kino/build.sh

# 同时跑 JVM 单元测试（默认用 `tools/kino/baseline-test-filter.init.gradle` 仅排除一项已在干净上游 main 上同样失败的弹幕计时测试；设 RUN_UPSTREAM_BASELINE_TEST=1 可跑全部 301 项）
PYTHON_EXE=/path/to/python3.11 RUN_UNIT_TESTS=1 bash tools/kino/build.sh

# 只构建正式签名包（需先放置 keystore.properties；RSA 证书）
PYTHON_EXE=/path/to/python3.11 BUILD_TASKS=":app-mobile:assembleUniversalRelease" bash tools/kino/build.sh
```

脚本环境变量：
- `PYTHON_EXE`：传给 Gradle 和 jsonpath 构建的 Python 3.11 解释器路径（默认 `python3`）。
- `AAPT2_OVERRIDE`：非默认 aapt2 可执行文件路径（对应 `-Pandroid.aapt2FromMavenOverride=`，仅特殊宿主需要）。
- `BUILD_TASKS`：覆盖默认 Gradle 任务列表。
- `SDK_DIR`：若仓库没有 `local.properties`，写入 `sdk.dir`；否则使用环境变量 `ANDROID_HOME` / `ANDROID_SDK_ROOT` 或已有 `local.properties`。
- 脚本不下载或修改 `gradle-wrapper.properties`，也不硬编码本机路径。下载慢的环境可像标准 Gradle 一样在 `GRADLE_USER_HOME/init.d/` 配置镜像源。

## 3. 产物与插件拆包

正式 release 经 `tools/mobile-protection.gradle` 的 `SealMobileApk` 封包：

- 宿主受保护 APK：`app-mobile/build/outputs/protected-apk/universalRelease/`
- 独立插件包：`app-mobile/build/outputs/mobile-plugins/universalRelease/<插件 id>/<abi>/<插件 id>-<abi>.koreplugin`
- 插件包包含 `plugin.json`、`plugin.sig` 与加密 `payload.kpg`；本体 APK 内不出现 `assets/koreplay/plugins/*.kpg`。

模块归属规则（与源码一一对应）：

| 源码位置 | 输出插件 |
| --- | --- |
| `ui`（除 theme 等宿主保留项）、`data` | `ui` |
| `androidx.media3.*`、`com.github.tvbox.osc.player.Exo*` | `media3` |
| `tv.danmaku.ijk.*`、`com.github.tvbox.osc.player.Ijk*` | `ijk` |
| `com.koreplay.player.mpv.*`、`is.xyz.mpv.*`、`libmpv*` | `mpv`（仅 `arm64-v8a`） |
| `mobile.ext.download.*` | `download` 扩展（Java 引擎 + Kotlin `PluginEntry`） |
| `mobile.ext.zhuiju.*` / `nodeprojects.*` | 对应扩展插件 |
| `mobile.download.DownloadService`（前台服务） | `host`（留在宿主可读 DEX，不进加密 core 载荷） |
| `com.koreplay.plugins.open.*` | `host` |
| `libpython3.11.so`、`libpython3.so` | `host`（两个架构均保留；解释器在 Android 原生库命名空间中） |
| `com.chaquo.*`、`libchaquopy_java.so`、`assets/chaquopy/` | `python`（3.11 使用插件 API 2，不能与原 3.10 插件 API 1 混装） |
| `libnode.so`、`assets/nodejs/`，包括完整 ICU 数据、npm 与许可 | `node`（不是 `nodeprojects`） |
| `com.whl.quickjs.*`、`libquickjs-android-wrapper.so`、`assets/js/` | `quickjs` |

**从 3.10 迁移**：先升级宿主，再更新同架构 Python 插件。旧插件与 3.11 解释器不匹配时会被拒绝加载，不得只替换插件或只检查通用运行时分类 API。其他运行时仍使用分类 API 1。

## 4. 正式签名

把 `keystore.properties.example` 复制为 `keystore.properties`（已在 `.gitignore` 忽略）并填真实 RSA 密钥。构建时 `mobile-protection.gradle` 会从私钥与证书派生 `libmobile_guard.so` 内嵌材料、插件主密钥和 `keyId`；因此**同一宿主和插件必须来自同一次或同一密钥签名的构建**。不要用官方 APK 里的 `libmobile_guard.so` 配本源码宿主，也不要拿临时测试签名冒充原 Kino 正式签名。

## 5. ARM64 Linux 本机（如手机 proot）的特别说明

Google Maven 的 `aapt2` 与 NDK `prebuilt/linux-x86_64` 工具链是 x86_64 ELF。纯 aarch64 Linux 内核不支持 binfmt 自动执行时：

- Kotlin/Java 编译与 JVM 测试可通过 qemu-x86_64 跑官方 `aapt2`：在临时目录下载并 `dpkg -x` 解压 `libc6-amd64-cross`、`libgcc-s1-amd64-cross` 得到 sysroot，用包装脚本执行 `qemu-x86_64-static -L <sysroot> /path/to/sdk/build-tools/37.0.0/aapt2 "$@"`，通过 `AAPT2_OVERRIDE` 传给构建脚本（本次迁移已用该方式实际跑通资源处理与 298 项单测）。脚本不要命名为带 `-wrapper` 的名字，AGP 要求文件名是 `aapt2`。
- `assembleUniversalDebug/Release` 会触发 CMake 编译 `mobile_guard`、Node 桥与 runner。x86_64 NDK 编译器链在无 x86 工具链原生执行能力的 ARM64 主机上需要额外工具链适配，或放到 x86_64 CI 构建。本机已完成 `compileUniversalDebugKotlin` 与 `compileUniversalDebugJavaWithJavac` 源码编译验证；不要声称未运行的原生 C++ 构建或实机安装已通过。
- Python 运行时默认包含 arm32 + arm64 依赖（上游 Chaquopy 配置），首次安装 Python 依赖较慢，中断后不要并行启动两个 Gradle 进程跑同一项目目录，以免 `pyramid/build/python` 目录冲突。构建前若遇重复目录报错，清理 `pyramid/build/python` 后单进程重跑即可。

## 6. 其他构建开关

- 上游默认每次构建前用 `git log` 重写已跟踪的界面版本记录源码文件，会弄脏工作树。本工程改为仅在传入 `-PkinoSyncChangelog=true` 时执行。
- 自有包名不以 `com.koreplay.mobile` 开头，因此不会自动拉取官方市场更新或弹出官方 Star 弹窗（它们签给官方包名，对 Kino 不适用）。如需插件在线市场，后续再配置指向 Kino 自己 Release 的清单源。
- 发行 guard 会核对运行中的包名，`app-mobile/build.gradle` 的 release 配置通过 `-DKOREPLAY_GUARD_PACKAGE=<applicationId>` 把包名传进 `mobile_guard.cpp`；改 `applicationId` 时不用改 C++ 源码，但必须重新构建本体与全部插件（插件封签绑定 guard 字节）。

补充：build.sh 支持用 `GRADLE_BIN` 指定已安装好的 Gradle 9.6 可执行文件，避免 wrapper 重新下载发行版。
