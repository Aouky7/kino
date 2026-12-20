# MPV 1.1.4–1.1.8：起播闪退根因与修复

更新于 2026-12-20。承接[阶段 D 剩余三库报告](<phaseD-mpvcore.md>)。1.1.4 起播闪退的排查与修复结论，并记录重编方法（构建脚本在临时工作区，未入库，见 §6）。

## 1. 现象

`mpv 1.1.4`（源码构建 `libmpv.so`/`libmpvffm.so`/`libmpv_cxx_rt.so` 封入）在设备上 `System.loadLibrary("mpv")` 即崩溃：

```
signal 11 (SIGSEGV), fault addr 0x0
#00 pc 0x901f4c libmpv.so   ← __bionic_getauxval
#01 pc 0x8cbce0 libmpv.so
#02 linker64 call_constructors
#03 linker64 do_dlopen
```

`mpv 1.1.3`（官方三库）正常。崩溃发生在库静态构造函数阶段，尚未进入 mpv 代码。

## 2. 直接崩溃点

反汇编 `0x901f4c`（compiler-rt `init_have_lse_atomics`）为：

```
bl   __libc_shared_globals
ldr  x8, [x0, #0x418]     ← 取 auxv 指针
ldr  x9, [x8]             ← x8 为 NULL，崩溃
```

## 3. 根因（独立复核确认）

构建脚本把 `-L$SYS/usr/lib/aarch64-linux-android23` 加进了链接参数。该目录**只有静态库**（`libc.a`、`libm.a`、`libdl.a`、`libz.a`），且排在 clang 自动追加的 `/23` 目录之前。于是 `-lc -lm -ldl -lz` 全部命中静态库，**整个 bionic libc 被静态链入 `libmpv.so`**。

库内的 `__libc_shared_globals` 是静态 libc 的私有副本，进程里真正的 bionic 初始化的是系统 libc 的那一份；私有副本永远为全零，`auxv` 指针恒为 NULL → `getauxval` 必崩。这不是对齐问题，对齐修复只挡住了第一个崩溃点，后续堆分配（scudo 未初始化）会立即再崩。

**判定证据**：
- 自建 `libmpv.so` 的 `DT_NEEDED` 里**没有 `libc.so`**（官方有）。
- 自建库**导出 979 个 libc 符号**（malloc/free/memcpy/getauxval…），官方为 0。
- `__bionic_getauxval` 在自建库内是本地函数，不是对系统 libc 的导入。

## 4. 修复

去掉 `-L$SYS/usr/lib/aarch64-linux-android23`，让 `-lc -lm -ldl -lz` 动态解析到 NDK 的 `.so`；`libc++_shared.so` 复制到 `prefix/lib` 后再用 `-lc++_shared` 链接，避免搜索路径污染；重链后按官方约定把 SONAME 与 `DT_NEEDED` 改为 `libmpv_cxx_rt.so`。

**修复后校验**（任一失败即未修好）：

```bash
# NEEDED 必须含 libc.so / libm.so / libdl.so / libz.so
readelf -d libmpv.so | grep NEEDED
# 不得导出 libc 符号
nm -D --undefined-only libmpv.so | grep -c ' getauxval\| malloc\| free\| memcpy'   # 期望 0
# __bionic_getauxval 必须是 UND（系统导入），不是本地定义
nm -D libmpv.so | grep __bionic_getauxval   # 期望 UND
# .init_array 回到 2 项（静态 libc 时是 6 项）
readelf -x .init_array libmpv.so | head
```

结果：`mpv 1.1.8` 装载与播放正常，用户设备验证通过。

## 5. 交付

| 版本 | 说明 |
| --- | --- |
| 1.1.4 | 三库源码构建，起播闪退 |
| 1.1.5 | 16 KB 页对齐修复（未解决闪退） |
| 1.1.6 / 1.1.7 | 二进制补丁尝试（`getauxval` 打桩等），覆盖不到后续初始化，放弃 |
| 1.1.8 | 根因修复（动态链接 libc），用户验证可播放 |

`1.1.8` 文件：`mpv-arm64-v8a-own-1.1.8.koreplugin`，17,595,537 字节，SHA-256 `b91fdfc45df318e2cd2f109999bd2f0ee8fe4f9c4f1a17631e1b498c450f66a4`（`out/upstream-build20-20261217/phaseD-mpvcore/package-record.json`）。

## 6. 重建方法与遗留

1.1.4–1.1.8 的构建脚本位于临时工作区 `/tmp/rev-kore-d/mpvlib/`（`env.sh`、`cross.txt`、`fetch.sh`、`build1*.sh`、`build-ffmpeg.sh`），**未入库且已被系统清理**。重建时按 §4 的关键约束重写脚本：

- 链接参数中不得出现 `-L$SYS/usr/lib/aarch64-linux-android*`（这是本次唯一根因）；
- `-lc -lm -ldl -lz` 必须解析到 `.so`，校验用 §4 的 `readelf`/`nm` 命令；
- 编译器仍用宿主 clang + NDK r28 sysroot（原因见[首库报告](<phaseD-libmpvjni.md>)）。

`-mno-outline-atomics` 全量重编未采纳：`getauxval` 动态解析后 compiler-rt 不再崩溃，无需再重编 harfbuzz/dav1d/curl。
