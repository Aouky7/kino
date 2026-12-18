# build.20 阶段 B：B10 详情 JSON 解析源码接管与双 DEX 回放

更新于 2026-12-18。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录第四批 **B10：详情 JSON 载荷到 `Movie.Video` 的映射**。范围取[阶段 B 类级盘点](<phaseB-inventory.md>)的「详情 JSON 解析」类 `AbsJson$AbsJsonVod`，共 12 个方法。该批全部是纯 JSON 到 bean 的映射，复用现成的双 DEX 回放工具，因此排在宿主配置类（B4–B6）之前先做。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `AbsJson$AbsJsonVod` | 12 | `<init>`、`toXmlVideo`、`applyPlayDetailTargets`、`applyVodFlagEpisodes`、`articleJson`、`jsonText`、`rawText`、`firstPresent`、`firstNonBlank`、`firstString`、`firstArray`、`nonNumericYearText` |

`AbsJson`（外层）与 `Movie`/`Movie.Video` 系列 bean 不在本批写范围；`AbsJson$AbsJsonVod` 的其余字段与非目标类逐字节不变（报告 `batchBinding`：1 个 owner、12 个方法变更、`nonTargetOwnersByteIdentical=true`）。

## 2. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B3 已验收产物 `0e319b4f…`（批次 `B1a+B1b+B2+B3`，838,044 字节） |
| 候选 DEX | B10 源码构建 `26661ac8…`（批次 `B1a+B1b+B2+B3+B10`，837,844 字节） |
| 转换 | 两侧各自完整反汇编、dex2jar、FrameFix `interface-static`（class 49 无 StackMapTable），各自成 JAR |
| 受控执行 | `AbsJson`、`AbsJson$AbsJsonVod` 与 `Movie`/`Movie.Video` 系列 bean 从各自 JAR 加载；Gson 用固定 APK 库 JAR；harness 类从既非参考也非候选的目录加载，并逐一断言 CodeSource |
| 用例 | 61 个，142 条断言，冻结在 `AbsJsonHarness` 内，两侧同一契约判分 |
| 差分 | 每个用例的每个观察字段必须逐字节相同 |
| 稳定性 | 两侧各回放 5 次，10 份观察文件必须逐字节一致 |
| 负控 | 5 项，只改反汇编出来的参考树，不动任一输入 DEX |
| 无事件流 | 被测方法体是纯 JSON 映射：无线程、无 HTTP、无 Android/LiveData/OkGo/Hawk 替身，因此本批没有 `events.main`/`events.pool` 分组，也没有静默期阶段 |

## 3. 用例覆盖

| 入口 | 用例数 | 关键检查 |
| --- | ---: | --- |
| `toXmlVideo` | 18 | 完整 XML 渲染、默认值、年份来源优先级（数字/别名/`vod_year` 后缀/全空）、备注优先级、`type_id` 非法与空、播放地址 `$$$` 拆分边界（空白段、段数不符、from 为空、两端空白）、详情目标 |
| `applyVodFlagEpisodes` | 14 | `sources`/`playSources` 别名、`vodFlags`/`vod_flags`、数组与标量、缺 name、合并已有、选集字段、无 URL 与非对象跳过、非法 JSON、`infoList` 为 null |
| `applyPlayDetailTargets` | 5 | 完整映射、JSON null、优先新别名、首个别名胜出、已有值保留、无 `UrlBean` |
| `firstPresent` | 5 | null 数组、跳过空串、顺序、保留数字、保留 JSON 对象 |
| `articleJson` | 4 | null、纯字符串、JSON 对象 |
| `firstNonBlank` / `jsonText` / `rawText` | 3+3+3 | 全空返回 null、去空白；字符串原样、JSON 渲染；null 与 JSON 输入 |
| `nonNumericYearText` / `firstArray` / `firstString` | 2+2+2 | 数字年份返回空串；第二个候选名命中；空串边界 |

## 4. 门禁结果

| 项 | 结果 |
| --- | --- |
| 用例 / 断言 | 61 / 142 |
| harness 自校验 | 参考 0 失败、候选 0 失败 |
| 差分 | 0 处不同 |
| 稳定性 | 5×2 次回放，10 份观察文件逐字节一致（`f76e42163c3ca01eb8350c2c87074b58829f181dcc925e0115cc81dba63eb5a0`） |
| 负控 | 5/5 各自在指定用例上分歧 |
| 绑定 | 1 个 owner / 12 个方法变更；非目标 owner 逐字节相同 |
| 输入绑定 | 报告 `sourceHashes` 覆盖 9 个源码/测试输入，与提交后的工作树逐一致（0 处不符） |

负控明细：

| 变异 | 位置 | 检出用例 |
| --- | --- | --- |
| `absjson-flag-keys` | `applyVodFlagEpisodes` 的 `"sources"` 键 | `xml-full`、`flags-sources` |
| `absjson-episode-keys` | `applyVodFlagEpisodes` 的 `"episodes"` 键 | `xml-full`、`flags-*` 共 11 例 |
| `absjson-null-placeholder` | `applyPlayDetailTargets` 的空占位 `""` | `detail-json-nulls` |
| `absjson-year-numeric` | `nonNumericYearText` 的空串返回 | `xml-full`、`year-numeric`、`year-alt`、`year-vodYear-suffix`、`nonNumericYearText-numeric` |
| `absjson-play-split` | `toXmlVideo` 的 `"$$$"` 分隔符 | `xml-full`、`play-blank-parts`、`play-length-mismatch`、`play-trimmed`、`detail-full`、`detail-json-nulls` |

首次门禁（`/tmp/rev-kore-b10/gate1`）只跑了差分与稳定性，未带 `--negatives`；补上负控的最终运行在独立目录 `gate2` 重跑，61 用例观察与 `f76e4216…` 稳定性哈希与首次运行相同。

## 5. 替身与桩修正

B10 的方法体引用 Gson 的数组/空值判断与 `Movie.Video` 的载荷字段，原编译桩缺这些成员，本批只补编译期桩（不进 DEX）：

- `b-src20/core-src/compile-stubs/com/google/gson/JsonElement.java`：加 `isJsonArray`、`isJsonNull`
- `b-src20/core-src/compile-stubs/com/google/gson/JsonArray.java`：加 `size`
- `b-src20/core-src/compile-stubs/com/github/tvbox/osc/bean/Movie$Video.java`：加 `contentJson`、`episodeMetaJson`、`playDetailJson` 字段
- `b-src20/core-src/compile-stubs/com/github/tvbox/osc/bean/Movie$Video$UrlBean$UrlInfo$InfoBean.java`：加六参构造器

运行时不需要新替身：映射只依赖两侧 JAR 里的真实 bean 与 Gson。

## 6. 可复现性

同一输入（`/tmp/rev-kore-b1a/prep`、S1 十批、`B1a+B1b+B2+B3+B10`）在两个互不相同的目录各构建一次：

| 构建目录 | SHA-256 | 字节数 |
| --- | --- | --- |
| `/tmp/rev-kore-b10/cand2` | `26661ac8309b0f56006502e331dd56d6537f562615ee4e1b9ef95ab7f9c965d4` | 837,844 |
| `/tmp/rev-kore-b10/cand3` | 同左 | 837,844 |

在当前 `tools/b_core20.py`（已包含 B10 定义）下重建 `B1a+B1b+B2+B3`，仍得到 `0e319b4f…`（838,044 字节），说明新增批次没有改变前序阶段的产物。

## 7. 边界与限制

- 只做受控 JVM 回放：不执行 Android/ART、真实网络、播放器、插件提供方或 UI。
- 本批只改 Core DEX 载荷里的 `AbsJson$AbsJsonVod`；`AbsJson` 外层、`SourceViewModel` 与宿主、UI 均未改动。
- 门禁判据是「与参考字节码行为一致」，不构成新增设备验收。
- `AbsJson` 外层（列表条目解析）与 `SourceViewModel` 其余方法仍在后续批次。

## 8. 证据路径

- 门禁报告：`out/upstream-build20-20261217/phaseB-replay/B10/absjson-report.json`（`out/` 不入库，与既有做法一致）
- 用例 fixture SHA-256：`94b755b256b445c34b2c963163f5880ff5efea4dd0e049768619823b5044bdfc`
- harness 源文件摘要、转换 JAR 摘要、负控与稳定性文件摘要均记录在同一报告的 `sourceHashes`、`replays`、`negativeControls`、`stability` 字段
- 工具自测：`tools/test_core_absjson_check.py`（13 项）