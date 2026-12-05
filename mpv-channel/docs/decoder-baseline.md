# MPV 通道与解码基线（v8）

本文是 2026-12-04 收尾时的开发基线记录。后续改动从这一版继续，不再回溯第一阶段固定包。

## 基线身份

| 项 | 值 |
| --- | --- |
| APK | `Kore-Own-MPV-arm64-20261204-151948.apk` |
| APK SHA-256 | `8de5f5173426f5d7fee7ca82c3bcd0d540219d89583b0661f7f7bd1dd9ece405` |
| 包名 | `com.koreplay.ownapp` |
| 架构 | arm64-v8a |
| 签名证书 SHA-256 | `dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d` |
| UI 插件 | 1.0.18 |
| MPV 插件 | 1.0.3 |
| `ownBuild` | `stage=2`、`feature=mpv-decoder-seed-v3`、`pluginSeed=own-mpv-decoder-v7` |

回滚包为同签名的 `Kore-Own-MPV-arm64-20261204-144922.apk`（v5，解码三档可用但插件不会自动替换）。

## 三通道播放

- 宿主按插件能力路由到 IJK(1) / EXO(2) / MPV(3)；MPV 以项目内 `mpv` 插件形式接入，沿用既有播放器插件合同（`AbstractPlayer`、`PlayerFactory`、`TrackInfo`）。
- 解码偏好是三档独立持久化设置：`自动`（默认）、`mediacodec 硬件`、`FFmpeg 软件`。界面文案：“下次起播生效；当前实际状态见播放器信息”。

## 两处关键修复

### 1. “播放与解码”入口只在 EXO 出现

播放器“更多设置”由 `ModernPlayerSettingsKt` 渲染，原条件写死为 `PlayerSession.getEngine() == 2`。改为 `engine >= 2`：EXO 与 MPV 都显示，IJK 保持不显示。

`PlayerSettingsSheetKt` 与 `PlayerSheetsKt` 中的同名行本来就无条件生成，不是这次问题的来源。

### 2. 覆盖安装本体不替换插件

`NativeIdentity.seedBundled` 原逻辑有两处写死：

1. 先看 `noBackupFilesDir/plugins/.own-mpv-decoder-v5` 标记文件，存在就直接 `return`，从不比对 assets 里插件的版本或摘要；
2. 逐插件判断依赖 `brokenTrial()`，它只认硬编码 SHA-256 白名单，不在表内的新插件按“已损坏”处理，也不会被替换。

现改为内容寻址：

- 删除标记文件短路，每次启动都进入逐插件比对；
- 新增 `NativeIdentity.intact(File, Context, String)`：先比文件长度与 assets 长度，再流式比 SHA-256，一致才跳过，否则覆盖；
- 新增 `NativeIdentity.streamSha(InputStream)`：64 KB 分块摘要；
- 标记文件名改为 `.own-mpv-seeded`，仅作首次写入记录，不参与跳过判定。

已验证的两种情形：

- 内容不同（UI 1.0.17 → 1.0.18）：覆盖安装后冷启动自动替换，插件管理界面直接显示新版本，无需手动装插件；
- 容器大小相同、仅摘要不同：仍能靠哈希识别并替换，只比大小会漏掉这一种。

## 构建脚本

| 脚本 | 作用 |
| --- | --- |
| `prepare_inputs.py` / `prepare_native.py` | 从固定基线解包、准备插件与 native 材料 |
| `package_channel.py` | 按既有 v2 机制重封载荷与 APK 并签名 |
| `patch_decoder_entry.py` | 入口条件 `engine >= 2` 的 UI DEX 重封 |
| `patch_decoder_seed_v6.py` | 内容寻址播种的宿主 `classes2.dex` 重封（产出 v8） |
| `build_seed_verify.py` | 只改插件版本号的验证包，用于确认自动替换 |
| `verify_channel.py` / `verify_materials.py` | 静态验包与材料核对 |

脚本内固定了各自的基线 APK 路径与哈希，为一次性重封记录。中间基线（v6 / v7 / v7b）已按空间纪律清理，如果要复跑早期脚本需先按记录重建对应基线。

## 验收状态

- 已实测：覆盖安装后自动替换插件（1.0.17 → 1.0.18）；MPV 内核下“播放与解码”入口可见，三档 `自动 / 硬件 / FFmpeg 软件` 正常渲染。
- 待实测：三档设置跨起播的持久化读回、播放器信息里的实际解码器与硬解回退显示、IJK 下入口确实不显示。

## 能力清单

内核已具备、壳尚未接上的功能（字幕、adapter 输入桥、缓存/网络选项、诊断等）与第一批实施顺序见 [MPV 能力清单](capability-inventory.md)。该清单由 `tests/capability_scan.py` 生成可复跑证据，入口在 `reports/capability-scan.json`。
