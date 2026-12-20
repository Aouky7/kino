# 阶段 D：media3 插件 FFmpeg 七库源码构建

更新于 2026-12-20。承接[阶段 D 盘点](<phaseD-inventory.md>)与[三库报告](<phaseD-mpvcore.md>)，把 media3 插件内七个 FFmpeg 固定输入库改为源码构建，并封入 `media3 1.0.10`。

## 1. 来源与许可

| 项 | 值 |
| --- | --- |
| 源码 | [FongMi/FFmpeg](https://github.com/FongMi/FFmpeg) 分支 `release-9.0-fongmi` 提交 `04482c8d13ac27b2a9fe93f5d388929eef8af5f4` |
| 判定依据 | 已发布 `libavutil.so` 内嵌 `FFmpeg version 04482c8`，与 FongMi 9.0-fongmi 提交一致 |
| 许可 | FFmpeg LGPL 2.1+（`--enable-version3` 下 GPL 兼容）；FongMi 分支为 ffmpeg.org 镜像加 ARC AV3A 补丁 |
| 构建参数来源 | FongMi/mpv-android `buildscripts/scripts/ffmpeg.sh`（同一套 configure；注释明确该七个共享库同时供 Media3 使用） |
| 编译器差异 | 上游产物由 NDK r28 clang 21.0.0 编译；本机 aarch64 无法执行 x86 工具链，沿用阶段 D 已接受的宿主 clang 18.1.3 + NDK r28 sysroot + compiler-rt 方案，因此**产物不逐字节相同**，对照以导出符号、SONAME、NEEDED 与版本字符串为准 |

## 2. 依赖（全部源码构建为静态库）

freetype 2.15.0、MbedTLS 3.6.8、dav1d（master，1.5.5）、libxml2 2.15.4、uavs3d `e72f7c34`（1.2.0）、libaribcaption 1.1.1，以及 FFmpeg 自带的 `dependency/avs3a`（arcdav3a）。工具链为 `--target=aarch64-linux-android23`；`libc++_shared.so` 取自 NDK sysroot 的 aarch64 版本。

## 3. configure 要点

```
--target-os=android --enable-cross-compile --arch=aarch64 --cpu=armv8-a
--enable-jni --enable-mediacodec
--enable-mbedtls --enable-libdav1d --enable-libxml2 --enable-libaribcaption
--enable-libarcdav3a --enable-libuavs3d --disable-vulkan
--enable-static --enable-shared --enable-pic --enable-gpl --enable-version3
--disable-stripping --disable-doc --disable-programs
--disable-muxers --disable-encoders --disable-devices
--enable-encoder=mjpeg,png --enable-muxer=mov,matroska,mpegts,spdif
```

与 mpv 构建的差异保留在：mpv 侧把七库聚合成一个 `libmpvffm.so` 并 `--disable-symver`；media3 侧保留七个独立 SONAME 与符号版本，不聚合。

## 4. 合同对照（已发布 1.0.9 vs 源码构建）

| 库 | 导出数 | NEEDED | SONAME |
| --- | --- | --- | --- |
| libavcodec.so | 178 = 178 | 一致（含 `libc++_shared.so`，来自 av3a C++） | 一致 |
| libavdevice.so | 15 = 15 | 一致 | 一致 |
| libavfilter.so | 67 = 67 | 一致 | 一致 |
| libavformat.so | 156 = 156 | 一致 | 一致 |
| libavutil.so | 627 = 627 | 一致（`libandroid`/`libdl`） | 一致 |
| libswresample.so | 23 = 23 | 一致 | 一致 |
| libswscale.so | 40 = 40 | 一致 | 一致 |

七库与已发布产物**逐库完全匹配**（`out/upstream-build20-20261217/phaseD-media3ffmpeg/contract-comparison.json`）。`libavutil.so` 内嵌版本字符串同为 `FFmpeg version 04482c8`。体积差异：`libavformat.so` 4.25 MB（已发布 3.40 MB）、`libavcodec.so` 15.4 MB（14.1 MB），来自 mbedtls/libxml2 版本与编译器差异，导出与依赖不变。

## 5. 未源码化成员（固定输入，保留理由）

`libffmpegJNI.so` **不是**官方 media3 或公开 PR 的产物：其符号含 Kore 私有的 `VideoSurfaceRenderer`、`DolbyVisionMappingPolicy`、`libplacebo` zero-upload 平面包装与 GLES direct-buffer 渲染，公开渠道无对应源码（官方 androidx/media 的 `ffmpeg_jni.cc` 只有音频解码；PR #1591 的命名与导出集合均不匹配）。`libkoreDovi.so`、`librtmp-jni.so` 同样无公开源码。三者在 1.0.10 中保持原样（SHA-256 与 1.0.9 相同），并记录为固定输入。

## 6. 封包与回读

`native-d/package_media3ffmpeg.py` 在 `media3 1.0.9`（SHA-256 `bd55aa3c…`）基础上替换七个成员，重封为 **`media3 1.0.10`**，`verify_plugin` 回读一致；DEX 未变（`classes.dex` SHA-256 相同，导出符号表不变）。

| 项 | 值 |
| --- | --- |
| 文件 | `media3-arm64-v8a-own-1.0.10.koreplugin` |
| SHA-256 | `5a2a6a4344ff1347bff63320299eb208f8ab089fbaf9993839d478b67d25af45` |
| 字节 | 15,666,359 |
| 变更成员 | 七个 `libav*`/`libsw*` |

## 7. 复现

构建脚本在临时工作区 `/tmp/rev-kore-m3/work/`（`env.sh`、`android-toolchain.cmake`、`deps.sh`、`build-ffmpeg.sh`），未入库；关键约束：

- 交叉编译必须用宿主 clang + `-rtlib=compiler-rt -resource-dir=<NDK clang 19 资源目录>`，否则找不到 `-lgcc`；
- 链接 `libaribcaption.a` 需 `-lc++_shared` 与 NDK 的静态 `libunwind.a`（`libclang/19/lib/linux/aarch64/libunwind.a`），且 `-lc++_shared` 不得进入全局 `--extra-ldflags`，否则七个库都会多出 `libc++_shared.so` 依赖（已发布仅 avcodec 有）；
- 链接 stage 在 7.4 GB 内存手机上易因内存紧张使 ld.lld 段错误，需 `make -j1` 并在失败后原样重试；
- pkg-config 修补点：`libaribcaption.pc` 的 `Libs` 追加 `-lc++_shared -L<clang>/aarch64 -lunwind`；`libxml-2.0.pc` 的 `Cflags` 需同时给 `-I${includedir}/libxml2 -I${includedir}`、`Libs` 追加 `-lm`；`uavs3d.pc` 去掉 Android 上不存在的 `-lpthread`。

## 8. 设备验证

尚未装载到设备。media3 是默认播放引擎，建议在用户设备上以 1.0.10 替换后播放一次软解样本（如 AV1/HEVC 或 ARIB 字幕片源）再确认；装载与播放结果待记。
