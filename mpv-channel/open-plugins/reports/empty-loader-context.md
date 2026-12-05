# Hotfix1 空插件启动：Context 窄证据（冻结）

日期：2026-12-05，Asia/Shanghai。责任范围：plugin-loader 只读核对实际 DEX；没有生产代码、最终包、Phone 或共享 Craft brief/plan/handoff 修改。

## 结论

Lead 返回的真实设备栈为 `NullPointerException: Context.getNoBackupFilesDir on null`，链路为 `OpenPlayers.stamp:123 → installed:135 → registrations:169 → hasInstalledPlayer:196 → PluginManagerScreenKt.OverviewCard:231`。时间为 12-05 19:41:32、19:41:44、19:41:46、19:42:43。原始日志由 Lead 取得；本 worker 没有直接读取设备 buffer。

Hotfix1 的无 UI 分支跳过 App.onCreate，因此 App.instance 保持默认 null；App.getInstance() 无回退地返回该字段。该实际 DEX 链与上述设备栈相符。Bootstrap 没有保存或公开 Context，也没有现成的公开 Context getter 可供 OpenPlayers 复用。

Lead 最终批准的最小修复为 OpenPlayers.installed 在 Context 为空时返回 Collections.emptyList，且不写缓存；保持既有接口，不新增 Context API 或字段。本 worker 没有实施修复。前期提出的 Context 缓存仅为讨论选项，不是最终修复要求，也没有落入生产代码。无需为填 singleton 而恢复整个 App 业务初始化链。

## 输入身份

- 实际 APK：`mpv-channel/out/open-plugins/host/Kore-Own-Open-Hotfix1-arm64-20261205-112409-851274.apk`。
- APK SHA-256：`de54c7b1c7eadfd8575e8cce1d99ae0969974e1a7574127b02e5981acc6706c7`。
- 重建材料：`mpv-channel/out/open-plugins/rebuild-inputs-hotfix1.zip`。
- 材料 SHA-256：`0a3515f9b38953a575f822b27f620a97d208f21023245cea25e16524e127fe5d`。

本 worker 从工作区文件重新计算上述两项 SHA，与 Lead 目标一致；实际方法证据均由 Craft 内置 DEX parser 直接从此 APK 读取。

## 实际 DEX 锚点

| 方法/对象 | 观察 | Craft Evidence |
|---|---|---|
| CapabilityBootstrap 类完整字段/方法面 | classes.dex，16 个字段、52 个方法；Context 仅作为 install(Context)、mountAssets(Context) 等方法参数，字段中没有 Context，也没有返回 Context 的公开方法。assets() 返回 AssetManager，不能替代 Context。 | `ev_049d70f9af03e1beeeebf2c4e556e560b720288145f2489547d9374fb8a02da2` |
| App 类 | classes.dex；private static App.instance；无公开 setter、无静态初始化方法；父类 MultiDexApplication。 | `ev_82a526c8e2ac9086c3db5c0edf721c00a4f39439c6ff09545b6304f9dc5e9945` |
| App.getInstance() | 0000 sget-object App.instance；0002 return-object。没有懒初始化、空检查或其他 Context 来源。 | `ev_51e2a5f4e6f7c2550b020607353e0c9b6fc8632255dd69aa12f07f80e772e2b7` |
| App.onCreate() | 0000 Application.onCreate；0003 才 sput-object this→App.instance。随后还有 DiagnosticLogger、initParams、onPreferencesReady、OkGo、Epg、ControlManager、AppDataManager、清理播放器缓存和 onClientCreate。 | `ev_3748d62433e6c2cf31dd272eaaf7e3a5bfba36ea93f326916871f5323a42b28c` |
| MobileApp.onCreate() | 0021 hasCapability("ui")；无 UI 时 0027 Hawk.init(this=v3)→002b build→002e return；App.onCreate 仅位于有 UI 路径 0063。 | `ev_abf103280cde86d60e914fd05c38e1665063ea8e0ffdf316dd9ed38904dff68e` |
| MobileApp.attachBaseContext(Context) | 0007 先完成 super.attachBaseContext；0011 再把实际 MobileApp this=v2 传入 Bootstrap.install。此时有效 Context 存在于调用者，但 Bootstrap 未保存在公开可取位置。Exception/LinkageError 被记录进 ReleaseIntegrity。 | `ev_2d9b3124d66987f52db3d966c8b2e86a86e29b719f08424c8cb8d8a11218c212` |

表中偏移为 DEX code-unit 十六进制偏移，不是 Java 源码行号。设备栈的 123/135/169/196/231 则为 Lead 提供的运行栈源码行号。

## 旧空集合同缺口

[loader-contract.json](loader-contract.json) 的 30 项中，空集断言只运行 `OpenPluginLoader.scan(emptyDirectory, ...)`，检查 manifest map 和 failures map 为空。它没有执行 MobileApp.onCreate 的无 UI 分支、App singleton 生命周期、宿主 Compose OverviewCard 或 OpenPlayers.stamp 的 Context 来源。测试还将 App/Context 等 Android 边界替换为 shim。因此旧 `empty clean startup` 标签并不构成空插件完整进程首启通过的证据。

本轮没有用新增 shim 测试、DEX 重组成功或包静态验签替代设备启动回归。Lead 已取得真实栈并负责对照最终安装包 hash；本 worker 不再扩大审计，也不新增宽泛测试。

## 最小反馈与边界

最小回归场景沿用已发生的真实设备路径：保留本体和设置，确保无 UI/播放器插件，冷启动进入宿主管理页并绘制 OverviewCard。关键反馈为同一调用链不再触发 null Context NPE；空结果不缓存，以免后续有效 Context 或正常加载路径持续读到伪空缓存。是否修复成功以 Lead 的候选包和实际设备结果为准。

本 worker 只写本报告。没有本轮编译或异步任务；没有创建 `/tmp/rev-kore-empty-loader` 中间件。其他 singleton、完整 Bootstrap 异常表和媒体功能审计在 Lead 收窄任务后停止。
