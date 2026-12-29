# Kino MPV 原生构建

`sources.json` 固定 [Android 构建脚本与 JNI](https://github.com/FongMi/mpv-android)、[mpv](https://github.com/FongMi/mpv)、[FFmpeg](https://github.com/FongMi/FFmpeg)、[libplacebo](https://github.com/FongMi/libplacebo)、libass 与 dav1d；其余依赖随该版本的 buildscripts（包括 NDK r30）。只构建现有 MPV 插件支持的 `arm64-v8a`。不发布、不签名、不自动替换主仓文件。

1. 在主仓手动运行 **Kino MPV native**。对照日志检查六个版本、四个输入摘要及任务来源。首次接入为 [52442533952](https://github.com/Aouky7/kino/actions/runs/52442533952)。重新构建用固定版本和配方，不保证不同运行器、工具或时间下产物逐字节相同。
2. 下载该次 `mpv-upstream-arm64-*` 到空目录，在主仓根目录执行以下命令。导入会替换四个库并生成 `bundled.json`，先确认工作区无其他改动。需要 Python 3、GNU binutils 和配套的 kino-market 源码。

```sh
gh run download "$RUN_ID" -R Aouky7/kino -n "mpv-upstream-arm64-$COMMIT" -D "$INPUTS"
sha256sum "$INPUTS"/*.so
python3 -B tools/kino/mpv_native.py --import-from "$INPUTS" --run "$RUN_ID"
python3 -B tools/kino/source-contract-check.py
```

`libplayer` → `libmpvjni`，`libffmpeg` → `libmpvffm`，`libc++_shared` → `libmpv_cxx_rt`，`libmpv` 名称不变。只等长改写 `.dynstr` 中的库名，不移动段或修改代码。脚本检查 ARM64、16 KiB 对齐、SONAME、依赖和还原后的上游摘要；不带参数可离线复核。`bundled.json` 描述进入 Android 构建前的文件，AGP 仍可剥离调试符号。`provenance.json` 仅保留迁移时的旧库记录。
