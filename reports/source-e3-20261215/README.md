# E3 恢复环境：重建与绑定记录

2026-12-15。**结论：在本机恢复的独立 ARM64 用户空间内，以 S1-12 源码为基线完成预检、397+399 项工具测试、两次宿主双 DEX 回读、完整 `release13` 重建、15 项回归门禁、修正后搜索补验和产物绑定；未执行独立机器、设备或播放验收。** 该环境与本机共享内核、PRoot 挂载命名空间及设备节点，属于同机隔离用户空间恢复，不是第二台机器或独立 VM。

## 恢复范围与共享层

- 源码：`4d786d5`（1066 个 Git 文件校验通过，树 `8e8c8ea3…`），源配置回放工具与新增路径单测的两文件补丁见 [runner.patch](<../../out/source-e3-20261215/arm64-checks/runner.patch>)。完整源码清单 675 → 676，另含 `ui-src/` 后当前快照 683 文件。
- 公开材料：15 项 `release13` 输入、额外 `host_base`、11 个工具入口、8 项库、23 个 dex2jar JAR、6 份外部 Core 参考 DEX 与历史规范 JSON，共 65 个不同路径的身份副本；详见 [arm64-environment.json](arm64-environment.json) 与 [public-pass.json](<../../out/source-e3-20261215/arm64-checks/public-pass.json>)。
- 运行环境：恢复的 `/opt/python`（Python 3.12.15，47 个 distribution）、Java 21.0.13.1、baksmali/smali 2.5.2、D8 9.2.4-dev、dex2jar、apksigner、zipalign 及 libarchive；工具启动与动态库解析记录在 [arm64-environment.json](arm64-environment.json)。没有沿用宿主 `/usr/lib/jvm`、`/root/tools` 或原工作树的路径。
- 共享层：同机 PRoot 内核与挂载命名空间、`/dev/null`、`/dev/random`、`/dev/urandom`、`/proc`；签名归档通过只在预检/构建阶段存在的绑定文件输入，无副本进入产物或报告。无法由本环境证明跨内核、跨设备或备份恢复后的隔离结论。
- 未执行：Android/ART 启动、Compose 渲染、真实 Room/SQLite/Hawk、网络、Spider、JNI/播放及设备验收。没有安装或替换用户安装包。

## 过程与障碍

1. Java wrapper 初始缺少 `dpkg` 导致 `smali` 退出 127；补入 `dpkg` 后重新检查 smali/baksmali 及其余工具。
2. 源配置回放 `FrameFix` 初始从原 `/root/tools/.../asm-9.5.jar` 取库，在恢复用户空间内不可见而编译失败；按 `runner.patch` 改为遵循当前路径配置 `/suite/dex-tools-v2.4/lib/asm-9.5.jar`，随后编译通过。
3. 公开材料检查先因缺少 `dpkg` 中止，补齐后完整通过；正式预检连续两次输出相同（15 项输入含 `host_base`、11 个工具、8 项库、23 个 dex2jar JAR、7 项摘要），详见 [arm64-environment.json](arm64-environment.json)。
4. 两次宿主双 DEX 回读：工具单测分别 397、399 项；主 DEX 11/11、次 DEX 37/37 个类 canonical 回读通过，寄存器变异被拒，源码与依赖快照稳定。两次运行的主 DEX 字节相同，次 DEX 有 59 个字节差异（头部、注解记录及偏移），7,566 个次 DEX 类逐类反汇编文本一致，属于 D8 输出布局差异；见 [host-fixture-comparison.json](<../../out/source-e3-20261215/host-fixture-comparison.json>)。

## 全量重建与门禁

构建在恢复根目录内以全新工作/输出目录执行（源与输出位于 `/src` 的隔离副本），`release13-s112-b` 的顶层与目标 `build-record.json` 均为 `passed`：

| 项目 | 结果 |
| --- | --- |
| 版本 | host `build.13 / 1.6.0 (10010)`，UI `1.0.27`，Media3 `1.0.7`，MPV `1.0.9` |
| 15 项回归 | 宿主九套 651 / 3858；Core 收藏 70/104、历史 41/41、SourceBean 62/62、AppData 12/77、HistoryHelper 16/175、RoomDataManger 17/67、搜索 51/222；UI 源配置 23 项、可见来源 3、调度 75/840、历史 10/120、聚合 13/870、偏好 16/288、状态 50/200 全部 PASS |
| 负控 | Core 各套 5/6/6/7/11/8/12，UI 各套 5/1/4/4/6/6/9 全部检出 |
| 正确性补验 | 用修正后的 `core_search_check.py`（含 `--negatives`）对实际 Core `a9215ab8…` 重跑：51 用例 / 222 断言、12 负控、双端来源验证通过；历史 S1-12 冻结搜索记录仍保留为过程记录 |
| 产物绑定 | 独立 [verify_binding.py](<../../reports/source-s1-13-20261215/verify_binding.py>) 对 E3 输出复核 541 项检查，见 [fresh-binding.json](fresh-binding.json)：APK、UI/Media3/MPV 插件摘要、APK v2/v3 签名、zipalign、protection.json/core.kpg、plugin.json 全部与构建记录一致 |

重建产物摘要（与 S1-12 原候选的字节摘要不同是 D8 布局差异，规范化内容一致）：

| 产物 | 字节数 | SHA-256 |
| --- | ---: | --- |
| `Kore-Own-build13-arm64.apk` | 17139814 | `1d951f7f436144bf733c6e762842b7c677dac32493772d0b8d6b36d1aecc2bb7` |
| `ui-arm64-v8a-own-1.0.27.koreplugin` | 6160271 | `7a2704e2d2356a6b888fa7c942be58b948dde41a2a569fbf35c7bb34cc4ba90f` |
| `media3-arm64-v8a-own-1.0.7.koreplugin` | 14343774 | `c2ef8d5203842c3c3155bc5dd7d1390e6b974496e4b0964e8433d49da9062a9a` |
| `mpv-arm64-v8a-own-1.0.9.koreplugin` | 20754072 | `853eb5075f8d4cb4db211e2e4ef73110ad092eaf96d04f785f9fbbfd51f78401` |

对应 DEX：主 `4bb70b37…`、次 `1cd812a3…`、Core `a9215ab8…`、UI `c24a6db3…`（完整值见 [fresh-binding.json](fresh-binding.json)）。

[e3-vs-s1-12-canonical.json](e3-vs-s1-12-canonical.json) 用项目现有 `build_host13.canonical_smali` 对两侧完整 DEX 逐 owner 比较：Core 512 类、UI 8867 类均一致，`canonicalChangedOwners=[]`；聚合摘要分别为 `5c74e07c…` 与 `838fd117…`（两侧相同）。这是对原有 S1-12 产物的规范化等价证明，不将随机 IV、D8 输出顺序或路径差异误记为源码变化。

## 结论与限制

- E3 恢复环境内的预检、工具测试、宿主回读、完整构建、修正搜索补验和独立产物绑定通过。**共享层与同机限制已记录，不能据此声称第二台独立设备验收通过。**
- 本记录不读取或输出私有密钥内容；公开产物摘要和验证脚本足以复核归档身份。封包容器的明文解密验证依赖原构建内部认证，辅助核验不重复解密。
- 原始大小非全屏字幕问题保持暂停，本轮没有新增设备验证或修复声明。
- E3 的恢复根目录位于 `/tmp`，验证完成后已按空间纪律清理；其公开构建/封包记录、核心/UI/宿主报告和命令日志摘要保留在 [`out/source-e3-20261215/build-evidence/`](<../../out/source-e3-20261215/build-evidence/>)。`fresh-binding.json` 中 `release` 字段记录的是清理前的原始临时路径，摘要与门禁值已由独立脚本重算并保存在报告中。
