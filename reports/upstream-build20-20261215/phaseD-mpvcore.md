# 阶段 D 剩余三个 native 库的源码构建

更新于 2026-12-20。承接[阶段 D 首库报告](<phaseD-libmpvjni.md>)，把 MPV 插件里剩余三个固定输入库（`libmpv.so`、`libmpvffm.so`、`libmpv_cxx_rt.so`）改为源码/工具链构建，并封入 `mpv 1.1.4`。1.1.4 起播闪退的根因与 1.1.5–1.1.8 修复过程见[根因报告](<phaseD-mpvcore-hotfix.md>)。

## 1. 工具链决定

NDK r28 的预编译工具链目录是 `linux-x86_64`（clang 为 x86_64 ELF），在本机 aarch64 Android 环境无法执行；`qemu-x86_64-static` 缺少 x86_64 glibc 装载器。因此沿用 `libmpvjni.so` 已接受的方案：**宿主 clang 18.1.3 + NDK r28 sysroot + compiler-rt**，用 `--target=aarch64-linux-android23` 交叉编译。

工作目录 `/tmp/rev-kore-d/mpvlib/`：`env.sh`（环境与编译器包装器）、`cross.txt`（meson 交叉文件）、`fetch.sh`（按 mpv-android `include/depinfo.sh` 锁定版本下载源码）、`build1*.sh` / `build2.sh` / `build3b.sh`（依赖分层构建）、`build-ffmpeg.sh`。

## 2. 依赖链（22 个静态库，装到统一 prefix）

libass、harfbuzz、freetype、fribidi、unibreak、libiconv、uchardet、libxml2、dav1d、mbedtls、curl、lua 5.2、bzip2、xz、zstd、uavs3d、**libplacebo（vulkan + opengl 后端，gpu-next 必需）**、以及上游所需 mbedtls 附属库。

**未构建并禁用的依赖**（差异来源）：libaribcaption（需要 Fontconfig）、libarchive（crypto 探测要 libmd）、libdvdread/libdvdnav（7.x 改用 meson，源码无 configure）、libbluray（autotools 与源码不匹配）、fontconfig（2.18 需 Rust）、rubberband（未建）。对应 DVD/蓝光光盘、压缩包读取、变速不变调功能。

若干依赖的 `pkg-config` 文件在 Android 下含 `-lpthread`（系统已并入 libc），逐个改为只保留 `-lm`；`iconv` 按上游做法在 mpv 的 `meson.build` 里改为 `declare_dependency` 指向 `libiconv.a`。

## 3. 三个库

| 库 | 来源 | 字节 | 说明 |
| --- | --- | ---: | --- |
| `libmpvffm.so` | FongMi/FFmpeg `release-9.1-fongmi` @ `e28f0167` | 25,254,864 | 七个 FFmpeg 共享库用上游 `ffmpeg-shared.py` 聚合为一个带版本符号的库；SONAME 改为 `libmpvffm.so`。configure 与已发布库同源参数，去掉 `libarcdav3a`/`libaribcaption` |
| `libmpv.so` | FongMi/mpv `fongmi` @ `5d296a70` | 10,235,664 | meson 参数按上游 `mpv.sh`，禁用 `vulkan`/`libarchive`/`dvdnav`/`libbluray`/`rubberband` |
| `libmpv_cxx_rt.so` | NDK r28 `libc++_shared.so` | 1,253,544 | strip 后 SONAME 与依赖改为 `libmpv_cxx_rt.so` |

**符号对比（导出数）**：`libmpv_cxx_rt.so` 2501/2501 完全一致；`libmpvffm.so` 1438/1543（差 105，即被跳过的 aribcaption/arcdav3a/archive/dvd 解码器）；`libmpv.so` 5121/12042（差 6919，主因是禁用 Vulkan 后 libplacebo 的 Vulkan 后端未链入）。

**JNI 闭包核对**：`libmpvjni.so` 的 78 个未定义符号中，74 个由新 `libmpv.so` 提供、3 个由 `libmpvffm.so` 提供（`av_jni_set_java_vm`、`av_jni_set_android_app_ctx`、`sws_getContext`）、1 个为系统 `liblog.so`；无缺口。

## 4. 封包与交付

`native-d/package_mpvlibs.py` 在 `mpv 1.1.3` 基础上替换三个库成员并重封为 **`mpv 1.1.4`**，`verify_plugin` 回读一致。

| 项 | 值 |
| --- | --- |
| 文件 | `mpv-arm64-v8a-own-1.1.4.koreplugin` |
| SHA-256 | `ddeb54090b8b13e4dd81c58e7f73ec451fa102c2e1af8e800ee3c0c728f32164` |
| 字节 | 18,031,093 |
| 变更成员 | `lib/arm64-v8a/libmpv.so`、`libmpvffm.so`、`libmpv_cxx_rt.so` |

已复制到 `/sdcard/Download/DSH-Go/`（旧 1.1.3 已移除）。

## 5. 边界

- 未做 Android 实机装载与播放验证；导出符号、SONAME、NEEDED 与 JNI 闭包已静态核对。
- `libmpv.so` 不含 Vulkan 后端（播放仍用 `gpu-api=opengl`，`gpu-next` 通过 libplacebo 的 OpenGL 后端工作）；不含 DVD/蓝光/压缩包读取与变速不变调。
- 与已发布库的配置差异来自第 2 节列出的跳过项，如需完全对齐需先补齐 Fontconfig（含 Rust 工具链）、libarchive、dvdnav/bluray、rubberband 与 Vulkan 头/桩。

## 6. 复跑

```bash
bash /tmp/rev-kore-d/mpvlib/fetch.sh        # 下载锁定源码
bash /tmp/rev-kore-d/mpvlib/build1.sh ...   # 分层构建依赖（build1b..1e、build2、build3b）
bash /tmp/rev-kore-d/mpvlib/build-ffmpeg.sh # FFmpeg 七个共享库
# 聚合：include/ffmpeg-shared.py link
# mpv：meson setup _b --cross-file=cross.txt ... && ninja -C _b
python3 -B native-d/package_mpvlibs.py
```
## 7. 设备反馈：1.1.4 起播闪退与 1.1.5 修复

用户安装 1.1.4 后，起播尚未出画即闪退。静态比对发现 `libmpv.so` 的 LOAD 段对齐为 `0x1000`（mpv 的 meson 链接未继承 `max-page-size`），而其余库与已发布库均为 `0x4000`；16 KB 页设备上混用对齐会导致 dlopen 失败。修复：mpv 链接追加 `-Wl,-z,max-page-size=16384`，重新 strip 后确认 LOAD 段全部为 `0x4000`，封为 `mpv 1.1.5`（SHA-256 `328cad0620cc80f59edd7c44c70fd1b874b148fe80aceb2ebdf09002447b7152`，18,030,826 B）。1.1.3 保留在下载目录用于回退。
