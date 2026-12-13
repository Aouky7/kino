# 本体模块与插件体系接管图

基线：Kore Own 当前更新到 build.13 / 10010，原 Hotfix2 复现与用户验收记录保留；管理界面五完整类 raw Smali 接管更新于 2026-12-07。新版方法级迁移与成套构建见 [build.13 说明](<build13.md>)。本文按当前职责划分逻辑 Module，作为后续源码化的工作地图；保留已有源码路径和类名，不增加仅转发调用的壳层，也不宣称原 Gradle 工程已经恢复。

## 本体总图

| Module | 负责什么 | 当前源码状态 | 处理顺序 |
| --- | --- | --- | --- |
| 启动与能力引导 | 建立宿主环境、选择架构、准备核心与插件能力 | `CapabilityBootstrap` 主类及 CountingStream / Entry / PackWriter / Staged 五类恢复 Java；外部回调与 IA marker 保留 | 已接管 |
| 身份与完整性 | 自有身份、保护清单、载荷认证和解密 | `NativeIdentity.java.in` 与历史构建脚本可编辑；部分底层仍为固定 native 二进制 | 保持现有合同，独立迁移 |
| 插件体系 | 安装验包、兼容、发现、运行时装载、注册、管理展示 | 详见下表；十一个 Java Module、缓存及 Screen 五类 Smali 纳入统一构建范围 | 当前主线 |
| 宿主与播放界面衔接 | 音轨、字幕与现有原生面板的连接 | `mpv-channel/` 内已有定向 Java/Smali 修改；多数原界面仍为发行代码 | 随具体需求迁移 |
| 数据与业务 | 源配置、搜索、详情、收藏、历史等 | S1-1/S1-2 已接管收藏与历史；S1-3 已接管 `SourceBean` 与 `api_line_list` 的 `ApiLine` / `ApiLineCodec` / `ApiLineStore`；S1-4a–S1-7b 已接管搜索链（UI 可见源、Core `getSearch` 与解析链、UI 调度/历史/聚合），详情 fallback 仍来自固定 core/UI DEX | 下一块按路线图选择，详情与其余偏好持久化待排期 |
| 构建与分发 | 固定输入、目标构建、签名、合同与验证记录 | [统一入口](<../tools/build.py>)：当前 `release13`，原 `host` / `ui` / `mpv` 复现目标保留 | 每个 Module 同步维护 |

UI 插件和 MPV 插件是独立分发目标；“本体接管”不把它们重新打进 APK。完整 native 源码、业务源码和新版品牌界面另行推进。

## 插件体系的六个 Module

| Module | 当前入口 / Interface | Implementation 与状态 | 必须保留的约束 |
| --- | --- | --- | --- |
| 安装与包认证 | `PluginPackageInstaller.validate/install/installedPlugins` 等原有入口 | 安装器及其 `Validated` / `InstalledPlugin` 模型已恢复 Java，单独编入主 DEX | 原验签、身份与大小限制、落盘和失败语义；保留模型私有反射字段与 native 调用边界 |
| 兼容校验 | `PluginCompatibility.check/checkPair/checkGuard$app_mobile/symbols` | 已恢复 Java；32 项访问顺序缓存为可编辑 Smali | schema、host API、分类 API、密钥编号、导入导出与 guard 检查顺序 |
| 发现与依赖处理 | `OpenPluginLoader.installedManifests/scan/prune/checkApi` | 已有 Java，本轮接入统一宿主构建 | 仅扫描指定架构、安装器验证、文件名与清单身份一致、原生库冲突和递归依赖剪枝 |
| 运行时装载 | `CapabilityBootstrap`、`MobileUiPlugins.load`、`MobileExtensions.getRegistry` 等真实调用点 | UI / 扩展入口与 Bootstrap 五类均恢复 Java；认证、JNI 解密、扫描与预加载等外部实现保留原字节码 | 保留 ClassLoader、代码与 native 数组顺序、反射、资源挂载、缓存、Lazy、排序与失败隔离；实际 DEX 回放和静态核对分别记载 |
| 播放器注册 | `OpenPlayers.validateRegistration/validatePair/choices/createFactory` 等现有入口 | 已有 Java，已接入统一宿主构建 | 稳定引擎编号、工厂类型、重复注册冲突、无 Context 早返回 |
| 管理与展示 | `OpenPluginCatalog`、`PluginManagerState` / `ViewModel` / `ViewModelKt` 及 12 个协程类 | 目录、15 个状态 / 协程类及下载器六类已接入；Group / Spec 两完整模型已接入；本轮接管 Screen 五完整类 raw Smali，原 Operation / Status 实现保留 | 分类、默认 mask、CAS / Flow 更新、刷新版本、下载清理、批量重试、取消和异常边界 |

`checkApi` 属于发现 Module 的协议规则，被兼容校验调用；签名认证只在安装器处理。目录展示读 `plugin.json` 只用于标题、分类和排序，不据此授予插件运行能力。`compile-stubs/` 和 JVM 测试适配器均不是第二套生产实现。

## 当前 Seam 与调用关系

```text
安装 / 导入
  → PluginPackageInstaller：验证并落盘
  → InstalledPlugin：供管理状态使用
  → OpenPluginCatalog.remember：刷新展示元数据缓存

启动 / 扫描
  → CapabilityBootstrap：认证、核心 / 插件缓存与装载协调
  → OpenPluginLoader.scan
      → discover → PluginPackageInstaller.validate
      → 文件名 / pluginId / ABI 对齐
      → 原生库同名内容冲突过滤
  → CapabilityBootstrap 调用兼容检查 / 依赖剪枝
      → PluginCompatibility → OpenPluginLoader.checkApi
      → OpenPluginLoader.prune
  → 原代码注入 / native 路径与资源挂载流程
  → UI / 扩展 / 播放器工厂

管理展示
  → 当前 Smali 源码 ManagerScreen 使用 PluginManagerState
      → OpenPluginCatalog.groups/specs/needsUi/progress
  → 源码 ViewModel.refreshInstalled → OpenPluginCatalog.failures
  → 源码 ViewModelKt.rememberTitles/pluginTitle
      → OpenPluginCatalog.remember/title
```

这是职责级调用图；完整引导顺序以恢复源码及固定 DEX 静态证据为准。Android / JNI、并发调度和成功的后认证装载仍需要设备验证。

## 本轮接管范围

前八份唯一生产 Java 源码继续累计保留：

- `mpv-channel/open-plugins/player-src/.../OpenPlayers.java`
- `host/src/.../PluginCompatibility.java`
- `mpv-channel/open-plugins/loader-src/.../OpenPluginLoader.java`
- `mpv-channel/open-plugins/catalog-src/.../OpenPluginCatalog.java`
- `host/src/.../PluginPackageInstaller.java`
- `host/src/.../MobileUiPlugins.java`
- `host/src/.../MobileExtensions.java`
- `host/src/.../bootstrap/CapabilityBootstrap.java`

本轮增加 `host/src/.../plugins/manager/` 中的 State / ViewModel / Kt 与 12 个同名顶层协程 Java 文件，共 15 份；随后增加 Downloader / Progress 及四个同名顶层协程 / 回调 Java 文件，共六份；本轮再增加 Group / Spec 两个完整模型、6 字段 / 8 方法；当前合计 31 份 Java 文件，编译为 42 个 Java class。本批另接管 Screen 五个 raw Smali 完整类、28 字段 / 173 方法，按原 1+4 分区装配；加原缓存共六个 Smali class。

缓存辅助类沿用 `host/smali/.../PluginCompatibility$decoded$1.smali`。统一宿主后端在原位置读取源码，先编译 Group / Spec，再编译 Players / Compatibility 与 Loader / Catalog，合并生产 class 后交给 D8；另以真实宿主依赖联合编译安装器及两个模型、UI / 扩展入口和 Bootstrap 五类。分批保留原 Kotlin 调用点与 Java 受检异常声明的差异；仅编译夹具不进入程序 JAR 或 APK，D8 的平台 lib 仍为真实 Android JAR。

host2 精确编入 32 个 Java class 和一个缓存 Smali class；主 DEX 精确替换安装器三类、两个运行入口与 Bootstrap 五类，共十个 Java class。本轮新增管理状态 15 类 64 字段 / 98 方法，前序 Bootstrap 五类 35 字段 / 64 方法继续累计；其余非目标 Smali、原七个 R8 调用者及 IA marker、core、native 库和资源保持。公开 ABI、原插件导出合同、Compatibility / Loader / Catalog 与主 DEX 含 private 成员的完整声明继续校验。Java 表达不了的生成标志、四个带连字符方法名、Staged IA 参数及四个 nested 的 InnerClass 访问元数据经精确身份检查后定向还原，保留新编译方法体。管理批次另恢复完整下载 R8 identity、原 class / member 注解与生成标志，仅删除经指令证明为纯 Object 调用的 Kt 隐式无参构造器；协程父类、arity、label / spill 与挂起点保留。

## 验证分层

| 检查 | 能证明什么 | 边界 |
| --- | --- | --- |
| 编译夹具与正式 class 集合 | 当前源码真实编译，夹具没有混入 | 不是实机 ClassLoader 验证 |
| 声明 / 非目标内容比较 | 已知接口与其余宿主内容保持 | 不等于行为相同 |
| Compatibility 实际 DEX 差分 | 原有 77 场景 / 252 比较在发行与候选中执行 | 受控 JVM，JSON / 部分平台依赖有适配 |
| Loader / Catalog 实际 DEX 差分 | 相同夹具跨发行与候选执行协议、发现、依赖、冲突、目录行为 | 安装认证和 Android / Compose 外部依赖用明确的测试替身；不替代真实包验签 |
| Installer 实际主 DEX 差分 | 三个目标类、真实 JCA 验签、ZIP / 流 / 文件操作、大小边界和失败清理执行一致 | NativeIdentity / Android 是可控边界，合成载荷不验证 AES-GCM 解密或内部成员；共用其他模块为发行字节码 |
| Runtime 入口实际主 DEX 差分 | 两个完整目标类、隔离 ClassLoader、真实反射 / 构造与固定外部 Kotlin Lazy，缓存、排序与失败隔离一致 | Bootstrap / ReleaseIntegrity / Registry / Android 为边界；不证明真实解密、DEX 注入或生产注册表行为 |
| Bootstrap 实际主 DEX 差分 | 五个完整目标类的文件、ZIP 打包、摘要、缓存、反射数组、JNI 参数交接与安装拒绝路径 | Android / JNI / 扫描等受控；完整的后认证成功装载、native 预加载和真实插件解密未执行 |
| Manager 实际 host2 DEX 差分 | 15 个完整类的默认 mask、Flow / CAS、挂起恢复、取消、下载清理、批量重试与刷新竞争 | 真实 Kotlin / 协程运行；Main / Compose / Downloader / Installer 是受控边界，HTTP / Android / ART 未动态验证 |
| Downloader 实际 host2 DEX 差分 | 六个完整类的请求、响应、进度、大小边界、取消等待、关闭与文件清理 | 固定 APK HTTP 库与真实 Kotlin / 协程；Call / Body 受控，Socket / TLS / Android / ART 未执行 |
| Models 实际 host2 DEX 差分 | 两个完整模型的 null、getter、String / List / ImageVector 原引用、List 修改可见性，以及发行 Catalog 的真实创建 | 34 场景 / 147 断言；Screen 六个 getter 和原 Screen / 枚举保持是静态检查，不代表 Compose 渲染或 ART |
| Screen 实际双 DEX 差分 | 完整五类来源、状态优先级、格式化、MutableState、URL 回调与受控 skip；127 场景 / 514 断言 | Material / Composer / 平台及目录受控；真实 Compose 渲染、重组和 Android / ART 另验 |
| 实际 DEX 启动类型门禁 | 主 / 次 DEX 类型引用表无 Bootstrap 临时 `_IA`，原 `-IA` marker 在主 DEX 唯一定义 | 专项静态检查，非全部引用可解析性或 Android 启动证明；旧工程包启动反馈及红绿检查见[修复记录](<bootstrap-ia-fix-validation.json>) |
| 构建后 APK 验签与合同检查 | 自有签名、保护清单、核心载荷及插件合同保持 | 设备启动、覆盖更新与实际插件加载另记 |

精确场景数、摘要、执行命令与通过状态以本轮验证记录和构建报告为准；测试替身只出现在隔离 JVM 中。

## 后续按此顺序推进

1. **安装与包认证（2026-12-07 源码接管完成）**：原安装器主类的 16 个方法及 `Validated` / `InstalledPlugin` 两个模型已接入正式主 DEX 构建。65 场景 / 273 比较通过，覆盖真实验签、路径 / 大小 / ABI 限制、失败清理与替换结果；两种实际 DEX 负向变异按预期检出。`install` 仍先验证 incoming，再循环验证其他已装包并做双向兼容检查，调用 `Files.move(REPLACE_EXISTING)` 并清理残余 incoming；保留原流程没有显式备份恢复或 `ATOMIC_MOVE` 的语义，移动后错误可能保留新目标。`InstalledPlugin.file` 私有反射字段与原 native Seam 保留，精确结果和设备验证边界见[安装器记录](<installer-validation.json>)。
2. **运行时装载与能力引导（2026-12-07 前序批次完成）**：`MobileUiPlugins` / `MobileExtensions` 入口见[运行入口记录](<runtime-validation.json>)。该批次恢复 `CapabilityBootstrap` 主类 52 方法 / 16 字段及四个缓存 / 打包模型，总计 64 方法 / 35 字段；保留认证、解密参数、缓存、代码与 native 路径顺序、资源挂载和延迟检查。七个 R8 调用者与空 IA marker 逐文件保留。原始 64 方法和 install 的 60 条异常区间完成静态核对；动态证据为实际 DEX 的受控 JVM 对照，完整后认证成功安装、ART 注入、真实 JNI 解密及 native 预加载仍待设备验证。该批次 45 项入口 / 后端测试和五套最终 DEX 回归共 378 场景 / 1524 断言通过，自有签名与 APK v2/v3 / 对齐验证通过；历史产物与结果见[能力引导验证](<bootstrap-validation.json>)，旧 APK 清理状态见本轮管理状态验证。
3. **插件管理状态（2026-12-07 源码接管完成）**：State / ViewModel / Kt 与 12 个协程，共 15 类 / 64 字段 / 98 方法已编入累计宿主。53 场景 / 1003 断言在实际发行与候选 DEX 上通过；默认 loading 单字节负控准确检出两场景。六套正式 DEX 回归共 431 场景 / 2527 断言、50 项后端测试和签名 / 合同检查通过。保留原目录、安装器与外部 R8 回调；精确产物、验证边界及只留最新版工程 APK 的清理状态见[管理状态验证](<manager-validation.json>)。
4. **下载器完整闭环（2026-12-07 源码接管完成）**：Downloader / Progress 与四个协程 / 回调共六类、24 字段 / 26 方法纳入累计构建；请求、限额、进度、取消等待和异常顺序保留。七套正式实际 DEX 差分共 486 场景 / 3181 断言，签名 / 合同 / 类型引用门禁通过；真实网络及设备运行边界见[下载器记录](<downloader-validation.json>)。
5. **管理数据模型（2026-12-07 源码接管完成）**：Group / Spec 两完整类纳入正式源码构建；原引用、可变 List 与三参数判空顺序保持，编译布局差异单独记录。59 项后端测试与八套正式 DEX 回归共 520 场景 / 3328 断言通过；最新候选、静态 ABI、完整 DEX 对照和清理见[模型记录](<models-validation.json>)。
6. **插件管理界面（2026-12-07 raw Smali 接管完成）**：五完整类、28 字段 / 173 方法按原 1+4 分区进入唯一累计构建；WhenMappings 纳入本批源码，Operation / Status 继续使用原实现。74 个直接入出站 helper 并集和 MainActivity 双入口保持。67 项后端测试、九套实际 DEX 回归共 647 场景 / 3842 断言通过，完整范围与设备边界见[界面源码说明](<screen-source.md>)和[验证](<screen-validation.json>)。
7. **build.13 接入（2026-12-08）**：宿主、core、UI与配套Media3已进入同一 `release13` 构建链，保留累计十一Java模块、Screen、MPV与独立分发；651场景 / 3858断言的九套宿主回归按精确DEX摘要绑定。具体边界和复现见[build.13说明](<build13.md>)。专项Android / ART启动、管理页与播放实机验收仍按用户要求挂起，后续由个人使用反馈触发排查；高层Kotlin / Compose原工程与完整业务、native源码按明确需求分批接管。

每步都要源码、受影响调用点、回归和统一构建一起完成。能优化的点先建立可复现证据；保留身份认证、大小限制、错误处理与既有插件兼容性。当前优先减少重复构建配置、限定生产类集合与复用差分门禁，不夹带无证据的运行行为重写。
