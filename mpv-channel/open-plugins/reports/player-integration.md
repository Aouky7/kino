# task-3：开放播放器注册与点播选择

## 状态与范围

实现位于 `com.koreplay.plugins.open.OpenPlayers`，放入 host2。播放器类别新增清单可以在没有新增宿主 ID 分支的情况下进入默认播放器设置、经典播放面板与现代播放面板，并经同一 Doikki `PlayerFactory` 建厂。旧 IJK=1 / EXO=2 / MPV=3 的 core factory 分支原文保留；外部入口 10–14 保留。

本任务保持直播专属菜单的旧 0..3 索引与切换循环；没有把新 ID 伪装成直播旧索引。core 显式 JSON `pl>=100` 已有通用 factory 分发，但直播独立选择菜单尚未动态扩展。短剧原固定 EXO 通路亦未扩展。

本成员未操作手机、未改 Craft 全局 target/brief/mode、未修改共享完整 smali 树、未总封包、未提交或推送。新桥的 Android/host 边界以 JVM doubles 验证，不能据此声明设备播放验收完成。

## 固定输入与技能

已读取技能目录，加载 `reverse-engineer-anything`、`ponytail`、`karpathy-guidelines`。当前成员 Craft Android tool 调用返回 unknown tool，CLI 也未在 PATH 暴露，因此本任务复用已安装 baksmali/smali/JDK/D8 做本地定向反汇编；没有伪造 Craft evidence。

- 当前固定 APK：`mpv-channel/out/audio-candidate/Kore-Own-MPV-Audio-arm64-20261205-084805-365324.apk`，SHA-256 `3da37746040b8f96224b737cd4867affde06c36a7655b48f2ffd5919c205cec8`。
- core DEX：`/tmp/rev-kore-audio/input/core/classes.dex`，SHA-256 `205cf61cef6953ba8b9087176c55d8f5150a7762b6caab63df0aad2d66864d73`。
- UI v11 DEX：`/tmp/rev-kore-audio/build/ui/classes.dex`，SHA-256 `dc0d1267846ee2d16b8dd0ff5b89625284fe795ed90a45e36066980e4ea95825`。
- 所有新增分析/构建中间件在 `/tmp/rev-kore-open-players`，没有编辑既有 v9 UI 共享树。

## 最小播放器合同

```json
{
  "pluginId": "sample100",
  "kind": "builtin",
  "category": "player",
  "title": "示例播放器",
  "displayOrder": 100,
  "player": {
    "engineId": 100,
    "factoryClass": "example.player.SampleFactory"
  }
}
```

新 ID 必须为整数 `100..2147483647`；1/2/3 只分别归属 ijk/media3/mpv，4..99（包括外部 10–14）保留。新 provider 使用 `kind=builtin` 或省略 kind，不借用 extension 的 `PluginEntry` 注册。

新 `factoryClass` 必须：

1. 在该插件认证 `compatibility.exports` 中声明 public C 符号，且该 owner 声明零参数 public static `create()` 的 M 符号。
2. 运行时通过 `Class.forName(name, false, loader)` 查到的类型可赋值给宿主 Doikki `PlayerFactory`。
3. 声明 `public static create()`，返回类型可赋值给 `PlayerFactory`，实际返回值也为非空 `PlayerFactory` 实例。

旧三个 ID 允许无 player 元数据回退，保持已部署旧包可用；即使添加元数据，旧 factory 仍由既有 PlayerHelper 分支负责。IJK 实际工厂是 core 匿名 `PlayerHelper$3`（默认）或 `$1(IJKCode)`（显式配置），还伴随 `loadLibrariesOnce`，故没有给它凭空换成新反射路径。Lead 为三个旧包添加的 factory 元数据是 legacy 标记。

同编号不同 provider：安装/启动路径由 plugin-loader 调用 `validatePair` 拒绝；registry 自身防御时隔离该编号所有参与者并逐 ID 记录失败，绝不按扫描顺序覆盖其中一个。相同 pluginId 的更新可替换原包，编号仍不得改掉既有 1/2/3。

## 对接 API

所有方法均为 `public static`：

```text
validateRegistration(JSONObject): void
validatePair(JSONObject, JSONObject): void
playersInfo(): HashMap<Integer, String>
choices(): List<kotlin.Pair<Integer, String>>
isAvailable(int): boolean
hasInstalledPlayer(): boolean
name(int): String
createFactory(int): xyz.doikki.videoplayer.player.PlayerFactory
getFailures(): Map<String, String>
```

`playersInfo` 的返回 ABI 为原有 HashMap，实例使用 LinkedHashMap 按 displayOrder 再 pluginId 稳定排序；10–14 保留在 core 列表，但本地三处 UI 选择仅列入可用本地播放器。

认证入口由 plugin-loader 提供：

```text
OpenPluginLoader.installedManifests(Context): Map<String, JSONObject>
```

registry 按插件目录文件 `name:size:mtime` 排序指纹缓存已认证清单；目录变化后重新认证，不在每次 Compose 绘制中重验所有插件。每次读取仍检查 `CapabilityBootstrap.hasCapability(pluginId)`，因此只有文件存在但未成功 stage 的包不会进入可用选择。静态初始化不触及 MPV 类型。

普通反射/链接/合同错误保存到 `getFailures` 并抛出带插件 ID 的 IllegalStateException；反射目标中的 VirtualMachineError/ThreadDeath 原样传播。`PlayerSession.play` 仅为新 ID>=100 添加 factory 错误消息与停止支路，旧 ID 的异常行为保留。plugin-catalog 已接手将 `getFailures` 合入其 manager refresh 失败集合，不在本任务重复修改 manager。

## 定向补丁面

- core `PlayerHelper.getPlayersInfo` → 认证 registry 动态表；旧公开 mPlayersInfo 字段保留 ABI。
- core 两条 `updateCfg` → 在现有分支之前增加 `engine>=100` 跳转；旧 IJK codec、native loader、EXO、MPV 指令原文保持。
- UI `PlayerSession.play` → 动态可用性、缺包名称及新 factory 可见错误返回。
- UI `PlayerSession.diagnosticReport/playerInfo` → 动态当前引擎标签。
- UI `PlayerSettingsSheetKt` → 动态经典选择和摘要。
- UI `PlayerSheetsKt` → 从原 core map 筛出已加载本地播放器，取消仅 1/2/3 限制。
- UI `ModernPlayerSettingsKt` → 动态摘要。
- UI `PlaybackSettingScreenKt` → 动态默认引擎选择和摘要。

音轨/字幕 adapter、`MpvAudioHost` / `MpvSubtitleHost` 桥、MPV 特有条件与生命周期保持；测试核对这些桥在 PlayerSession 中的引用计数未变化。

## 复跑与交接

```bash
python3 mpv-channel/open-plugins/tests/players_check.py

python3 mpv-channel/open-plugins/patch_players.py \
  --core-smali CORE_TREE \
  --ui-smali UI_TREE \
  --check --report PLAYER_PATCH_PLAN
```

去掉 `--check` 实施六类定向补丁。所有文件先预检，再逐文件临时文件 replace；二次应用和后段锚点漂移会在写入前终止。不是跨文件写入失败下的事务回滚。

生产桥编译后完整 host2 子树在 `/tmp/rev-kore-open-players/build/host2-bridge/com/koreplay/plugins/open/OpenPlayers*.smali`，仅包含 OpenPlayers 及其内部类，不含任何 test stubs。Lead 合入自己的完整 host2 树并重组。定向 patched core/UI 查询树在 `/tmp/rev-kore-open-players/patched`，不是完整组装输入；总封包应在 Lead 的完整 v11 树上调用补丁。

机器测试结果见 [player-check.json](<player-check.json>)；最终摘要和桥字节见 [player-delivery.json](<player-delivery.json>)。

## 测试与边界

生产 Java registry 的 JVM 测试使用独立编译的 `fixture.player.Factory100` JAR，registry 源码不登记该类名或 ID。通过认证清单入口的测试替身注入记录，真实反射选出工厂，并由该工厂创建具有独立 identity 的 AbstractPlayer。验证 legacy 三 ID、EXO-only、缺包、能力准备失败、移除、重复编号双方隔离与诊断、保留编号、整数/溢出、C/M ownership、错误类型、错误返回、空返回、普通工厂异常、致命异常传播、缓存读取与目录变化。

JSON 解析使用既有 `javax.json-1.0.4.jar`，其上窄 org.json API 适配器仅在测试使用；Android/host loader/capability 类型是测试替身。此层证明注册/选择逻辑，不证明 Android ART 的动态加载或媒体播放；真实安装/签名/兼容入口的整合由 plugin-loader/Lead 完成。

smali 层验证 core 两旧工厂方法减去新增 dispatch 块后与原文完全相等、方法/字段声明保持、check-only只读、二次应用失败、后段漂移全体零写入，以及 core/UI 窄树都能组装。设备端新播放器启动、画面/声音、Compose交互与原音轨字幕回归仍须在总构建后验证。
