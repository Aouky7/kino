# Kore Own build.20 第二阶段（S1 源码化重放）交接

更新于 2026-12-17。**build.20 第二阶段 S1 源码化重放已完成并交付。** 在 build.20 第一阶段 `final2` 基线上重建 17 批 S1 参考链并逐批重放，通过全量累积构建、九套宿主回归、封包签名/认证回读和独立只读审计，本体与十个插件已按固定目录交付。尚无 Android 实机验收结论。

本轮只完成阶段 A（S1 重放）；阶段 B（S1 剩余业务）、阶段 C（S2 高层界面）、阶段 D（S3 native/JNI）和阶段 E（品牌与界面）仍按[源码化总计划](../../docs/source-master-plan.md)等待用户安排。原始大小非全屏字幕问题继续保持暂停。

## 版本与分发

| 组件 | 本阶段候选 |
| --- | --- |
| 宿主 | `com.koreplay.ownapp`，versionName `1.6.0`，versionCode `1006001`，`ownBuild.feature=build20-phase2-s1` |
| Core | `db15885a…`（839,184 字节；规范化内容与参考链 prefix-10 一致） |
| UI | Own `1.0.28`（基于官方 `1.0.19`；`0de3c571…`，与参考链 prefix-07 规范一致） |
| Media3 | Own `1.0.9`（官方 `1.0.8` 全量代码及资源重新封装） |
| 追剧 | Own `1.0.12`（官方 `1.0.11` 重新封装） |
| MPV | 保持 Own `1.0.9`（摘要未变） |
| 其余 provider | ijk/java/node/nodeprojects/python/quickjs Own 固定包（摘要未变） |

第二阶段沿用第一阶段的版本号：宿主 `1006001`、UI `1.0.28`、Media3 `1.0.9`、追剧 `1.0.12`、MPV `1.0.9`。与 build.13 的 S1 批次相同，这是工程累积候选而非新的实机验收版本；`ownBuild.feature` 与 `phase1Only=false/s1SourcesUsed=true` 明确区分两阶段产物。

## 构建入口

在项目根目录运行第二阶段累积构建（默认 `tools/build.py build release20` 保持第一阶段路径不变）：

```sh
python3 -B reports/upstream-build20-20261215/phase2_release.py \
  --work /tmp/rev-kore-p2-release20-1 \
  --out out/upstream-build20-20261217/phase2-final1
```

运行器复用锁定清单 `tools/build-inputs20.json` 与 `tools/build_release20.py`，把 Core 10 批与 UI 7 批完整传给 `patch_core20.build_dex` / `patch_ui20.build_dex`。新增的 phase-2 门禁校验：`phase1Only=false`、`s1SourcesUsed=true`、`s1Batches` 完整、各批次 `PASS`、预期新增 owner（Core：`VodCollectStore`、`VodHistoryStore`；UI：`ApiLineStore`、`ApiLine`、`ApiLineCodec`）、无移除 owner、S1 源码快照未变、Core 525 类与 UI 9,278 类计数闭合、第一阶段 9 个路由/品牌方法清单保持。只有全部组件、九套宿主回归和封包门禁通过才签名。默认第一阶段路径的原有门禁与测试保持通过。

## 参考链与逐批回放

在 build.20 `final2` 基线上按 S1 原顺序构建 Core 11 个前缀（10 批）和 UI 8 个前缀（7 批）参考 DEX；逐类规范反汇编显示每批只改变计划内的 S1 目标方法，没有未计划 owner 变化。报告见 [参考链 README](../../out/upstream-build20-20261217/phase2-reference-chain/README.md)（`reference-chain-verification.json` SHA-256 `eb38dad4…`）。

上游 build.20 与 S1 目标重叠两处，均已在 `s1-src20/` 重锚为 build.20 语义后通过：Core `SourceBean.isPush()Z`（S1-3）与 `SourceViewModel.getSearch(...)`（S1-4b）。UI 无目标方法重叠。

逐批回放以相邻前缀 DEX 作为 reference/candidate 运行宿主检查器，17 批全部 PASS，负控 117/117 检出；各报告均绑定链前缀 DEX 摘要。汇总见 [回放摘要](../../out/upstream-build20-20261217/phase2-replay/README.md)（`summary.json` SHA-256 `47f0d180…`）。

| 批次 | 检查器 | 用例 | 断言/检查 | 负控 |
| --- | --- | ---: | ---: | ---: |
| Core S1-1 | core_collect_check.py | 70 | 104 | 5 |
| Core S1-2 | core_history_check.py | 41 | 792 | 6 |
| Core S1-3 | core_sourcebean_check.py | 62 | 62 | 6 |
| Core S1-4b | core_search_check.py | 54 | 234 | 12 |
| Core S1-6 | core_search_check.py | 54 | 234 | 12 |
| Core S1-10 | core_appdata_check.py | 12 | 77 | 7 |
| Core S1-11 | core_historyhelper_check.py | 16 | 175 | 11 |
| Core S1-12 | core_roomdata_check.py | 17 | 67 | 8 |
| Core S1-13 | core_vodinfo_check.py | 48 | 869 | 7 |
| Core S1-14 | core_playabledetail_check.py | 33 | 198 | 8 |
| UI S1-3 | core_sourceline_check.py | 23 | 23 项行为检查 | 5 |
| UI S1-4a | ui_source_visibility_check.py | 3 | 24 项行为检查 | 1 |
| UI S1-5 | ui_search_scheduler_check.py | 75 | 840 | 4 |
| UI S1-6b | ui_search_history_check.py | 10 | 120 | 4 |
| UI S1-7b | ui_search_aggregate_check.py | 13 | 870 | 6 |
| UI S1-8 | ui_search_prefs_check.py | 16 | 288 | 6 |
| UI S1-9 | ui_search_state_check.py | 50 | 200 | 9 |

### build.20 适配

- 测试替身 `host/tests/core_search_jvm/.../ApiConfig.java` 增加 `isNodeJsSource`，与 build.20 语义一致（`api` 以 `/spider/` 开头且不含 `://`）。
- 5 个变异锚点增加 build.20 备选（寄存器/行号变化）；`core_search_check.py` 增加可选 `--nodejs-cases`（S1-4b/S1-6 使用，3 用例），冻结的 build.13 51 用例 / 222 断言契约保持。
- `core_sourcebean_check.py` 的 DEX2JAR 空合成标记增加 build.20 的 `player/danmu/DanmuEffect`（6 个），工具测试中的标记数断言同步。
- 回放驱动按检查器映射 `--reference-dex` / `--reference-core` / `--reference-ui`；对没有冻结参考摘要的检查器不加 `--expected-reference-sha256`。
- `tools/build_release20.py` 与 `tools/package_build20.py` 增加可选 `s1_batches` 参数与 phase-2 门禁；`tools/test_build_release20.py` / `test_package_build20.py` 增加相应正负控测试。

## 最终构建结果（phase2-final1）

全新工作/输出目录完整累积构建通过，记录见 [构建记录](../../out/upstream-build20-20261217/phase2-final1/build-record.json)（SHA-256 `c0703929…`）、[release20-gates.json](../../out/upstream-build20-20261217/phase2-final1/release20/release20-gates.json) 与 [package-record.json](../../out/upstream-build20-20261217/phase2-final1/release20/package-record.json)（SHA-256 `71c1cbee…`）。

- 版本身份：`com.koreplay.ownapp`，`1.6.0 / 1006001`，签名证书 `dc00781f…`，零内嵌插件、启动不播种；`ownBuild.feature=build20-phase2-s1`。
- 四份 DEX：primary `0474607f…`（9,284,264 字节）、secondary `65cd8ee3…`（7,389,224 字节）、Core `db15885a…`（839,184 字节）、UI `0de3c571…`（9,754,280 字节）。
- 九套宿主回归全部 PASS：兼容性 106/376、插件系统 55/110、安装器 65/689、运行时 49/868、Bootstrap 138/591、管理器 114/9870、下载器 60/1307、模型 48/161、屏幕 236/829；合计 **871 场景 / 14,801 断言**，失败套件数为 0，观察值绑定本轮精确双 DEX。
- Core 组件：525 类回读一致，第一阶段 9 个路由/品牌方法保持，S1-1 新增 `VodCollectStore`、S1-2 新增 `VodHistoryStore`；UI 组件：9,278 类候选、27 个原样资源成员、S1-3 新增三个源配置类；两者 `phase1Only=false`、`s1SourcesUsed=true`、批次完整。
- 封包：11 份产物通过真实字节/摘要绑定、认证回读、v2+v3 签名与 `zipalign -c -p 4`；`actualContracts=PASS`、跨提供方缺失成员为空。

## 独立只读审计

只读审计脚本由主代理编写并执行（不构建、不重放、不签名）：

- 结果：[phase2-independent-audit.json](../../out/upstream-build20-20261217/phase2-audit/phase2-independent-audit.json)，PASS，SHA-256 `e7a00099…`。
- 核对：顶层/目标/门禁/封包记录、692 份源码与清单快照、组件报告与产物字节、九套套件报告及归档、签名/对齐日志、APK 与 10 个插件的认证回读与合同；独立运行 `apksigner verify` 与 `zipalign -c`（退出码均为 0）。
- 规范 DEX 对照：最终 Core（525 owner）规范聚合 `68ea0a64…` 与参考链 prefix-10 一致；最终 UI（9,278 owner）规范聚合 `5cea3808…` 与参考链 prefix-07 一致；差异 owner 为空，证明全部 17 批重放字节码进入最终产物。原始 DEX 字节编排不保证跨构建逐字节相同，因此比较采用规范化内容；最终 DEX 摘要仍以构建绑定为准。
- 范围限制沿用：静态与受控 JVM 证据，不含 Android/ART 装载、Compose 渲染、真实网络、播放或设备验收。

## 交付

- 交付核验：[phase2-delivery-verification.json](../../out/upstream-build20-20261217/phase2-audit/phase2-delivery-verification.json)，PASS，SHA-256 `42ee0463…`。
- 本体 `Kore-Own-build20-arm64.apk`（17,385,739 字节，SHA-256 `ec2b3dc6c58fad3abdd1fecdc3562bcd1271e635f10e2175cff689ab4821f8db`）放入 `/sdcard/Download/DSH-Go/kore/`。
- UI `1.0.28`（`489c6e77…`，6,405,784 字节）、Media3 `1.0.9`（`bd55aa3c…`，14,610,514 字节）、追剧 `1.0.12`（`e8f8d575…`，738,309 字节）及 7 个摘要未变插件放入 `/sdcard/Download/DSH-Go/kore插件/`。
- 发布前快照显示两个交付目录为空（[phase2-delivery-before.json](../../out/upstream-build20-20261217/phase2-audit/phase2-delivery-before.json)），因此本次复制 11 份产物并逐字节校验，未删除旧文件；按只保留最新约定，交付目录现有 1 个 APK 与 10 个插件。
- 数据来源：全部产物位于 `out/upstream-build20-20261217/phase2-final1/release20/`，逐文件摘要见其 `SHA256SUMS`。

## 测试与证据

- 构建前工具测试：`python3 -B -m unittest discover -s tools -p 'test_*.py'`，556 项通过、1 项跳过。
- 17 批回放全部 PASS，117 个负控全部检出；参考链 17 批计划外 owner 变化为 0。
- 源码冻结：构建记录与审计绑定 692 份源码文件摘要；S1 源位于 `s1-src20/`，Core/UI S1 适配位于 `tools/s1_core20.py`、`tools/s1_ui20.py`。
- 临时目录清理记录见 `out/upstream-build20-20261217/cleanup/`；阶段一历史记录保持原样。

## 下一步

阶段 A 完成，后续顺序按[源码化总计划](../../docs/source-master-plan.md)：

1. **阶段 B（S1 剩余业务）**：先出类级盘点（详情/选集/回退调用链、`checkPush`、`checkThunder`、`SourceViewModel` 其余方法、宿主 `ApiConfig`、`SearchViewModel` 其余 68 方法等），再按批执行同一门禁。
2. 阶段 C 的第一个页面为宿主后备插件管理页；阶段 D 的第一个库为 MPV JNI 桥；阶段 E 的名称与图标待用户确定。
3. 实机验收继续单列记录，不作为源码化阶段的阻塞门禁；暂停的原始大小非全屏字幕问题不自动恢复。
