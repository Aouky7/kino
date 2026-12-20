# build.20 阶段 D 续：MPV 插件同步官方 `runtime-mpv 1.2.0`

更新于 2026-12-20。按用户要求，把 mpv 插件的原生闭包从官方 `runtime-mpv 1.1.4` 同步到 FongMi/Release 当前最新的 `runtime-mpv 1.2.0`（module 发布页 2026-12-19 更新），并重建插件。脚本见 `native-d/upgrade_mpv120.py`，记录在 `out/upstream-build20-20261217/mpv120/sync-record.json`。

## 1. 输入（FongMi/Release 官方件，逐个核对 GitHub 摘要）

| 件 | 版本 | 字节 | SHA-256 |
| --- | --- | ---: | --- |
| `runtime-mpv-1.2.0-arm64-v8a.apk` | 1.2.0 | 18,508,156 | `2bcdbc6d9da9d67f…` |
| `mobile-arm64_v8a.apk`（FFmpeg 与 libc++ 闭包） | 5.9.7 | 57,761,703 | `122de8d38de4cd43…` |

运行时清单 `assets/runtime.json` 核对为 `module=mpv`、`packageName=com.fongmi.runtime.mpv`、`versionName=1.2.0`。TV 5.9.7 发布说明要求“使用 MPV 播放時請更新 MPV 模組至 1.2.0”，两者配套。

## 2. 原生库与别名改写

沿用等长 SONAME/NEEDED 别名（只改动态名字符串，代码段/符号表/程序头逐字节不变）：

| 别名库 | 来源 | 原始 SHA-256 | 别名后 SHA-256 | 字节 | 改写 |
| --- | --- | --- | --- | ---: | --- |
| `libmpv.so` | runtime 1.2.0 `libmpv.so` | `090e999589de2603…` | `b4344bb3c59f7050…` | 18,403,976 | NEEDED `libffmpeg.so→libmpvffm.so`、`libc++_shared.so→libmpv_cxx_rt.so` |
| `libmpvjni.so` | runtime 1.2.0 `libplayer.so` | `61b9cda064cd7b0d…` | `e25dfeea6f3cd89a…` | 66,864 | SONAME→`libmpvjni.so`；NEEDED 同上 |
| `libmpvffm.so` | TV 5.9.7 `libffmpeg.so` | `8affd797e83f7331…` | `262faf57b6254e2d…` | 24,773,688 | SONAME→`libmpvffm.so`；NEEDED `libc++_shared.so→libmpv_cxx_rt.so` |
| `libmpv_cxx_rt.so` | TV 5.9.7 `libc++_shared.so` | `b5d97c38a728afe2…` | `5aa8934d9dfb63ee…` | 1,423,696 | SONAME→`libmpv_cxx_rt.so`（与旧闭包相同，未变） |

闭包关系：`libmpvjni.so → libmpvffm.so, libmpv.so, libmpv_cxx_rt.so`；`libmpv.so → libmpvffm.so, libmpv_cxx_rt.so`；`libmpvffm.so → libmpv_cxx_rt.so`；全部 16 KB 页对齐。1.2.0 的 `libplayer.so` 新增 `libjnigraphics.so` 依赖（位图字幕用 `AndroidBitmap_*`）。

## 3. JNI 合同与 Java 适配器

1.2.0 桥的 JNI 导出为 **28 个**（1.1.4 的 27 个 + `getBitmapSubtitleFrame`）。`create()` 现在还会用 `GetStaticMethodID` 查找静态方法 `resolveCencKey(String, byte[]): byte[]`（CENC 密钥回调），找不到就报 `register CENC key resolver` 并失败。因此在 `mpv-channel/src/is/xyz/mpv/MPVLib.java` 补了：

```java
public static byte[] resolveCencKey(String request, byte[] keyId) { return null; }
```

Kore 目前没有加密内容密钥来源，返回 `null` 即可；不新增 native 声明（门面仍 18 个）。重建适配器 DEX：`ADAPTER_CHECK_PASS checks=151`，DEX 87,552 字节，SHA-256 `8cda690fe9d073b0…`（旧 87,472 字节 `cbbadf2225127f96…`）。

合同检查 8 项全部通过：18 门面 native 导出、28 JNI 导出与 1.2.0 一致（含 `getBitmapSubtitleFrame`）、`resolveCencKey` 存在、9 回调、5 个 Stream 方法、四库装载顺序、闭包 SONAME/NEEDED/16KB 对齐/`libjnigraphics`、全部未定义符号在闭包内可解析。负控 4 组（JNI 导出改名、回调描述符清零、SONAME 改名、删除 `resolveCencKey`）全部拒绝。

## 4. 封包回读

以 `phaseB-release` 的 `mpv 1.0.9` 插件为基线，替换 `classes.dex` 与三个库（`libmpv_cxx_rt.so` 不变），版本定为 **1.1.0**：

| 项 | 值 |
| --- | --- |
| 产物 | `out/upstream-build20-20261217/mpv120/mpv-arm64-v8a-own-1.1.0.koreplugin` |
| SHA-256 / 字节 | `5a87835e87ff78167a8858c8e126dc99f0d40cdcdf41e5f6221d4be2e434301f` / 20,804,135 |
| `contentSha256` | `a14383ff9d0cb6d44843998a9dedffa348203a4cce6f32bf088d69c717ded73e` |
| 变化成员 | `classes.dex`、`lib/arm64-v8a/libmpv.so`、`libmpvffm.so`、`libmpvjni.so`（`libmpv_cxx_rt.so` 逐字节不变） |
| 回读 | `verify_plugin` 解密、验签、成员表核对与重建结果一致 |

## 5. 复跑

```bash
# 输入放到 /tmp/rev-kore-mpv120/（文件名见 §1）
KORE_ADAPTER_WORK=/tmp/rev-kore-mpv120/adapter \
KORE_ANDROID_JAR=/root/android-sdk/platforms/android-37.0/android.jar \
KORE_D8=/root/android-sdk/build-tools/37.0.0/d8 \
python3 -B mpv-channel/tests/adapter_check.py
python3 -B native-d/upgrade_mpv120.py
```

## 6. 边界

- 未在 Android 设备上装载或播放验证。
- 本次 `libmpvjni.so` 用的是官方 1.2.0 二进制（别名改写），不是源码构建；阶段 D 的源码构建桥（1.1.4 时代，`49e7eab2…`，`mpv 1.0.10` 候选）由此被 1.1.0 取代。若要把 1.2.0 桥也源码化，可把 `native-d/build_jni.py` 的提交改到 FongMi/mpv-android `0c67c2ba…` 并同步 mpv 头文件后重跑。
