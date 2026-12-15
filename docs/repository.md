# 仓库维护与备份

本仓库保存可审阅的实现与可重复执行的检查，当前入口见[项目首页](<../README.md>)。目录整理保留现有脚本和源码位置，避免破坏历史构建链的相对路径与导入关系。

## 目录职责

| 目录 / 文件 | 职责 | 是否跟踪 |
| --- | --- | --- |
| `tools/` | 日常构建入口、后端、锁定清单和测试 | 是 |
| `core-src/`、`ui-src/` | Core 与 UI 的 Java 源码和编译占位类 | 是，编译占位类不进入最终 DEX |
| `tools/baselines/` | Core 回归使用的固定参考材料 | 历史规范 JSON 在 Git 中，S1-12 需要六份外部 DEX，S1-13 需要七份 |
| `host/` | 宿主可编辑 Java / Smali、仅编译 ABI 夹具和实际 DEX 差分测试 | 是；正式产物和完整日志留在 `out/` |
| `mpv-channel/` | 适配器、宿主桥、UI 补丁、测试及精简报告 | 是；原始证据和本地产物除外 |
| `docs/` | 当前说明、计划、验收及历史导航 | 是 |
| `reports/`、`public/` | 保留的精简记录和公开签名证书 | 是 |
| `contract-analysis/`、`native-recovery/` | 历史研究材料与必要复现实现 | 是；原始快照除外 |
| 根目录脚本、`NativeIdentity.java.in` | 被现有构建链复用的历史实现 | 是；保持路径 |
| `build/`、`out/`、`__pycache__/` | 中间件、产物、日志和缓存 | 否 |
| `.agents/` | 本地工作树和智能体运行状态 | 否 |
| `local-paths.json`、`*.local.json` | 当前机器的路径覆盖 | 否 |

忽略规则见 [.gitignore](<../.gitignore>)。已在 Git 中的文件需要单独检查，新增忽略规则不会自动清除既有提交历史。精简报告中的历史路径、公开证书和摘要是复现依据，不能因此当成私钥或新设备验收。

## 本地路径配置

固定输入和工具身份来自 [tools/build-inputs.json](<../tools/build-inputs.json>)；本机配置只覆盖路径，不覆盖 SHA-256、版本或签名身份。

首次配置可以复制[样例](<local-paths.example.json>)：

```bash
cp docs/local-paths.example.json local-paths.json
```

把样例路径改为本机现有固定输入和签名归档位置，再运行：

```bash
python3 -B tools/build.py check release13 --config local-paths.json
python3 -B tools/build.py build release13 --config local-paths.json
```

这是当前 build.13 目标；`all` 保留旧 Hotfix2 / UI1.0.26 / MPV1.0.9 的三目标复现。[E1](<source-e1.md>)已将路径覆盖贯通到回归器和九套子测试，默认及同机替代位置均已通过。普通工具测试的历史生成夹具由 E2 分批拆分，第二环境恢复另属 E3；最新状态见[开发计划](<source-roadmap.md>)与[构建前提](<build13.md#复现前提与已知限制>)。

样例不含实际私钥、密码或载荷 root。若工具链位置也有变化，按[构建说明](<p2d-build.md#固定输入与工具链>)覆盖对应路径；工具或输入身份变化需要单独审阅和迁移，不用路径配置跳过检查。

## 提交范围

提交可编辑源码、定向补丁、测试、固定输入清单和必要文档。每次提交前检查暂存区，避免包含：

- 签名私钥、密码、载荷 root、认证令牌和其他机器凭据。
- 原始 RAR、APK、`.koreplugin`、重建 ZIP、工具 JAR 和 native 二进制。
- 反编译树、原始诊断 / 设备日志、智能体状态、构建缓存及完整构建输出。
- 仅适用于当前机器的真实本地配置。

公开证书保留在 `public/`；新增精简验证记录应写清输入、输出、执行范围和限制。构建成功、方法回放通过、用户反馈通过分别记录，候选版本不因上传仓库而成为已实机验收版本。

## 仓库之外还需备份

仅保存 Git 仓库不足以恢复当前构建。至少分别保管：

1. **固定输入**：清单列出的官方宿主/UI/Media3、Own 对照宿主与快照、UI/MPV/Media3、其余提供方插件及原始 RAR，逐项按 SHA-256 核对。
2. **私有签名材料**：既有签名归档；私钥、密码和载荷 root 不进入 Git，公开证书不能替代私钥。
3. **已实机验收产物**：保留原字节 APK 和匹配插件，工程重建使用新随机 IV 时外层摘要可能不同。
4. **工具链**：与锁定清单匹配的工具和类库；本轮只验证同一已配置环境，不声明环境自动恢复已实现。
5. **Core 参考 DEX** 需要另存 `tools/baselines/` 中的七份二进制。第七份 `core-vodinfo-s1.dex` 取自 [S1-12 最终 Core](<../reports/source-s1-12-20261214/release13-s1-12e-binding.json>)。按 [Core 构建器](<../tools/patch_core13.py#L274-L301>)核对摘要，保留 Git 内的历史规范记录。仅运行顶层预检无法发现缺失的参考 DEX。

按 [E3 恢复清单](<source-e3-recovery.md>)准备材料并逐步验证。同机恢复的隔离 ARM64 用户空间已完成工具测试、宿主双 DEX 回读和完整构建（见[本次记录](<../reports/source-e3-20261215/README.md>)）；独立机器/VM 仍待执行。构建与仓库上传都不自动安装应用或清理用户数据。

## 历史材料

旧首页保存在[开发记录归档](<history/development-log.md>)。其中旧版一体包、启动播种和绝对路径是当时事实；当前本体 / 插件独立分发，日常构建以[P2-D 说明](<p2d-build.md>)为准。
