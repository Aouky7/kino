# build.20 阶段 B：B4 宿主 ApiConfig 源管理源码接管与双 DEX 回放

更新于 2026-12-18。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录第五批 **B4：宿主 `ApiConfig` 源管理与查询**。范围取[阶段 B 类级盘点](<phaseB-inventory.md>)的宿主 `ApiConfig` 源管理 16 个方法；这是阶段 B 第一个宿主批次，也是第一条宿主方法级拼接接缝。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfig` | 16 | `get`、`<init>`、`<clinit>`、`getSource`、`getSourceBeanList`、`getHomeSourceBean`、`getPushSourceBean`、`getPushSourceBeanList`、`getSwitchSourceBeanList`、`copySources`、`clearAllSources`、`removeSource`、`reorderSources`、`setSourceBean`、`getCurrentProxySource`、`isNodeJsSource` |

`ApiConfig` 其余 98 个方法（配置加载/解析、直播、spider/代理、node、loader 等，B5/B6 范围）、17 个内部类、全部字段与类壳不在本批写范围；候选相对基线的规范化对照（报告 `batchBinding`）显示只有 `ApiConfig` 一个 owner 变化、15 个方法正文变化、其余 owner 逐字节相同。计划内的 `<clinit>` 经编译后与参考的 `static constructor` 正文完全相同（都是空 `return-void`），所以 16 个目标方法里只有 15 个正文变化。

## 2. 宿主接缝

- 新增 `tools/b_host20.py`：批次 `B4` 的 owner/方法清单与源码映射；`compile_batch` 用 javac + D8 只编译 `ApiConfig` 源码（其余成员用 `compile-stubs` 顶住，桩不进 DEX，报告 `compileOnlyStubsExcluded=true`），反汇编后由 `stage_batch` 按方法名+描述符只替换目标方法正文；类壳、字段、方法声明、非目标方法与非目标 owner 必须逐字节/逐文本相同，否则失败关闭。
- `tools/build_host20.py` 的 `build_dex(ctx, inputs_dir, *, b_batches=())` 增加按批参数（默认空，保持 phase-one 行为），在 identity 字面量改写之后、最终装配之前调用 `b_host20.apply`，把变化 owner 记为 `phaseBSource` 并写入报告 `phaseB`；CLI 增加 `--b-batches`。宿主构建报告 `host20-build.json` 的 `phaseBSourcesUsed=true`、`bBatches=["B4"]`。
- 源码：`b-src20/host-src/java/com/github/tvbox/osc/api/ApiConfig.java`（263 行，16 个目标方法）与 `b-src20/host-src/compile-stubs/com/github/tvbox/osc/viewmodel/SourceViewModel.java`（编译桩，`clearAllSources` 调用 `clearRuntimeCache`）。其余被调用类型沿用 `b-src20/core-src/compile-stubs` 与 `core-src/java` 的 `SourceBean`。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | phase 2 交付 `phase2-final1` 的 host20 primary `0474607f…`（9,284,264 字节；并行装配的不可变交付件） |
| 候选 DEX | 同一 host20 构建加 B4 的 serial 重建 `00292cd1…`（9,284,124 字节） |
| Core 依赖 | phase 2 交付的 core20 `db15885a…`，转成 JAR 供 `LiveChannelGroup` 的 CodeSource 断言 |
| 库依赖 | 固定 own 宿主 APK（`9828a8c5…`）的 `classes2.dex` 库 JAR（Gson） |
| 转换 | 两侧各自完整反汇编、dex2jar、FrameFix `interface-static`（class 49 无 StackMapTable）；宿主主 DEX 有 56 个含 `-` 的合成类名会被 dex2jar 改成 `_`，门禁按同一规则核对转换后的类集合 |
| 受控执行 | `ApiConfig` 从各自宿主 JAR 加载；Gson 来自固定库 JAR，`LiveChannelGroup` 来自固定 core20 JAR；`SourceBean`、`IJKCode`、`MD5`、`LOG`、`AdBlocker`、`SourceViewModel`、`Hawk`、`Handler`、`Looper`、`TextUtils` 是编译进 harness 目录的替身，逐一断言 CodeSource 指向 harness 目录 |
| 用例 | 55 个，178 条断言，冻结在 `ApiConfigHarness` 内，两侧同一契约判分 |
| 差分 | 每个用例的每个观察字段必须逐字节相同 |
| 稳定性 | 两侧各回放 5 次，10 份观察文件必须逐字节一致 |
| 负控 | 5 项，只改反汇编出来的参考树；另加一项未变异单类转换基线，证明负控路径本身与参考回放一致 |
| 无事件流 | 被测方法体是进程内 map/list 记账：无线程、无 HTTP、无 Android/LiveData/OkGo 调用，因此本批没有 `events.main`/`events.pool` 分组，也没有静默期阶段 |

宿主 `ApiConfig` 类还引用了 Android 与插件类型（`android.content.Context`、`com.github.catvod.crawler.JsLoader` 等），harness 只提供实际执行到的类的替身；JVM 校验会因这些类型缺失而拒绝加载类，因此 harness 以 `-noverify` 运行。每条实际执行路径仍会解析它用到的类，缺失即抛 `NoClassDefFoundError`；frame-fix 仍保留用于接口调用点修复。

## 4. 用例覆盖

| 入口 | 用例数 | 关键检查 |
| --- | ---: | --- |
| `get` / `<init>` | 2 / 4 | 单例、预设状态、默认字段、IJK 选中/未知、广告预填、Hawk 与日志调用 |
| `getSource` | 6 | 缺失返回 null、命中、`push_agent`/`push_fallback` 合成 bean、名称与类型、已有 push 源优先、null 键 |
| `getSourceBeanList` / `getSwitchSourceBeanList` / `copySources` | 2 / 1 / 1 | 顺序与副本隔离、空表 |
| `getHomeSourceBean` | 2 | 未设置回退 `emptyHome`、设置后返回自身 |
| `getPushSourceBean` / `getPushSourceBeanList` | 4 / 2 | 直接命中、首个 push 源、合成回退、nodejs 判定、过滤顺序与空表 |
| `clearAllSources` | 1 | 清空、重建搜索表、清空首页源、调用 `SourceViewModel.clearRuntimeCache` |
| `removeSource` | 5 | null/空/缺失、命中、移除首页源并置空 |
| `reorderSources` | 7 | null/空、单元素、有效重排、同序不写、未知键保留、全未知 |
| `setSourceBean` | 3 | 无 URL、有 URL（MD5 键）、空 key |
| `getCurrentProxySource` | 7 | `siteKey`、回退首页、回退播放 key 并写回、无 key、缺失回退、空 `siteKey`、无首页源 |
| `isNodeJsSource` | 8 | null/空、spider 前缀、精确前缀、含 URL、URL+spider、普通地址、前导空白 |

## 5. 门禁结果

| 项 | 结果 |
| --- | --- |
| 用例 / 断言 | 55 / 178 |
| harness 自校验 | 参考 0 失败、候选 0 失败 |
| 差分 | 0 处不同 |
| 稳定性 | 5×2 次回放，10 份观察文件逐字节一致（`353a97afc5abf11e5b00268161f4c80313310d38b815dd7eae94089734b66f0a`） |
| 负控 | 5/5 各自在指定用例上分歧；未变异单类转换基线与参考回放一致 |
| 绑定 | 1 个 owner / 15 个方法变化（16 个目标方法中 `<clinit>` 正文相同）；非目标 owner 逐字节相同 |
| 输入绑定 | 报告 `sourceHashes` 覆盖 22 个源码/测试输入（harness Java、替身、b-src20 宿主源码、b_host20/build_host20 与门禁脚本），与提交后的工作树逐一致（0 处不符） |

负控明细：

| 变异 | 位置 | 检出用例 |
| --- | --- | --- |
| `apiconfig-push-agent-key` | `getSource` 的 `"push_agent"` 键 | `getSource-push-agent`、`getPushSourceBean-synth` |
| `apiconfig-push-name` | `getSource` 的 `"推送"` 名称 | `getSource-push-agent`、`getPushSourceBean-synth` |
| `apiconfig-nodejs-prefix` | `isNodeJsSource` 的 `"/spider/"` 前缀 | `isNodeJsSource-spider`、`isNodeJsSource-spider-exact` |
| `apiconfig-proxy-sitekey` | `getCurrentProxySource` 的 `"siteKey"` 键 | `proxy-siteKey`、`proxy-play-key`、`proxy-play-missing`、`proxy-empty-siteKey` |
| `apiconfig-home-api-key` | `setSourceBean` 的 `"home_api"` 键 | `setSourceBean-no-url`、`setSourceBean-url`、`setSourceBean-empty-key` |

## 6. 可复现性

同一输入（`/tmp/rev-kore-b1a/prep`、`B4`）在两个互不相同的目录各构建一次：

| 构建目录 | primary SHA-256 | secondary SHA-256 | 字节数（primary / secondary） |
| --- | --- | --- | --- |
| `/tmp/rev-kore-b4/hostbuild-out` | `00292cd11afdc531cc49ca13df59bc50aa7b001c8f1d2361cc5afbf42af156c7` | `9283afb241c0c8c5629801803a26b3953407121b9e0b6d37322c02dd9017d2bd` | 9,284,124 / 7,389,224 |
| `/tmp/rev-kore-b4/hostbuild2-out` | 同左 | 同左 | 同左 |

两次构建的 `host20-build.json`（去掉路径与命令字段）完全相同。参考 `0474607f…` 与候选 `00292cd1…` 的反汇编对照只差 `ApiConfig` 的 15 个方法正文（门禁 `batchBinding`）；候选 secondary `9283afb2…` 与 `phase2-final1` 的 secondary `65cd8ee3…` 反汇编逐文件比较 0 处差异（7,968 个类），两者只是装配布局不同（交付件是 `-j 2` 并行装配产物，见[装配可复现性](<phaseB-reproducibility.md>)）。

## 7. 边界与遗留

- 门禁的 `-noverify` 是宿主类引用 Android/插件类型的直接结果；它不改变字节码语义，但意味着 JVM 校验本身不在这条门禁的覆盖范围内。
- 未执行 Android/ART、真实 Hawk/OkGo、网络、插件装载或 UI；55 个用例是受控 JVM 回放。
- 编译桩（`SourceViewModel` 等）只用于编译，不进 DEX；`ApiConfig` 的 98 个非目标方法与 17 个内部类仍是固定字节码，属 B5/B6。
- 阶段 B 累积构建（`build_release20`）接入宿主 `b_batches` 留到批次全部完成后的发布步骤。
- 门禁报告存档：`out/upstream-build20-20261217/phaseB-replay/B4/apiconfig-report.json`（`out/` 不入库，与既有做法一致）。
