# MPV 音轨/视轨显示 0 条：宿主合同缺口定位

日期：2026-12-04（Asia/Shanghai）。本轮按 Lead 指定只读定位，仅生成本报告；未修改源码、未操作设备、未提交或推送，未写共享 Craft brief/plan/findings/handoff。

## 结论

**当前 MPV 通道完成了基础播放控制、第三引擎分发和释放协调，尚未接入 Kore 的音轨/视轨/内嵌字幕轨道管理合同。** 音轨、视轨显示 0 条有确定的静态原因：已打包 `PlayerSession.tracks(TrackKind)` 只识别 IJK 与 EXO 实现，遇到 `MpvPlayer` 会直接返回空列表，期间根本没有查询 MPV 的媒体轨道。等待加载完成、装回另外两个插件，均不会补出这条分发路径。

另有第二处独立缺口：`PlayerSession.selectTrack` 同样只转发给 IJK/EXO；MPV 适配器实际 DEX 也没有轨道枚举/选择方法。只修列表显示仍会留下“看得到、选不动”。

Lead 本轮转述用户已确认“播放中切换引擎正常，但 MPV 音轨/视轨面板 0 条”。这是本轮用户运行观察；本报告的调用链结论来自源码/实际 DEX 静态复核。未读取用户该媒体的原始轨道数据，未独立重现其播放。

## 身份与诊断边界

| 输入 | SHA-256 / 说明 |
|---|---|
| 当前交付 APK | `7b58cf083986e0fd0af15c5b05f485df650709504e84f76389f3f8d7d1a16b7f`，见[构建记录](build-record.json:42) |
| 已组装 UI DEX | `3f1912e8669268f4e0b407a3c27eb4bdc5c897aae9e3cc48a788111f224758aa`，本轮重新计算 |
| 已组装 MPV DEX | `f3e80f3d3b9c414d04bce3f7b94ea4f76bdf447d9179249de7f10fe1fe3e4da8`，本轮重新计算 |
| 配套 Media3 DEX | `cb4dc32e9dc70e8dae8731a554e62ce9c27ae2b4b6bf1e9bd2f09321efba0fc4` |
| 配套 IJK DEX | `38b260e000d42b28abfc0bc3fc5813dbd19e5bf6825981770f22e767a9f5dfaa` |

已加载 diagnosing-bugs、ponytail、reverse-engineer-anything，复用既有反编译缓存和 Craft Android 显式 path 查询。仓库内未发现 GLOSSARY 或本区域 ADR。本轮限定静态定位，因此未执行设备反馈循环和修复/回归阶段；也未将静态扫描描述为播放复现。

已运行一次只读 DEX 检查命令 `PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY' ... PY`，用现有 Androguard 读取实际 UI/MPV DEX：枚举 `tracks`、`selectTrack` 的 `instance-of` 与调用指令，检查 MPV 父类/方法集合，再核对三份 Java 源码与[插件构建记录](plugin-build.json:6)的摘要。输出：

```text
STATIC_GAP tracks only IJK/EXO type gates; no MPV invocation
STATIC_GAP selectTrack only IJK/EXO type gates; no MPV invocation
STATIC_GAP MPV: AbstractPlayer subclass, no track contract and no track-list property references
STATIC_GAP MPV: all 4 old-plugin capability combinations reach empty list; media metadata never queried
uiDexSha256 3f1912e8669268f4e0b407a3c27eb4bdc5c897aae9e3cc48a788111f224758aa
mpvDexSha256 f3e80f3d3b9c414d04bce3f7b94ea4f76bdf447d9179249de7f10fe1fe3e4da8
Source hashes match plugin-build.json; no files written or runtime playback invoked
```

这是针对结构缺口的确定性信号；它验证分发遗漏，不模拟 native 解复用或实际 UI 绘制。诊断优先核对的三种解释为：宿主类型分发缺支、MPV缺轨道适配、底层数据未就绪。前两项已由实际 DEX 确认；第三项仍可能影响后续新实现的刷新时序，但不足以解释当前必走空列表的路径。

## 1. 宿主列表、选择与数据模型

### 列表入口

[PlayerSession.tracks](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSession.smali:11736>) 实际方法：

```text
tracks(TrackKind): List<TrackInfoBean>
  player = MyVideoView.getMediaPlayer(): AbstractPlayer
  if player == null: emptyList
  if hasCapability("ijk") && player instanceof IjkMediaPlayer:
      info = player.getTrackInfo()
  else if hasCapability("media3") && player instanceof ExoPlayer:
      info = player.getTrackInfo()
  else:
      info = null
  if info == null: emptyList
  Audio/Video/Subtitle -> info.getAudio/getVideo/getSubtitle
```

实际 DEX 的相关偏移为 `0x17` IJK类型判断、`0x28` EXO类型判断、`0x33`空值、`0x36`空列表。MPV直接继承AbstractPlayer，且不继承上述两类。因此另外两个插件有无安装的4种组合都不改变MPV结果。**这里没有 MPV 的 capability/type 分支。** 本轮证据 E1。

计数不是 native 缓冲值：

| 现有界面 | 读取入口 |
|---|---|
| [现代面板音轨](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/ModernPlayerSettingsKt.smali:3866>) | `session.tracks(Audio).size()`→拼接“条” |
| [现代面板视轨](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/ModernPlayerSettingsKt.smali:3986>) | `session.tracks(Video).size()` |
| [经典面板音轨](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSettingsSheetKt.smali:4666>) | 同一 `tracks(Audio)` |
| [经典面板视轨](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSettingsSheetKt.smali:4751>) | 同一 `tracks(Video)` |
| [字幕面板](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSheetsKt.smali:14747>) | `tracks(Subtitle)`；空则显示“这个视频没有内挂字幕” |

最后一条文案在MPV下也会落入同一个适配缺口，当前空列表不证明媒体没有内嵌字幕。

### 选择入口

[PlayerSession.selectTrack](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSession.smali:9289>)：

```text
selectTrack(TrackKind kind, TrackInfoBean bean): void
  currentPlayer = videoView.getMediaPlayer()
  保存当前位置、记录观看时间、pause
  mediaHash = MD5(request.url)
  IJK类型 -> IjkMediaPlayer.setTrack(bean.trackId, mediaHash)
  EXO类型 -> ExoPlayer.setTrack(bean, mediaHash)
  字幕kind则showSubtitle(true)
  200ms后seekTo(原位置) + start
```

200ms回调的实际实现见[延迟恢复](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSession.smali:267>)。MPV当前没有实际轨道切换调用；原有pause/恢复的周边行为并不代表已执行选择。证据 E2。

精确点击入口：

- [音轨回调](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSheetsKt.smali:12270>)：`PlayerSheets_0pPyTCo$lambda$1$1$0`→`selectTrack(Audio,bean)`。
- [视轨回调](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSheetsKt.smali:13670>)：`PlayerSheets_0pPyTCo$lambda$1$2$0`→`selectTrack(Video,bean)`。
- [字幕回调](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSheetsKt.smali:15882>)：`SubtitleSheetContent$lambda$1$0$0`→开启字幕→`selectTrack(Subtitle,bean)`。

### 共享模型

[TrackInfo](</tmp/rev-kore-mpv-channel/routing-worker/core-classes/com/github/tvbox/osc/player/TrackInfo.smali:15>)在core提供audio/video/subtitle三份列表、add/get方法；[TrackInfoBean](</tmp/rev-kore-mpv-channel/routing-worker/core-classes/com/github/tvbox/osc/player/TrackInfoBean.smali:6>)有：

```text
name:String, language:String, selected:boolean,
trackId:int, index:int, renderId:int,
trackGroupId:int, groupIndex:int, bitmapSubtitle:boolean
```

轨道条目 UI 用name作为标题、language作为副标题、selected作为勾选。name为空白时显示trackId，见[label](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSheetsKt.smali:16431>)。**name和language应始终提供非null值**：当前 UI 会对两者做isBlank/非空检查，见[条目读取](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSheetsKt.smali:2848>)。不需要重新设计列表面板或DTO。

## 2. EXO / IJK 已有实现

| 项目 | EXO（Media3插件） | IJK插件 |
|---|---|---|
| 枚举 | `ExoPlayer.getTrackInfo():TrackInfo`；通过`trackSelector.getCurrentMappedTrackInfo()`遍历renderer/group/format | `IjkMediaPlayer.getTrackInfo():TrackInfo`；读取内层`getTrackInfo():IjkTrackInfo[]` |
| 类型 | Media3 renderer type 1=audio、2=video、3=text | IJK track type 1=video、2=audio、3=timed text，和前者编号含义不同 |
| 标识 | bean.renderId=renderer；trackGroupId/groupIndex=group；trackId/index=group内轨道 | bean.trackId/index=遍历的全局轨道索引；所选项来自`getSelectedTrack(type)` |
| 显示过滤 | 限支持的轨道；去重TrackGroup、跳过未声明CC；字幕写bitmapSubtitle | 跳过attached-picture视频；字幕分支仅保留可识别文本，跳过bitmap字幕 |
| 选择 | `setTrack(TrackInfoBean,String)`→私有`setTrack(renderer,group,track,mediaHash)`；校验后`TrackSelectionOverride`+setParameters | `setTrack(int,String)`→内层`selectTrack(index)` |
| 记忆 | 仅音频选择分支保存group+track | 当前setTrack包装使用既有AudioTrackMemory保存索引 |

完整EXO枚举由E4a/E4b两页覆盖，选择由E5/E6覆盖；IJK枚举由E7a/E7b覆盖，选择由E8覆盖。二者都在Doikki AbstractPlayer之外提供Kore专有轨道方法；[AbstractPlayer本身](../../mpv-channel/compile-stubs/xyz/doikki/videoplayer/player/AbstractPlayer.java)没有轨道API，实际DEX核对见E10。

因此不能把EXO的group索引、IJK的数组索引或某一内核记忆值直接作为MPV track ID。MPV的音频/视频/字幕ID还应连同轨道类型使用，显示序号与后端ID分别保留。

## 3. 当前MPV缺失的接入点

实际类`com.koreplay.player.mpv.MpvPlayer`父类为AbstractPlayer；Craft枚举其完整方法集合未发现`getTrackInfo`、`setTrack`或`selectTrack`，见E3。[当前源码](../src/com/koreplay/player/mpv/MpvPlayer.java:19)与正式插件构建摘要一致。

[Session.start](../src/com/koreplay/player/mpv/MpvPlayer.java:301)只观察时间、时长、速度、缓存、暂停、seekable、宽高和旋转；[FILE_LOADED处理](../src/com/koreplay/player/mpv/MpvPlayer.java:424)仅采样duration/seekable/width/height后通知prepared。没有轨道列表快照、track-list相关属性、aid/vid/sid读回或选择分发。E3与本轮只读结构检查交叉支持。

[MPVLib](../src/is/xyz/mpv/MPVLib.java:60)已有typed getter、`observeProperty`、`enqueueCommand`，所以后续优先复用现有JNI合同，不需为了枚举轨道立即扩展C++或引入第三套播放器框架。具体属性在这份1.1.3桥上的可读性、刷新事件和响应仍需下一轮针对性验证。

这也与原[适配说明的范围](../docs/mpv-adapter.md:104)相符：轨道选择未接入。此前151项适配器检查覆盖基础控制/回调/释放屏障，不含真实轨道枚举或切换；不能把该通过数字解释为完整播放器功能覆盖。

## 4. 字幕需要分成两条路径

### 内嵌字幕轨道与输出

内部字幕列表同样受`tracks(Subtitle)`两类型分发限制。选择后还需处理实际字幕呈现、开关和偏移：

- [bindSubtitle](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSession.smali:3461>)给IJK接`setOnTimedTextListener`，给EXO接`setOnCuesListener`；无MPV专属绑定。
- [showSubtitle](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSession.smali:10850>)先更新开关和可见性，无外挂路径时还可能选择首个内嵌字幕。
- [updateSubtitleVisibility](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSession.smali:12500>)目前在SimpleSubtitleView与EXO MobileSubtitleView之间切Android可见性，没有把开关传给MPV。
- [shiftSubtitle](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSession.smali:10610>)更新通用外挂引擎与EXO内嵌延迟，没有MPV分支。

MPV底层可能按自身默认规则选择/渲染字幕；当前0条列表并不证明这种自动渲染也缺席。用户本轮未提供这部分观察。即便底层自动出现字幕，现有Kore开关也没有控制它的专属调用。

### 外挂文本字幕

[bindSubtitle](</tmp/rev-kore-mpv-channel/routing-worker/ui-classes/com/github/tvbox/osc/mobile/ui/player/PlayerSession.smali:3496>)对所有AbstractPlayer先调用`SimpleSubtitleView.bindToMediaPlayer(player)`；非空外挂路径的通用分支会设置subtitlePath并显示SimpleSubtitleView。[DefaultSubtitleEngine$2](</tmp/rev-kore-mpv-channel/routing-worker/core-classes/com/github/tvbox/osc/subtitle/DefaultSubtitleEngine$2.smali:38>)仅依赖`AbstractPlayer.isPlaying()/getCurrentPosition()`做时间同步，见E9。

因此**宿主外挂文本字幕存在可复用的通用通路**；这不同于MPV原生轨道管理缺口。尚未针对本媒体验证外挂格式、解析结果、暂停/seek同步，报告不将“未专项验收”写成“完全没有代码路径”。外挂PGS另有EXO专属处理，也不能自动视为MPV已兼容。

## 5. 最小后续补齐方案（本轮未实施）

### 第一层：音轨/视轨列表与真实选择

1. 在MpvPlayer新增与既有Kore风格一致的公开`getTrackInfo():TrackInfo`和明确带type+mpvId的选择方法；例如`selectTrack(int kind,int mpvId)`，kind合同另明定1=audio、2=video、3=subtitle。插件不依赖UI的TrackKind类，不修改Doikki基类，也不改成EXO/IJK子类。
2. 在现有WORK串行线程读取`track-list/count`及`track-list/N/{id,type,title,lang,codec,selected,...}`叶属性。优先用既有typed getter；不要假定`getPropertyString("track-list")`返回JSON。区分缺省/无效值，限制count与字符串长度，剔除封面图片等非可选视轨；没有title/lang时以非null默认值填bean。
3. `bean.trackId`保存真实MPV ID；显示序号另放index，不拿数组位置当后端ID。按type分入TrackInfo三列表，从底层selected/aid/vid/sid确定实际选中项。先在FILE_LOADED、prepared通知之前发布首份快照；后续轨道/选中项变化在WORK更新整份快照，UI getter只读已发布结果。
4. 在`PlayerSession.tracks`和`selectTrack`各增加同样的MPV能力+实际类型分支。列表转发getTrackInfo；选择在WORK发送`set aid/vid/sid <mpvId>`并处理reply/属性回读。列表和点击共用同一类型/ID合同，回归原有pause/200ms seek/start周边语义。不能以enqueue成功直接伪造selected。
5. 轨道变更必须给MAIN一个可观察刷新信号：最小可用Runnable listener配一项轨道revision状态。至少保证面板保持打开、暂停不再推进进度时也刷新勾选，而非依赖偶然的进度重绘。reset/release清空快照、撤销旧listener；旧session的快照/选择确认不得污染下一媒体。点击时重验当前会话、type和ID存在。
6. 当前目标是列表和选择，不复用IJK/EXO的持久化索引。若随后要记忆MPV选择，应按内核/媒体键隔离并重验，不把原有AudioTrackMemory整数原样当作MPV ID。

### 第二层：内嵌字幕的完整用户操作

在上述字幕列表/选择合同完成后，优先让MPV沿其现有视频Surface进行native字幕呈现，避免再实现一套cue解析器。给`bindSubtitle/updateSubtitleVisibility/shiftSubtitle`补MPV分支，将Kore开关和偏移映射到`sub-visibility`、`sub-delay`，并约定与宿主外挂文本字幕的互斥，防双层字幕。sid=指定ID、关闭/恢复和默认选择的具体行为要读回确认，不能把列表可见算成字幕功能完成。

此路径是最小设计建议；固定运行库对文本/ASS/bitmap字幕的实际输出、开关和延迟符号尚未实测。字体/颜色/位置等其余Kore字幕控件应逐项映射并验收后再声明支持，不能只复用同名UI标签。

### 打包合同也需同步

[package_channel.py](../package_channel.py:187)目前host.imports.mpv只提取工厂C行与create M行；mpv.imports.host只取Doikki的3个owner。后续新增接口时应同步：

- 插件compile stubs与imports.host加入实际使用的core `TrackInfo/TrackInfoBean`及字段/方法，精确匹配宿主exports。
- 新MPV exports包含枚举、选择及必要listener/字幕控制方法；UI的compatibility.imports增加它实际调用的MPV类/方法，保持现有gzip+base64换行符号集合与子集校验。
- UI和MPV版本递增、重新生成files/明文/密文摘要、GCM、应用层签名和宿主保护表；native四库、工厂编号与加载合同无需因此改变。
- 交付必须让新UI和新MPV配套安装。当前seed的一次性marker已存在，后续单独覆盖APK不等于用户已获得升级后的两插件；迁移/管理器覆盖导入需显式验证，保留未知用户自装插件与配置。

## 6. 后续最小反馈循环与测试信号

当前媒体轨道数量未知，故后续使用已知内容的固定小型多轨样片：至少2音轨（不同频率/语言）、2视轨（不同颜色/画面标记）、2内嵌字幕（可见不同文本）；另备无字幕/纯音频样片、外挂SRT。原始流清单先独立记录，MPV层ID允许不同于容器序号。

| 检查 | 明确的通过/失败信号 |
|---|---|
| 根因复现 | 实际MPV WORK读到audio/video轨道>0，而同一会话`PlayerSession.tracks(Audio/Video)`为0；修复后两层类型/ID/数量对应 |
| ID映射 | 用非连续ID的JNI double检验“显示第2项”选择真实ID；运行态记录点击kind/id和回读aid/vid/sid，二者相等 |
| 选择生效 | command reply无错、底层选中ID变化、UI唯一selected同步；音调/画面/字幕文本也实际变化；只有日志accepted不算通过 |
| 异步刷新 | 打开面板保持不关；加载完成、切轨、暂停状态下的轨道变化都能刷新，不依赖重进面板或进度tick |
| 生命周期 | EXO→MPV→IJK→MPV及切集/返回重进，快照属于当前player/session；旧回调被忽略，destroy/event(1)屏障继续保持 |
| 无轨与异常 | 无字幕确实为空；音频文件video为空；查询返回null、ID消失、旧条目点击均不发错误选择命令或导致会话退出 |
| 字幕完整性 | 选字幕→出现对应文本；关闭后无残留；恢复选中正确；正负延迟符合定义；无重复的native/Android字幕层 |
| 外挂文本 | 使用现有SimpleSubtitleView通路测试SRT、暂停、seek和延迟；分别记录它与native字幕的结果 |
| 既有回归 | EXO/IJK原列表/选择、播放位置、音画、用户配置历史收藏保持；正常单视轨显示1是有效结果，不应为了计数造条目 |

测试日志建议仅记录session/generation、kind/id、native counts、UI counts、reply及selected回读，不输出完整媒体URL或用户header。测试修改若进入下一轮，应以这套真实调用链为回归入口；目前仅静态定位，无性能推测。

## 7. 证据索引与未知项

本轮Craft均使用显式DEX路径；未切active target/mode或改共享调查内容。

| 编号 | Evidence ID | 内容 |
|---|---|---|
| E1 | `ev_e329ae769d48f97bb500f8c8c1aa9001c85f2c699d38f276a97aa4ee082a02d2` | 已打包UI `PlayerSession.tracks`完整56指令，MPV落空路径 |
| E2 | `ev_49d3fa8cf55fff159d04126e5c7d57167f755685a5acf52bfb1fd40d2c67d522` | 已打包UI `selectTrack`完整53指令，仅IJK/EXO转发 |
| E3 | `ev_5705b671e42ea950666642a54d5f2a458dfe7ff21407559fe04a538c8531fc98` | 实际MPV类完整成员清单、父类及缺少轨道方法 |
| E4a | `ev_ce2f6189fc48b72cea2cc4189b362bffb422136e2aef0bce852da68d185d2c9f` | EXO枚举前150/207指令 |
| E4b | `ev_f355dc44c4e7762a042f2be9e0895d7e1fcca1b60678af075ff2ddc16824a588` | EXO枚举余57指令，bean索引/selected与分类 |
| E5 | `ev_36ef370178ecde494e3e366ce52755f62f5563ca0d98db5ce3078fa762f27752` | EXO bean到renderer/group/track映射 |
| E6 | `ev_1459e671f0a458d30b47c996fd3bd6f50511628d269bea1352e94a378aac4816` | EXO实际TrackSelectionOverride与记忆条件 |
| E7a | `ev_195a0dcb1f69a376e42c0759854a55f96aa12cf9486f51e51e62c4911e28ff2c` | IJK枚举前120/174指令 |
| E7b | `ev_531d5cb483f322938534132bce9d41ed1499ca27ef5f28a8bc85419512536408` | IJK余54指令，文本字幕过滤与索引 |
| E8 | `ev_69417dd4a81bfe2cd61d7b1bbafafb3077ca8dc80500a9e21b09047c63e34032` | IJK实际selectTrack与记忆包装 |
| E9 | `ev_0dc368f90153340b843d75fdbd7e204c8b51cb2f2df8bb147945b5a4ee716b62` | 已打包core外挂字幕时间同步仅依赖AbstractPlayer |
| E10 | `ev_08f4ec13b2db2b1d525dc23edd15f1fb04962a82e19ffd4fd5a5a82fee43cd25` | 实际host AbstractPlayer完整方法集，无轨道API |

仍未知：用户当前片源的真实轨道数量/格式；固定MPV桥对track-list叶属性、轨道变化事件、ID及native字幕属性的运行表现；保持面板打开时需要的确切Compose重绘触发；外挂文本和bitmap字幕实测；新增接口后的原位插件升级表现。本轮没有把这些未知项伪装成已经完成的验证。

给用户的准确回答可为：**“是，目前这版先完成了MPV基础播放和三引擎切换；音轨、视轨和内嵌字幕的管理还没接上宿主。面板0条是这段接口缺口，不代表视频里真的没有轨道。下一步需要一起补轨道枚举、点击选择和状态刷新。”**
