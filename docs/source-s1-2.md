# S1-2：历史 JSON 与播放位置源码接管

更新：2026-12-09。状态：**S1-2 完成；fresh release13 构建、回归、认证回读与独立交付均通过。**

本页以下 `out/` 链接指本地完整原始材料；GitHub 上直接查看[精简验证归档](<../reports/source-s1-20261209/README.md>)、[最终容器核验](<../reports/source-s1-20261209/final-container-verification.json>)与[验证及交付摘要](<../reports/source-s1-20261209/validation.json>)。本次代码提交为 `66b4933`；对应构建绑定的 382 份代码输入摘要在归档中保存。

本批在 S1-1 收藏基线之上恢复历史 JSON 读写实现，保持当前续播和数据合同。实际生产目标为 [VodRecord](<../core-src/java/com/github/tvbox/osc/cache/VodRecord.java>)、[VodHistoryStore](<../core-src/java/com/github/tvbox/osc/cache/VodHistoryStore.java>) 两个完整 Java owner，以及 `RoomDataManger` 的三个静态转发方法：`getVodInfo`、`saveHistory`、`removeSameNameVodRecords`。

## 接管与保持

- 既有 core 511 类中只允许 `VodRecord` 与 `RoomDataManger` 变化，新增 `VodHistoryStore` 后为 512 类。509 个非目标类完整保持，facade 另有 12 个方法保持；完整 `RoomDataManger` 不计为源码恢复。
- S1-1 收藏的两个源码 owner、四个 wrapper 继续保留；累计 core 完整源码 owner 为四个。
- 原 `insertVodRecord` 事务入口、Runnable/synthetic、Gson exclusion strategy 与 TypeToken nested 类保留；生产 Store 复用真实 helper。
- 保留 Room v2、identity `ba4eefe4bec99210a4f9ed7c2bbec73e`、六字段历史表、三键唯一索引、`INSERT OR REPLACE`、SQL NULL 以及原 JSON 格式。
- 按 `apiUrl/sourceKey/vodId` 复用原 id，`history_merge` 开关、trim 同名清理、单行 JSON/删除异常继续处理以及查询异常向外传播均按原行为复现。
- `playPosition`、`totalDuration`、播放选集与 watchedEpisode 等字段仍位于完整 `VodInfo` JSON。播放器位置缓存 `CacheManager`、`PlayerSession`、`PlaybackPrefs`、MPV/JNI 与 UI 都保持固定实现。

范围及原行为依据见[实际 DEX 依赖盘点](<../out/source-s1-history-20261209/analysis/s1-2-history-position-scope.md>)和[验证设计](<../out/source-s1-history-20261209/verification/history-verification-design.md>)。

## 已完成的验证

| 检查 | 当前实际结果 | 证据 |
| --- | --- | --- |
| 自包含工具测试 | 173 / 173 PASS | [测试日志](<../out/source-s1-history-20261209/verification/tool-tests-current.log>)、[源码与 JDK 绑定](<../out/source-s1-history-20261209/verification/tool-tests-current.json>) |
| S1-1 reference 对自身校准 | CALIBRATION，41 场景 / 41 步骤 / 792 断言；六项负控均检出 | [校准报告](<../out/source-s1-history-20261209/verification/history-calibration-lead-3.json>) |
| S1-2 候选历史回放 | PASS，41 场景 / 41 步骤 / 792 断言；六项负控均检出 | [候选历史报告](<../out/source-s1-history-20261209/verification/history-candidate-lead-1.json>) |
| S1-2 候选收藏回放 | PASS，70 场景 / 104 步骤；五项负控检出 | [候选收藏报告](<../out/source-s1-history-20261209/verification/collection-candidate-2.json>) |
| Fresh release13 宿主九套回归 | PASS，651 场景 / 3,858 断言 | [最终 DEX 回归](<../out/source-s1-history-20261209/release13-final-1/release13/reports/actual-dex-regression.json>) |
| Fresh release13 收藏回归 | PASS，70 场景 / 104 步骤；五项负控检出 | [封包绑定收藏报告](<../out/source-s1-history-20261209/release13-final-1/release13/reports/actual-core-regression.json>) |
| Fresh release13 历史回归 | PASS，41 场景 / 792 断言；六项负控检出 | [封包绑定历史报告](<../out/source-s1-history-20261209/release13-final-1/release13/reports/actual-history-regression.json>) |
| 最终封包与同字节来源 | PASS；APK v2/v3 签名与 zipalign；解密 core 与所有回归 SHA 相同 | [容器核验](<../out/source-s1-history-20261209/release13-final-1/release13/final-container-verification.json>)、[构建记录](<../out/source-s1-history-20261209/release13-final-1/build-record.json>) |

历史验证直接从两份实际 core DEX 选取完整目标类及模型闭包，转换后执行；目标业务不从 Java 重编，也不裁剪类。Gson 使用锁定宿主 secondary DEX 的实际实现。Hawk、AppDataBase、RoomDatabase、TextUtils 与 DAO/SQLite 是显式测试 adapter。每个场景使用独立 classloader、全新合成库，并核对 CodeSource、目标类字节与 adapter 没有覆盖目标类。

独立 oracle 与双侧差分共同检查事件、返回值、异常、完整历史 JSON 和非目标表/identity/schema。六项负控对冻结 reference Smali 实际修改，再组装 DEX、转换、执行，分别覆盖丢失位置、忽略合并开关、三键混用、同名删除遗漏、JSON 异常逸出、NULL 转空串。插入时间先按实际调用时间窗验证，再仅归一化已观测时间。

先前校准的 ordering 与 SQL 原文不匹配失败记录保留；当前桥接使用实际 DAO 原文，包括查询中 `sourceKey/vodId` 的反引号。工具测试首轮两项因外层 Java 缺少 `libjli.so` 搜索路径失败，补齐锁定 JDK 的 `JAVA_HOME/PATH/LD_LIBRARY_PATH` 后 173 项通过；生产源码未因此修改。

**已知覆盖限制（P2，非当前候选缺陷）：** 独立 oracle 的 `getVodInfo` 返回投影检查 id/name 与续播字段，但没有逐字段比较所有一般 `VodInfo` 元数据（例如 `pic`、`playerCfg`、`reverseSort`、`tid`、`year`）。其中 `pic` 也未出现在 Java harness 的双侧返回视图，因此若候选在解析后单独清空 `pic`，当前 oracle 和 reference/candidate 差分都会漏检。`seriesMap/seriesFlags` 不在 oracle 投影，但 Java harness 双侧视图已记录，因此不属于同一双侧漏检。当前目标实现直接返回 Gson 解析出的对象，审查未发现上述字段变更；这项检查仍未证明每个一般返回字段逐一一致。后续扩展应以完整 `VodInfo` 普通实例字段补齐 oracle/view 和含非默认值的 GET fixture，并重新生成绑定该测试源码的候选/发布报告。

## 输入、来源与构建

- 独立 candidate-2 DEX 为 `7f9bb33351926a78c4dfaf6a0ec39ac84524184d523cbb8832e3f648954af887`；fresh release 最终 core DEX 为 `a6e1c2d6877cf711adcc4374e8600cffe4ef737a42f7881c53fb31c817eb2051`，最终值贯穿 source build、collection/history candidate、package record 与 signed APK 解密回读。
- fresh release 应用 SHA-256 为 `acbee40fbe8ceecf4a0c5189cf719a3b3a042516beb215f1789544b60479738d`。更新插件 UI 1.0.27 SHA `4143ccdd5163b82f1027292a7e52e9c0b1b55316764a5f24f55913c616aa0908`、Media3 1.0.7 SHA `1b9475f91ff11c54bff454f06bc02271523f47f494ed5efe19346b020dd71634`；MPV 1.0.9 保持原 SHA `853eb5075f8d4cb4db211e2e4ef73110ad092eaf96d04f785f9fbbfd51f78401`。
- 所有 10 个独立插件 ID 均通过容器签名、payload 摘要与解密核验。APK、三个更新插件和七个原样提供方插件按本体/插件分离路径交付；逐文件路径、ID、版本、长度及 SHA 见[交付核验记录](<../out/source-s1-history-20261209/release13-final-1/delivery-verification.json>)。

统一入口仍为：

```bash
python3 -B tools/build.py check release13
python3 -B tools/build.py build release13 \
  --work /tmp/rev-kore-s1-history-release-final-1 \
  --out out/source-s1-history-20261209/release13-final-1
```

当前手机 Ubuntu 环境执行工具测试与构建时使用锁定 JDK，并将其 `lib` 与 `lib/server` 加入 `LD_LIBRARY_PATH`。输入与工具身份仍由原清单验证。

## 交付与实际边界

最终本体继续使用 `com.koreplay.ownapp`、自有归档签名和 `1.6.0 / 10010`；插件合同沿用 UI 1.0.27、Media3 1.0.7、MPV 1.0.9。本体和插件已经按[分发约定](<distribution.md>)分别交付：APK 位于 `/sdcard/Download/DSH-Go/kore/`，10 个按 ID 去重的插件位于 `/sdcard/Download/DSH-Go/kore插件/`；逐文件摘要见[交付核验](<../out/source-s1-history-20261209/release13-final-1/delivery-verification.json>)。未自动安装或导入插件。

Android ART、真实 Android Room DAO_Impl、LiveData/Flow/Compose、JNI 装载、真实播放与用户数据库均未执行；专项实机验收和原始大小非全屏字幕继续挂起。所有库均为一次性合成数据。本批不自动安装、导入插件、提交或推送。
