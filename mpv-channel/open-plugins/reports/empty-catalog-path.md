# Hotfix1 无插件启动：目录绘制调用链

状态：只读结论冻结。目标为 [Hotfix1 APK](../../out/open-plugins/host/Kore-Own-Open-Hotfix1-arm64-20261205-112409-851274.apk)，SHA-256 `de54c7b1c7eadfd8575e8cce1d99ae0969974e1a7574127b02e5981acc6706c7`。

## 真实 APK / DEX 观察

1. `MobileApp.onCreate` 无 `ui` 能力时在 `0x27–0x2e` 仅执行 `Hawk.init(this).build()` 后返回，跳过 `App.onCreate`；后者 `0x03` 才写 `App.instance`。`App.getInstance` 只读该静态字段。
2. `MainActivity.onCreate` 在 `hasCapability("ui")==false` 时调用 `showPluginManager()` 后直接返回；该分支不进入 `MobileUiPlugins.load/mount`。`showPluginManager` 在 `uiPlugin==null` 时通过宿主 `setContent` 建立目录页，`showPluginManager$lambda$0$3:0x109` 调用真实 `PluginManagerScreen`。
3. `OverviewCard` `0xa5` 读取 `loading`；为 false 时，`0xab` 直接调用 `OpenPlayers.hasInstalledPlayer()`，没有以 UI 能力或空目录跳过。空列表仍走此摘要分支。
4. 真实 `OpenPlayers`：`hasInstalledPlayer → registrations → installed`；`installed:0x03` 取 `App.getInstance()`，`0x07` 原值传入 `stamp(Context)`，没有 null 检查。`stamp:0x02` 直接调用该参数的 `Context.getNoBackupFilesDir()`。因此空宿主尚未初始化的 `App.instance` 会沿此路径到达解引用。

## 与设备栈、旧测试的关系

- Lead 已报告设备日志在 19:41:32 / 19:41:44 / 19:41:46 / 19:42:43 均为 `Context.getNoBackupFilesDir` 的 null receiver NPE，调用栈为 `stamp:123 → installed:135 → registrations:169 → hasInstalledPlayer:196 → OverviewCard:231`，且已安装 APK SHA 与上述 Hotfix1 一致。本 worker 未读取设备日志，此处明确引用 Lead 的运行证据。
- 旧23断言只检查 [catalog_check.py:109–112](../tests/catalog_check.py#L109-L112) 的空目录分组、规格和 `needsUi`，并未执行 Compose `OverviewCard`；其 [OpenPlayers stub](../patch_catalog.py#L239-L241) 的 `hasInstalledPlayer()` 仅返回布尔字段 `available`，从未触及真实 `App.getInstance()/stamp`，所以该初始化边界未被覆盖。

## Craft evidence IDs

| 事实 | Evidence |
|---|---|
| Hotfix1 身份与两份 DEX | `ev_a3d1f9f8c5318b5d41f0cd840d9d7d76d74ae6b8af82c912e73c16858b84b0b4` |
| MobileApp 无UI分支 | `ev_53bab0eb6dff785e56b971d0aeba18e6c8dedfd5eca103d0d323332c6a832b7b` |
| App.onCreate 写 instance / getInstance 只读 | `ev_5ec83496d58503fe50cd802466af9563807af62b8f726422a520e2c59dbc563b` / `ev_7206a053444e32e532cf95bcb26af320809a1db0558e175456130a130b489256` |
| MainActivity.onCreate / showPluginManager / Compose根调用 | `ev_426fe492011d84946f53aaac06a1d7bc0b94dcf241cf7c2589a46b9e82a4a865` / `ev_452845291e0ff32022033636b4389537f1ef70b25fa57dbe3b0c6afb1561dda7` / `ev_1b4df0eea1c5e9a3a83dd550924a7f3ab028a593d457e9726f9f3e989bd3a28d` |
| OverviewCard / hasInstalledPlayer 真实调用者 | `ev_ac1907031fa9ed6b871c08dd39e8b5f3dd8cda30c7cea227edc532266175adfb` / `ev_b1c98823b3a1cd135d2f33cb4479bdcadc2d265c2f8fda265a2c48d2a61dd459` |
| hasInstalledPlayer / registrations / installed / stamp | `ev_2d51a7fbcc5dd4123a1ac51352e5aac21e69867718e52cf7ddcd60ecf02ed973` / `ev_f15182b1a4d83589180186e755db77110316c946ab6b6c20f7ea66607e302a18` / `ev_a584c152dfbece64a12265a034ff95230fe68bf0b8660f8c2c096b504fa879af` / `ev_43d47ca1ea8a0c92c4c7981646f913f8af2cca0d8bb276cd8b94d3c058ffc624` |

## 边界

本 worker 仅新增此报告；未改生产、最终包、原检查器或共享 Craft brief/plan/handoff，未运行 phone/adb、安装、清数据或提交。无后台任务、无本轮临时目录。按 Lead 最新分工，停止全类审查和重复红脚本；实际 seam 红绿由 players worker 负责，Lead 负责修复 DEX 与类型验证。以上是 APK 静态链路与独立注明来源的设备证据，不声明修复已在设备解除闪退。
