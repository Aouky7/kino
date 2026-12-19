# build.20 阶段 B：B7f UI `SearchViewModel` 三个趋势榜单取数体源码接管

更新于 2026-12-19。按[源码化总计划](<../../docs/source-master-plan.md>)阶段 B 分批施工，本文记录 **B7f**——把 [B7e](<phaseB-b7e.md>) 分发的三个榜单取数方法（豆瓣 / 聚好看 / 夸克）从源码接管，并退役 Quark 取数体里那个 R8 合成 `Function1` 查询转换器。

## 1. 批次范围

| Owner | 方法数 | 方法 |
| --- | ---: | --- |
| `SearchViewModel` | 3 | `fetchDoubanTrending(I)`、`fetchKomectTrending(I)`、`fetchQuarkTrending(I)` |

| 退役（R8 合成 Function1） | 新增（具名） | 用途 |
| --- | --- | --- |
| `$$ExternalSynthetic$kp$dba9f0db…` | `SearchViewModel$JsonErrors` | 前者是 Quark 查询串的 `Map.Entry → "k=v"` 变换器（源码改为直接拼接，不再需要）；后者是把 org.json 的受检 `JSONException` 原样重抛的助手（保持上游「异常向上抛」的形态，且不给方法加 `Throws` 注解） |

## 2. 源码语义

| 方法 | 分类映射 | 端点与请求 | 解析 |
| --- | --- | --- | --- |
| `fetchDoubanTrending` | 1→`movie_showing`、2→`tv_hot`、3→`tv_variety_show`，其它→空表 | GET `m.douban.com/rexxar/api/v2/subject_collection/{collection}/items?start=0&count=20`，`Referer: https://movie.douban.com`，桌面 UA | `subject_collection_items[]`；`title` 空则跳过；`rating.value/count`；封面 `cover.url → pic.large → pic.normal → ""`；`pv = value>0 ? "豆瓣 "+trimZeros(value) : formatStat("热度",count)`；`comment=card_subtitle`；`upinfo=分类标签+"热榜"` |
| `fetchKomectTrending` | 1 电影、2 电视剧、3 综艺、4 少儿，其它→空表 | POST `msi.nsoap.komect.com/msi/cbiz/dp/contentInfo/homePage/list`，body 含 `openId/provCode/licensedParty/deviceType/contentTypeIndexs[{contentType,pageNum=1,pageSize=20}]`，头 `auth/Origin/Referer/channelId`，Android UA | `recode==1`；`data.items[0].contentInfoList[]`；`dpContentName` 空则跳过；`dpContentPicUrl`；`pv=formatStat("播放", dpPlayCount)`；`comment=dpContentShortDesc`；`upinfo=分类标签+"热榜"` |
| `fetchQuarkTrending` | 1 电影、2 电视剧、3 综艺，其它→空表 | GET `quark.sm.cn/api/rest?` + `LinkedHashMap` 参数（`method=yingshi_list.getData`、`q=default`、`hit=20`、`fi_channel`、`vendor=100002`、`belong=other`、`start=1`、`fi_rank_type=最新`、`fi_cate/fi_area/fi_year=全部`、`second_tag=true`、`_=当前毫秒`），参数按插入顺序 `key=urlEncode(value)` 用 `&` 拼接 | `item[]`；`title` 空则跳过；`src`；`pv=formatStat("热度", hot_score)`；`comment=episode_count`；`upinfo=分类标签+"热榜"` |

细节：`fetchKomectTrending` 的 `contentType` 用「电视剧」，而 `trendingCategoryLabel` 返回「剧集」（上游如此，本批照抄）；豆瓣的 `value>0` 用 `Double.compare(value,0.0)>0`，与 Kotlin 对 `NaN` 的「大于」语义一致；`org.json` 的受检异常经 `JsonErrors` 原样重抛。

新增编译桩：`SearchViewModelKt`（`httpGetJson`/`httpPostJson`/`urlEncode`）、`MapsKt__MapsJVMKt`、`TrendingItem`，并给 `MapsKt__MapsKt` 补 `linkedMapOf(Pair[])`。

## 3. 回放门禁设计

| 项 | 内容 |
| --- | --- |
| 参考 DEX | B7e 已验收产物 `cc398565…` |
| 候选 DEX | 加 `B7f` 的 `d364a063…` |
| 绑定检查 | 参考侧带 1 个退役类（Quark 变换器）、候选侧带 1 个新增类（`JsonErrors`）；公共 17 个 owner 里只有 `SearchViewModel` 变化 |
| 替身 | `SearchViewModelKt` 桩替换 HTTP（记录 GET/POST 的 URL 与 body，可切换抛错）、`urlEncode` 用真实 `URLEncoder`；**org.json 为真实实现**；`MapsKt__MapsJVMKt`/`MapsKt__MapsKt`/`CollectionsKt___CollectionsKt`（含 `linkedMapOf` 与 `joinToString$default` 的**正确掩码位**）等公开门面桩 |
| 用例 | 22 例：豆瓣 7（3 条、80 条截断、封面回退、无 rating、空载荷、非法分类、HTTP 失败）、聚好看 6（3 条、recode≠1、无 items、空标题、非法分类、HTTP 失败）、夸克 5（3 条、空标题、无 item、非法分类、HTTP 失败）、分发 4（三榜各一 + 空） |
| 观察项 | 返回条目（标题/封面/pv/comment/upinfo）、请求 URL 与 POST body、异常 |
| 负控 | 6 个 smali 变异：豆瓣 collection 名、豆瓣「豆瓣 」前缀、聚好看 pageSize 20→21、聚好看「播放」前缀、夸克 `method` 参数、夸克 `episode_count` 键，全部检出 |

## 4. 结果

- 构建登记件 `out/upstream-build20-20261217/phaseB-ui/B7f/ui20-build.json`：`status=PASS`、13 批累积、`missingDeclarations=[]`；`retiredDeclarations` 33 行（B7c 3 类 + B7e 3 类 + B7f 1 类）；保留计数 42,405 个非目标上游方法逐字节不变、目标方法 105 个、退役类方法 14 个；`classCounts.candidate=9,278`。
- **可复现**：独立装配路径（B7e 反汇编 → B7f staging → 单独 smali 装配）产出与正式管线**逐字节相同**的 `d364a063…`。
- 回放门禁 `out/upstream-build20-20261217/phaseB-replay/B7f/board-fetchers-report.json`：`status=PASS`，22 用例 0 差异，6 负控全检出。
- 官方 DEX：`classes.dex d364a063…`（9,753,908 字节）。
- 单测：`test_patch_ui20` 18 项、`test_patch_ui13` 22 项、`test_build_release20`、`test_package_build20` 通过。

## 5. 已知限制

- HTTP 是替身（不联网），`org.json` 为真实实现；解析路径已按三类载荷逐一覆盖。
- 夸克 URL 的 `_=<毫秒>` 参数在记录时归一化为 `<millis>`，因此比较的是参数顺序与编码，不是毫秒值本身。
- view model 仍用 `Unsafe` 分配跳过构造。
- 不涉及设备、ART、真实网络或 Compose 渲染。

## 6. 对 B7 的推进

B7 的榜单链路（分发 + 三个取数体）至此全部源码化。剩余一组是**续体类方法**（`beginSearch`、`resumeSearch`、`onInput`、`loadTrending`、`request`、`runSource`、`fetchSuggestions`、`fetchSourceItems`、`quickSearch`、`fetchIqiyiSuggestions`、`fetchTencentSuggestions` 等），需要在编译桩里镜像这些内部类并让编译期 owner 检查放行。