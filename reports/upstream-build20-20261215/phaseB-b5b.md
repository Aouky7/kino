# build.20 阶段 B：B5b 宿主 ApiConfig 配置物化源码接管与双 DEX 回放

更新于 2026-12-18。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录第七批 **B5b：宿主 `ApiConfig` 的配置物化**，即把一份 API/配置 JSON 变成运行期状态的两个方法：`parseJson` 与 `loadDefaultConfig`。这是 B5 拆分的第二块；`parseJson` 是 R8 后 1,756 行 smali 的最大单体。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `ApiConfig` | 2 | `parseJson(String, String)`、`loadDefaultConfig()` |

候选相对参考的规范化对照（门禁 `batchBinding`）：1 个 owner 变化、**2 个**方法正文变化、非目标 owner 逐字节相同。B5 剩下的加载流程（`loadConfig`、`loadJar`×2、`loadJarAsync`、`jarLoader`、`downloadJarAsync`、`fetchConfigAsync`、`readConfigFile`、`replaceCache` 与 `$1`–`$7`、四个回调接口）留到 B5c。

## 2. 源码与接缝

- `b-src20/host-src/java/.../ApiConfig.java` 增至 839 行：新增 `parseJson`（约 230 行）与 `loadDefaultConfig`（约 40 行 + 一段默认配置 JSON 常量），并补齐 5 个字段（`jarCache`、`ijkCodes`、`mDefaultParse`、`myHosts`、`vipParseFlags`，均按参考字段顺序插入，`jarCache` 不写初始化值以免污染已接管的空 `<clinit>`）。
- 新增编译桩：`WebSniffRules`、`VideoParseRuler`、`M3u8`、`OkGoHelper`、`ParseBean`、`LiveSettingItem`、`LiveSettingGroup`、`IJKCode`、`AdBlocker`，并补齐 `DefaultConfig.safeJsonInt/safeJsonStringList`、`JsonElement.getAsInt`、`JsonArray.get` 与 `JsonArray implements Iterable`。
- `tools/b_host20.py` 增加批次 `B5b`，`BATCH_ORDER = ('B4', 'B5a', 'B5b')`；三个批次方法集合两两不交（单测固定），每批仍只 DEX 化 owner。
- 同一个 owner 源码被三个批次共用，构建时按批依次拼接；B5b 拼接前后 `preservedMethodCount = 112`。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B5a 已验收产物 `f01d9757…`（9,284,036 字节） |
| 候选 DEX | 同一 host20 构建加 B5b 的 serial 重建 `7b2d2a93…`（9,283,776 字节） |
| 绑定检查 | 两侧完整反汇编后结构化对照：只有 `ApiConfig` 变化、只有这 2 个方法正文变化 |
| 执行 JAR | 从各自 DEX 切出 `ApiConfig` 与嵌套类型，重新装配 / dex2jar / FrameFix，成为该侧 side JAR；harness 断言 CodeSource |
| 依赖来源 | Gson 来自固定 own 宿主 APK 的库 JAR；`LiveChannelGroup` 来自 phase 2 交付 core20 的 JAR |
| 替身 | `Hawk`、`LOG`、`MD5`、`AdBlocker`、`DefaultConfig`、`WebSniffRules`、`VideoParseRuler`、`OkGoHelper`、`ProxyRule`、`ParseBean`、`LiveSettingGroup`、`LiveSettingItem`、`IJKCode`、`SourceBean`、`SourceViewModel`、`Handler`/`Looper`/`TextUtils`，全部编译进 harness 目录并断言 CodeSource，调用参数进观察字段 |
| 同批冻结方法 | `initLiveSettings`、`getLiveGroupIndex`、`addSuperParse`、`setDefaultParse`、`loadProxyRules`、`clearSpiderCache` 不从源码接管，仍由 side JAR 里的冻结字节码执行，两侧完全相同 |
| 用例 | 16 个，148 条断言，冻结在 `ApiConfigMaterializeHarness` 内（观察值先按 smali 语义人工核对，再固化为 `EXPECTATIONS`） |
| 差分 / 稳定性 / 负控 | 观察逐字段相同；两侧各回放 5 次共 10 份文件逐字节一致；5 项负控 + 未变异单类基线 |
| 无事件流 | 两个方法都不建线程、不发网络、不碰文件系统与 Android ART；`lives` 相关的 `loadLiveApi`（915 行、依赖 Spider/JarLoader）在 fixture 里不触发，因此没有事件流阶段 |

## 4. 用例覆盖

| 入口 | 用例数 | 关键检查 |
| --- | ---: | --- |
| `loadDefaultConfig` | 3 | 首次加载（2 个解码组 × 14 个选项、57 条广告）、`ijk_codec` 命中「软解码」、广告已预填时不再重复添加、重复调用不重建 `ijkCodes` |
| `parseJson`（站点） | 5 | 最小 1 站点、全字段站点（21 个字段 + categories）、`hide` 优先级选首页源、缺 `type` 站点被跳过并记日志、`py_` 前缀强制 `filterable=1` |
| `parseJson`（解析/宿主） | 3 | `parses` 解析 + `addSuperParse` 插入「超级解析」、`parse_default` 命中 P2 时 P2 成为默认且「超级解析」默认位被清除、`hosts` 的 `k=v` 拆分（含格式错误项） |
| `parseJson`（规则/广告/DNS） | 3 | `rules` 的 host/rule、host/filter、hosts/regex、hosts/script 四类登记到 `VideoParseRuler`（含空 regex 列表）、广告去重、`doh` 写入与「同值不重复写」 |
| `parseJson`（直播分支） | 1 | `live_api_url` 与当前 URL 相同仍进入直播分支：`initLiveSettings` 建 7 个分组、`live_group_list` 落 Hawk |

## 5. 门禁结果

| 项 | 结果 |
| --- | --- |
| 用例 / 断言 | 16 / 148 |
| harness 自校验 | 参考 0 失败、候选 0 失败 |
| 差分 | 0 处不同 |
| 稳定性 | 5×2 次回放，10 份观察文件逐字节一致（`8630290d46c25deca9cae7e5d7a6b241a8affa5ed92d1d11c6d3540386e89bcf`） |
| 负控 | 5/5 检出；未变异单类基线与参考回放一致 |
| 绑定 | 1 个 owner / 2 个方法正文变化；非目标 owner 逐字节相同 |
| 输入绑定 | 报告 `sourceHashes` 覆盖 132 个源码/测试输入，与该批次提交时的树一致（0 处不符） |

负控明细：

| 变异 | 位置 | 检出用例 |
| --- | --- | --- |
| `apiconfig-spider-key` | `parseJson` 的 `"spider"` 键 | 13 个 parseJson 用例 |
| `apiconfig-searchable-key` | `parseJson` 的 `"searchable"` 键 | 13 个 parseJson 用例 |
| `apiconfig-parse-default-key` | `parseJson` 的 `"parse_default"` 键 | `parseJson-parses`、`parseJson-parses-default` |
| `apiconfig-ijk-codec-key` | `loadDefaultConfig` 的 `"ijk_codec"` 键 | `loadDefaultConfig-codec-soft` |
| `apiconfig-ijk-options-key` | `loadDefaultConfig` 的 `"options"` 键 | 全部 16 个用例（构造 `ApiConfig` 时就会跑该分支） |

## 6. 可复现性

同一输入（`/tmp/rev-kore-b1a/prep`、`B4+B5a+B5b`）在两个互不相同的目录各构建一次：

| 构建目录 | primary SHA-256 | 字节数 |
| --- | --- | --- |
| `/tmp/rev-kore-b5/build3-out` | `7b2d2a9358ba19b173aed2be51d503b1ff03b4862d3a48bdcd332f753b6959ed` | 9,283,776 |
| `/tmp/rev-kore-b5/build4-out` | 同左 | 同左 |

两次构建的 `host20-build.json`（去掉路径与命令字段）完全相同。secondary DEX 仍是 `9283afb2…`（7,389,224 字节），与 B4/B5a 相同：这三批只改宿主主 DEX 里的 `ApiConfig`。

## 7. 边界与遗留

- `-noverify`：宿主类引用不在 harness classpath 上的 Android/插件类型（如 `android.content.Context`、`JsLoader`），每条实际执行路径仍在运行期解析自己的类。
- `initLiveSettings` 等六个同批冻结方法随 side JAR 执行；它们的行为两侧相同，因此不影响差分结论，但也不在本批源码范围内。
- `parseJson` 的 `lives` 分支只覆盖到「建分组 + 写 Hawk」；真正的 `loadLiveApi`（915 行，依赖 Spider/JarLoader/JsLoader/IPyLoader）不在 fixture 触发，属 B6。
- 未执行 Android/ART、真实 Hawk、真实 Gson 网络、插件装载或 UI。
- 每批报告绑定的是该批次提交时的树；同一 owner 源码继续增长时，早期报告以各自提交为准（B4 → `e339e37`，B5a → `e25f570`）。
- 门禁报告存档：`out/upstream-build20-20261217/phaseB-replay/B5b/apiconfig-materialize-report.json`（`out/` 不入库）。