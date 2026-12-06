# 原生音频同步侧栏接入定位（task-1）

## 结论与边界

采用 **append 真正的 `PlayerSheet.MpvAudioSync` 枚举常量 + 统一 PlayerSheets 派发 identity guard + 原样 `PlayerPanel`**。两种设置入口都已有 `Function1<PlayerSheet>`，保持原入口位置即可切换面板，不扩展 `SettingsPage`，不改现有映射表，不触碰字幕/音频后端。

本报告来自最新输入 DEX 和 lead 已生成的 smali，只做静态定位。未重复反编译、未运行设备、未构建、未提交或推送。已加载 `ponytail`、`reverse-engineer-anything`，使用实际 Craft 0.6.1 Android schema；Deep 已开。

交付收尾已清理本任务临时反编译树。下文 `/tmp/rev-kore-native-panel` 链接记录当时定位，不代表文件继续驻留；按 [重建说明](<../README.md#重建>) 可从固定 UI 1.0.22 恢复相同输入和原始备份。最终验证摘要见 [专项与回归结果](<test-summary.txt>)、[DEX 隔离](<dex-isolation.json>)。

- 输入：[UI DEX](</tmp/rev-kore-native-panel/input/ui/classes.dex>)，SHA-256 `23432797d0b42b16b7484ae88d10acb74b47b4e89632e46aeeef0df77a6b050b`。
- 已有 smali 根：`/tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/`。
- 以下所有寄存器/行号均指该输入，而非后续 patched tree。
- 尺寸参数以本报告中的 **槽位与指令语义** 为准，替代先前消息中的暂定 width/height 名称。

## 1. 两层状态：外层 PlayerSheet 与设置钻取 SettingsPage

[PlayerSheet](</tmp/rev-kore-native-panel/build/baseline/PlayerSheet.smali#L1-L89>) 为 `public final enum extends java.lang.Enum`，并非 sealed/open 类型；新增普通对象或子类会与现有 check-cast/ordinal 契约冲突。原 ordinal：

```text
0 None, 1 Speed, 2 Audio, 3 VideoTrack, 4 Subtitle,
5 Url, 6 Cast, 7 DanmakuSearch, 8 DanmakuSettings,
9 DanmakuStyle, 10 DanmakuDelay, 11 Scale, 12 Engine,
13 Disc, 14 Episodes, 15 Settings, 16 Parse.
```

新增常量须 append 为 ordinal `17`；增加 field、`<clinit>` 初始化及 `$values()` 数组项，保留原 0–16 的对象/顺序。`$ENTRIES` 已由 `$values()` 结果构建，继续复用即可。原 `$values()` `.registers 18`、`<clinit>` `.registers 3`，扩容 `$values()` 时核对新最高寄存器与 `filled-new-array/range` 范围。

[SettingsPage](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/SettingsPage.smali#L33-L179>) 是独立枚举：Root0/Sleep1/Url2/Repeat3/Skip4/LongPressSpeed5/BottomProgress6/PlayerInfo7/Engine8/Style9。原生「长按倍速」位于 **SettingsPage.LongPressSpeed**，并非 `PlayerSheet.Speed`。

[PlayerSettingsPanel](</tmp/rev-kore-native-panel/build/baseline/PlayerSettingsSheetKt.smali#L2590-L2753>) remember 一个 `MutableState<SettingsPage>`，初始 Root，`AnimatedContent` label=`settingsDrill`。getter=`PlayerSettingsPanel_fPzlwME$lambda$1(MutableState):SettingsPage`，setter=`...$lambda$2(MutableState,SettingsPage):void`；`...$lambda$3$0(MutableState):Unit` 将其置 Root。ordinal 只用于 pageForward/pageBackward 动画方向。

### 为什么外层真枚举路线更小

classic 根内容已有内层 page-state，但 modern 的媒体分组只捕获外层 `Function1<PlayerSheet>`，没有内层 `Function1<SettingsPage>`。扩 `SettingsPage` 需要改 modern 闭包捕获链或搬入口；外层真枚举路线让两入口一致，不改既有闭包结构、不移动音频行。

## 2. classic / modern 精确入口

### classic

[根内容方法](</tmp/rev-kore-native-panel/build/baseline/PlayerSettingsSheetKt.smali#L2910-L2923>)：

```text
PlayerSettingsPanel_fPzlwME$lambda$5$1(
  PlayerSession, Function0, Function1, MutableState,
  ColumnScope, Composer, int):Unit
.registers 34
```

`p0→v0=session`，`p1→v1=onDismiss`，`p2→v2=onSheet:Function1<PlayerSheet>`，`p3→v3=inner page-state`，`p5→v9=composer`。

[音轨行后](</tmp/rev-kore-native-panel/build/baseline/PlayerSettingsSheetKt.smali#L4700-L4730>) 原调用：

```smali
invoke-static {v0, v9}, Lcom/github/tvbox/osc/mobile/ui/player/MpvAudioRow;->classic(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Landroidx/compose/runtime/Composer;)V
```

扩为 `(session,onDismiss,onSheet,composer)` 的新 helper 调用可直接用 `{v0,v1,v2,v9}`。此处都是低寄存器，保持生产原方法 `.registers 34`。

[既有音轨点击回调](</tmp/rev-kore-native-panel/build/baseline/PlayerSettingsSheetKt.smali#L5434-L5449>) 已示范先 `onDismiss.invoke()`，再 `onSheet.invoke(PlayerSheet.Audio)`。

### modern

[媒体分组](</tmp/rev-kore-native-panel/build/baseline/ModernPlayerSettingsKt.smali#L3507-L3520>)：

```text
ModernSettingsRoot_hAhCLxo$lambda$0$4(
  PlayerSession, Function0, Function1, ColumnScope, Composer, int):Unit
.registers 29
```

`p0→v0=session`、`p1→v1=onDismiss`、`p2→v2=onSheet:Function1<PlayerSheet>`、`p4→v15=composer`。

[现有音频行](</tmp/rev-kore-native-panel/build/baseline/ModernPlayerSettingsKt.smali#L3914>) 调用可同样扩为 `{v0,v1,v2,v15}`，无需修改捕获类/构造器。

[openAfterDismiss](</tmp/rev-kore-native-panel/build/baseline/ModernPlayerSettingsKt.smali#L4648-L4658>) 精确签名：

```text
ModernSettingsRoot_hAhCLxo$openAfterDismiss(Function0,Function1,PlayerSheet):void
.registers 3
```

先 F0 invoke，后 F1 invoke；沿用该顺序即可。

## 3. 统一 PlayerSheets 派发和 guard

[统一派发方法](</tmp/rev-kore-native-panel/build/baseline/PlayerSheetsKt.smali#L989-L1067>)：

```text
$r8$lambda$gJq6GCOUMW-znmUwi2ds52vnP7Y(
 PlayerSheet,Function0,boolean,PlayerSession,Dp,Function1,
 boolean,Function0,Function0,Function0,String,List,int,int,
 Function1,Function1,List,List,int,Function1,Composer,int):Unit
.registers 38
```

关键槽：`p0=currentSheet`，`p1=onDismiss`，`p2=visible`，`p3=session`，`p4=传给PlayerPanel的第二个Dp槽`，`p5=onSheet`，`p6=inline`，`p20=composer`（函数开头 `v10=p20`）。注意 p0 实际绝对寄存器为 v16，p1=v17 等；调用新 helper 若使用非 range invoke，先 `move-object/from16` 搬到低寄存器。

推荐在 `:cond_25` 后、读取 `PlayerSheetsKt$WhenMappings` 前检查 `p0 == PlayerSheet.MpvAudioSync`，独立 `startReplaceGroup(uniqueKey)` → 新 panel helper → `endReplaceGroup`，跳至既有 trace 收尾。其余路径原样落回原 switch。identity guard 命中新页后不读取 mapper；不必给新常量加映射 case。

[isPagePanel](</tmp/rev-kore-native-panel/build/baseline/PlayerSheetsKt.smali#L16383-L16423>) 仅 None/Speed/Scale/Audio/VideoTrack 的映射值 1–5 返回 false，其余（包含未映射值0）返回 true。因此新常量已自然成为 page panel，不加 guard、不改返回逻辑。

### 外层导航/返回/关闭

- 入口：复用既有 `onDismiss()` → `onSheet(MpvAudioSync)`。
- 面板 Header 左箭头 `onBack`：捕获相同 `onSheet`，调用 `onSheet(PlayerSheet.Settings)`。Settings composition 重建，inner page-state 从 Root 起步。
- 面板 Header 右关闭 `onDismiss`：原样接外层 `p1`，回到 None 的既有行为。
- 现有 [Host BackHandler](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerHostKt.smali#L29588-L29652>) 用于非 None sheet 的系统返回，走 host 关闭；不与 Header 左箭头混为一谈。若要求系统返回也回设置根，应另立需求，不顺手改现有契约。

## 4. PlayerPanel 精确参数（以此表为准）

[PlayerPanel](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelKt.smali#L5572-L6006>)：

```text
PlayerPanel-vVIl1s8(String,String,boolean,Dp,Dp,boolean,boolean,
                  Function0,Function0,Function3,Composer,int,int):void
.registers 52
```

| 槽 | 语义/建议传值 |
|---|---|
| p0 | title=`音频同步` |
| p1 | subtitle，可 null |
| p2 | scrollable，默认 true（default-mask 0x4） |
| p3 | 旧调用传 playerMaxHeight 的第一个Dp槽；复制原 settings 传值 |
| p4 | 第二个Dp槽：在 overlay lambda 中作为 topOffset；**不是 maxWidth** |
| p5 | forceBottom，默认 false（default-mask 0x20） |
| p6 | visible，原样传外层 PlayerSheets lambda 的 p2 |
| p7 | onBack，返回 Settings |
| p8 | onDismiss，外层关闭 |
| p9 | `Function3<ColumnScope,Composer,Integer,Unit>` 内容 |
| p10 | Composer |
| p11 | Compose changed flags；不要把250ms动态值标为固定不变 |
| p12 | default-mask；空subtitle+默认滚动+默认forceBottom可沿用0x26 |

尺寸证据：[overlay约束](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelKt.smali#L198-L297>) 对传入的Dp计算 `BoxWithConstraints.maxHeight−offset`，scrim/面板 TopCenter 加同样 paddingTop。[playerMaxHeight](</tmp/rev-kore-native-panel/build/baseline/PlayerSheetsKt.smali#L16459-L16560>) 在横屏返回 null、竖屏返回 `screenWidthDp*9/16`。当前主方法第一个Dp槽被保留/回传，实际 overlay闭包只捕获第二个Dp槽。最稳妥是按原 Settings 路径逐槽复制：p3=`inline?null:playerMaxHeight(c,0)`，p4=外层原Dp，避免新增布局推导。

p6 visible 的证据：[LaunchedEffect](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelKt.smali#L6770-L6891>) 将其写入 remembered visibility state，再驱动 AnimatedVisibility。p5 forceBottom 与 `windowLayout.landscape` 决定 bottom/右侧布局；[原生位置与动画](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelKt.smali#L344-L500>) 已处理 `panelEnter/panelExit` 和 `CenterEnd`，直接复用，不新增动画。

## 5. 原生内容、颜色和间距

这些 [PlayerPanelKt helper](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelKt.smali>) 会自行 `isModernUi` 分支转到 [PlayerPanelModernKt](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelModernKt.smali>)，调用方不手工分两套颜色/字体。

```text
PanelHeader(String title,String subtitle,Function0 onBack,Function0 onDismiss,Composer,int):void
PanelRow(String title,String subtitle,boolean selected,ImageVector,Function0 onClick,Composer,int changed,int defaults):void
PanelInfo(String label,String value,Composer,int):void
PanelSection(String title,Composer,int):void
PanelDivider(Composer,int):void
PanelChip(String title,boolean selected,Modifier,Function0,Composer,int,int defaults):void
PanelSpacer(int,Composer,int,int defaults):void
```

- Shell 背景取 MaterialTheme.colorScheme.surface；当前原生播放上下文的深色主题自然继承，不读 Android Activity 的 colorAccent/textColor，不加硬编码色。
- scrollable shell 已有纵向滚动，内容 padding start/end=16dp、top=4dp、bottom=16dp；[依据](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelKt.smali#L7853-L7917>)。Header 自带安全区、关闭和返回。
- classic PanelRow：fillMaxWidth、clip 10dp、clickable、水平8dp/垂直12dp；主文 onSurface，副文 onSurfaceVariant，选中 primary；[依据](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelKt.smali#L4535-L4596>)。
- classic PanelInfo：行 padding 水平8dp/垂直7dp，label宽64dp，value weight1；12sp；[依据](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelKt.smali#L3856-L4152>)。
- classic PanelSection：12sp Medium/onSurfaceVariant，start8/top14/end0/bottom6dp；[依据](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelKt.smali#L5294-L5350>)。
- classic PanelDivider：左右8dp、1dp高、outlineVariant alpha0.25；[依据](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelKt.smali#L2351-L2428>)。

### PanelInfo 长文本是否截断

**classic/modern 默认均不限制行数，正常换行展开。**

- classic label/value 都调 `Text-Nvy7gAk`，default-mask=`0x3ffe8`，覆盖 overflow/softWrap/maxLines 默认，未强制省略；[value调用](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelKt.smali#L4035-L4152>)。
- modern wrapper 调 `ModernPanelInfo(label,value,0,null,c,flags,0xc)`；0x4默认位把maxLines设 `0x7fffffff`；[wrapper](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelKt.smali#L3791-L3811>)、[默认处理](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelModernKt.smali#L1917-L1936>)。内部虽然显式overflow Ellipsis，但默认maxLines无限；[value调用](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerPanelModernKt.smali#L2241-L2304>)。无需新文本组件，也无需对诊断info手动截行。

## 6. 现有 speed / subtitle delay 复用边界

[长按倍速内容](</tmp/rev-kore-native-panel/build/baseline/PlayerSettingsSheetKt.smali#L6568-L6827>) 仅原生 PanelRow+PanelDivider，2.0x/3.0x/4.0x；点选调用 `session.updateLongPressSpeed(F)` 后回 Root。这证明三条操作行与 native shell 的组合已是现有模式。音频调整行需要保持面板打开，避免复制其回 Root 的 click 行为。

[字幕时间轴](</tmp/rev-kore-native-panel/build/baseline/PlayerSheetsKt.smali#L3040-L3228>) 是 FlowRow+PanelChip，值为−1000/−500/+500/+1000ms，回调最终 `session.shiftSubtitle(J)`；只复用组件模式，避免复用字幕业务回调。

另有 `PlayerSheetsKt.DelayAdjustCard(String title,String hint,String value,Function0 minus,Function0 plus,Function1<String> input,Composer,int):void`，带16dp圆角、surfaceContainerLow、14/12/14/8dp padding和自定义文本输入。当前需求只有±50ms/归零，不必引入其输入/解析路径，直接三条 PanelRow 更小。

保留 [MpvAudioHost](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/audio-host-src/com/github/tvbox/osc/mobile/ui/player/MpvAudioHost.java#L29-L109>) 的 state/current/adjust/info/headline；requested 与 confirmed 分开显示，切集/换播放器时 token、request、player identity 继续失效；panel自身dispose停止250ms回读。旧AlertDialog show入口改由新路由取代，后端原字节保留。

## 7. 全 UI 枚举消费核对

搜索边界：现有 `/tmp/rev-kore-native-panel/smali/ui` 整树和对应单个 UI DEX（8322类），不是历史测试fixture或旧解包目录。Craft 已分页读完 PlayerSheet 的171条直接引用/77个caller；另检索全部33个 PlayerSheet 入参/返回声明和 `values/getEntries/ordinal`。

需增加新页 guard 的 exhaustive 派发 **仅** 统一 `PlayerSheetsKt.$r8$lambda$gJq6GCOUMW-znmUwi2ds52vnP7Y`。

- `PlayerSheetsKt$WhenMappings` 是全树唯一 `PlayerSheet.values()` consumer，按values长度动态分配数组；新enum append后长度18，新槽保持0。
- 映射数组的两个consumer：统一派发（default有异常路径，因此guard）和 `isPagePanel`（default true，不抛异常）。
- [PlayerSheets入口 ordinal](</tmp/rev-kore-native-panel/build/baseline/PlayerSheetsKt.smali#L11227>) 只用于 Composer.changed；不走exhaustive switch。
- [PlayerHost ordinal第一处](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerHostKt.smali#L24684-L24720>)、[第二处](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerHostKt.smali#L29520-L29575>) 也只用于 Composer.changed/LaunchedEffect key。
- Host第3处ordinal是 [Lifecycle.Event](</tmp/rev-kore-native-panel/smali/ui/com/github/tvbox/osc/mobile/ui/player/PlayerHostKt.smali#L30661-L30697>)，不是PlayerSheet。
- MobileRoot/DetailScreen 的 PlayerSheet setter/getter 和合成回调只更新状态；非PlayerSheet枚举的其它ordinal/switch原样保留。
- 静态扫描覆盖直接字节码；反射/JNI/运行时加载不在该证据能力内。

## 8. Craft 证据索引

| 证据 | 内容 |
|---|---|
| `ev_3286a6a052bddc441d1cfb6d3ae1c1d450f73411bd00012a40d37796d0d718d4` | PlayerSheet为final enum，现有字段、方法与寄存器 |
| `ev_958671cc64825015b88a6184a26386748338985fb1512e6274c90f7faead1b53` | PlayerPanelKt精确签名/寄存器 |
| `ev_0063cdbd154ec749e701833e595f6e675602d128e0ef63f70fa9eb43761b225c` | modern组件精确签名/寄存器 |
| `ev_94e78395df9f48c61b15a103b59fce75cad7c9b27c1aed72742fad25b315c2fc` | SettingsPage统一派发，原生长按模板 |
| `ev_75694e60c310dc7b59ae53f7d67fc5644f35e7348d13101d9462a881af935974` | openAfterDismiss点击顺序 |
| `ev_c4e61502b2aa413992bf906b5fadff42cb6346521b1fe7513ab8dedd08b213af` | isPagePanel默认true，无exhaustive throw |
| `ev_d11050793f7309cebc81e656d0cbcba3eef9641da981265a636b65b6e08463dc` | PlayerSheet直接引用0–59/171 |
| `ev_7790aea59558f1570b6b90106ac8bd6043d2e39a28f02cb2855a3e2b8e779338` | PlayerSheet直接引用60–170/171 |

## 最小实施清单

1. append真枚举MpvAudioSync，保持原ordinal和entries契约。
2. 两个设置根原调用传已有onDismiss/onSheet到新入口行；非MPV沿用原隐藏条件。
3. 统一Sheets分派前增加identity guard；所有错误/非MPV短路也平衡Composer group。
4. 复用原PlayerPanel+PanelInfo/PanelSection/PanelRow，三条调整行保持可达。
5. 250ms回读由composition生命周期托管，退出/换流后停止；不改变现有音频提交/确认逻辑。
6. 专项静态/汇编与可见性测试由lead实施；本定位报告未声称设备验证。

省略：未扩SettingsPage、未搬入口、未新增主题/尺寸/动画、未读取无关数据。剩余验证：新实现的Compose组/参数寄存器与实际设备表现需单独审阅/测试。

## 9. 新实现只读审阅（lead 追加委托）

这次变更将音频设置入口切换到已有播放器侧栏，并用 composition 拥有的250ms观察器更新确认值。提交音频更改仍走原Host/MPV后端。按单播放器、UI主线程、每秒4次缓存回读的预期负载审阅。

已加载 `ponytail-review`，完整读取并串联：

- [导航动作](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/native-panel/src/com/github/tvbox/osc/mobile/ui/player/MpvNativeAudioAction.java#L8-L23>)。
- [观察状态](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/native-panel/src/com/github/tvbox/osc/mobile/ui/player/MpvNativeAudioState.java#L15-L82>)。
- [Compose侧栏](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/native-panel/smali/MpvNativeAudioPanel.smali#L1-L180>)。
- [接入补丁](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/native-panel/patch.py#L28-L102>)、原Host state/adjust/current/info/headline，以及 [实际音频格式化](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/src/com/koreplay/player/mpv/MpvPlayer.java#L562-L603>)。

### 审阅结论

**当前未发现必修缺陷。** 下列项已由源码/字节码对照确认：

1. `render(session,dismiss,onSheet,Dp,visible,inline,composer)` 的槽与统一guard对应；Dp传到原Panel p4、visible传p6，第一Dp继续走原playerMaxHeight调用；mask0x26保留原滚动/forceBottom默认。
2. `.registers 23/16/12/6` 的参数别名与局部变量不重叠；普通invoke参数最高v15，超v15入口参数先用from16搬低，13槽Panel调用使用range。双入口row生成也保留原p0绝对位置。
3. `rememberComposableLambda(...,true,...)` 提供受跟踪的重组作用域；其content读取 `snapshot.getValue()`，动态PanelInfo value没有错误标成常量。changed=6只固定常量label。
4. 观察器按session与dismiss身份remember；`DisposableEffect(state,state)` 仅启动一次，dispose removeCallbacks；失效binding先dispose后dismiss，不再次排队。调整回调检查active/current，旧回调不写新播放。
5. 实际/请求值分离，读取未知值保持未知；用Arrays.equals避免相同快照重组。字段前缀substring长度4/8/5与当前真实getAudioInfo协议相符。
6. 所有显式startReplaceGroup都有匹配endReplaceGroup；error空/非空共用同一外层group，新增条件只增减该group内原生行，三条调整行不受错误条件遮蔽。
7. 返回只调F1(Settings)；打开按dismiss→F1(MpvAudioSync)；右关闭继续原回调。真enum append与现有17项fallback不冲突。

### 验证边界

本审阅未执行构建、JVM测试或设备；lead已新增 [专项检查](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/native-panel/tests/check.py>)，其导航、pending/readback、±10000边界、dispose、source/token/player/EXO切换断言可供lead执行。运行结果由执行方报告，静态审阅不替代设备可见性/手势/长文本实测。

Verdict: 静态审阅通过，进入既定专项与封包验证；无需额外抽象、主题或动画改动。
