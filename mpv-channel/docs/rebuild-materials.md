# MPV 基础通道：源码、补丁与重封输入

日期：2026-12-04。当前对应宿主 SHA-256 `7b58cf083986e0fd0af15c5b05f485df650709504e84f76389f3f8d7d1a16b7f`。本材料保留新增 Java 源码、宿主 smali 补丁生成器、测试和当前已编译输入；不是整个 Kore 或 MPV/FFmpeg 的完整上游源码恢复。

## 本次交付边界

- 用户确认 MPV 播放、暂停、快进退正常，并进一步报告播放中切换引擎正常；未说明完整切换顺序和反复重建次数。
- MPV 音轨/视轨/内嵌字幕的宿主列表与选择尚未接入。实际 UI 只分发 EXO/IJK，MPV 返回空列表；不是影片缺轨结论。
- 适配器固定 `hwdec=no`，没有 MPV 解码模式选择。卡顿原因仍待测量；未把软解配置当成已证实的卡顿归因。
- 本轮没有更新、启动或停止手机应用，没有读取或改动用户配置、历史或收藏，没有提交或推送。

## 材料组织

- `mpv-channel/src/`：三份新增 Java 源码。
- `mpv-channel/compile-stubs/`：仅编译用的既有 Doikki ABI，不打包进插件。
- `mpv-channel/host/patch_host.py`：宿主主 DEX、core、UI 的第三引擎分发补丁。
- `mpv-channel/patch_seed.py`：第二 DEX 的十插件迁移及已知旧 UI 定向升级补丁。
- `mpv-channel/tests/adapter_check.py`：已从临时目录保留的确定性 JNI double 回归检查。
- `mpv-channel/instrumentation/`：设备测试入口源码；当前保持用户主导手测，测试入口修正版尚未完成实机复跑。
- `mpv-channel/reports/`：构建、签名、静态验包、人工验收和本轮缺口定位记录。
- `build-inputs/{host,host2,core,ui,mpv}/classes.dex`：当前封包所用的五份固定编译输入。
- `build-inputs/native/arm64-v8a/`：与当前插件匹配的四份原生库，已应用防共存冲突的等长 SONAME/NEEDED 别名。
- `MATERIALS.json`：逐文件长度与 SHA-256，记录宿主/基线身份和外部前提。该清单是完整性校验，不是独立签发身份。

未包含私钥文件、密码文件、payload-root.key、用户数据、完整临时反编译树或构建工具安装包。已编译宿主输入沿用已交付 APK 中的身份实现；这不等于开放签名私钥。

## 首先核验，再恢复当前重封输入

在全新目录解开材料 ZIP，然后执行：

```sh
python3 mpv-channel/verify_materials.py
python3 mpv-channel/verify_materials.py \
  --restore-build /tmp/rev-kore-mpv-channel/build
```

第一条验证全部成员，第二条只恢复九份固定输入。目标已存在且内容不同时停止，不覆盖不同构建。无需原来的 routing-worker、adapter-worker 或 staging 目录。

仍需在本机独立保存的外部前提：

1. 已验收的第一阶段 APK，SHA-256 `a2768dbb3645f97cb2af6934088d458233ed0c00737a37eb3b8c5a0ef535207a`，脚本固定路径见 prepare_inputs.py。
2. `/root/archive/kore-own-stage1/` 的原签名归档。更新须使用同一签名身份；材料包仅包含公开身份记录，不替代私钥。
3. Python 3 与现有依赖：cryptography 50.0.2、androguard 4.1.4、loguru 0.8.0；Java/javac、smali/baksmali、apksigner、zipalign；Android 37 jar 和 build-tools 37.0.0。版本记录为本机环境，并非全部版本兼容声明。

具备上述前提后，当前重封路径为：

```sh
python3 mpv-channel/prepare_inputs.py
# 上一步认证并还原基线载荷，不使用旧临时目录。
python3 mpv-channel/verify_materials.py \
  --restore-build /tmp/rev-kore-mpv-channel/build
python3 mpv-channel/package_channel.py
python3 mpv-channel/verify_channel.py
```

`package_channel.py --tracks-candidate` 已使用已验收 MPV 基包重新封装候选；输入包摘要固定为 `7b58cf083986e0fd0af15c5b05f485df650709504e84f76389f3f8d7d1a16b7f`，输出目录、报告目录与 APK 轮换目录均隔离于基础版。随机 IV 和签名时间会使重封 APK 与本次交付不同字节；回滚使用此前的 matched-backup ZIP。

## 从补丁/新增源码重新生成输入的顺序

1. prepare_inputs.py 认证固定第一阶段 APK，获得未经 MPV 补丁处理的 host 两份 DEX、core/UI 载荷与元数据。
2. 用默认 baksmali 输出分别反编译 host/classes.dex、host/classes2.dex、core/classes.dex 和 ui/classes.dex；保留调试行号及参数寄存器。不要拿窄查询树组装完整 DEX。
3. patch_host.py 的 `--check` 先校验全部锚点；随后去掉 `--check`，对 core/UI/host 主 DEX 实施第三引擎补丁。
4. patch_seed.py 先 `--check`，再实施 host 第二 DEX 的迁移补丁。不要再次应用第一阶段包名/签名补丁。
5. 用 smali assemble 重组四份 DEX，校验类/成员 ABI、DEX header、严格字符串顺序，并逐项对照 reports/host-routing.json 与 seed-migration.json。
6. build_plugin.py 使用新增 Java 与不打包的编译桩生成 MPV DEX；tests/adapter_check.py 检查 JNI 声明、基础操作和释放屏障。
7. 四份原生库沿用本包固定输入。prepare_native.py 若另行从 P0 原库重做别名，还需要外部原库和原 provenance；本包并未声称从 C/C++ 全源码编译这些库。
8. 把五份 DEX 与四份原生库放到 build/ 对应路径，执行 package_channel.py 和 verify_channel.py。

基础版材料包恢复验证仍不等于一次独立全源码重建。本轮音轨/视轨接口与 MPV 独立解码设置 UI 均已封装。最终 decoder 候选 UI 插件为 1.0.16、MPV 插件为 1.0.3；播放器“更多设置”中的“播放与解码”现为固定入口，不再受内核或 capability 条件隐藏，点击后按当前内核保留 EXO 原路由或显示 MPV 三档解码方式。宿主种子沿用 `own-mpv-decoder-v4`，按精确摘要迁移已知旧候选。最终构建与回归摘要见 [playback-entry.md](../reports/decoder/playback-entry.md)。

静态构建和回归通过。设备当前安装 v4；用户截图显示 MPV 的更多设置区域，但可见画面未到达“播放与解码”所在行。v5 尚未安装复验；真实 Compose 显示、EXO/MPV 点击分流、三档偏好持久化、目标媒体的 MediaCodec/FFmpeg 状态与 GPU 输出仍待实机确认。本材料也不声称从 MPV/FFmpeg 全源码重建。

## 2026-12-04 音轨/视轨候选版

候选材料包 `Kore-Own-MPV-tracks-source-materials.zip` 含 98 个带 SHA-256 的文件及 `MATERIALS.json`，包括五份固定 DEX、四份匹配原生库、Java/宿主补丁源码、测试和检查日志；不含 APK、签名私钥、密码或用户数据。导出时验证了全部成员，并在隔离目录恢复九份构建输入。

候选宿主 APK 从已验收 MPV 基包派生：`Kore-Own-MPV-arm64-20261203-162015.apk`，SHA-256 `7b58cf083986e0fd0af15c5b05f485df650709504e84f76389f3f8d7d1a16b7f`。重封前将该基包放入 `mpv-channel/out/` 固定名称下，并复用本机 `/root/archive/kore-own-stage1/` 私有签名归档。

```sh
python3 mpv-channel/verify_materials.py \
  --root /path/to/extracted-materials \
  --restore-build /tmp/rev-kore-mpv-channel/tracks/build
python3 mpv-channel/build_plugin.py --tracks-candidate
python3 mpv-channel/package_channel.py --tracks-candidate
python3 mpv-channel/verify_channel.py --tracks-candidate
```

这条路径复用经过验证的固定 DEX/原生输入；它不是从完整上游源码构建 MPV/FFmpeg 的全源码重建。验包摘要和人工测试步骤位于 `reports/tracks/`。
