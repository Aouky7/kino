# S1-4a：UI 搜索可见源过滤切片证据

2026-12-11。本页记录 S1-4a `SourceVisibilityKt.visibleSources` 的源码切片验证。**状态：已完成。** 完整 release13 构建（宿主 + core + UI + MPV + 封包 + 签名 + 回读）通过，最终 UI DEX `12ea4443…` 与 `sourceVisibility` 绑定写入 build record，`verify_visibility_regression` 在该记录上 PASS。

## 已落地的生产与测试输入

| 文件 | 作用 |
| --- | --- |
| [`SourceVisibilityKt.java`](<../../ui-src/java/com/github/tvbox/osc/mobile/data/SourceVisibilityKt.java>) | 生产 owner：`visibleSources(List<SourceBean>)`，`null` 返回空列表，`getHide() != 1` 保留 |
| [`SourceBean.java`](<../../ui-src/compile-stubs/com/github/tvbox/osc/bean/SourceBean.java>) | 编译期 stub，只提供 `getHide()`，不进入产物 |
| [`patch_ui13.py`](<../../tools/patch_ui13.py>) | 从 Java 编译、D8、反汇编后只替换目标方法体，保留类头/字段/其他方法 |
| [`build_release13.py`](<../../tools/build_release13.py>) | `verify_ui_source` 契约校验 + `run_visibility_regression` / `verify_visibility_regression` 专项回归 |
| [`ui_source_visibility_check.py`](<../../host/tests/ui_source_visibility_check.py>) | actual reference/candidate UI DEX 的 JVM 差分 runner |
| [`SourceVisibilityHarness.java`](<../../host/tests/ui_source_visibility_jvm/SourceVisibilityHarness.java>) | 隔离 URLClassLoader 回放，校验 CodeSource 与对象同一性 |
| [`test_ui_source_visibility_check.py`](<../../tools/test_ui_source_visibility_check.py>) | runner 自身单测：变异拼接、锚点唯一性、装配产物校验 |
| `test_build_release13.SourceVisibilityGateTests` | 门禁正反两侧单测 |

`SourceVisibilityHarness` 通过 test-only `kotlin.collections.CollectionsKt__CollectionsKt` shim 提供 `emptyList()`：actual owner 的 `null` 分支调用该类，而锁定 Kotlin 2.2.10 中它是 package-private，直接在 JVM 回放会抛 `IllegalAccessError`。该 shim 只存在于测试目录，已纳入 runner 哈希绑定，不进入任何产物。

## 本轮实际结果

| 检查 | 结果 |
| --- | --- |
| reference/candidate 行为差分 | PASS；3 组用例、24 项断言、输出一致 |
| 用例 | `null`、空列表、hide=1/0/其他值/顺序/对象同一性 |
| 真实 DEX 负控 | PASS；`if-eq` → `if-ne` 反转被检出 |
| runner 单测 | PASS；4 项 |
| 构建门禁单测 | PASS；`SourceVisibilityGateTests` 正反两侧 |
| 当前工作树工具测试 | PASS；211 项（日志见本目录） |
| ui13 阶段单独验证（最终构建前） | PASS；`status=PASS`、15 个阶段全 `exit 0`、候选 UI DEX `da6da8b4…`、读回一致、上游声明全保留、DEX 标识符预算未超。该结果已被下面的完整构建取代，只作过程记录 |
| 候选 UI DEX 差分 | PASS；reference `dc87ceb9…` 对 candidate `da6da8b4…`，3 组用例 / 24 项断言一致，`hide-branch-inverted` 负控检出 |
| 完整 release13 构建 | PASS；`out/source-s1-4a-20261211/release13-final-2/build-record.json`，宿主 651/3858、core 70/104、历史 41、SourceBean 62、源配置 23 项检查 + 5 个负控 |
| 可见源门禁（真实构建记录） | PASS；`sourceVisibilityRegression` 3 组用例 / 24 项断言、负控 1 检出；candidate `12ea4443…`、reference `13952dc3…` |
| 封包与签名 | PASS；v2/v3 签名、zipalign、本体与官方 core 认证、插件零内嵌、启动不播种 |

绑定值：

- reference UI DEX（S1-3 冻结产物）：`dc87ceb90e92b8e213b16e535260be83bf2ae85eb61713b252e793c714d982eb`
- reference `visibleSources` 方法规范哈希：`8fd917e5fd7b25db740618c50756eb67b59cbebe50157e70278dddfc95ae51fa`
- candidate owner DEX（当前 Java 源经锁定 javac/d8 构建）：`ffccd8e1939ca203dda01d278955e1e0a2dacd818e9507ce18281972a7f45184`
- ui13 构建目标候选 UI DEX（release13 输入，含 line-store 与可见源两个切片）：`da6da8b46cb3b37ead55f9541c54b07f71e1be71bc8efc7536ff82fc1f99d43d`
- candidate `visibleSources` 方法规范哈希：`473d4937039ce09dce9f0c887ea66fe9aec311e68e13766633de25b3c28d2be5`
- 可见源切片前置 DEX（本构建产出，作 replay reference）：`b421ab7b1a8d7be1f2f2232fd0abd2edb373a803ef52712eff50c257f2f58055`
- 负控变异 owner DEX：`a5a1311d7b0d91c5ea778fd63d243b421c779a47dadf3ce1a84e02bb706085fc`
- release13-final-2 最终 UI DEX：`12ea44437ad994d5c968c1b075702cdaac08bfc0196be79517689e3fa90fac8f`；core DEX：`98d0e73425c75e9f7f74c6b5a3b602c2345a5d02e2dc269e07bc7d5efc22c71d`
- release13-final-2 前置可见源 DEX（本构建产出）：`13952dc338213b29dab19d9ed457381aaa11a88ecbc25020460a1d71688bfb55`
- 逐方法规范哈希在两次独立构建中一致：reference `8fd917e5…`、candidate `473d4937…`

机器摘要见 [`actual-ui-source-visibility-owner.json`](<actual-ui-source-visibility-owner.json>)、[`actual-ui-source-visibility-fresh-ui13.json`](<actual-ui-source-visibility-fresh-ui13.json>)、[`ui13-stage-fresh.json`](<ui13-stage-fresh.json>)、[`tool-tests-current.log`](<tool-tests-current.log>)。

## 完成判定与剩余边界

对照本切片原定的三条完成条件：

1. fresh release13 完整重建，`sourceVisibility` 与迁移清单写入构建记录，最终 UI DEX 哈希绑定到本切片源码 —— 已满足（`release13-final-2/build-record.json`，`uiSource.uiDexSha256=12ea4443…`，`candidateMethodCanonicalSha256=473d4937…`）。
2. 用最终 UI DEX 作为 candidate 重跑 runner，并让 `verify_visibility_regression` 在真实构建记录上通过 —— 已满足（`sourceVisibilityRegression.status=PASS`，报告 `reports/actual-ui-source-visibility.json`，证据目录 `ui-source-visibility-evidence/`）。
3. 九套宿主回归、封包、签名与容器回读 —— 已满足（651/3858 九套、APK v2/v3 与 zipalign、认证与回读）。

剩余边界（不改变本切片完成判定）：

- Android/ART、真实设备、真实网络、Compose 渲染、实际安装均未执行；JVM 回放只证明行为等价与门禁有效性。
- Core/UI DEX 字节在两次独立构建间并非逐字节一致：差异集中在 DEX 头 `checksum`/`signature` 与 debug-info 流（约 162 字节），因此按构建记录绑定 DEX 字节、按方法规范哈希绑定源码映射；后者在独立构建间稳定。
- 本切片只接管 `visibleSources` 一个方法；搜索调度、Core `getSearch` 与 `SearchViewModel` 仍在固定 DEX。

## 文档口径修订

独立审查指出 S1-3 归档中两处口径问题，已修正：

- `validation.json` 的 `tools` 由 `PASS/173` 改为 `INHERITED_PASS`，并显式标注 `sourceBatch: S1-2`、`recordDate: 2026-12-09`、`coversCurrentS1_3Sources: false`。173 项来自 S1-2 验证目录，未覆盖 S1-3 新增的 `test_api_line_codec.py`、`test_core_sourcebean_check.py` 与更新后的 `test_build_release13.py`。
- 历史回归由含糊的 `steps: 41` 改为 `fixtureCasesPerSide: 41` / `fixtureExecutions: 82` / `oracleAssertionsPerSide: 396` / `oracleAssertionsBothSides: 792`；792 是 reference 与 candidate 两侧 `evaluate` 检查合计，不含负控。

当前工作树工具测试已在 S1-4a 变更后重新执行，结果为 211 项通过，可作为后续批次的真实基线；S1-3 的历史 173 项仍按其原记录保留。
