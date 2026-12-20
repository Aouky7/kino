# Kore Own 源码化总计划

更新于 2026-12-20。本文是源码化工作的唯一总计划：目标、完成标准、阶段顺序、每阶段门禁和当前状态。逐批证据在 `reports/source-s1-*/`，交接入口见 [HANDOFF.md](<HANDOFF.md>)，build.13 时代的批次细则见 [source-roadmap.md](<source-roadmap.md>)。两者与本文冲突时，以本文的阶段与顺序为准；已完成批次的记录不因本文更新而改写。

## 1. 目标与不变量

目标：保持现有使用行为，把固定业务实现逐模块替换为可编辑、可编译并进入正式产物的源码，构建可复现。

不变量（任何阶段都不改）：

- 包名 `com.koreplay.ownapp`、自有签名、用户数据格式与位置、插件稳定编号。
- 本体与插件独立分发；宿主零内嵌插件、启动不播种；构建与验证不自动安装、提交或推送。
- 静态检查与受控 JVM 回放不宣称为 Android/ART、Compose 渲染、真实网络、播放或设备验收。

## 2. 完成标准与门禁

一个模块计为完成，须同时具备四条（与[路线图](<source-roadmap.md#如何认定源码化完成>)一致）：

1. **可编辑实现**：目标范围明确，源码是生产构建的实际输入。
2. **进入真实产物**：记录编译、目标分发件和最终 DEX/库来源；区分导出文本、定向补丁和完整类接管。
3. **行为与数据兼容**：核对 Interface、调用点、成功/失败路径、数据格式和非目标内容。
4. **可复现证据**：源码摘要、产物摘要、命令和回归结果绑定到同一批次；既有基线单独保留。

每批必须通过的门禁（数值以当轮构建报告为准）：

- 九套宿主实际 DEX 回归全 PASS（build.20 第一阶段基线：871 场景 / 14801 断言）。
- 受影响 Core/UI 的双 DEX 差分回放与负控全部检出；非目标类规范化对照不变。
- 源码冻结清单；封包 v2/v3 签名、zipalign、认证回读；独立只读核验。
- 失败记录保留，不把校准或失败改标为通过。

## 3. 当前状态（2026-12-20）

| 项 | 状态 |
| --- | --- |
| 发布基线 | build.20 第一阶段 `final2` 已通过并交付（[交接](<../reports/upstream-build20-20261215/phase1-release.md>)）：宿主 `1.6.0 / 1006001`、UI `1.0.28`、Media3 `1.0.9`、追剧 `1.0.12`、MPV `1.0.9`；四份 DEX primary `46d707f8…`、secondary `1a53b28d…`、Core `92a5bcbb…`、UI `a827f56d…` |
| 源码化进度 | build.13 上 S1-0 至 S1-14 共 17 批已完成（`release13-s1-14d`）；**build.20 上 17 批也已全部重放并交付**（`phase2-final1`，`s1SourcesUsed=true`，见[第二阶段交接](<../reports/upstream-build20-20261215/phase2-release.md>)）。**阶段 B 类级盘点已完成**（见[阶段 B 盘点](<../reports/upstream-build20-20261215/phaseB-inventory.md>)），批次 B1a、B1b、B2 已接管 `SourceViewModel` 详情链路，B3 接管播放/推送地址解析 34 个方法，B4 接管宿主 `ApiConfig` 源管理 16 个方法，B5a 接管同一类的配置文本解析 13 个方法，B5b 接管配置物化 2 个方法，B5c1 接管 jar 加载流程 5 个方法（退役 4 个匿名回调类、改发 4 个具名内部类），B5c2 接管直播配置物化 12 个方法，B5d 接管辅助方法 31 个，B5e 接管配置加载链 8 个方法（退役 2 个匿名回调、改发 2 个具名内部类），B5f 接管异步取配置与 jar 下载 3 个方法（退役 6 个匿名 Runnable、改发 6 个具名内部类），B6a 接管 node 配置与代理分发 6 个方法（换掉 1 个 shipped 合成谓词类），B6b 接管直播配置物化 2 个大方法，**宿主 `ApiConfig` 至此全部方法源码化**，B10 接管详情 JSON 解析 12 个方法；UI 侧首个批次 B7a 接管 `SearchViewModel` 的 6 个访问器与统计格式化方法并验证 UI 源码通路，B7b 接管同类的 7 个 `update{}` 视图状态写回方法（掩码逐位对齐），B7c 接管调度分发并首次退役 R8 合成 Runnable、改发 3 个具名内部类，B7d 接管运行时拆除链与搜索入口 7 个方法（掩码 0x7fffb/0x6bf00 对齐），B7e 接管趋势榜分发并退役 3 个合成 Function0、改发具名榜单类，B7f 接管三个榜单取数体（豆瓣/聚好看/夸克）并退役 Quark 查询转换器的合成 Function1，B7g 接管运行时建池/定时器创建、两个定时回调体与三个挂起入口并退役 2 个合成 ThreadFactory，B7h 接管搜索主链八个方法（分发、恢复、输入、榜单刷新、两个 XML 取数、快速搜索、单源执行；零类变化、复用已发布续体类），B8 接管 `SearchViewModel` 的构造与类初始化（其后该类全部具名方法均在源码里，剩余 25 个 R8 合成/桥冻结），B9a 为第二个 UI owner `ApiConfigViewModel` 补上编译/拼接接缝并接管其类初始化、构造与三个状态访问器加状态复位，B9b1 接着接管该类的持久化刷新、行排序、本地脚本行同步与首页记忆 5 个方法（零类变化，沿用已发布上送器），B9b2 再接管该类八个自定义源/节点缓存入口（取视图模型作用域启动已发布续体，块类型、捕获值与启动标志逐项一致），B9b3a 再接管四个激活入口（活动地址与节点就绪判定、node 缓存时长复制、删除后重激活或清空）（新增 12 个编译桩），B9b3b 再接管节点激活挂起状态机与 IO 拆除跳转（含复用续体分支），B9b3c 再接管传统激活状态机（清节点源、等待拆除、配置加载与 jar 加载两个取消点），B9b3d 接管最后一条回退状态机（目标校验、持久化、首页记忆、节点预热或传统重激活），均通过双 DEX 回放门禁（B3 见[报告](<../reports/upstream-build20-20261215/phaseB-b3.md>)，B4 见[报告](<../reports/upstream-build20-20261215/phaseB-b4.md>)，B5a 见[报告](<../reports/upstream-build20-20261215/phaseB-b5a.md>)，B5b 见[报告](<../reports/upstream-build20-20261215/phaseB-b5b.md>)，B5c1 见[报告](<../reports/upstream-build20-20261215/phaseB-b5c1.md>)，B5c2 见[报告](<../reports/upstream-build20-20261215/phaseB-b5c2.md>)，B5d 见[报告](<../reports/upstream-build20-20261215/phaseB-b5d.md>)，B5e 见[报告](<../reports/upstream-build20-20261215/phaseB-b5e.md>)，B5f 见[报告](<../reports/upstream-build20-20261215/phaseB-b5f.md>)，B6a 见[报告](<../reports/upstream-build20-20261215/phaseB-b6a.md>)，B6b 见[报告](<../reports/upstream-build20-20261215/phaseB-b6b.md>)，B10 见[报告](<../reports/upstream-build20-20261215/phaseB-b10.md>)，B7a 见[报告](<../reports/upstream-build20-20261215/phaseB-b7a.md>)，B7b 见[报告](<../reports/upstream-build20-20261215/phaseB-b7b.md>)，B7c 见[报告](<../reports/upstream-build20-20261215/phaseB-b7c.md>)，B7d 见[报告](<../reports/upstream-build20-20261215/phaseB-b7d.md>)，B7e 见[报告](<../reports/upstream-build20-20261215/phaseB-b7e.md>)，B7f 见[报告](<../reports/upstream-build20-20261215/phaseB-b7f.md>)，B7g 见[报告](<../reports/upstream-build20-20261215/phaseB-b7g.md>)，B7h 见[报告](<../reports/upstream-build20-20261215/phaseB-b7h.md>)，B8 见[报告](<../reports/upstream-build20-20261215/phaseB-b8.md>)，B9a 见[报告](<../reports/upstream-build20-20261215/phaseB-b9a.md>)，B9b1 见[报告](<../reports/upstream-build20-20261215/phaseB-b9b1.md>)，B9b2 见[报告](<../reports/upstream-build20-20261215/phaseB-b9b2.md>)，B9b3a 见[报告](<../reports/upstream-build20-20261215/phaseB-b9b3a.md>)，B9b3b 见[报告](<../reports/upstream-build20-20261215/phaseB-b9b3b.md>)，B9b3c 见[报告](<../reports/upstream-build20-20261215/phaseB-b9b3c.md>)，B9b3d 见[报告](<../reports/upstream-build20-20261215/phaseB-b9b3d.md>)）；装配改为串行后批次链可重建（见[装配可复现性](<../reports/upstream-build20-20261215/phaseB-reproducibility.md>)) |
| 源码位置 | Core `core-src/`、UI `ui-src/`、源配置 `source-config/`、宿主 `host/`；S1 共 15 份 Core 源文件、4 份 UI 源文件 |
| 构建接缝 | `tools/patch_core20.py`、`tools/patch_ui20.py` 支持按批 `s1_batches`（默认仍为 phase1）；`reports/upstream-build20-20261215/phase2_release.py` 是第二阶段累积构建入口；`tools/build_release20.py` 管完整构建/九套回归/phase-2 门禁；`tools/package_build20.py` 管封包 |
| 参考 DEX | `tools/baselines/` 在 Git 外，需随[仓库外备份](<repository.md#仓库之外还需备份>)保留 |
| 二阶段 | 阶段 A 已完成并交付（Timeline `tree-241daafa4ba0e470`）；阶段 B 批次 B1a–B5b、B5c1、B5c2、B5d、B5e、B5f、B6a、B6b 与 B10 已接管并重跑门禁；宿主 `ApiConfig` 已全部方法源码化。UI 侧 B7a 验证通路、B7b 接管状态写回、B7c 接管调度并完成首次合成类退役、B7d 接管运行时拆除与搜索入口、B7e 接管趋势榜分发并退役第二组合成类、B7f 接管三个榜单取数体、B7g 接管运行时创建/定时回调/三个挂起入口，B7h 接管搜索主链八个方法（beginSearch/resumeSearch/onInput/loadTrending/fetchSuggestions/fetchSourceItems/quickSearch/runSource，零类变化、复用已发布续体类），B7 至此全部完成，B8 完成 `SearchViewModel` 的构造与类初始化（该类具名方法全部源码化），B9a 完成 `ApiConfigViewModel` 的接缝与 6 个状态单元方法，B9b1 完成持久化刷新、行排序、本地脚本行同步与首页记忆 5 个方法，B9b2 完成自定义源 CRUD 与节点缓存 8 个方法（启动已发布续体，捕获值与标志逐项对齐），B9b3a 完成四个激活入口（判定与启动逐项对齐），B9b3b 完成节点激活状态机与拆除跳转，B9b3c 完成传统激活状态机（配置加载与 jar 加载两个取消点，含复用续体分支），**B9b3d 完成 restorePrevious，`ApiConfigViewModel` 全部具名方法已源码化**；UI 侧交付记录见[阶段 B 交付](<../reports/upstream-build20-20261215/phaseB-release.md>)（Timeline `tree-de799457e12f4e84`）；原 `tree-c545fecd7d5e1f9b` 暂停条目被本阶段取代，build.13 历史证据保留 |
| 阶段 D | MPV 四库源码构建完成并封入插件：`libmpvjni.so`（MPV `1.0.10`），`libmpv.so`/`libmpvffm.so`/`libmpv_cxx_rt.so`（MPV `1.1.4`，[三库报告](<../reports/upstream-build20-20261215/phaseD-mpvcore.md>)）；1.1.4 起播闪退的根因（链接误加 `-L$SYS/usr/lib`，整个 bionic libc 静态混入）在 **1.1.8** 修复并校验，**用户设备验证播放正常**，见[根因报告](<../reports/upstream-build20-20261215/phaseD-mpvcore-hotfix.md>)。media3 的七个 FFmpeg 库已源码构建（FongMi/FFmpeg `04482c8d13ac`）并封入 `media3 1.0.10`，导出/NEEDED/SONAME 与 1.0.9 逐库一致；`libffmpegJNI.so` 因含 Kore 私有渲染扩展（VideoSurfaceRenderer/DolbyVisionMappingPolicy/libplacebo zero-upload）无公开源码，保留固定输入，见[七库报告](<../reports/upstream-build20-20261215/phaseD-media3ffmpeg.md>) |

## 4. 阶段与顺序

| 阶段 | 内容 | 前置 | 完成门禁 | 状态 |
| --- | --- | --- | --- | --- |
| **A. build.20 二阶段重放** | 把 build.13 已接管的 17 批 S1 源码在 build.20 基线上重放 | 用户恢复；build.20 一阶段 `final2` 基线 | 全部批次进入 build.20 产物；每批差分与负控；九套回归、封包与独立核验通过；新候选交付 | 已完成并交付（`phase2-final1`） |
| **B. S1 剩余业务** | 详情/选集/回退剩余调用链、`checkPush`、`checkThunder`、`SourceViewModel` 其余方法、宿主 `ApiConfig`、`SearchViewModel` 其余 68 方法等 | A 完成或用户指定 | 先出类级盘点，再按批执行同一门禁 | 盘点已完成（[报告](<../reports/upstream-build20-20261215/phaseB-inventory.md>)）；B1a–B5b、B5c1、B5c2、B5d、B5e、B5f、B6a、B6b、B10、B7a、B7b、B7c、B7d、B7e、B7f、B7g、B7h、B8 与 B9a 已接管并过门禁（B3 见[报告](<../reports/upstream-build20-20261215/phaseB-b3.md>)，B4 见[报告](<../reports/upstream-build20-20261215/phaseB-b4.md>)，B5a 见[报告](<../reports/upstream-build20-20261215/phaseB-b5a.md>)，B5b 见[报告](<../reports/upstream-build20-20261215/phaseB-b5b.md>)，B5c1 见[报告](<../reports/upstream-build20-20261215/phaseB-b5c1.md>)，B5c2 见[报告](<../reports/upstream-build20-20261215/phaseB-b5c2.md>)，B5d 见[报告](<../reports/upstream-build20-20261215/phaseB-b5d.md>)，B5e 见[报告](<../reports/upstream-build20-20261215/phaseB-b5e.md>)，B5f 见[报告](<../reports/upstream-build20-20261215/phaseB-b5f.md>)，B6a 见[报告](<../reports/upstream-build20-20261215/phaseB-b6a.md>)，B6b 见[报告](<../reports/upstream-build20-20261215/phaseB-b6b.md>)，B10 见[报告](<../reports/upstream-build20-20261215/phaseB-b10.md>)，B7a 见[报告](<../reports/upstream-build20-20261215/phaseB-b7a.md>)，B7b 见[报告](<../reports/upstream-build20-20261215/phaseB-b7b.md>)，B7c 见[报告](<../reports/upstream-build20-20261215/phaseB-b7c.md>)，B7d 见[报告](<../reports/upstream-build20-20261215/phaseB-b7d.md>)，B7e 见[报告](<../reports/upstream-build20-20261215/phaseB-b7e.md>)，B7f 见[报告](<../reports/upstream-build20-20261215/phaseB-b7f.md>)，B7g 见[报告](<../reports/upstream-build20-20261215/phaseB-b7g.md>)，B7h 见[报告](<../reports/upstream-build20-20261215/phaseB-b7h.md>)，B8 见[报告](<../reports/upstream-build20-20261215/phaseB-b8.md>)，B9a 见[报告](<../reports/upstream-build20-20261215/phaseB-b9a.md>)，B9b1 见[报告](<../reports/upstream-build20-20261215/phaseB-b9b1.md>)，B9b2 见[报告](<../reports/upstream-build20-20261215/phaseB-b9b2.md>)，B9b3a 见[报告](<../reports/upstream-build20-20261215/phaseB-b9b3a.md>)，B9b3b 见[报告](<../reports/upstream-build20-20261215/phaseB-b9b3b.md>)，B9b3c 见[报告](<../reports/upstream-build20-20261215/phaseB-b9b3c.md>)，B9b3d 见[报告](<../reports/upstream-build20-20261215/phaseB-b9b3d.md>)），B7/B8 全部完成、B9a、B9b1、B9b2、B9b3a、B9b3b、B9b3c 与 B9b3d 已接管，UI `ApiConfigViewModel` 至此全部具名方法源码化；**阶段 B 累积交付完成**：Core `26661ac8…`、宿主 `63a71d59…`/`9283afb2…`、UI `2004e5bd…` 封包为 `Kore-Own-build20-arm64.apk`（`ffd80159…`），九套宿主回归 9/9 PASS（871 用例、14,801 断言），见[阶段 B 交付](<../reports/upstream-build20-20261215/phaseB-release.md>) |
| **C. S2 高层界面** | 先恢复宿主后备插件管理页的 Kotlin/Compose 源码与构建配置，再按页扩展 | 工具链锁定（Kotlin/Compose 版本与依赖） | 高层源码进入实际入口；127 场景 / 514 断言与负控；真实渲染/点击另行验收 | 未开始 |
| **D. S3 native / JNI** | 首选 MPV JNI 桥，逐库核定来源、许可、ABI、JNI 合同与 NDK 构建 | 选定库；NDK 与源码版本核定 | 源码构建产物封包回读、JNI 合同检查；设备装载/播放另记 | MPV 四库全部源码构建：`libmpvjni.so`（mpv-android `1d94206`，MIT）源码构建 62,704 B `49e7eab2…`，7 项 JNI 合同 + 4 负控通过，封入 `mpv 1.0.10` 回读一致；`libmpv.so`/`libmpvffm.so`/`libmpv_cxx_rt.so` 封入 `mpv 1.1.4`，JNI 闭包核对 78 符号无缺口（[三库报告](<../reports/upstream-build20-20261215/phaseD-mpvcore.md>)）。1.1.4 起播闪退（构建误加 `-L$SYS/usr/lib`，整个 bionic libc 静态混入）在 **1.1.8** 修复并校验：`NEEDED` 含 `libc.so`、零 libc 导出、`.init_array` 回到 2 项，**用户设备验证可播放**（[根因报告](<../reports/upstream-build20-20261215/phaseD-mpvcore-hotfix.md>)）。media3 七库（FongMi/FFmpeg `04482c8d13ac`）源码构建并封入 `media3 1.0.10`：导出 178/15/67/156/627/23/40、NEEDED、SONAME 与 1.0.9 逐库一致，`FFmpeg version 04482c8` 一致；`libffmpegJNI.so`/`libkoreDovi.so`/`librtmp-jni.so` 无公开源码，保留固定输入（[七库报告](<../reports/upstream-build20-20261215/phaseD-media3ffmpeg.md>)）；设备装载/播放由用户实测，其余门禁见各报告 |
| **E. P2-E 品牌与界面** | 名称/图标、关于页与版本信息、关键页面一致性 | 用户确定名称与图标 | 资源、签名、覆盖更新与数据保留实测 | 未开始 |
| 并行 | E3 独立机器/VM 恢复；实机验收 | 用户安排 | 按[恢复清单](<source-e3-recovery.md>)在第二环境重跑；实机结论单列 | 条件触发 |

顺序理由：build.20 已是当前发布基线，源码化成果还停在 build.13；不先重放，后续任何源码改动都要在旧基线上做、再迁一次。

## 5. 阶段 A 施工要点

- **A1 参考链**：在 build.20 `final2` 基线上建立每批的参考/候选对照，记录上游差异（插件市场、WebDAV、直播后台、插件兼容、预加载等）是否触及该批 owner。先读 `reports/upstream-build20-20261215/{contracts,overlap,decisions}.md`。
- **A2 分批重放**：按原批次顺序 S1-0 → S1-14（含 4a/4b/6b/7b）。`patch_core20.py` / `patch_ui20.py` 需从 phase1-only 扩为可按批选择 S1 owner 与冻结成员；每批仍单独留差分回放、负控、冻结源码与构建绑定。同一生产文件只由一个执行者改，构建前冻结。
- **A3 绑定与发布**：每批用新的 `/tmp/rev-kore-…` 工作目录与 `out/` 输出目录；跑九套回归、封包、签名回读与独立核验；新候选按[分发约定](<distribution.md>)交付，`keep-latest 2` 与 `space-audit` 收尾。
- **B 的盘点**：动代码前先出类级清单（目标类、调用点、副作用、固定依赖、所属分发件），据此定批次与用例；清单写入报告后再开工。

## 6. 执行与证据规则

- 主代理统筹：拆分任务、协调写范围、审阅最终 diff、集成验收；实施与分析可分派子代理或子进程。
- 每项回报包含实际改动、命令、产物/来源摘要、验证结果与剩余边界；未执行的设备验证保持原状态。
- 进度以“已完成业务闭环、已接管目标类、剩余固定依赖”记录；全项目盘点完成前用实际完成项报告进度。
- 临时目录、探针与旧构建在核验无进程占用、逐文件归档后清理；签名材料只从批准的归档目录读取，不进源码或证据包。

## 7. 已确认的决定（2026-12-16 用户确认）

1. 优先级：A（重放）先于 B（新业务源码化）。
2. C 的第一个页面：宿主后备插件管理页（已有源码与回归）。
3. D 的第一个库：MPV JNI 桥。
4. E 的名称与图标：尚未确定，等用户给出后再进入该阶段。
5. 实机验收单列记录，不作为源码化阶段的阻塞门禁。
