# build.20 阶段 D（S3 native / JNI）固定原生依赖盘点

更新于 2026-12-20。本文是[源码化总计划](<../../docs/source-master-plan.md>)阶段 D 动工前的只读清单：宿主 APK 与全部十个插件内的 `.so`，逐项记录字节、SHA-256、ELF 机器、SONAME/NEEDED、导出符号与 JNI 导出数。盘点只读，不构建、不改包、不签名；机器可读清单见 [inventory.json](<../../out/upstream-build20-20261217/phaseD-inventory/inventory.json>)（SHA-256 `235eca57e3651a15…`）。

## 1. 基线

| 产物 | SHA-256 |
| --- | --- |
| `Kore-Own-build20-arm64.apk` | `ffd80159ba81c68ac49b5057031a61fcf1e412b7087d164fa68c2efcf6a412ab` |

十个插件与宿主共 50 个 `.so`，合计 171,349,840 字节。全部为 ELF64 AArch64（`arm64-v8a`），宿主的 `libc++_shared.so` / `libconceal.so` / `libmobile_guard.so` / `libpython3.10.so` 另有 `armeabi-v7a` 版本。

## 2. 插件内 native 库

> 本表记录 1.0.9 基线。自 `media3 1.0.10` 起，七个 `libav*`/`libsw*` 已改为源码构建（FongMi/FFmpeg `04482c8d13ac`），导出、SONAME 与 NEEDED 逐库与 1.0.9 一致；`libffmpegJNI.so`、`libkoreDovi.so`、`librtmp-jni.so` 因无公开源码保持固定输入。见[七库报告](<phaseD-media3ffmpeg.md>)。

| 插件 | 库 | 字节 | SHA-256 | 导出 | JNI | SONAME | NEEDED（非系统） |
| --- | --- | ---: | --- | ---: | ---: | --- | --- |
| ijk 1.0.3 | `libijkffmpeg.so` | 12,585,416 | `3fe80ee6204ec26f…` | 10072 | 0 | libijkffmpeg.so | — |
| ijk 1.0.3 | `libijksdl.so` | 481,352 | `8f878a2a7cb4a613…` | 893 | 0 | libijksdl.so | libijkffmpeg.so |
| ijk 1.0.3 | `libplayer.so` | 422,536 | `948d06b4dbe5f284…` | 741 | 0 | libplayer.so | libijkffmpeg.so, libijksdl.so |
| media3 1.0.9 | `libavcodec.so` | 14,098,296 | `54c02b9013743ed5…` | 178 | 0 | libavcodec.so | libswresample.so, libavutil.so, libc++_shared.so |
| media3 1.0.9 | `libavdevice.so` | 9,288 | `d522c475d5d5157d…` | 15 | 0 | libavdevice.so | libavformat.so, libavutil.so |
| media3 1.0.9 | `libavfilter.so` | 4,275,432 | `c4b47f3fb22ff72c…` | 67 | 0 | libavfilter.so | libswscale.so, libavformat.so, libavcodec.so, libswresample.so, libavutil.so |
| media3 1.0.9 | `libavformat.so` | 3,399,696 | `805443787223a4f6…` | 156 | 0 | libavformat.so | libavcodec.so, libavutil.so |
| media3 1.0.9 | `libavutil.so` | 741,192 | `8b5dd5d6d1cf3a16…` | 627 | 0 | libavutil.so | — |
| media3 1.0.9 | `libffmpegJNI.so` | 1,344,144 | `27cbe35c18e1a6eb…` | 905 | 22 | libffmpegJNI.so | libswresample.so, libavcodec.so, libavformat.so, libavutil.so |
| media3 1.0.9 | `libkoreDovi.so` | 499,800 | `e58c08caf5c6dcbf…` | 1 | 1 | libkoreDovi.so | — |
| media3 1.0.9 | `librtmp-jni.so` | 92,072 | `10c651e1f1ae6da0…` | 153 | 17 | librtmp-jni.so | — |
| media3 1.0.9 | `libswresample.so` | 96,832 | `aeab0a7a36fbb7ce…` | 23 | 0 | libswresample.so | libavutil.so |
| media3 1.0.9 | `libswscale.so` | 1,234,064 | `bccbfe95f2b34564…` | 40 | 0 | libswscale.so | libavutil.so |
| mpv 1.0.9 | `libmpv.so` | 18,323,960 | `40471da8b188b92a…` | 11179 | 0 | libmpv.so | libmpvffm.so, libmpv_cxx_rt.so |
| mpv 1.0.9 | `libmpv_cxx_rt.so` | 1,423,696 | `5aa8934d9dfb63ee…` | 2337 | 0 | libmpv_cxx_rt.so | — |
| mpv 1.0.9 | `libmpvffm.so` | 24,762,552 | `21ac76043f65cd6a…` | 1151 | 0 | libmpvffm.so | libmpv_cxx_rt.so |
| mpv 1.0.9 | `libmpvjni.so` | 60,232 | `b02f1fffa15eb93e…` | 88 | 27 | libmpvjni.so | libmpvffm.so, libmpv.so, libmpv_cxx_rt.so |
| node 1.0.2 | `libnode.so` | 70,283,608 | `6856e3c7eab99b8c…` | 29398 | 0 | libnode.so | libc++_shared.so |
| node 1.0.2 | `libnode_bridge.so` | 32,288 | `803b06647ec60045…` | 3 | 3 | libnode_bridge.so | libc++_shared.so |
| node 1.0.2 | `libnode_project_bridge.so` | 4,336 | `33e4eea7a1a76a48…` | 1 | 1 | libnode_project_bridge.so | libc++_shared.so |
| node 1.0.2 | `libnode_runner.so` | 9,312 | `35f368254ab91e35…` | 0 | 0 | — | libc++_shared.so |
| python 1.0.3 | `_bz2.cpython-310.so` | 82,632 | `c3f8f76cc5a918c9…` | 36 | 0 | — | libpython3.10.so |
| python 1.0.3 | `_ctypes.cpython-310.so` | 218,392 | `d3ff123637ff5a3d…` | 17 | 0 | — | libpython3.10.so |
| python 1.0.3 | `_datetime.cpython-310.so` | 105,680 | `bfa3bfff0f362edd…` | 1 | 0 | — | libpython3.10.so |
| python 1.0.3 | `_lzma.cpython-310.so` | 242,592 | `04d8821ee797a975…` | 83 | 0 | — | libpython3.10.so |
| python 1.0.3 | `_random.cpython-310.so` | 14,392 | `432a0fec3df46750…` | 1 | 0 | — | libpython3.10.so |
| python 1.0.3 | `_sha512.cpython-310.so` | 22,880 | `70f43ee7153ffb86…` | 1 | 0 | — | libpython3.10.so |
| python 1.0.3 | `_struct.cpython-310.so` | 46,664 | `70a2a47f0960de4d…` | 1 | 0 | — | libpython3.10.so |
| python 1.0.3 | `binascii.cpython-310.so` | 27,600 | `dbc176d928ff9792…` | 1 | 0 | — | libpython3.10.so |
| python 1.0.3 | `chaquopy.so` | 763,640 | `16b2376bc6973cbd…` | 2 | 0 | chaquopy-3.10.so | libpython3.10.so |
| python 1.0.3 | `math.cpython-310.so` | 55,968 | `5f9ce605aa6978a6…` | 1 | 0 | — | libpython3.10.so |
| python 1.0.3 | `mmap.cpython-310.so` | 25,520 | `38062af28e0698d2…` | 1 | 0 | — | libpython3.10.so |
| python 1.0.3 | `zlib.cpython-310.so` | 37,632 | `698a1bb55f7c7b65…` | 1 | 0 | — | libpython3.10.so |
| python 1.0.3 | `libchaquopy_java.so` | 154,688 | `47584e5d35f6e9fd…` | 30 | 27 | libchaquopy_java-3.10.so | libpython3.10.so |
| python 1.0.3 | `libcrypto_chaquopy.so` | 3,784 | `766c1744b32da624…` | 0 | 0 | libcrypto_chaquopy.so | libcrypto_python.so |
| python 1.0.3 | `libcrypto_python.so` | 3,721,048 | `c6c31b928c480e77…` | 5377 | 0 | libcrypto_python.so | — |
| python 1.0.3 | `libsqlite3_chaquopy.so` | 3,784 | `1e348dceef9c4675…` | 0 | 0 | libsqlite3_chaquopy.so | libsqlite3_python.so |
| python 1.0.3 | `libsqlite3_python.so` | 886,520 | `6b0f0012ffff95d2…` | 273 | 0 | libsqlite3_python.so | — |
| python 1.0.3 | `libssl_chaquopy.so` | 3,768 | `024d7a7696e78944…` | 0 | 0 | libssl_chaquopy.so | libssl_python.so |
| python 1.0.3 | `libssl_python.so` | 623,736 | `60b083de76e184b1…` | 517 | 0 | libssl_python.so | libcrypto_python.so |
| quickjs 1.0.2 | `libquickjs-android-wrapper.so` | 1,288,336 | `373219322eb78bb2…` | 801 | 27 | libquickjs-android-wrapper.so | — |
| ui 1.0.28 | `libandroidx.graphics.path.so` | 10,096 | `41e9a793c43a0f4f…` | 1 | 0 | libandroidx.graphics.path.so | — |

## 3. 宿主 APK 内 native 库

| 库 | 字节 | SHA-256 | 导出 | SONAME | NEEDED |
| --- | ---: | --- | ---: | --- | --- |
| `lib/arm64-v8a/libc++_shared.so` | 1,253,544 | `cd61762848882a16…` | 2340 | libc++_shared.so | libc.so, libm.so, libdl.so |
| `lib/arm64-v8a/libconceal.so` | 267,928 | `9bc3cc06192654d1…` | 29 | libconceal.so | liblog.so, libstdc++.so, libm.so, libc.so, libdl.so |
| `lib/arm64-v8a/libmobile_guard.so` | 325,296 | `48e4270aab1f5072…` | 1 | libmobile_guard.so | libdl.so, libc.so |
| `lib/arm64-v8a/libpython3.10.so` | 3,484,592 | `c2729103a41a7929…` | 1630 | — | libm.so, libdl.so, libc.so |
| `lib/armeabi-v7a/libc++_shared.so` | 850,380 | `e7e20f6e0f3f181e…` | 2341 | libc++_shared.so | libc.so, libm.so, libdl.so |
| `lib/armeabi-v7a/libconceal.so` | 210,328 | `f5c5e80209e60419…` | 23 | libconceal.so | liblog.so, libstdc++.so, libm.so, libc.so, libdl.so |
| `lib/armeabi-v7a/libmobile_guard.so` | 220,160 | `64d031085c71f267…` | 1 | libmobile_guard.so | libdl.so, libc.so |
| `lib/armeabi-v7a/libpython3.10.so` | 2,218,156 | `46295435df27e393…` | 1630 | — | libm.so, libdl.so, libc.so |

## 4. 候选与首个目标

| 候选库 | 规模 | 说明 |
| --- | ---: | --- |
| `mpv` 的 `libmpvjni.so`（上游名 `libplayer.so`） | 60,232 B | mpv-android JNI 桥，27 个 JNI 导出；源码公开（MIT），改动面小，首选 |
| `mpv` 的 `libmpv.so` / `libmpvffm.so` | 18.3 MB / 24.8 MB | mpv 内核与 FFmpeg 闭包，构建链重（meson + FFmpeg + libplacebo），本轮不做 |
| `media3` 的 FFmpeg 七库 + `libffmpegJNI.so` | 约 21 MB | 需 FFmpeg 完整源码构建，本轮不做 |
| `ijk` 三库 | 约 13.1 MB | IJK 播放器闭包，本轮不做 |
| `node` 的 `libnode.so`（70.3 MB）、`python` 的 Python 闭包 | — | 通用运行时，非自有业务，按锁定版本复用 |
| `libmobile_guard.so` / `libconceal.so` | 325 KB / 268 KB | 宿主签名保护原生链，已有独立恢复记录（native-recovery） |

首个目标选定 **`libmpvjni.so`（上游 `libplayer.so`）**：它是 mpv 播放器与 `is.xyz.mpv.MPVLib` 之间唯一的 JNI 桥，源码来自 FongMi/mpv-android 分支 `fongmi`，MIT 许可；构建只需 NDK 与头文件，不涉及 FFmpeg/mpv 全量重编。其余三库（`libmpv.so`、`libmpvffm.so`、`libmpv_cxx_rt.so`）在本轮保持固定输入，作为剩余固定依赖记录。

## 5. 来源线索

- `libmpvjni.so` 的 `.comment` 记录 clang 21.0.0 / 22.0.1 与 LLD 21.0.0（Android NDK 工具链）；本机可用 NDK 为 28.2.13676358，编译器版本不同，因此源码构建产物与现有库**不会逐字节相同**，对照以导出符号、NEEDED 与 JNI 合同为准。
- 已发布库含 `Java_is_xyz_mpv_MPVLib_supportsAudioPcm` / `setAudioPcmCapture` / `readAudioPcm`，含字符串 `ISO stream %s failed`、`mode=audio stage=pcm_capture droppedFrames=%u`、`mpv shutdown is still in progress`，不含位图字幕（`secondary-sub-bitmap`）与 CENC（`register CENC key resolver`）字符串——与 FongMi/mpv-android 提交 `1d94206`（jni: expose decoded audio PCM to Android）一致，其后提交 `9e76479`（位图字幕）与 `0c67c2b`（CENC）未进入该二进制。
- 现有别名关系（`mpv-channel/reports/native-aliases.json`）：`libplayer.so → libmpvjni.so`、`libffmpeg.so → libmpvffm.so`、`libc++_shared.so → libmpv_cxx_rt.so`，`libmpv.so` 不变；只改等长 DT_SONAME/DT_NEEDED 字符串。

## 6. 未源码化成员与原因（2026-12-20）

| 成员 | 包版本 | 原因 |
| --- | --- | --- |
| `libffmpegJNI.so`、`libkoreDovi.so`、`librtmp-jni.so` | media3 1.0.10 | 含 Kore 私有渲染扩展（`VideoSurfaceRenderer`、`DolbyVisionMappingPolicy`、libplacebo zero-upload、GLES direct），公开渠道无源码；官方 androidx/media 仅音频 JNI，PR #1591 命名与导出集合不符。保留固定输入，SHA-256 与 1.0.9 相同。 |
| `libplayer.so`、`libijksdl.so`、`libijkffmpeg.so` | ijk 1.0.3 | `libijkffmpeg` 内嵌 FFmpeg 4.0（`58.18.100`），configure 字符串完整提取，依赖 openssl 1.0.2u + libxml2 2.9.2；但原版由 NDK r11（GCC 4.9 / clang 3.8，`libstdc++.so`）构建，本机 aarch64 无法执行该工具链，且 FFmpeg 4.0 的 aarch64 汇编（`fft_neon.S`、`vp9mc_neon.S`）在现代 lld 下 `whole-archive` 链接报 PIC 重定位错误（4.0 时代未完全 PIC 化）。静态库已编出，共享库无法按合同链接；`libijksdl`/`libplayer` 另依赖旧 ndk-build。保留固定输入。 |
| `libnode.so`、`libnode_bridge.so`、`libnode_project_bridge.so`、`libnode_runner.so` | node 1.0.2 | Node.js `v24.22.1`（NDK r27 / clang 18.0.4 构建，70 MB）；nodejs-mobile 构建链含 V8 全量交叉编译，本机无法执行 NDK x86 工具链，按盘点「通用运行时，按锁定版本复用」保留固定输入。 |
| python 插件闭包（`_*.cpython-310.so`、`lib*_python.so`、`chaquopy.so` 等 14 个）与宿主 `libpython3.10.so` | python 1.0.3 / 宿主 1.6.0 | Chaquopy Python 3.10 运行时（宿主 APK 内 `libpython3.10.so` 3.48 MB）；构建需 Chaquopy 工具链与 NDK，按盘点「通用运行时，按锁定版本复用」保留固定输入。 |
| 宿主 `libmobile_guard.so`、`libconceal.so` | 宿主 1.6.0 | 签名保护原生链，已有独立恢复记录（`native-recovery`），不纳入本轮源码化。 |
