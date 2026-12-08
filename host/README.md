# 宿主源码模块

build.13 接入继续使用以下累计源码，统一入口选择 `release13`；`host` 保留原 Hotfix2 复现行为。新版版本约束、core/UI 三方迁移与回归绑定见 [build.13 说明](<../docs/build13.md>)。设备专项保持挂起。

本目录承载逐块恢复的宿主实现。当前 **插件兼容校验、播放器注册、开放插件发现与依赖、目录展示、安装与包认证、UI 运行入口、扩展运行入口、能力引导、插件管理状态与协程、插件下载器、管理数据模型** 十一个 Java Module 及缓存 Smali 纳入统一 `host` 目标，并替换固定宿主中的对应类；累计 31 份 Java 文件、42 个 Java class 和 6 个 Smali class；新增管理界面五完整类由当前 raw Smali 装配，原始 Kotlin / Compose Gradle 工程仍待恢复。职责与迁移顺序见[本体模块图](<../docs/host-modules.md>)。运行时沿用一个实现，不叠加另一套校验器。

这是部分宿主源码重建：`CapabilityBootstrap` 主类及四个缓存 / 打包模型已恢复 Java；其调用的 `NativeIdentity` / JNI、七个 R8 回调类与 IA marker、其余业务代码、主 DEX 十个 Java 源码类和一个 Screen Smali 源码类之外的实现、core、native 库和资源仍来自锁定的二进制基线。包名 `com.koreplay.ownapp`、自有签名、用户数据位置、本体与插件独立分发保持。

## 文件职责

| 文件 | 职责 |
| --- | --- |
| [PluginCompatibility.java](<src/com/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility.java>) | 可编辑校验实现；保持原 3 字段、8 方法的完整声明 |
| [缓存辅助类 Smali](<smali/com/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility$decoded$1.smali>) | 原 25 方法，包括 Kotlin 生成的桥方法；从固定 APK 定向反汇编，纳入源码构建 |
| [OpenPluginLoader.java](<../mpv-channel/open-plugins/loader-src/com/koreplay/plugins/open/OpenPluginLoader.java>) | 发现、协议检查、原生库冲突与依赖剪枝；复用已有唯一源码 |
| [OpenPluginCatalog.java](<../mpv-channel/open-plugins/catalog-src/com/koreplay/plugins/open/OpenPluginCatalog.java>) | 目录元数据、分类排序、快照与失败呈现；复用已有唯一源码 |
| [PluginPackageInstaller.java](<src/com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller.java>) | 主 DEX 安装器及 `Validated` / `InstalledPlugin` 两模型；分别保持 6 字段 / 16 方法、5 / 6、8 / 10 |
| [安装器差分入口](<tests/installer_check.py>) | 主 DEX 三个目标类、真实 JCA 验签与 ZIP / 流 / 文件操作对照；Android / JNI 为明确边界 |
| [MobileUiPlugins.java](<src/com/github/tvbox/osc/mobile/plugins/MobileUiPlugins.java>) | UI 运行入口，保持原 3 字段 / 3 方法、volatile 缓存与同步加载；命中缓存仍校验能力 |
| [MobileExtensions.java](<src/com/github/tvbox/osc/mobile/extension/MobileExtensions.java>) | 扩展运行入口，保持原 6 字段 / 7 方法、Kotlin Lazy、排序、临时注册表与失败隔离 |
| [运行入口差分](<tests/runtime_check.py>) | 两个实际主 DEX 类、真实反射与固定外部 Kotlin Lazy；引导 / 身份 / 注册表 / 平台是明确边界 |
| [CapabilityBootstrap.java](<src/com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.java>) | 能力引导主类及 CountingStream / Entry / PackWriter / Staged；完整保留五类 35 字段 / 64 方法与认证、缓存、注入及异常顺序 |
| [能力引导差分](<tests/bootstrap_check.py>) | 五个实际主 DEX 类、真实文件 / ZIP / 摘要 / 反射操作；Android / JNI 与扫描等外部依赖明确受控 |
| [PluginManagerState.java](<src/com/github/tvbox/osc/mobile/plugins/manager/PluginManagerState.java>)、[PluginManagerViewModel.java](<src/com/github/tvbox/osc/mobile/plugins/manager/PluginManagerViewModel.java>)、[PluginManagerViewModelKt.java](<src/com/github/tvbox/osc/mobile/plugins/manager/PluginManagerViewModelKt.java>) 与 12 个同目录协程类 | 15 个完整类、64 字段 / 98 方法；状态、下载 / 安装 / 批量 / 移除、挂起恢复、进度与失败语义 |
| [管理状态差分](<tests/manager_check.py>) | 实际 classes2.dex 的 15 类，真实 Kotlin / 协程挂起恢复；平台、下载器、安装器与 Compose 是明确边界 |
| [PluginDownloader.java](<src/com/github/tvbox/osc/mobile/plugins/manager/PluginDownloader.java>)、[PluginDownloadProgress.java](<src/com/github/tvbox/osc/mobile/plugins/manager/PluginDownloadProgress.java>) 与四个同目录协程 / 回调类 | 六个完整类、24 字段 / 26 方法；请求、进度、限额、挂起恢复、取消等待和文件清理 |
| [下载器差分](<tests/downloader_check.py>) | 六个实际 DEX 类与固定 APK 的完整 HTTP 依赖，真实 Kotlin / 协程，Call / Body 受控；无实际 Socket / Android / ART |
| [PluginGroup.java](<src/com/github/tvbox/osc/mobile/plugins/manager/PluginGroup.java>)、[PluginSpec.java](<src/com/github/tvbox/osc/mobile/plugins/manager/PluginSpec.java>) | 两个完整模型、6 字段 / 8 方法；逐参判空与 String / List / ImageVector 原引用语义 |
| [管理模型差分](<tests/models_check.py>) | 两侧实际模型 DEX、发行 Catalog 创建、可变 List 与引用身份；Screen getter 描述符和原枚举静态门禁 |
| [管理界面五类 Smali](<smali-screen/>) | 28 字段 / 173 方法，保持原 1+4 DEX 分区、完整声明、注解与编译后 Compose ABI；原始 Kotlin 尚未恢复 |
| [管理界面差分](<tests/screen_check.py>) | 两侧实际双 DEX 完整五类、来源核对；格式化、状态、URL 回调和受控 Composer skip；真实渲染另验 |
| `compile-stubs/` | 仅编译 ABI 夹具；不进入正式 DEX |
| [差分测试入口](<tests/compatibility_check.py>) | 从实际发行及候选 DEX 选择两个目标类，经 smali→dex2jar→ASM 后分别在 JVM 执行同一夹具 |
| [插件体系差分入口](<tests/plugin_system_check.py>) | Loader / Catalog 的发行与候选实际 DEX 对照；安装器、平台与界面依赖为明确的测试边界 |
| `tests/jvm/` 与差分入口中的边界定义 | JVM 驱动、JSON 测试适配器及 class 格式/可见性转换；平台与展示替身仅生成到隔离工作目录 |
| [统一宿主后端](<../tools/build_host.py>) | 编译、定向替换、声明与非目标代码比较、差分、保护重签及 APK 验签 |

缓存 Smali 初始 SHA-256 为 `80151b19614c0c6d4327ce8ee394c3d6b94d9de0cf00512f53c7ae0fcbc26f03`。本次编译的各源码和夹具摘要记录在 `host-build.json` 的 `moduleSourceSha256` 中，完整源码清单记录在总 `build-record.json` 中。

## 保留的语义

- `check`：插件/宿主 schema、host API 闭区间、密钥编号、双向符号与资源导入；继续调用原 `OpenPluginLoader.checkApi`。
- `checkPair`：继续先调用原 `OpenPlayers.validatePair`，再验证定向导入/导出。
- `checkGuard$app_mobile`：按架构匹配 `libmobile_guard.so` 路径与 SHA-256；首个路径匹配项决定结果，沿用主 DEX 中原映射 helper。
- `checkSymbols`：空需求短路，其余保持逐行完整符号匹配；不做 trim、标志位归一或容错解码。
- `decode`：严格 Base64→GZIP→UTF-8；编码长度上限 `0x800000`，解压读取按每行 UTF-16 长度加一累计至 `0x4000000`，集合上限 1,000,000 项。检查顺序、重复行/空行边界与异常保持。
- `symbols`：32 项访问顺序 LRU，同步 Map；保留命中对象身份、可变集合行为和失败不入缓存。

现存 Kotlin guard helper 和三个抛异常 synthetic 类仍使用原主 DEX 字节码。Java 源码中的 `CloseableKt.closeFinally`、Kotlin sequence 调用和 synthetic 描述符与原实现一致。

## 编译边界

1. 原桥 ABI 夹具与 `compile-stubs/` 合并编成单独 JAR。
2. 使用 `javac -source 8 -target 8`，以夹具 JAR 和锁定 Android JAR 组成 bootclasspath；先编 Group / Spec，再编 Players / Compatibility，随后以正式 class 和夹具为 classpath 编 Loader / Catalog。原 Kotlin no-throws 调用点不因 Java 源码的受检异常声明而改写。
3. D8 的 program 输入仅为正式编译 class JAR；夹具仅作 classpath。正式 class 与 DEX 的类集合均设精确范围检查，禁止夹具混入。
4. Loader / Catalog 后先编译下载器六类，再编译管理状态的 15 类，将精确 32 个 Java class 及缓存 Smali 装入固定 Hotfix1 的 host2；另以真实 host2 class 与编译夹具联合编译安装器三类、两个运行入口与能力引导五类，精确十个 class 装入主 DEX。两侧非目标 Smali 全文摘要保持，覆盖原 R8 外部回调类和 IA marker；额外或缺失生产类都使构建失败。管理协程保留原 SuspendLambda / ContinuationImpl 父类、arity、bridge、label / spill 字段及挂起点，不用线程替换。
5. 全部公开 ABI、Compatibility / Loader / Catalog 和主 DEX 的全部声明（含 private）、固定 Hotfix2 实际导出声明均须保持。Java 表达不了的 `synthetic` / `bridge` 标志，仅在方法身份和其他访问属性逐项一致后定向还原。Bootstrap 四个带连字符的方法按完整 identity 恢复原名，Staged 的 IA 构造参数及 D8 单独产生的 IA `check-cast` 类型操作数按精确描述符恢复；检查两侧实际 DEX 的类型引用表均无临时 `_IA`，且原 `-IA` marker 只在主 DEX 定义一次。四个 nested 保持原 package-visible class 标志，并单独恢复原 InnerClass `0x19` 元数据。保留新编方法体，不改旧调用者。旧合同自身的继承差异继续单独报告，不改写旧合同。
6. 下载器六类仅按完整 invoke identity 将编译别名 `kotlin.Result.constructor_impl(Object)` 还原为原 `constructor-impl(Object)`；实际 host2 方法引用表禁止临时别名残留，六类逐方法 invoke 目标身份集合保持；集合相同不代表调用次数或控制流相同。保留原 `Result.Companion` 读取点，方法级 Java 编译辅助泛型 / Throws 由原方法注解替换，不增加生产 helper。管理批次按完整 identity 恢复下载回调中含连字符的 R8 名称；仅移除 Kt 唯一且经指令核对的纯 Object 隐式构造器。字段 / 方法标志、静态值、泛型、EnclosingMethod / InnerClass 注解来自固定原类，方法体仍来自本轮 Java 编译；其他访问属性、描述符或父类漂移会终止构建。
7. Java 替换和非目标检查后，从当前 `smali-screen/primary` / `secondary` 精确覆盖原 1 / 4 个完整 Screen 类；缺文件、额外类、错 owner / 分区或声明与注解漂移均终止，不从基线回填缺失源码。实际 DEX 再核对全部 28 字段 / 173 方法和原分区，原外部 helper 与枚举保持。
8. 九套实际 DEX 差分通过后才重签保护清单和 APK；Screen 报告还须匹配两侧四个实际 DEX 摘要。最终回读验证成员、core、合同、自有签名与 zipalign。

`java.io`、`org.json`、反射、Cipher / Future 等调用使用窄编译 ABI，表达原字节码的无 checked-throws 声明。`IOException`、`GeneralSecurityException`、`InterruptedException` 三个编译夹具临时声明为 RuntimeException 子类；反射异常保持真实层级，Method / Field 等仅擦除 API 的 throws。这些声明只影响 javac，D8 的 `--lib` 为真实 Android JAR，夹具 JAR 仅作 classpath；精确 class 集合门禁禁止它们进入正式 DEX。异常 handler 和最终实际 DEX 行为另行核对，不能由编译通过推断。Kotlin stdlib 2.2.10 与 kotlinx-coroutines-core-jvm 1.10.2 只用于 JVM 差分依赖，摘要锁定于 [构建输入清单](<../tools/build-inputs.json>)，稳定副本位于签名归档下独立的 `dependencies/`；正式宿主保留原有 Kotlin / 协程字节码。

## 构建与回归

在项目根目录执行：

```bash
python3 -B -m unittest discover -s tools -p 'test_*.py' -v
python3 -B tools/build.py check host
python3 -B tools/build.py build host
```

构建工作目录和输出目录必须全新，路径覆盖只改变位置、不改变锁定摘要。详见 [统一构建说明](<../docs/p2d-build.md>)。

独立差分命令：

```bash
python3 -B host/tests/compatibility_check.py \
  --reference-dex /path/issued-classes2.dex \
  --candidate-dex /path/candidate-classes2.dex \
  --work /tmp/rev-kore-compat-check-new \
  --report /path/new-report.json
```

可选 `--config /path/local-paths.json` 使用与统一构建一致的路径配置；reference DEX 及共用依赖 APK 均验证固定 Hotfix2 摘要，不接受任意参考文件。

兼容模块夹具覆盖 77 个场景、252 项预期/差分比较，包括正反例、委托 API/player 校验、guard、异常、严格压缩解码、边界和缓存桥方法。两侧真正执行各自 DEX 中的两个目标类；共用依赖方法来自发行 APK 的原字节码，不用成功桩代替校验。

## Loader / Catalog 差分

使用 `host/tests/plugin_system_check.py`，参数同兼容差分入口。两侧从各自 DEX 提取 Loader / Catalog 及三个目录内部 class；正式目标不从 harness 或共用依赖装载。安装器认证、Android Context / ABI 和 Compose 模型为隔离 JVM 的可编程边界，不把替身验证记成真实安装或平台运行。

精确场景、观察值、负向变异和最终构建状态见[插件体系验证记录](<../docs/plugin-system-validation.json>)及本轮产物中的 `reports/plugin-system.json`。既有兼容测试显式只编自己的 harness 与 JSON 适配器，避免新测试类污染原回归。

## Installer 差分

[安装器入口](<tests/installer_check.py>) 使用相同 CLI 参数，但输入为固定 Hotfix2 的 `classes.dex` 与候选主 DEX。三个目标类来自各侧实际 DEX，并检查 CodeSource；共同的兼容、发现、注册和 synthetic 依赖来自固定发行字节码，不冒充候选 host2 的整体运行测试。

夹具使用既有归档身份在 Python 内存中签署合成清单；密钥与密码不复制到夹具、日志或报告。目标代码实际执行原证书摘要钉扎、X.509、JCA RSA、ZIP 枚举、流摘要和文件操作；NativeIdentity 与 Android 输入边界可控，合成载荷不代表 AES-GCM 解密或内部成员真实性已验证。

安装流程保留原有语义：incoming 验包后校验其他已装包与双向兼容，使用 `Files.move(REPLACE_EXISTING)`，退出清理残余 incoming。原实现没有显式备份回滚；移动后再出现错误时新目标可能保留。`MAX_PACKAGE_SIZE` 的导入限制在真实输入流累计字节数处执行，不是 `File.length` 预检；真实 256 MiB exact / +1、8 MiB +1 清单和非空目录移动失败均有窄场景。精确结果与最终包身份见[安装器验证](<../docs/installer-validation.json>)。

## Runtime 入口差分

[运行入口](<tests/runtime_check.py>) 使用固定 Hotfix2 主 DEX，完整提取 `MobileUiPlugins` / `MobileExtensions`，核对两侧各 3 / 7 方法、目标 CodeSource 和依赖无阴影；每个场景使用新的无父 URLClassLoader。真实执行类初始化、反射构造、类型转换与固定外部 Kotlin stdlib 的 Lazy，后者不是从 APK 提取，只在测试副本开放类可见性。

UI 保持缓存命中仍调用 `requireCapability`、冷路径缺能力返回 null；扩展保持排序、每插件临时注册表、成功 register 后合并、失败记录与原异常隔离。直接抛出的 `VirtualMachineError`（除 `InternalError`）与反射构造包装后的异常分别处理；Lazy 仅成功时缓存，`getFailures` 返回副本。

Bootstrap、ReleaseIntegrity、ExtensionRegistry、Android Log / MainActivity 是明确的可编程边界；本套测试不证明真实身份验证、载荷解密、DEX 注入或生产注册表实现。短线程探针只验证错误后释放监视器。精确场景、变异检出和最终包身份见[运行入口验证](<../docs/runtime-validation.json>)。

## Bootstrap 能力引导差分

[能力引导入口](<tests/bootstrap_check.py>) 使用固定 Hotfix2 的主 DEX 和候选主 DEX，完整提取五个目标类，不从生产 Java 重新编译测试目标。每场景使用新的无父 ClassLoader，核对各目标及固定 helper 的 CodeSource，并排除 harness / 依赖包阴影。原 R8 回调与抛异常 helper 保留实际发行字节码；测试转换仅对 dex2jar 改名的空 IA marker 作断言后还原。

132 个场景、567 项断言覆盖真实文件 / ZIP / CRC / 对齐 / 摘要、公开证书验签、缓存读写、反射与 ClassLoader 数组合并、受控 JNI 十参数交接、合成明文包处理、安装快速返回及认证拒绝分支。实际 DEX 中 `dexIndex` 的单指令负控在保持发行独立预期和类来源检查通过的前提下检出三场景。`directMethods` 是反射入口清单，不代表指令或分支覆盖率。

Android Context / AssetManager / Handler / dalvik loader、NativeIdentity 的认证 / token / decrypt、扫描 / 兼容 / 可选 native 预加载是显式测试边界。五类 64 方法和原 install 的 60 条异常区间完成静态核对；新编 install 为 55 条区间，typed-catch 类型集合保持，区间数量变化反映编译布局，不能据此宣称控制流图相同。完整后认证成功装载、真实 JNI 解密、ART hidden API 和 native 预加载未动态验证。最终候选身份、持久日志与清理记录见[能力引导验证](<../docs/bootstrap-validation.json>)。

2026-12-07 实机反馈揭示了一项此前 JVM 差分漏检的启动缺陷：工程交付包 `dff12035…` 的 `parseCache` 仍含 `check-cast … CapabilityBootstrap_IA`，而实际保留的类是 `CapabilityBootstrap-IA`。构造器签名还原和声明集合检查覆盖不到这条独立类型指令。对既有归档 JAR 的隔离 ClassLoader 探针确认：临时类不存在，空值 cast 所在的 `parseCache` 仍可正常返回；因此 JVM 差分通过不证明 Android 类型解析通过。修复在既有构建器精确恢复该操作数，新增实际 DEX 类型表门禁；旧包红测、修复包绿测、签名和新候选边界见[启动类名修复记录](<../docs/bootstrap-ia-fix-validation.json>)。设备启动验收仍单独记录。

## Manager 管理状态与协程差分

[管理状态入口](<tests/manager_check.py>) 使用固定 Hotfix2 的 `classes2.dex` 和累计候选 host2 DEX，完整提取 State / ViewModel / Kt 与 12 个协程类。测试核对每类实际 CodeSource，禁止目标从 harness 或依赖阴影加载；驱动真实 Kotlin stdlib 2.2.10 和 kotlinx-coroutines 1.10.2 的 suspend / resume。两库按固定摘要归档，正式 APK 继续使用原有字节码。

发行自检为 53 场景 / 1003 断言，覆盖默认构造与 copy 的各 256 个 mask、状态 / 进度、refresh 版本竞争、下载文件 finally 清理、批量失败子集重试、挂起恢复、取消 / Exception / Error 差异。将原 DEX 默认 loading 的一个代码字节从 true 改为 false，独立预期和类来源检查继续通过，差分准确检出 `state-masks` / `vm-init`；其余 payload 逐字节保持，DEX 校验头重算并验证。

Compose 状态、生命周期 Main dispatcher、Downloader、Installer、目录与平台使用可编程边界；协程 IO 交接与恢复实际执行，真实 HTTP、包认证 / 安装和 Android Main / ART 不在本套 JVM 执行范围。原 98 方法静态审阅与动态场景分别记录，后者不代表所有分支覆盖。累计候选、正式六套回归、签名与清理结果见[管理状态验证](<../docs/manager-validation.json>)。

## Downloader 下载器差分

[下载器入口](<tests/downloader_check.py>) 从发行与候选实际 classes2.dex 提取完整六类，执行 55 场景 / 654 项断言，核对每类 CodeSource 和依赖无阴影。HTTP / Okio 及原 R8 helper 来自固定 APK；Kotlin 2.2.10 与协程 1.10.2 为锁定的外部 JVM 库，Call / ResponseBody / 流由夹具驱动。真实目标代码处理 URL、请求、响应、进度、限额及临时文件；中间进度按有效顺序比较，不假定时钟驱动的固定次数。

保留原 256 MiB 默认上限、已知长度预检、累计超限在 chunk 写前检查、精确限额可过，以及取消后 Call.cancel → NonCancellable 等 finished → 删除并重抛。onResponse 仅 catch Exception；FOS / InputStream 在成功 resume 前关闭，Response 在其后关闭，Error 与 suppressed 异常保持原边界。原方法注解保留；修正了 trim 后 toString 的 owner 与默认构造器的 default-only 委托前检查，两处均按实际 DEX 静态复核。构造器行为场景覆盖非空 factory 的 mask 0..3 和主构造 null；synthetic(null, mask) 矩阵与 factory 引用身份未断言。实际 DEX 负控、静态复核、累计七套回归与最新候选见[下载器验证](<../docs/downloader-validation.json>)。Socket / TLS / 重定向、Android / ART、覆盖安装及设备线程时序仍待实机验收。

## Models 管理数据模型差分

[模型入口](<tests/models_check.py>) 使用发行与累计候选实际 classes2.dex 中的完整 `PluginGroup` / `PluginSpec`，保持两类 6 字段 / 8 方法；每侧目标 CodeSource 独立核对，禁止 harness 或依赖阴影。34 场景 / 147 断言覆盖逐参及组合 null、getter 值、String / List / ImageVector 引用身份和外部 List 修改可见性。原列表不复制、不包装；真实 DEX getter 单字节负控检出 6 场景，发行独立预期与来源门禁继续通过。

构造器静态核对三次 `Object.getClass` 按参数 1 / 2 / 3 顺序执行，之后直接保存三原引用。Java 编译要求 `Object.<init>` 从发行版三次判空之后移到之前；getter 以 `v0` 替代发行版复用 `p0`，返回字段保持。完整声明与原附属注解恢复，包括 `plugins` 的 `List<PluginSpec>` 字段泛型；不新增 equals / copy / component 等方法，不宣称完整指令排列相同。

共同依赖中的发行完整 Catalog 字节码实际创建各侧真实模型；InstalledPlugin / State / ImageVector 和平台展示依赖为受控边界。原 Screen 的六个 getter 描述符、完整 Screen / WhenMappings / Operation / Status Smali 均静态检查保持；枚举继续使用发行代码，编译夹具不提升为生产实现。Compose 渲染与 Android / ART 未执行。最新八套正式回归共 520 场景 / 3328 断言、源码快照、签名、完整 canonical 对照与清理见[模型验证](<../docs/models-validation.json>)。

## Screen 管理界面源码与差分

五个完整类从当前可编辑 raw Smali 进入原一主 / 四次 DEX 分区，共 28 字段、173 方法；完整源码身份、方法行号和恢复范围见[界面源码边界](<../docs/screen-source.md>)。这是编译后源码接管，原始 Kotlin / Compose Gradle 工程仍待恢复。MainActivity 的 UI 插件优先 / 宿主 fallback 双入口、74 个直接入出站 helper 并集与原枚举保留，明确区别于五个源码类。

[界面差分](<tests/screen_check.py>) 从两侧实际双 DEX 提取完整五类并校验 CodeSource，保留全部 173 个方法。127 场景 / 514 断言验证字节格式化、状态优先级、MutableState 读写、URL trim 回调与副作用顺序和受控 Composer skip。真实 DEX 执行字节单点负控在发行预期与来源检查仍通过时准确检出两项格式化差异。新增后端测试另将源码方法体常量改为 0x100001，实际装配并反汇编回读，证明当前文件正文进入产物。

平台、Material、Composer 和 Catalog 边界均受控；完整方法转换或 skip 分支执行不等于真实 Compose 渲染。Android / ART、布局、点击、重组、协程与设备主线程时序及覆盖安装仍待实机验收。累计九套回归、67 项后端测试、签名、源码快照及完整 canonical 对照见[界面验证](<../docs/screen-validation.json>)。

## 验证边界

这是受控 JVM 对照：`org.json` 是基于 JSR-353 的适配器，损坏 JSON 的消息来自适配器；Kotlin multifile 类在单独测试副本中开放可见性，dex2jar 结果经 ASM 调整格式，JVM 验证保持开启。空指针异常消息归一，显式校验和压缩异常消息精确比较。少量损坏 GZIP 夹具保留生成时的头部时间，因此不同运行的 fixture 摘要可能不同。

本轮没有执行 Android 启动、用户插件加载、native identity、Android 并发调度或覆盖更新设备测试。APK 是沿用 Hotfix2 版本号的工程候选，实机验收单独记录；构建不自动安装、提交或推送。前序记录分别见[兼容模块](<../docs/host-source-validation.json>)、[发现与目录](<../docs/plugin-system-validation.json>)、[安装器](<../docs/installer-validation.json>)和[运行入口](<../docs/runtime-validation.json>)；能力引导的历史记录见[验证](<../docs/bootstrap-validation.json>)；管理批次见[管理状态验证](<../docs/manager-validation.json>)；下载器批次见[下载器验证](<../docs/downloader-validation.json>)；模型历史批次见[模型验证](<../docs/models-validation.json>)；最新界面批次见[界面验证](<../docs/screen-validation.json>)。
