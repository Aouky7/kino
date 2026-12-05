# 插件列表随安装扩展：静态核对（2026-12-05）

## 结论

Kore Own 支持安装扩展插件后动态增加管理列表项与功能入口。当前实现采用“固定内置目录 + 动态 extension 分组”，播放引擎分组仍只登记 EXO / Media3 和 IJK。MPV 已接入播放通道和宿主 API 合同，其管理目录登记尚未补齐。

本轮核对代码和包内数据，未执行设备安装、移除、重启或界面操作。

## 固定输入

- 已按用户要求读取 [GOAL.md](<../../GOAL.md>) 和 [host-routing.md](<../docs/host-routing.md>)。
- 当前核对 [v11 APK](<../out/audio-candidate/Kore-Own-MPV-Audio-arm64-20261205-084805-365324.apk>)，SHA-256 `3da37746040b8f96224b737cd4867affde06c36a7655b48f2ffd5919c205cec8`。
- 包名 `com.koreplay.ownapp`，版本名/号 `1.6.0 / 10009`，UI `1.0.21`、MPV `1.0.6`。参见 [构建记录](<../out/audio-candidate/Kore-Own-MPV-Audio-arm64-20261205-084805-365324.build-record.json>)。
- UI DEX SHA-256 `dc0d1267846ee2d16b8dd0ff5b89625284fe795ed90a45e36066980e4ea95825`；现存构建 DEX 已与构建记录核对。UI 调用引用另由 Craft 直接读取该 DEX。
- 本记录区分原始 DEX 静态观察、构建元数据、推导及设备验证。已载入技能 `reverse-engineer-anything` 与 `ponytail`。

## 三处列表的实际来源

| 位置 | 实际机制 | 安装后的变化 |
|---|---|---|
| 设置中的“插件管理：N 个已安装” | UI 协程调用 `PluginPackageInstaller.installedPlugins(context).size()` | 数量来自扫描并验证后的已安装集合 |
| 插件管理中的内置分组 | `PluginManagerScreenKt.<clinit>` 构造 `pluginGroups` 和 `allPlugins` | 安装/移除更新既有行状态；新增内置 ID 还需目录登记 |
| 插件管理中的“扩展功能” | 从已安装列表筛选 `getExtension()==true`，合并不在固定目录中的失败 ID，去重排序并生成行 | 合同匹配的 `kind=extension` 插件可动态追加；名称/描述有清单和回退路径 |
| 软件设置的扩展功能入口 | `MobileExtensions.load` 调用插件注册，UI 读取 `ExtensionRegistry.getSettingsEntries()` | 提供设置入口的扩展在重新打开应用、成功加载并注册后出现 |

### 安装扫描与生效时点

`PluginPackageInstaller.installedPlugins` 枚举 `Context.getNoBackupFilesDir()/plugins`，逐包执行 `validate`，要求文件名匹配 `<pluginId>-<abi>.koreplugin`，并读取版本、顶层 `kind`、标题和描述。它没有把扫描限制为管理页的固定七个 ID。

`PluginManagerViewModel.installPackage` 成功后调用 `refreshInstalled`；同时明确显示“已安装，重新打开应用后生效”。管理状态刷新与新代码/功能入口生效是两个时点。

扩展注册约定为：加载 `com.github.tvbox.osc.mobile.ext.<id>.PluginEntry`，构造实现 `MobileExtension` 的实例，调用 `register(ExtensionRegistry)`。宿主提供 `settingsEntry`、`page`、`navTab`、`detailTab` 等接口。新插件仍需匹配签名身份、ABI、host/extension API 与符号合同；只增加一个文件名或标题不等于完成注册。

## MPV 的具体遗漏

实际 v11 APK 的宿主 `pluginSystem.apis` 包含 `mpv=1`，已嵌入 MPV `1.0.6`。MPV 清单顶层未声明 `kind=extension`；`nodeprojects` 和 `zhuiju` 则明确声明该值。

但 `PluginManagerScreenKt.<clinit>` 中：

- 界面目录：`ui`。
- 运行环境目录：`java / python / node / quickjs`。
- 播放引擎目录：`media3 / ijk`。
- 以上固定目录均没有 `mpv`。

动态追加正常已安装项时又只筛选 extension，因此 MPV 成功安装且没有失败记录时，既不在播放引擎固定目录，也不会进入扩展分组。由此推导：已安装总数可以增加，而播放引擎仍显示 `2/2`、MPV 管理行缺席。

这说明管理界面尚未覆盖新引擎，不据此判断 MPV 播放失败，也不把截图的已安装总数反推为具体某个插件已在设备上加载。

此外，`OverviewCard` 的“至少安装一个播放引擎”检查也只检查 `media3 / ijk`；`pluginTitle` 固定映射没有 MPV，`rememberTitles` 又只记 extension 标题。相关位置见 [管理页分析文本](</tmp/rev-kore-audio/smali/host2/com/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt.smali:3461>) 和 [标题逻辑](</tmp/rev-kore-audio/smali/host2/com/github/tvbox/osc/mobile/plugins/manager/PluginManagerViewModelKt.smali:109>)。

若下一轮补齐 MPV 的管理表现，最小范围是：

1. 将 `mpv` 登记到播放引擎目录；分组分母由三项列表自然得到。
2. 同步 `OverviewCard` 的播放引擎可用性检查。
3. 为内置 MPV 补标题映射，覆盖安装/移除消息、管理行等调用位置。
4. 验证 MPV 单独安装、移除、失败及 EXO/IJK/MPV 共存的管理状态和计数。

保留现有播放器路由与扩展注册机制即可；本轮仅确认，以上改动尚未实施。

## Evidence

完整记录见 [Craft 证据包](<plugin-list-evidence-20261205.json>)。

- 当前 APK 身份：`ev_b7ec65ef99a5504be3971428ccbaeb27d9c8a90e73a45c4e25e0af713d84434a`。
- 固定内置/播放分组：`ev_d2a6b85729fe5694fb55efbcfd1ea599e4072c1b7d295e6a3abc9aa5ca07900e`。
- 已安装目录扫描、extension 标志：`ev_90ae9bf100ebaff821213959889c7a11041ed313d1c5b0826059593cbdd74570`。
- 动态 extension 筛选：`ev_7d12aea8e5dc0c0025c18a661f5eb25d38bf1d381ceb2eac5e32d13426b84c1c`（该方法指令 90–249/329，分页观察）。
- 生成“扩展功能”分组：`ev_ae39b2d75d91be7656c4f3b9591e5a83b75873168379231f993ac30a4bd91691`（该方法指令 250–281/329，分页观察）。
- 扩展入口加载与注册：`ev_232f04a1f9ad0cab3012c655783ed4347e251e10f5b143b5e24e8ebde0ae66c8`。
- Registry 接口：`ev_096a20f1dc94bf308d628c1a1e961d9e28f29a6c1e7feb41ea59b048bbbf530a`。
- 当前 UI DEX 的 SettingsScreen 直接调用 `getSettingsEntries`：`ev_d5da227f2621ea405a77de09e24166c70319940c7782d3d2deb0fcbfd5c311a4`。
- 安装成功后刷新及重开提示：`ev_534a948f2c97eb96a2b785262beb5f94fb7d49c3130ac5ea63340039cfc56ef9`（该方法后段 40–104/105）。

清单种类和宿主 apis 使用只读 ZIP/JSON 提取核对，属于普通工具观察；没有为其伪造 Craft Evidence 编号。静态指令分页的覆盖边界保留如上。

## 待设备验证

未知 extension 包的新增、重开后设置入口、移除后入口变化，以及 MPV 管理目录补齐后的状态交互均待实机验证。当前结论已足够回答列表扩展能力与 `2/2` 的代码原因。
