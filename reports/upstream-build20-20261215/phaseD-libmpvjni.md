# build.20 阶段 D：MPV JNI 桥（`libmpvjni.so`）源码构建与合同检查

更新于 2026-12-20。本文是[源码化总计划](<../../docs/source-master-plan.md>)阶段 D（S3 native / JNI）的首个库记录：把 mpv 插件里的 JNI 桥 `libmpvjni.so`（上游名 `libplayer.so`）改为由锁定源码构建，并完成来源核定、JNI 合同检查与封包回读。设备装载与真实播放未执行，单列在末尾。

## 1. 结论

| 项 | 值 |
| --- | --- |
| 目标库 | `lib/arm64-v8a/libmpvjni.so`（`is.xyz.mpv.MPVLib` 的 JNI 桥） |
| 上游来源 | FongMi/mpv-android 分支 `fongmi`，提交 `1d942065f53e50998cea5196637541c7eb9c88ae`（MIT） |
| 头文件来源 | FongMi/mpv `5d296a70…`（`client.h`、`stream_cb.h`）；FongMi/FFmpeg `e28f0167…`（`libavcodec/jni.h`、`libswscale/swscale.h` 等） |
| 工具链 | NDK 28.2.13676358 的 sysroot 与 libc++ 19 头文件；宿主 aarch64 `clang 18.1.3` + `lld 18.1.3`；目标 `aarch64-linux-android24` |
| 构建产物 | `out/upstream-build20-20261217/phaseD/libmpvjni.so`，62,704 字节，SHA-256 `49e7eab2163ccd58…` |
| 已发布对照 | 60,232 字节，SHA-256 `b02f1fffa15eb93e…`（不逐字节相同，见 §3） |
| JNI 合同 | 7 项检查通过，4 组负控全部拒绝（`JNI_CONTRACT_PASS checks=7 negatives=4 exports=86 undefined=77`） |
| 封包回读 | `mpv-arm64-v8a-own-1.0.10.koreplugin`，`contentSha256` `b59258a536ac1190…`；仅 `libmpvjni.so` 一个成员变化，`verify_plugin` 回读一致（容器 SHA-256 每次封装因随机 IV 不同，最近一次 `e99dd6acdc2919b3…`，20,755,295 字节） |

其余三库 `libmpv.so`、`libmpvffm.so`、`libmpv_cxx_rt.so` 本轮保持固定输入（见 §5）。

## 2. 来源核定

- **上游仓库与提交**：`https://github.com/FongMi/mpv-android`，分支 `fongmi`。已发布桥的字符串集合含 `ISO stream %s failed`、`mode=audio stage=pcm_capture droppedFrames=%u`、`mpv shutdown is still in progress`，**不含**位图字幕（`secondary-sub-bitmap`、`BitmapSubtitleFrame`）与 CENC（`register CENC key resolver`）——即最后包含的 JNI 改动是提交 `1d94206`（jni: expose decoded audio PCM to Android），其后 `9e76479`（位图字幕）与 `0c67c2b`（CENC）未进入该二进制。该提交的 `app/src/main/jni` 下 19 个文件摘要写入 [source-lock.json](<../../native-d/source-lock.json>)，构建时逐个核对。
- **许可证**：仓库 `LICENSE` 为 MIT（Copyright (c) 2016 Ilya Zhuravlev / sfan5）。
- **头文件**：JNI 源码引用 `mpv/client.h`、`mpv/stream_cb.h`（含 FongMi 扩展 `mpv_audio_pcm_frame`、`mpv_set_audio_pcm_callback`）与 `libavcodec/jni.h`、`libswscale/swscale.h`。分别取 FongMi/mpv 分支 `fongmi` 提交 `5d296a702b349809f2a74f94ea0d7ca0864bbdb2` 与 FongMi/FFmpeg 分支 `release-9.1-fongmi` 提交 `e28f0167e66c64affb80c2a80758b69ea3d4283c`。`libavutil/avconfig.h` 是 FFmpeg configure 的生成头文件，按 aarch64 目标常量补齐（`AV_HAVE_BIGENDIAN 0`、`AV_HAVE_FAST_UNALIGNED 1`），记录在 source-lock 的 `generatedHeaders`。
- **构建配置**：上游 `Android.mk`（该提交）列出 10 个源文件、`LOCAL_CFLAGS := -Werror`、`LOCAL_CPPFLAGS += -std=c++11`、`LOCAL_LDLIBS := -llog -ldl`；`Application.mk` 为 `APP_PLATFORM := android-23`、`APP_STL := c++_shared`、`APP_SUPPORT_FLEXIBLE_PAGE_SIZES := true`。脚本沿用这些源文件、优化级别 `-O2`、`-std=c++11`、`-Werror` 与 16 KB 页对齐。

## 3. 构建与对照

本机是 arm64 Android 上的 proot Ubuntu，装好的 NDK 只带 `linux-x86_64` 宿主工具链，无法执行；因此用宿主 `clang 18.1.3`/`lld 18.1.3` 配合 NDK 的 Android sysroot（API 24）与 `clang/19` 资源目录（提供 `libclang_rt.builtins-aarch64-android.a`）交叉编译。完整参数在 `source-lock.json` 的 `toolchain.flags` 与 `build-record.json`，可复跑：

```bash
python3 -B native-d/build_jni.py    # 构建 + 源文件/头文件摘要核对
python3 -B native-d/check_jni.py    # JNI 合同 + 负控
python3 -B native-d/package_mpv.py  # 封入 MPV 插件并回读
```

| 项 | 已发布 `libmpvjni.so` | 源码构建 |
| --- | --- | --- |
| 字节 | 60,232 | 62,704 |
| 导出符号 | 88 | 86 |
| JNI 导出 | 27 | **27，集合完全一致** |
| 未定义符号 | 65 | 77（全部由闭包与系统库解析） |
| SONAME | `libmpvjni.so` | `libmpvjni.so` |
| LOAD 对齐 | 0x4000 | 0x4000 |
| NEEDED | `libmpv.so`、`libmpvffm.so`、`liblog.so`、`libdl.so`、`libc.so`、`libm.so`、`libmpv_cxx_rt.so` | 同上但无 `libm.so`（`--as-needed` 下未引用，非合同项） |

不逐字节相同的原因：已发布库的 `.comment` 显示 clang 21.0.0 / 22.0.1 与 LLD 21.0.0（NDK r29+），本机构建用 clang 18.1.3 与 libc++ 19 头文件；导出差异只在 2 个新增、4 个消失的 `std::__ndk1` 模板实例符号（`__assoc_sub_state`、`__split_buffer` 等），JNI 与关键符号一致。为使 ABI 面与已发布库对齐（已发布库不引用任何 `__cxa_throw`/`_Unwind_Resume`，而是引用 `__libcpp_verbose_abort`），构建启用 `-fno-exceptions -fno-rtti -fstack-protector-strong -D_FORTIFY_SOURCE=2`；源码本身没有 try/catch，语义不变。

## 4. JNI 合同检查（`check_jni.py`）

| # | 检查 | 结果 |
| ---: | --- | --- |
| 1 | ELF64 AArch64、SONAME `libmpvjni.so`、16 KB 页对齐、NEEDED 闭包只含四库与系统库 | 通过 |
| 2 | 门面 `mpv-channel/src/is/xyz/mpv/MPVLib.java` 的 18 个 native 声明全部有对应 `Java_is_xyz_mpv_MPVLib_*` 导出 | 通过 |
| 3 | 27 个 JNI 导出与已发布桥集合相同（含 PCM 三项 `supportsAudioPcm` / `setAudioPcmCapture` / `readAudioPcm`） | 通过 |
| 4 | 9 个强制回调的名称与描述符齐全（`eventProperty`×5、`event`、`eventCommandReply`、`eventEndFile`、`logMessage`） | 通过 |
| 5 | `Stream` 类名、5 个方法名与描述符齐全（`read`/`seek`/`size`/`cancel`/`close`） | 通过 |
| 6 | `loadLibraries()` 四库装载顺序仍为 `mpv_cxx_rt` → `mpvffm` → `mpv` → `mpvjni` | 通过 |
| 7 | 全部未定义符号在插件四库与系统库桩中可解析（`memfd_create` 为 bionic API 30+，设备为 Android 15） | 通过 |

负控（在构建产物副本上做真实字节变异，全部被拒绝）：JNI 导出改名、回调描述符清零、SONAME 改名、NEEDED 去 `libmpvffm.so`。

## 5. 封包回读（`package_mpv.py`）

以 `phaseB-release` 的 `mpv-arm64-v8a-own-1.0.9.koreplugin`（SHA-256 `853eb5075f8d4cb4…`）为基线，只替换 `lib/arm64-v8a/libmpvjni.so`，版本递增为 `1.0.10`，用归档中的 payload root key 与签名证书重新封装：

| 项 | 值 |
| --- | --- |
| 产物 | `out/upstream-build20-20261217/phaseD/mpv-arm64-v8a-own-1.0.10.koreplugin` |
| 容器 SHA-256 / 字节 | 每次封装随机 12 字节 IV，容器摘要随之变化；首次 `e7d6b5f385266d5d…`（20,755,299），复跑 `e99dd6acdc2919b3…`（20,755,295） |
| `contentSha256`（稳定身份） | `b59258a536ac1190823f7da737fb22d3d063f0f68745c367c65d8919484ae439` |
| 变化成员 | 仅 `lib/arm64-v8a/libmpvjni.so`（5 个成员中 4 个逐字节不变：`classes.dex`、`libmpv.so`、`libmpvffm.so`、`libmpv_cxx_rt.so`） |
| 回读 | `verify_plugin` 重新解密、校验签名与成员表，`decoded == rebuilt` 且桥库摘要等于构建产物 |

记录见 `out/upstream-build20-20261217/phaseD/build-record.json`、`contract-report.json`、`package-record.json`。

## 6. 剩余固定依赖与边界

- **仍是固定输入**：`libmpv.so`（mpv 内核）、`libmpvffm.so`（FFmpeg 闭包）、`libmpv_cxx_rt.so`（libc++_shared）保持已发布字节；它们需要 mpv + FFmpeg + libplacebo 的整套 meson/ninja 构建，超出本机可行范围，按“每次选一个确需编辑或替换的库”的原则留待后续。
- **未执行**：Android 设备上的装载、`MPVLib` 生命周期、解码与播放（包括 EXO→MPV→IJK 切换）均未做；本报告只覆盖源码构建、JNI 合同与封包回读。
- **版本差异**：构建产物与已发布库非逐字节相同（NDK/clang 版本不同）；如需与已发布桥完全同工具链，需要在具备 x86_64 宿主（或安装 NDK r29+）的机器上复跑 `build_jni.py` 的同一来源。
