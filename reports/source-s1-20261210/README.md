# S1-3：SourceBean 与源配置源码归档

2026-12-11。本批生产代码基线为提交 [`8c1dc6f`](https://github.com/Aouky7/kore-own/commit/8c1dc6f339c2b8181893afd940fb506400088187)，在 S1-2 历史记录闭环之上接管 SourceBean 与 API 源配置读写。完整构建材料保留在本地 [`out/source-s1-config-20261210/release13-final-3/`](<../../out/source-s1-config-20261210/release13-final-3/>)；本目录保存可入库的摘要与绑定关系。

**归档边界：** 已核对 `8c1dc6f` tree 包含生产源码/构建/测试变更，但不包含当前 `reports/source-s1-20261210/` 两个摘要文件；本报告与路线图同步在当前工作树形成，尚未进入新的 Git commit。本报告不把本地 `out/` 产物当作 Git 已跟踪文件。

## 本批生产范围

- Core 完整 owner：[`SourceBean.java`](<../../core-src/java/com/github/tvbox/osc/bean/SourceBean.java>)。
- 源配置纯 Java owner：[`ApiLine.java`](<../../source-config/java/com/koreplay/sourceconfig/ApiLine.java>)、[`ApiLineCodec.java`](<../../source-config/java/com/koreplay/sourceconfig/ApiLineCodec.java>)。
- UI 存储 owner：[`ApiLineStore.java`](<../../ui-src/java/com/github/tvbox/osc/mobile/data/ApiLineStore.java>)。
- `ApiConfigViewModel` 仅将 `readLines()` 与 `writeLines(Function1)` 委托到新 Store；原 reference 的内联偏好实现仍保留。
- 持久化键保持 `api_line_list`；列表解析、增改、删除、移动、合并和 SourceBean 的字段访问/超时/搜索标志行为均有专项检查。

## 绑定结果

| 检查 | 实际结果 |
| --- | --- |
| release13 构建 | PASS；宿主 `1.6.0 / 10010`，UI `1.0.27`，Media3 `1.0.7`，MPV `1.0.9` |
| SourceBean 实际 DEX 回放 | PASS；62 场景 / 62 步骤；6 个负控全部检出 |
| 源配置实际 UI DEX 回放 | PASS；23 项行为检查；5 个负控全部检出 |
| 宿主九套实际 DEX 回归 | PASS；651 场景 / 3,858 断言 |
| 收藏回归 | PASS；70 场景 / 104 步骤；5 个负控 |
| 历史回归 | PASS；41 个 fixture/侧、82 次双侧执行、792 个 oracle 断言合计（396/侧）；6 个负控 |
| 工具测试 | 沿用 S1-2 验证记录：173 / 173 PASS（2026-12-09；未覆盖 S1-3 新增/更新工具测试）。[测试日志](<../../out/source-s1-history-20261209/verification/tool-tests-current.log>)、[测试记录](<../../out/source-s1-history-20261209/verification/tool-tests-current.json>) |
| APK | 17,139,814 bytes；SHA-256 `823885ec33bb305912cea48ca6f122ac81e65b3a27163c5a6e8abbba276b9c3e` |
| Core DEX | SHA-256 `586b2818813f2dfff6cab66f41a2ec4ea94c5d7a42c322a7541e59cbaa01cc74` |
| UI DEX | SHA-256 `dc87ceb90e92b8e213b16e535260be83bf2ae85eb61713b252e793c714d982eb` |
| 签名与对齐 | APK v2/v3、zipalign、认证容器回读 PASS |

详细机器摘要见 [`validation.json`](<validation.json>)；源码输入和 DEX 绑定见 [`out/.../reports/core13.json`](<../../out/source-s1-config-20261210/release13-final-3/release13/reports/core13.json>)、[`out/.../reports/ui13.json`](<../../out/source-s1-config-20261210/release13-final-3/release13/reports/ui13.json>) 和 [`build-record.json`](<../../out/source-s1-config-20261210/release13-final-3/build-record.json>)。

## 验证边界

专项回放使用实际候选 DEX 转换后的完整目标类、JVM、内存 Hawk 替身和纯 codec；核心数据回放使用 SQLite SQL-contract probe。未执行 Android/ART、真实 Room DAO_Impl、Compose 渲染、真实网络、Spider 插件、JNI、设备安装或用户数据库。上述 PASS 只证明本批已覆盖的源码行为、结构门禁、实际 DEX 来源和封包绑定。

本批构建开始时间早于生产代码提交 `8c1dc6f`；审查逐项核对了 `reports/core13.json` 的 25 项与 `reports/ui13.json` 的 10 项源码摘要和该提交的文件内容，结果一致。后续构建记录应直接写入 Git commit，减少追溯歧义。

## 下一批

S1-4 搜索入口、调用点、模型、存储、外部依赖和类级回归设计已完成，见 [`docs/source-search-20261211.md`](<../../docs/source-search-20261211.md>)。当前工作树的 S1-4a `SourceVisibilityKt.visibleSources` 有部分源码/构建接线，但测试、actual UI DEX runner 和 release13 gate 未完成；不计为已验证模块。之后实施 Core `SourceViewModel.getSearch` 及必要 callback/provider 闭包，SearchViewModel 调度/聚合仍另批。
