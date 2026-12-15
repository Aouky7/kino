# S1-13：`VodInfo` 剧集排序与播放资料源码接管

2026-12-15。**状态：已完成（本批范围）。** 本批把 Core 的 `VodInfo` 四个业务方法（`extractNumber`、`isReverse`、`reverse`、`setVideo`）改为可编辑 Java 并进入正式 `release13` 构建；`<clinit>`、`<init>`、28 个实例字段、类壳与其余 511 个类冻结。双 DEX 回放 48 用例 / 869 断言通过，7 组真实字节码负控检出；工具测试 431 项通过；一次完整构建、16 项门禁、签名封包和独立绑定核验通过。未执行 Android/ART、设备、真实网络/数据库或播放验收。

## 输入与范围

| 材料 | 作用 |
| --- | --- |
| [`VodInfo.java`](<../../core-src/java/com/github/tvbox/osc/bean/VodInfo.java>) | 仅 `extractNumber`、`isReverse`、`reverse`、`setVideo` 四个业务方法；引用原 `RegexUtils`、`Movie$Video` 与两个内部类。构造器和 `<clinit>` 不入最终 DEX |
| `core-src/compile-stubs/` 中 7 个 `VodInfo` 依赖 stub | 仅编译用，D8 输出与回放边界均核验 `compileOnlyStubsExcluded=true`；最终 Core 不增加这些 owner |
| [`patch_core13.py`](<../../tools/patch_core13.py>) | `VODINFO_OWNER`、`VODINFO_METHODS`、`VODINFO_FROZEN`、7 个 stub、`compile_business_owner` / `stage_vodinfo` / `verify_vodinfo_reference`；引用门禁只过滤编译源 DEX 的 javac `Signature` 元数据引用，实际最终 Core 引用仍校验 |
| [`core_vodinfo_check.py`](<../../host/tests/core_vodinfo_check.py>) | 完整读取两侧 DEX → 仅抽 9 个目标/依赖类 → 独立 JVM 回放；校验两侧 9 个类 CodeSource、观察文件、样本清单、7 个负控及 511 个其余 owner |
| [`VodInfoHarness.java`](<../../host/tests/core_vodinfo_jvm/VodInfoHarness.java>) | 驱动四个方法、读取 28 个实例字段、记录异常与部分写入后的状态；所有目标/依赖类必须来自该侧实际 JAR |
| [试装报告](vodinfo-pilot.json) | 封装前 48/869 与故意改错报告的拒收记录；校准 48/869；最终的 `release13-s1-13c` 重跑仍为 48/869 |
| [搜索误判与修正](search-replay.json) | 同一个 `wd→word` 查询键变异：旧搜索 runner 误报 PASS，修正后对参考与候选分别校验来源并检出 14 个差异；未改动的 S1-12 经修正 runner 仍 PASS |

## 行为与调用关系

静态调用证据见 [详情、选集与播放源码范围](<../../docs/source-detail-playback.md>)。UI 的 `DetailViewModel`、`TmdbDetailViewModel` 与 `PlaybackHistoryKt` 仍使用原有入口；本批不接管 UI 详情请求、选集回调、网络或播放器。

| 方法 | 已对照行为 | 用例 |
| --- | --- | ---: |
| `extractNumber` | 首段 ASCII 数字；无匹配返回 0；空值和溢出异常保留 | 12 |
| `isReverse` | 最多六对相邻剧集；升/降序先累计到两次决定；相同值不计 | 17 |
| `reverse` | 原地反转每条线路；共享列表反转两次；异常时保留已完成的写入 | 6 |
| `setVideo` | 先写入 14 个资料字段；无/空线路保留旧剧集；线路存在但都无剧集则清空；重复线路保留位置与最后组；有效线路 ≤5 才自动判断倒序 | 13 |

用户可见行为以 S1-12 Core `9bcf0a3f…` 为参考。最终 Core 相对参考规范化只改变 `VodInfo` 一个 owner（512 个 owner 集合一致），UI 的 8,867 个 owner 规范化逐类一致；详见 [S1-13 与 S1-12 规范化对照](s1-13-vs-s1-12-canonical.json)。完整 DEX 回放核对 28 个实例字段、两个冻结初始化方法和类壳注解，报告字段 `memberReferencesPreserved=true` 与 `methodAbiPreserved=true`。

## 构建与验证

最终构建为 `release13-s1-13c`，工作目录 `/tmp/rev-kore-release13-s113-c`、输出 `out/source-s1-13-20261215/release13-s1-13c`；构建日志与工具测试日志分别保存在 [build-release13-s1-13c.log](<../../out/source-s1-13-20261215/build-release13-s1-13c.log>) 与 [tests-after-fix.log](<../../out/source-s1-13-20261215/tests-after-fix.log>)。第一次 `release13-s1-13b` 在 Core 引用门禁失败：javac 为泛型字段生成的 `Ldalvik/annotation/Signature;` 引用不在配置的 `android.jar` 中；但该引用只存在于编译中间 DEX，最终 `VodInfo` 类壳已保留原注解。修正为只从编译源 `vodinfo_facts['references']` 过滤该元数据引用后，431 项工具测试和全新构建均通过，失败日志保留在 [build-s113b-failed-signature.log](<../../out/source-s1-13-20261215/build-s113b-failed-signature.log>)。

| 项目 | 最终值 |
| --- | --- |
| 版本 | host `build.13 / 1.6.0 (10010)`、UI `1.0.27`、Media3 `1.0.7`、MPV `1.0.9` |
| APK | `Kore-Own-build13-arm64.apk`，17139814 B，`a018e796e92cc6262165580c772aeb1c3756e009ce8d4823eec63e610ee2795a` |
| UI 插件 | `ui-arm64-v8a-own-1.0.27.koreplugin`，6160257 B，`4b0305f7b5188186b5a6c8b8f8c9cbd786afd3bcb0c752da3ab7925d67f3f8b6` |
| Media3 / MPV | `db80ca11937d65ca73820fca006ab82d26b735cb6e280ce5ca0c38df62b08e07`（14343772 B）/ `853eb5075f8d4cb4db211e2e4ef73110ad092eaf96d04f785f9fbbfd51f78401`（20754072 B，未变） |
| DEX | 主 `67059e0e…`、次 `47e9d975…`、Core `43dadb8c514dcb970621c79e0ccf853729323a32d955de40979e7faa35515b75`（821488 B，512 类）、UI `93556299…`（9334276 B，8867 类） |
| 签名与对齐 | 签名证书 `dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d`；独立 `apksigner` v2/v3 通过；`zipalign -c -p 4` 通过 |
| 引用与入口 | `actualReferenceClosure.missingMembers=[]`；APK 含 `assets/koreplay/core.kpg`、`protection.json`/`.sig`，`classes.dex`/`classes2.dex` 与构建记录一致；UI/Media3/MPV 的 `plugin.json` 与载荷摘要核对通过 |
| 源码编译 | `VodInfo`：`sourceDexSha256=61eb91de…`、`sourceJarSha256=1e7d388a…`、`compileStubClassCount=7`、`compileStubJarSha256=d222c51…`、类 `8c4c788f…`、最终 owner Smali `3617d1e9…`、编译源构造器丢弃且未进入最终 DEX |

### 门禁汇总（16 项）

| 门禁 | 结果 |
| --- | --- |
| 宿主九套实际 DEX | 651 场景 / 3858 断言 PASS，主次 DEX 与构建记录一致 |
| Core 收藏 / 历史 / SourceBean / AppData / HistoryHelper / RoomDataManger | 70/104、41/41、62/62、12/77、16/175、17/67 PASS；负控 5/6/6/7/11/8 全部检出 |
| Core 搜索 | 51/222 PASS；12 负控检出；双端来源校验通过 |
| Core 剧集 | **48/869 PASS；7 负控全部检出；两侧 9 个目标/依赖类来源校验通过** |
| UI 源配置 / 可见来源 | 23 项结构+行为检查 / 5 负控；3 场景 / 1 负控 PASS |
| UI 搜索调度 / 历史 / 聚合 / 偏好 / 状态 | 75/840、10/120、13/870、16/288、50/200 PASS；负控 4/4/6/6/9 全部检出 |

独立绑定核验见 [release13-s1-13c-binding.json](release13-s1-13c-binding.json)（551 项断言 PASS）；完整构建记录保留在 `out/source-s1-13-20261215/release13-s1-13c/`，预检报告见 [preflight.json](<../../out/source-s1-13-20261215/preflight.json>)。本批冻结的 S1-12 参考 DEX 为 [`tools/baselines/core-vodinfo-s1.dex`](<../../tools/baselines/core-vodinfo-s1.dex>)（`9bcf0a3f…`），属于 Git 外材料。

## 未执行与保留项

- 未在 Android/ART 上启动、点击或运行 Compose；UI `getDetail`/`getPlay` 调用链、网络、Spider、真实 Room/SQLite、Hawk 和设备播放均未在本批执行。
- `VodInfo` 四个方法之外的其余业务类仍为固定字节码，包含详情请求/回退搜索；`SourceViewModel.hasPlayableDetail` 及其中间调用是下一批候选，尚未改动。
- 未自动安装、替换用户安装包或修改用户数据；MPV 原始大小非全屏字幕继续暂停。
