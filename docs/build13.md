# build.13 迁移与独立分发

当前集成目标为官方 `v1.6.0-build.13`，实际 APK 内部版本为 `1.6.0 / 10010`。自有包继续使用 `com.koreplay.ownapp` 与原归档签名。本体、UI、Media3 和 MPV 独立分发，宿主零内嵌插件，启动不播种、不补装。

专项设备验收按用户要求挂起。这里的静态、签名和受控 JVM 结论不代表 Android/ART 启动、Compose 渲染或媒体播放已验收；原始大小非全屏字幕问题保持暂停。

## 当前构建入口

在仓库根目录使用同一个 [build.py](<../tools/build.py>)：

```bash
python3 -B tools/build.py check release13
python3 -B tools/build.py build release13 \
  --work /tmp/rev-kore-release13-new \
  --out out/build13/new
```

工作目录和产物目录都必须是全新、互不嵌套的路径。构建会重新认证输入、从当前可编辑接管模块编译宿主、三方合并 core/UI、完整反汇编回读，再重封载荷并签名。`host`、`ui`、`mpv` 和 `all` 继续作为原 Hotfix2/UI1.0.26/MPV1.0.9 的工程复现目标；当前新版成套构建选择 `release13`。

[固定输入清单](<../tools/build-inputs.json>)锁定官方 APK/UI/Media3、Own 对照输入、原始 RAR 和七个保持原样的插件提供方的摘要，同时锁定已配置工具链。九套回归每轮重新运行，独立报告绑定本轮实际 DEX。[E1](<source-e1.md>)已贯通顶层 `--config`、回归器及九套测试，并校验前后消费的真实路径与摘要。所有输入摘要保持固定。签名材料继续从归档读取，不进入源码快照或交付材料。

## 复现前提与已知限制

完整重建已在本轮配置环境中通过；新克隆还需恢复固定二进制、工具链与签名归档。可从[路径示例](<local-paths.example.json>)建立本机配置。

1. **路径配置已由 E1 贯通。** 当前[构建后端](<../tools/build_release13.py>)将最终解析路径写入持久配置，传给[回归器](<../tools/regress_host13.py>)及全部九套测试；实际消费路径和摘要在前后、报告与续跑时复核。默认路径及非默认位置各 fresh 九套 651 场景 / 3858 断言通过，非默认位置完整重封、签名和回读通过，见[E1 结果](<source-e1.md>)。替代位置仍在原 proot 环境；跨机器恢复另属 E3。
2. **历史 build.13 基线曾有 124 项工具测试与生成夹具依赖。** E2 已把自包含语义测试与真实装配/回读检查分离；当前源码可由明确入口生成 roundtrip 夹具，当前 checkout pair 通过，primary 11/11、secondary 37/37 owner 完整回读，负向 mutation 被门禁拒绝。历史反编译树仍留在 Git 外；新克隆按 E2 入口准备真实装配材料。

3. **单独恢复 `tools/baselines/` 下的 Core 参考 DEX。** 前三份见[恢复记录](<../reports/source-s1-8-20261213/frozen-baseline-restore.json>)。S1-10 至 S1-12 又增加三份，S1-13 增加 `core-vodinfo-s1.dex`（取 [S1-12 最终 Core](<../reports/source-s1-12-20261214/release13-s1-12e-binding.json>) 原字节），S1-14 增加 `core-playabledetail-s1.dex`（取 [S1-13 最终 Core](<../reports/source-s1-13-20261215/release13-s1-13c-binding.json>) 原字节）。八份 DEX 在 Git 外，`history-s1-canonical.json` 随 Git 提供。按 [E3 清单](<source-e3-recovery.md>)准备文件，对照 [Core 构建器](<../tools/patch_core13.py#L274-L301>)核验八项摘要。顶层 `check release13` 未覆盖这些文件。

上述 E2 夹具限制已完成拆分；release13-final-3 统一门禁承接 173 项历史工具测试，fresh 宿主九套实际回归为 651 场景 / 3858 断言，收藏 70/104、历史 41/792、SourceBean 62/62、源配置 23 项检查均通过。S1-3 生产源码、报告与实际 DEX 绑定见[本批归档](<../reports/source-s1-20261210/README.md>)；历史 build.13 的 124 项结果仍作为旧基线保留。

## 接管范围

| 层 | 本轮处理 |
| --- | --- |
| 宿主 | 十一个 Java 模块及 Screen 五个完整 raw Smali 类从当前源码进入新版两份 DEX；保留官方类分区、公开 ABI、MobileApp 与 VideoView 实现；更新 Bootstrap/ReleaseIntegrity 的 10010 版本约束 |
| Core | 在新版 510 类基础上迁入播放器和直播路由的六个 Own 方法。已接管收藏、历史、`SourceBean`、`getSearch`、`getDetailFallbackSearch`、搜索回调与 JSON/XML 解析，以及 `AppDataManager`、`HistoryHelper`、`RoomDataManger` 的指定方法。最终 Core 共 512 类，详见[源码交接](<HANDOFF.md#2-已完成基线>)。 |
| UI | 保留新版 8834 类中的预告片、评分、主题和播放变化，迁入三十个 Own helper 及 MPV 设置，保留两条全屏进度条渲染路径。已接管 `ApiLine`、`ApiLineCodec`、`ApiLineStore`、两个源配置委派方法、可见源过滤、`SearchViewModel` 的 15 个方法与 `SearchUiState` 的 26 个方法。[其余固定实现](<HANDOFF.md#仍依赖固定实现的部分>)分开记录。 |
| 旧扩展兼容 | 新版 WindowLayout 多出 boolean 参数，为旧追剧插件补两个旧签名入口，以 false 转发新版方法；新版方法本身保持 |
| Media3 | 采用 build.13 配套新版实际 DEX 与全部资源，补足旧版缺少的七个预告片缓存声明；UI 新增的第八项 first-frame 接口旧版已具备 |
| MPV | 1.0.9 容器逐字节保持，不重新编译 native，不改变既有本地续播实现 |

这仍是部分源码接管与定向迁移工程；官方完整 Kotlin/Compose Gradle 工程及全部 native 源码尚未恢复。

## 封包门禁

- APK 以官方 build.13 全量资源为基底，仅重写包身份及已审阅载荷/DEX/清单；655 个 res 成员、五个 Inter 字体及其资源 ID 保留。
- UI 以认证的新 28 成员明文 ZIP 为基底，只换 DEX，其余 27 项保持，包括 Inter 许可、评分标记图和新版 Emby 主题。Media3 全部 10 项载荷成员保持。
- exports 来自实际最终 DEX，另外产生同一真实成员的反射标志位格式别名；不合并旧清单中的失效符号。两个 `$r8$clinit` 实际为 4121，合同 25 来自去除 synthetic 的既有反射格式。
- 检查最终 host/core/UI/Media3/MPV 的跨提供方实际成员和继承关系，以及所有十个插件的声明合同。DEX 门禁对 Android boot classpath 及其继承 API 留有明确边界，未将其当作设备运行结果。
- 自有 RSA、AES-GCM、成员摘要、APK v2/v3、zipalign 及最终解密回读通过后才发布产物。

## 每轮实际 DEX 的九套回归

实际候选 DEX 未打测试补丁。九套测试比较兼容、发现/目录、安装器、运行入口、Bootstrap、管理状态、下载器、模型和 Screen，共 651 场景 / 3858 断言，45 个目标类验证真实来源。

Bootstrap 原 10009 输入在新 10010 宿主的版本分支发生预期差异：原失败观察保留，再以正确签名的 10010 夹具完整回放，并单独比较两侧对 10009/10010 的四个接受/拒绝分支。该适配不修改候选 DEX。

统一 `release13` 入口会在每次完整重建后，直接对本轮主/次 DEX 重新执行九套测试，再签包；不复用旧候选观察。回归器从本轮 `PASS`、`10010`、`com.koreplay.ownapp` 的宿主构建报告绑定两份实际 DEX 摘要，逐套核对真实类来源与冻结测试源码。显式断点续跑仅在输入、工具、完整源码摘要、构建报告和已消费依赖全部相同时保留已完成结果。受控 JVM 仍采用固定 Hotfix2 的公共依赖和已记录的 DEX-to-JVM 修复，因此不代表整个新版 Android 依赖图或实际渲染已动态验证。

## 使用与回退

按[分发约定](<distribution.md>)分别放置本体与插件。使用新版需要配套 Own UI1.0.27 与 Media3 1.0.7；MPV 保持1.0.9，其余插件保留原自有版本。官方原签插件与 Own 使用不同身份和密钥，不混用。

导入 UI 和 Media3 应成套安排，完成后再重开。版本由10009升到10010，旧宿主降级受 Android 安装版本规则约束；保留当前数据与备份，沿用[回滚说明](<rollback.md>)，不通过卸载清数据验证回退。本轮构建与交付不自动安装、不导入用户已装插件。

本轮 S1-3 完整重建、fresh 九套回归、收藏/历史/SourceBean/源配置差分、独立签名封包及容器回读均已通过。最终 APK 和 10 个独立插件已分别交付到[本体目录](/sdcard/Download/DSH-Go/kore/)与[插件目录](/sdcard/Download/DSH-Go/kore插件/)；本批 core SHA `586b2818813f2dfff6cab66f41a2ec4ea94c5d7a42c322a7541e59cbaa01cc74`、UI SHA `dc87ceb90e92b8e213b16e535260be83bf2ae85eb61713b252e793c714d982eb`。SourceBean 62/62、源配置 23 项、宿主 651/3858、收藏 70/104、历史 41/792 及交付摘要见[S1-3 归档](<../reports/source-s1-20261210/README.md>)。S1-4 搜索盘点与边界见[搜索设计](<source-search-20261211.md>)；S1-4b 至 S1-14 的搜索、数据库生命周期、历史/线路工具、收藏/历史门面、`VodInfo` 剧集转换与 `hasPlayableDetail` 可播详情判断源码化已完成，最新工程候选（`release13-s1-14d`、APK `fadf0017…`、core DEX `11b486ad…`、UI DEX `f75dbdd0…`）见 [LATEST.json](<../LATEST.json>) 与 [S1-14 记录](<../reports/source-s1-14-20261215/README.md>)。未自动安装或执行设备测试。

`release13` 每轮重建后运行的整套门禁现已扩到 16 项（宿主九套 + core 收藏/历史/SourceBean/AppData/HistoryHelper/RoomDataManger/搜索源/剧集 `VodInfo`/可播详情 + UI 线路/可见来源/搜索调度/历史/聚合/偏好/状态），S1-14 一轮为 651/3858、70/104、41、62/62、12/77、16/175、17/67、51/222、48/869、33/198、23 项、3/24、75/840、10/120、13/870、16/288、50/200 全部 PASS，工具单测 463 项 OK。冻结参考 DEX 已移出会被清理的 `out/`，改放 `tools/baselines/` 并在 `patch_core13.py` 里以 SHA 钉住，恢复过程见[S1-8 记录](<../reports/source-s1-8-20261213/README.md>)，S1-10 新增 AppData 基线 `2ccace53…`、S1-11 HistoryHelper `3abcd9c6…`、S1-12 RoomDataManger `3e95f2cc…`、S1-13 `core-vodinfo-s1.dex`（`9bcf0a3f…`）、S1-14 `core-playabledetail-s1.dex`（`43dadb8c…`）。S1-13 候选 `release13-s1-13c` 保留为历史基线；当前工程候选为 [release13-s1-14d](<../reports/source-s1-14-20261215/release13-s1-14d-binding.json>)。
