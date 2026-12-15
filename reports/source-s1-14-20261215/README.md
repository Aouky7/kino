# S1-14：`SourceViewModel.hasPlayableDetail` 可播详情判断源码接管

2026-12-15。**状态：已完成（本批范围）。** 本批把 Core `SourceViewModel` 的 `hasPlayableDetail(AbsXml)` 方法体改为可编辑 Java 并进入正式 `release13` 构建；`SourceViewModel` 其余 98 个成员、`VodInfo` 和其余 511 个 owner 冻结。双 DEX 回放 33 用例 / 198 断言通过，8 组真实字节码负控检出；工具测试 463 项通过；一次完整构建、16 项门禁、签名封包和独立绑定核验通过。未执行 Android/ART、设备、真实网络/数据库或播放验收。

## 输入与范围

| 材料 | 作用 |
| --- | --- |
| [`SourceViewModel.java`](<../../core-src/java/com/github/tvbox/osc/viewmodel/SourceViewModel.java>) | 新增 `hasPlayableDetail(AbsXml)` 的方法体；编译后按 `PLAYABLEDETAIL_METHODS` 单独拼接，排在 `VodInfo` 之后。类壳、字段和其余成员保持原字节码 |
| [`patch_core13.py`](<../../tools/patch_core13.py>) | `PLAYABLEDETAIL_METHOD` / `PLAYABLEDETAIL_METHODS`、`SEARCH_DECLARED` 增补、`SEARCH_COMPILE_ONLY`、`stage_playabledetail`、`verify_playabledetail_reference`；冻结 S1-13 参考 `tools/baselines/core-playabledetail-s1.dex`（`43dadb8c…`），并核验 `hasPlayableDetail` 改动前后其余 511 个 owner 不变 |
| [`core_playabledetail_check.py`](<../../host/tests/core_playabledetail_check.py>) | 完整读取两侧 DEX → 仅抽七个目标类和 Gson 依赖 → 独立 JVM 回放；校验两侧装载来源、观察文件、样本清单、8 个负控及 511 个其余 owner |
| [`PlayableDetailHarness.java`](<../../host/tests/core_playabledetail_jvm/PlayableDetailHarness.java>) | 驱动 `hasPlayableDetail`，构造空链、空列表、多条视频、空项、空白 URL 和异常输入，记录返回值与调用后的对象状态；所有目标/依赖类必须来自该侧实际 JAR |
| [试装报告](playabledetail-pilot.json) | 封装前 33/198 与故意改错报告的拒收记录；最终 `release13-s1-14d` 重跑仍为 33/198 |
| [规范化对照](s1-14-vs-s1-13-canonical.json) | 最终 Core 相对 S1-13 只改变 `SourceViewModel` 一个 owner；UI 8,867 个 owner 规范化逐类一致 |

## 行为与调用关系

静态调用证据见 [详情、选集与播放源码范围](<../../docs/source-detail-playback.md>)。`hasPlayableDetail` 的两个调用点 `postDetailResponse`（`0014`）和 `resolvePushDetail`（`00f6`）的字节码未改动；本批不接管详情请求、回退搜索、UI `getDetail`/`getPlay` 或播放器。

| 观察 | 保留行为 | 用例 |
| --- | --- | ---: |
| 空对象链与空列表 | `absXml`、`movie`、`videoList`、`infoList`、`beanList` 为空或列表为空，或 `url` 为空时返回 false | 10 |
| 只看第一条视频 | 首条视频为空或资料缺失时，即使第二条视频可播也返回 false；首条可播而后续不可播时返回 true | 8 |
| 跳过空项并继续 | 中间的 `urlInfo` 或 `bean` 为 null 时跳过，后续有效项仍返回 true；嵌套项全无效时返回 false | 8 |
| URL 判断不去空白 | 只有空格、Tab 或混合空白的 URL 也返回 true；首尾带空格的 URL 返回 true | 5 |
| 异常原样传播 | 列表 `isEmpty()` 为 false 而 `get(0)` 抛 `IndexOutOfBoundsException`、`iterator()` 为 null 抛 `NullPointerException` 时照常抛出 | 2 |

33 个用例都核对传入对象在调用后保持不变。用户可见行为以 S1-13 Core `43dadb8c…` 为参考。最终 Core 相对参考规范化只改变 `SourceViewModel` 一个 owner（512 个 owner 集合一致，`changedOwners=["com/github/tvbox/osc/viewmodel/SourceViewModel"]`），UI 的 8,867 个 owner 规范化逐类一致；详见 [S1-14 与 S1-13 规范化对照](s1-14-vs-s1-13-canonical.json)。完整 DEX 回放核对 98 个保留方法、类壳与字段元数据，报告字段 `memberReferencesPreserved=true`、`classShellAndFieldMetadataPreserved=true`。

## 构建与验证

最终构建为 `release13-s1-14d`，工作目录 `/tmp/rev-kore-release13-s114-d`、输出 `out/source-s1-14-20261215/release13-s1-14d`；构建日志与工具测试日志分别保存在 [build-release13-s1-14d.log](<../../out/source-s1-14-20261215/build-release13-s1-14d.log>) 与 [tests-s1-14d.log](<../../out/source-s1-14-20261215/tests-s1-14d.log>)。三次失败构建的日志保留在 `out/source-s1-14-20261215/`（失败构建目录已清理）：`release13-s1-14a` 在 Core 收藏门禁失败，旧的收藏检查仍把 `hasPlayableDetail` 当作未迁移的搜索 owner 方法（`CORE_COLLECT_CHECK_FAILED: Non-search method changed: hasPlayableDetail(...)`），修正收藏检查的允许清单后通过；`release13-s1-14b` 在 PlayableDetail 行为门禁失败，回放 runner 的 `observed` / `candidateObserved` 带有用例名而门禁按无名字典比较，修正为忽略 `name` 并单独核对后通过；`release13-s1-14c` 在来源路径门禁失败，Gson 必须来自 `work/libraries/libs.jar` 而目标类来自工作 JAR，修正来源校验后通过。三次失败日志分别保留在 [build-release13-s1-14a.log](<../../out/source-s1-14-20261215/build-release13-s1-14a.log>)、[build-release13-s1-14b.log](<../../out/source-s1-14-20261215/build-release13-s1-14b.log>)、[build-release13-s1-14c.log](<../../out/source-s1-14-20261215/build-release13-s1-14c.log>)。

| 项目 | 最终值 |
| --- | --- |
| 版本 | host `build.13 / 1.6.0 (10010)`、UI `1.0.27`、Media3 `1.0.7`、MPV `1.0.9` |
| APK | `Kore-Own-build13-arm64.apk`，17139814 B，`fadf00172126faf8a331b8d20f799a9dc3643ebc7db19c2b77afcd0c2df1d058` |
| UI 插件 | `ui-arm64-v8a-own-1.0.27.koreplugin`，6160270 B，`8f7df6273380c6e4b203a11cf5b33ddbcd9643e2853a9af675a9bd3271eeea89` |
| Media3 / MPV | `19ad03908c6a8ee71e86bf665c15719acd7f3d1bc5b0695d95837342f4dc8229`（14343770 B）/ `853eb5075f8d4cb4db211e2e4ef73110ad092eaf96d04f785f9fbbfd51f78401`（20754072 B，未变） |
| DEX | 主 `6ca2e3fb…`、次 `0ac9f6c0…`、Core `11b486ad5b0553f2bc47352f57bfad0148a5c6bbc62d3e11a9d0403fae64c6a3`（821496 B，512 类）、UI `f75dbdd0…`（9334276 B，8867 类） |
| 签名与对齐 | 签名证书 `dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d`；独立 `apksigner` v2/v3 通过；`zipalign -c -p 4` 通过 |
| 引用与入口 | `actualReferenceClosure.missingMembers=[]`；APK 含 `assets/koreplay/core.kpg`、`protection.json`/`.sig`，`classes.dex`/`classes2.dex` 与构建记录一致；UI/Media3/MPV 的 `plugin.json` 与载荷摘要核对通过 |
| 源码编译 | `SourceViewModel` 与搜索 owner 同批编译（4 个 owner）：`sourceDexSha256=641785f6…`、`sourceJarSha256=8ac47a0a…`、`compileStubJarSha256=ecac1538…`、`compileOnlyStubsExcluded=true`；`hasPlayableDetail` 按 `PLAYABLEDETAIL_METHODS` 单独拼接，最终 owner Smali `29b15ee9…`，其余 98 个方法与类壳未变 |

### 门禁汇总（16 项）

| 门禁 | 结果 |
| --- | --- |
| 宿主九套实际 DEX | 651 场景 / 3858 断言 PASS，主次 DEX 与构建记录一致 |
| Core 收藏 / 历史 / SourceBean / AppData / HistoryHelper / RoomDataManger | 70/104、41/41、62/62、12/77、16/175、17/67 PASS；负控 5/6/6/7/11/8 全部检出 |
| Core 搜索 | 51/222 PASS；12 负控检出；双端来源校验通过 |
| Core 剧集 | 48/869 PASS；7 负控全部检出；两侧 9 个目标/依赖类来源校验通过 |
| Core 可播详情 | **33/198 PASS；8 负控全部检出；两侧 8 个类（七个目标类 + Gson）来源校验通过** |
| UI 源配置 / 可见来源 | 23 项结构+行为检查 / 5 负控；3 场景 / 1 负控 PASS |
| UI 搜索调度 / 历史 / 聚合 / 偏好 / 状态 | 75/840、10/120、13/870、16/288、50/200 PASS；负控 4/4/6/6/9 全部检出 |

独立绑定核验见 [release13-s1-14d-binding.json](release13-s1-14d-binding.json)（561 项断言 PASS）；完整构建记录保留在 `out/source-s1-14-20261215/release13-s1-14d/`，预检报告见 [preflight.json](<../../out/source-s1-14-20261215/preflight.json>)。本批冻结的 S1-13 参考 DEX 为 [`tools/baselines/core-playabledetail-s1.dex`](<../../tools/baselines/core-playabledetail-s1.dex>)（`43dadb8c…`），属于 Git 外材料。

## 未执行与保留项

- 未在 Android/ART 上启动、点击或运行 Compose；UI `getDetail`/`getPlay` 调用链、网络、Spider、真实 Room/SQLite、Hawk 和设备播放均未在本批执行。
- `hasPlayableDetail` 的两个调用点及其副作用、回退搜索，`checkPush`、`checkThunder`、`SourceViewModel` 的其余方法和宿主 `ApiConfig` 仍为固定字节码。
- 未自动安装、替换用户安装包或修改用户数据；MPV 原始大小非全屏字幕继续暂停。
