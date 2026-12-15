# S1-9 状态回放门禁：只读核对报告

范围：只读静态比对。不跑真实 DEX 全量回放（Lead 的 PASS 已入档），不改
`host/tests/ui_search_state_check.py` 与 `host/tests/ui_search_state_jvm/StateHarness.java`。
本文件是唯一新增文件。

冻结版基线：`host/tests/ui_search_state_jvm/StateHarness.java`（327 行，单文件，44 case）
与 `host/tests/ui_search_state_check.py`（456 行）。Lead 记录的结果：
`{"status":"PASS","caseCount":44,"assertionCount":176,"negatives":6}`。

---

## 1. 现版实际核对了什么

`compare()`（`ui_search_state_check.py:284-298`）对每个 case 只比较**两个字段**：

| 字段 | 来源 | 说明 |
|---|---|---|
| `returned` | `StateHarness.record()` | 经 `render()`/`String.valueOf()` 折叠后的单值 |
| `thrown` | `StateHarness.record()` | 异常**类名**，非消息 |

断言数 = 44 case × 2 字段 = 88，参考侧 + 候选侧 = 176，与入档一致。
除此之外还有三条非逐字段的强断言：

- `ui_search_state_check.py:288` 步骤名与顺序必须与 `CASE_NAMES` 完全一致；
- `:399` `ref_steps == can_steps` 整体 JSON 相等；
- `:400` `frozenMethodSha256` 相等（`<clinit>`、默认参数桥、`copy$default` 三个合成方法
  逐方法文本哈希）。

**关键事实**：`record()` 把一切非 `String/Number/Boolean` 的返回值 `String.valueOf()` 折叠
（`StateHarness.java:102-105`）。因此对象的引用身份、字段可空性、集合可变性、比较短路顺序
全部在进入 `compare()` 之前就已经丢失。这是下面所有缺口的共同根因。

---

## 2. 原设计 8 个比较字段 vs 现版覆盖

| # | 我原设计的比较字段 | 现版是否覆盖 | 现版实际等价物 / 缺的证据 |
|---|---|---|---|
| 1 | `returned` 值 | ✅ 覆盖 | `compare()` 直接比较 |
| 2 | `thrown` 异常类 | ✅ 覆盖 | 但只比类名，不比消息（见 G7） |
| 3 | 返回对象的**引用身份** | ❌ 未覆盖 | 被 `String.valueOf()` 折叠。仅 `entry-of-hit` 用 `==` 比了 identity（`:224-226`），`getTabs/getResults/getHistory/getSuggestions/getBlockedSources/getTrending` 的 identity 全未观测（见 G4） |
| 4 | 返回集合的**可变性/防御性拷贝** | ❌ 未覆盖 | 折叠成 `[h1, h2]` 后，返回原引用与返回 `new ArrayList<>(...)` 完全同形（见 G4） |
| 5 | 各字段**可空性** | ⚠️ 部分覆盖 | `ctor-null-*` 只覆盖 10 个槽位的构造器入参；`copy()` 的 10 个 `checkNotNullParameter` 一个都没测（见 G2） |
| 6 | `equals` 的**字段集合与短路顺序** | ⚠️ 弱覆盖 | 19 个字段里只有 `input`、`keyword` 两个被单独扰动；其余 17 个字段"是否参与 equals"未验证（见 G1）。短路顺序不可观测（`equals` 只返回布尔），且发布版本身也不可观测，不列为缺口 |
| 7 | `copy` 的**逐字段保真** | ⚠️ 弱覆盖 | `copy-identical` 只断言 `equals|hash|identity` 三件事；`copy-changed-keyword` 只看 `keyword`。`copy` 里任何一个**非 input/keyword** 字段被漏传/错位，只有在该字段同时参与 `equals` 时才会被 `copy-identical` 间接抓到（见 G3） |
| 8 | `copy$default` **掩码位语义** | ⚠️ 仅结构冻结 | `copy$default` 只在 `frozenMethodSha256` 里做文本哈希（`:400`），从不执行。掩码为 0（全取默认）与掩码全 1（全显式）两种语义路径都没有运行时观测（见 G6） |

另有一项 bridge 观测（原设计里让 harness 通过 `copy$default` 走 Kotlin 默认参数桥，观察
"哪些位被尊重"）现版完全没有对应实现。

---

## 3. 缺口清单

严重度：**必须补** = 会造成"候选错误但门禁仍绿"的真实漏检；**建议补** = 语义点未覆盖，
但当前重建路径下实际出错概率低；**可记录** = 理论缺口，不值得为它加 case。

### G1 — `equals` 只验证了 19 个字段中的 2 个（必须补）

- 现版覆盖：`equals-self` / `equals-same-content` / `equals-keyword-differs` /
  `equals-input-differs` / `equals-null-and-foreign` 五个 case（`:262-290`）。
- 缺的证据：除 `input`、`keyword` 外，`searching`、`tabs`、`selectedTab`、`results`、
  `aggregated`、`history`、`resultViewMode`、`trendingViewMode`、`trendingCat`、
  `trendingGroupKey`、`trendingSwitching`、`trending`、`suggestions`、`suggestionsLoading`、
  `showSuggestions`、`blockedSources`、`onlyDefaultSource` 共 17 个字段，**没有任何一个**
  被单独扰动后断言 `equals == false`。
- 后果：把 Java 重建里 `equals` 的任意一个 `if (!Intrinsics.areEqual(this.X, that.X)) return false;`
  整段删掉，44 个 case 全绿。例如删掉 `blockedSources` 那三行（`SearchUiState.java` 的 equals
  末段），候选与参考行为在真实 UI 上会在"屏蔽源变化但其余不变"时判等——正是搜索页最容易
  出现的一种状态变化。
- 最小补丁建议：在 `StateHarness.main` 的 `equals-input-differs` 之后，加 17 个
  `equals-<field>-differs` case，每个用一次 `build(...)` 只改一个字段的入参，断言
  `equals == false`；对应在 `expectations()` 里补 17 行 `(name, False, None)`，并把名字追加进
  `CASE_NAMES`。改动只在 case 表 + 期望表，不动 `compare()` 签名。

### G2 — `copy()` 自己的 10 个空值检查完全没测（必须补）

- 现版覆盖：`ctor-null-*` 10 个 case 打的是**构造器**（`constructWithNull` → `stateConstructor`，
  `:135-142`、`:238-246`），槽位 `0,1,3,5,6,7,11,13,14,17`。
- 缺的证据：`copy()` 方法体内也有同名的 10 个 `Intrinsics.checkNotNullParameter`（见
  `ui-src/java/.../SearchUiState.java` 的 `copy` 方法）。`copy` 的全部调用点
  （`copy-changed-keyword`、`copy-identical`、`equals-same-content` 等）传的都是非空实参。
- 后果：把 `copy` 里的 10 个 `checkNotNullParameter` 全部删掉，44 个 case 全绿；而在 Kotlin
  语义下 `state.copy(input = null)` 应当抛 NPE，删掉后变成静默构造出 `input == null` 的状态，
  后续 `getHasKeyword()` 会以 `keyword.length()` 崩在别处——错误被推迟且换了位置。
- 最小补丁建议：加 `copy-null-<slot>` 10 个 case，复用现有 `copy(...)` 辅助方法但把某个实参
  置 null，断言 `thrown == java.lang.NullPointerException`。注意 `copy` 目前不接受 null 覆盖，
  需要一个 `copyWithNull(int slot)` 变体。

### G3 — `copy` 的非 input/keyword 字段保真未直接验证（必须补）

- 现版覆盖：`copy-changed-keyword`（`:247-253`）断言 `keyword` 变化 + 新实例 + 原实例不变；
  `copy-identical`（`:254-261`）断言 `equals|hashCode相等|新实例`。
- 缺的证据：17 个非 input/keyword 字段，没有一个是"`copy` 之后逐个读回比对"的。
  `copy-identical` 能间接兜住"该字段参与 equals"的情形，但它一旦与 G1 叠加就失效：G1 让
  "某字段不参与 equals"检不出来，于是"copy 漏传该字段"也一起检不出来，两个缺口互相掩护。
- 后果：`copy` 里把 `blockedSources` 传成 `onlyDefaultSource` 之外的另一个同型字段、或传成
  空 `Set`，只要 `equals` 也不看 `blockedSources`，全绿。
- 最小补丁建议：`copy-identical` 之后加一个 `copy-preserves-all-fields` case，返回
  `copy(base, base.getInput(), base.getKeyword())` 的 19 个 getter 渲染串用 `|` 拼接，
  与 `base` 的同一拼接串比对，结果写成 `true`。一个 case 覆盖 19 个字段，代价最小。

### G4 — 集合/对象 getter 的引用身份与可变性未观测（建议补）

- 现版覆盖：`getter-tabs` 等只比较 `String.valueOf()` 后的 `[(t, v)]`。
- 缺的证据：发布版 getter 直接返回字段引用（Kotlin `val` 字段，无防御性拷贝）。若重建改成
  `return new ArrayList<>(tabs);` 或 `Collections.unmodifiableList(tabs)`，渲染串完全相同。
- 后果：调用方若对 `getTabs()` 结果做原地修改（`SearchViewModel` 里对 history/suggestions 的
  追加是真实存在的模式），语义从"改到状态"变成"改了个副本"或"抛
  UnsupportedOperationException"。属于真实但低频的差异。
- 最小补丁建议：加 `getter-identity` 一个 case，断言
  `getTabs()==传入tabs && getResults()==传入results && getHistory()==传入history &&
  getSuggestions()==传入suggestions && getBlockedSources()==传入blocked &&
  getTrending()==传入trending`，输出布尔。

### G5 — `hashCode` 只观测了一个整数值（建议补）

- 现版覆盖：`hash-code`（精确整数）+ `hash-code-equal-instances`（两实例相等）。
  期望值由 `expectations()` 里独立的 Python 31 链模型算出（`:193-227`），这一点很好：
  它不是抄 Java 实现，是独立复算。
- 缺的证据：只有一个 fixture 点，而该 fixture 的 `results` 是空 Map。空 Map 的
  `hashCode()` 是 0、`size()` 是 0，所以**任何在空 Map 上取值为 0 的表达式**都不可区分：
  `results.hashCode()`、`results.size()`、字面量 `0` 三者在这个 fixture 上完全同值。
  同理 `blockedSources` 是单元素 `LinkedHashSet`，集合哈希等于元素哈希，所以
  `blockedSources.hashCode()` 与"取首元素哈希"也不可区分。
  （注意：**整条 `results` 项删掉**是能被抓到的——链会从 `31*v+0` 变成 `v`，后续全部移位。
  真正的盲区是"项还在、但算的不是集合哈希"。）
- 后果：`hashCode` 里 `results` 用了错误的聚合方式检不出来。`equals` 看 `results` 而
  `hashCode` 只看 `size()`，会破坏 equals/hashCode 契约（相等对象哈希必等仍成立，但不等对象
  极易同桶），`HashMap` 里桶分布退化。
- 最小补丁建议：加 `hash-code-keyed` 一个 case，用已有的 `keyed` fixture（`results` 有 1 个
  条目）算 hashCode，在 `expectations()` 里用 Python 模型算出对应值。这一条能同时把
  `results` 项与 `SourceSearchEntry` 的 `hashCode` 纳入观测。

### G6 — `copy$default` 掩码语义从未执行（建议补）

- 现版覆盖：`copy$default` 只在 `extract()` 的 `frozenMethodSha256` 里做文本哈希（`:400`），
  结构被冻结，但从不调用。
- 缺的证据：掩码位与参数位的对应关系。发布版 `copy$default` 的第 20 个参数是 `int mask`，
  位 i 置位表示"第 i 个参数取默认（即 `this.<field>`）"。若重建把某个参数的默认值接错，
  文本哈希会变（能抓）；但若 Java 侧 `copy` 的语义正确而 `copy$default` 桥接路径（R8 生成，
  本次冻结不动）与重建后的 `copy` 组合出问题，当前无运行时观测。
- 后果：低。`copy$default` 是冻结字节码，本身不变；风险只在它与重建 `copy` 的**组合**上。
  而 Kotlin 调用方（`SearchViewModel` 的 `state.copy(keyword = ...)`）走的正是这条路径。
- 最小补丁建议：加 `copy-default-keyword-only` 一个 case，通过反射调用
  `copy$default(state, null,null,false,null,0,null,null,null,0,0,0,null,false,null,null,false,false,null,false, <mask>, null)`，
  其中 `<mask>` 只把 keyword 位清零（其余全置 1），断言返回对象的 `keyword == "kw2"` 且其余
  18 个 getter 与 `base` 全同。这是唯一能真正验证"掩码位 = 参数位"的办法。

### G7 — 异常只比类名，不比消息（可记录）

- 现版覆盖：`record()` 记录 `error.getCause().getClass().getName()`（`:98`）。
- 缺的证据：`Intrinsics.checkNotNullParameter` 抛的 NPE 消息形如
  `Parameter specified as non-null is null: method ...SearchUiState.<init>, parameter history`。
  参数名写错（例如 `"histroy"`）或方法名不对，类名仍是 NPE，检不出来。
- 后果：纯诊断信息差异，不影响运行时行为。用户可见的崩溃栈文案会变。
- 结论：可记录，不建议为它加 case——收益是消息字符串，成本是每个 case 的期望值都要带完整
  Kotlin 消息模板，脆且长。

### G8 — `getHasKeyword` 的边界只有空/非空两点（建议补）

- 现版覆盖：`has-keyword-non-empty`（`"kw"` → true）、`has-keyword-empty`（`""` → false）。
- 缺的证据：实现是 `keyword.length() > 0`（`SearchUiState.java:183-184`）。若重建误写成
  `!keyword.isBlank()` 或 `keyword.trim().length() > 0`，那么 `" "`（单个空格）在发布版是
  **true**、在误写版是 **false**。当前两点采样（`"kw"` / `""`）对这个误写完全无感。
- 后果：用户在搜索框敲一个空格时，搜索按钮的可用态会不同。真实且容易发生（"空白算不算
  有输入"是这类代码最常被"顺手优化"的一处）。
- 最小补丁建议：加 `has-keyword-blank` 一个 case，`copy(base, "输入 kw", " ")` 后读
  `getHasKeyword()`，断言 `true`。一个 case 就锁死 `length()>0` 语义。

### G9 — `entryOf` 的键匹配语义只有 3 点（可记录）

- 现版覆盖：命中（identity `==`，`:224-226`）、未命中（null）、null 键（NPE）。
- 缺的证据：`results` 用 `LinkedHashMap`，键为 `String`。发布版 `entryOf` 走
  `Intrinsics.checkNotNullParameter(key, "key")` 后 `results.get(key)`。大小写/前后空格的
  敏感性由 `Map.get` 决定，重建若改成 `getOrDefault` 或忽略大小写遍历，现有 3 点检不出来。
- 后果：低——`entryOf` 的调用方传的都是 `SourceSearchEntry.key` 原值。
- 结论：可记录。

### G10 — `toString` 只比一个完整串（已充分覆盖）

- 现版覆盖：`to-string` 精确比较整串（`:301-305`），`expectations()` 里由 Python 独立拼出。
  分隔符、字段顺序、字段名、"true/false" 渲染全部在串里，`to-string-separator-renamed`
  负样本也证明这条链是活的。
- 结论：不是缺口。唯一残余是"嵌套 `TrendingState.toString` 的实现"由被冻结的
  `TrendingState` 类提供，不在本 owner 重建范围内，合理。

---

## 4. 与 6 个负样本的关系

现版 6 个负样本（`:84-86`、`:311-328`）分别打：`input` getter 换字段、`getHasKeyword` 条件
反转、`hashCode` 乘数 31→32、`toString` 分隔符改名、`equals` 里 input→keyword、`getTrending`
换字段。它们全部落在**已经被 case 覆盖的字段**上，所以能被抓到。

按严重度排序，G1 / G2 / G3 恰好都落在**负样本没有触及的字段与成员**上：

- 没有 `equals-<blockedSources>-differs` 这类 case，也没有"删掉某字段的 equals 分支"的负样本；
- 没有 `copy-null-*` case，也没有"删掉 copy 里某个 checkNotNullParameter"的负样本；
- 没有"copy 漏传某字段"的负样本。

也就是说负样本集合与 case 集合的覆盖边界高度重合，两者一起在同样的 17 个字段上留白。
这是我认为 G1 必须补的核心论据：它不是一个孤立的 case 缺口，而是**case 表与负样本表
同时留白的同一块区域**。

---

## 5. 结论

- 现版门禁在它覆盖到的语义面上是**扎实**的：44 case、176 断言、独立 Python 模型复算
  hashCode/toString（不是抄实现）、6 个真实字节码负样本、三条整体强断言
  （步骤名序 / 两侧 JSON 全等 / 冻结合成方法哈希）。这部分不需要动。
- 缺口集中在 `record()` 的 `String.valueOf()` 折叠与"只扰动 input/keyword"这两处取舍上，
  共 **9 条**（G1–G9；G10 经核对判定为已充分覆盖，不计入缺口），分布是：
  必须补 3 条（G1、G2、G3）、建议补 4 条（G4、G5、G6、G8）、可记录 2 条（G7、G9）。
  三条必须补合计约 28 个新 case，且都只动 `CASE_NAMES` + `expectations()` +
  `StateHarness.main` 的 case 表，不需要改 `compare()` 契约。

缺口 9 条，其中必须补 3 条（G1 equals 字段集合、G2 copy 空值检查、G3 copy 逐字段保真）。

---

## 6. Lead 追加（2026-12-14）：缺口关闭状态

本节的改动全部落在 `host/tests/ui_search_state_check.py` 及其 harness、单测上；评测面（`compare()`
的两字段 + 三条整体强断言）没有放宽，只增加了 case 与负控。

| 缺口 | 状态 | 落地方式 |
|---|---|---|
| G1 `equals` 字段集合 | 已关闭 | 新增 `equals-field-set`：对 17 个非 input/keyword 槽位逐个 `variant(slot)` 扰动后断言 `equals == false`，结果编码成 17 位 `|` 串 |
| G2 `copy` 的 10 个空值检查 | 已关闭 | 新增 `copy-null-fields`：10 个可空槽位逐个置 null 走 `copy`，期望 10 个 `java.lang.NullPointerException` |
| G3 `copy` 逐字段保真 | 已关闭 | 新增 `copy-field-fidelity`：19 个槽位逐个替换后 `copy`，与 fixture 的 19 个 getter 逐位比对，编码成 19×19 的 `0/1` 串 |
| G5 `hashCode` 的集合聚合 | 已关闭 | 新增 `hash-code-keyed`：用单条目的 `keyed` fixture 算 hashCode，期望值由 Python 独立算出的 `SourceSearchEntry` 链 + `Map.hashCode` 异或求和模型给出；负控 `hash-results-field-swapped` 把 `Map.hashCode()` 换成 `size()`，在 keyed 上被检出，在空表 fixture 上不触发（正是原盲区） |
| G8 `getHasKeyword` 空白串 | 已关闭 | 新增 `has-keyword-blank`：`keyword = " "` 期望 `true` |
| G4 集合/对象 getter 的引用身份 | 已关闭 | 新增 `getter-identity`：7 个 getter 与传入 fixture 的 `==` 比对，编码成 7 位 `|` 串 |
| G6 `copy$default` 掩码语义 | 未在本批执行 | `copy$default` 仍是冻结合成方法；掩码位与参数位的运行时对应由 S1-8 偏好回放（`0x5ffff` / `0x3ffff` / `0x7fdff` / `0x7feff` 四组）覆盖，本批不重复 |
| G7 异常消息、G9 `entryOf` 键匹配 | 仍记为已知边界 | 按原结论保留为"可记录"，不加 case；README 的边界一节照录 |

新增 2 个负控到总表（`copy-aggregated-field-swapped`、`equals-history-field-swapped`）后发现
`copy-aggregated-field-swapped` 的锚点在参考实现与重建里都不存在：`copy` 两侧都是"装新实例"而不是
"逐字段写回"，方法体里没有任何 `->aggregated:` 字段引用。该负控的锚点改为打在喂给构造器的参数装载
（`move-object/from16 vN, p7` → `p8`），语义仍是"把 history 顶进 aggregated 槽位"。

最终一轮：`{"status":"PASS","caseCount":50,"assertionCount":200,"negatives":9}`。
