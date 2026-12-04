# 宿主轨道与配套升级合同审查

What this change does: 本补丁把 MPV 的音轨、视轨快照和真实轨道 ID 接到既有播放器面板，并用独立 Compose revision 驱动刷新。升级规则只替换已知基础版 UI/MPV 容器，保留未知用户插件；字幕轨道仍明确返回空列表，不计入本次完成范围。

**结论：本次限定审查未发现剩余阻断项。可进入候选封包与验收，不代表设备迁移、原生选轨或实际面板绘制已经通过。**

日期：2026-12-04（Asia/Shanghai）。任务：task-13。假设负载是单应用进程、单活动 MPV 会话，底层操作在 WORK 串行执行，界面状态在 MAIN 更新。

## 范围与约束

主审 [patch_tracks.py](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/host/patch_tracks.py>)、[patch_tracks_seed.py](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/patch_tracks_seed.py>)、[package_channel.py](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/package_channel.py>)；连带读取宿主列表/选择调用者、prepared/release 路径、配对兼容性校验、[MpvPlayer.java](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/src/com/koreplay/player/mpv/MpvPlayer.java>)与编译桩。

本审查只写本文。未改实现，未运行封包/签名，未读取签名私钥，未操控、安装、启动或停止手机应用，未提交、推送或上传；未改共享 Craft brief/plan/findings/handoff。使用 Craft 时均指定实际 DEX 路径。

## 1. 真实产物身份

| 对象 | SHA-256 |
|---|---|
| [基础 UI DEX](</tmp/rev-kore-mpv-channel/tracks-host/baseline-ui.dex>) | `3f1912e8669268f4e0b407a3c27eb4bdc5c897aae9e3cc48a788111f224758aa` |
| [候选 UI DEX](</tmp/rev-kore-mpv-channel/tracks/build/ui/classes.dex>) | `71fa5c9afdeb8861f773637cc9b4e7342e9b53fc7d90b6e430318596799959d4` |
| [候选 host2 DEX](</tmp/rev-kore-mpv-channel/tracks/build/host2/classes.dex>) | `787b34706742bf944b18aba1b15e2a91d8067bca517aa27bdbab14060ba61bb9` |
| [候选 MPV DEX](</tmp/rev-kore-mpv-channel/tracks/build/mpv/classes.dex>) | `2588df59b9662a748763f8997265aa5bff29459346ffd068fa8f17d6b8676bc7` |
| [候选 host 主 DEX](</tmp/rev-kore-mpv-channel/tracks/build/host/classes.dex>) | `cdc518b13fee2d95899bfb0989b018cdb025f7c454c956a93ab687f3c87f3ca3` |
| [候选 core DEX](</tmp/rev-kore-mpv-channel/tracks/build/core/classes.dex>) | `205cf61cef6953ba8b9087176c55d8f5150a7762b6caab63df0aad2d66864d73` |

两份补丁源码摘要：轨道补丁 `105dfa32591d3aea9ffd5fdbd42d2a58f04a18e6e9a557746f56a6535bf55f21`；迁移补丁 `f5fc5220a022028db0929813f3f4b44487bf42dce1adb54c4a57225f7a8fcf8a`。

适配器冻结源码摘要 `9beae642484bef7278b2f5fabc0facdaaf135753fb326b935174d0567f3763a2`，本轮重新核对，与 [plugin-build.json](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/reports/tracks/plugin-build.json>)记录及播放器成员交接一致。结论绑定上述快照，不扩大到随后另行修改或重新生成的产物。

## 2. 寄存器、旧内核与字幕边界

- `tracks` 仍为 5 个寄存器、2 个入参：`p0=v3`、`p1=v4`。revision 读取仅临时使用 v0，随后覆盖为当前 player；v1 是能力/类型临时值；v2 提前初始化为 null。MPV 路径把 `p0` 替换为 TrackInfo 后直接汇入已有分发，不再把它当 PlayerSession 使用。
- `selectTrack` 仍为 10 个寄存器、3 个入参：`p0=v7`、`p1=v8`、`p2=v9`。早期字幕判断使用尚无活值的 v3；后期 v4/v5/v6 用于 player/kind/id，不覆盖 v1/v2 保存的位置或 v3 的既有媒体键。
- 音轨明确传 kind=1，视轨 kind=2；传的是 `TrackInfoBean.trackId`，不是数组序号。MPV 字幕在 pause 之前直接返回，没有伪装成已支持的字幕选择。
- IJK/EXO 的能力检查、真实类型检查、原选择调用以及后续 pause/200ms seek/start 语义保持。真实 DEX 对比确认 PlayerSession 只有构造器、`tracks`、`selectTrack`、`bindSubtitle`、`releasePlayer` 五个既有方法发生指令变化，另加两个私有 helper。
- 缺 MPV 能力时先走条件跳转，不执行新增 MPV 调用；旧内核分支保留。此结论是控制流与边界检查结果，不替代 Android 类校验器的实机验收。

对应候选 DEX 证据：列表 E1、选择 E2，见文末索引。

## 3. 刷新、解绑与会话身份

- revision 在构造器里、注册已有状态监听器之前初始化；没有借用播放状态、进度或 playToken 制造刷新。
- `tracks()` 在每次读取列表时读取 IntState；现代/经典面板及轨道弹层的调用点在 Compose 执行内直接查询列表，不是把第一次结果永久 remember。因此 revision 变化具有建立重新计算依赖的代码路径。
- `bindMpvTracks()` 接到既有 `bindSubtitle()` 开头；prepared 状态回调原本就会调用此入口。注册后主动递增 revision，补偿首份 FILE_LOADED 快照早于 listener 注册的时序。
- helper 保存 PlayerSession、当前 player、revision。执行前重新取当前 mediaPlayer 并比较对象身份；已切引擎时不写旧 revision。
- `releasePlayer()` 的第一条调用就是 `clearMpvTracks()`，先清 listener、再更新 revision、再执行原来的观看时间处理和 release。
- 冻结适配器的 MAIN 投递还检查 listener 注册对象、最新快照对象、session stopping 与 request/lifecycle/token。reset/release 立即清 listener 和快照；宿主 player 身份检查与适配器代际检查互补，不能只依赖其中之一。
- getter 返回副本，不在 Compose 调用中读 JNI；WORK 选轨会重验 owner/session/type/id。FILE_LOADED 先刷新快照再通知 prepared；轨道属性变更和 command reply 都会触发重读，不把 command accepted 当成 selected 已确认。

E3–E7 直接支持 helper、绑定与解绑位置；适配器相关结论由冻结源码与 E10 的真实 ABI 交叉支持。本轮没有执行实际 Compose 绘制或原生事件循环。

## 4. host2 迁移的具体结论

**候选 host2 DEX 已包含新的 `.own-mpv-tracks-v1` marker 和已知基础 UI/MPV 的定向替换逻辑；旧 `.own-mpv-channel-v1` marker 不再让本次迁移提前返回。** E8/E9 支持此结论。

迁移行为：

1. 基础 UI 1.0.12 容器摘要 `d040b5ccb9b66fc54604e8b89132c72b9fa221916934548d2cf449c8ab5a72f4` 与基础 MPV 1.0.0 容器摘要 `9112e38da511c1b78d4616c0bf8ad1058134ea22ae5164b242fdaa89a78a5a8a` 均重新计算，与白名单常量逐字匹配。
2. 新增 MPV 文件名门控只允许该固定 MPV 文件名进入摘要判断；MPV 分支只接受它自己的已知旧摘要。UI 摘要不会因改名成 MPV 而获得替换资格，反之亦然。
3. 未知 UI/MPV 和其他用户插件保持原样；第一阶段已知 UI 与原有历史试验包规则保留，没有扩大成全量覆盖。
4. 既有 seed 方法仍检查十个内置插件；先写临时文件并同步，再重新判断目标是否仍需替换、rename，最后才写新 marker。中途失败时没有新增“先写 marker、以后永久跳过”的路径。
5. 新增比较只用 v1/v2/v3；原方法 7 个寄存器中 `p0=v6` 保留，流读循环和异常处理未被改写。候选 `seedBundled` 的实际指令序列除 marker 外保持原结构；`brokenTrial` 是明确增加白名单门控，不改身份和签名检查。

本轮把迁移补丁输出截获在内存中，屏蔽 `write_text` 和 `os.replace`，解释实际生成的文件名/摘要判断：已知基础 UI、已知基础 MPV、已知第一阶段 UI、未知 UI、未知 MPV、两种异名已知内容、其他插件、历史追剧包、未知追剧包，以及非文件，共 11 项全部符合预期。补丁前后 smali 摘要为 `9811a5b18fefbf79c8ece51f5444a5597e0c601140be711602680b3a06cc086a` → `260f939be12022dccb2bd3a7d2af65b7b14fc3899ae1cebb784ab482c6d4d9ab`，与 [seed-applied.json](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/reports/tracks/seed-applied.json>)一致。

**限制：上述分支模型不是在 Android/JVM 中执行完整迁移。** 两次 rename 之间故障、真实存储错误、首次启动 marker 落盘及重启恢复仍需后续验收；本轮不把代码审查写成设备迁移通过。

## 5. 封包与 ABI 合同

- 候选模式单独使用 tracks/build、tracks-candidate 输出和 tracks 报告；UI/MPV 分别递增为 1.0.13 / 1.0.1。
- UI imports 与宿主 imports 都包含实际 MPV 类声明和三个公开轨道方法，且从本次 MPV DEX 导出集合取值；没有手写不匹配的访问标志。
- MPV imports.host 增加实际 core 的 TrackInfo/TrackInfoBean，两类合计 22 项声明在既有 host exports 有对应项，编译桩没有进入插件 DEX。既有元数据将构造器记为访问标志 1，DEX 另含 constructor 标记 65537；本轮核对该差异仅为 `0x10000`，未把它误报为缺类或缺方法。
- 压缩符号集合仍是排序去重、换行、gzip、base64 的既有格式；四项轨道 ABI 已实做打包/解包集合往返检查。
- UI exports 合并新增 helper/field/method 声明；插件文件表、plain/content/payload 摘要与签名仍沿用原封装路径。未引入跳过兼容性、签名或内容校验的分支。
- 所需 UI→MPV 符号由配对校验检查；MPV 也必须满足宿主 imports。未知旧插件保留是数据保留规则，不等同于保证任何未知版本都兼容。

### 审查期间发现并已由 Lead 修正

候选封包最初仍在基础 TEMP 目录运行 `keep-latest build '*.apk' 2`，会清理错 build 目录且不轮换候选 APK。已向 Lead 报告；当前代码用 `cleanup_build_apks()` 根据候选模式选择 `BUILD.parent`，基础模式保持 TEMP。已重读 [清理函数](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/package_channel.py#L105-L107>)，不再列为未解决问题；相关新增测试由 Lead 执行，本审查未代跑清理操作。

## 6. 本轮亲自执行的检查

| 检查 | 结果与边界 |
|---|---|
| [host_tracks_check.py](</root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel/tests/host_tracks_check.py>) 对原宿主树 | `RED_REPRODUCED`：边界播放器明确有两音轨，原宿主返回 0 |
| 同一检查器对候选宿主树 | `HOST_TRACKS_CHECK_PASS checks=24`；覆盖真实 ID 分发、旧内核、revision、当前 player 身份与解绑；非 Android/native 执行 |
| 标签规范化比较 | 285 个 PlayerSession 方法，语义差异为 0；解释旧补丁文本树与从固定 DEX 重新反汇编树的摘要不同，不是实现漂移 |
| 真实 UI DEX 变更范围 | 仅预期五个既有方法变化，新增两个私有 helper |
| 定向迁移分支模型 | 11 项通过，所有磁盘写入在调用时屏蔽 |
| MPV 轨道 ABI | 实际 DEX 的类 + 三方法共 4 项，编码往返精确一致 |
| core 轨道 ABI | 两类共 22 项，与宿主公开合同对应；编译桩未打包 |
| 冻结适配器身份 | 源码摘要及候选 DEX 摘要与播放器成员交接匹配 |

检查过程中有三类审查器自身的失败，均已查明后修正输入或假设：比较了标签命名不同的反汇编树；最小判断解释器未跳过方法注解；以 DEX constructor 标志和既有 JVM 风格元数据做未经转换的集合等同。最终检查通过，未将这些探针限制写成候选缺陷。

播放器成员报告的原 151 项与新增 58 项 JNI double 通过是独立成员的验证结果，本轮没有重复运行会写构建目录的适配器测试。

## 7. Craft 证据索引

| 编号 | Evidence ID | 已观察内容 |
|---|---|---|
| E1 | `ev_bc81daf23df1f7329041417c999e957750027bfc08808ac2b8ba90d127237b96` | 候选 tracks，75 条指令，完整 |
| E2 | `ev_bff3537da6bee091ea862e7a2667eaf4a78497fe58e81403403276322b66c394` | 候选 selectTrack，80 条指令，完整 |
| E3 | `ev_9dbddbf0fd097327b5ca2b04b8ec153642009192a82f6e0ce8bd02db13dfc313` | helper.run，13 条指令，完整 |
| E4 | `ev_efc4d50d0c3c56509b495521892fec8aa845cfd6ebd0dad3e7de2e543f83844d` | bindMpvTracks，19 条指令，完整 |
| E5 | `ev_1392758601cc63057033aadf5d3e39b88ca0b5e9ce0e420668b8d40551dbd173` | clearMpvTracks，18 条指令，完整 |
| E6 | `ev_484da6f1ed10a4d23488e1da2a5f566601473a4886a092e294bc612e1d9d67ef` | bindSubtitle 前 35/86 条，证明第一条调用绑定；其余由已读 smali 补足 |
| E7 | `ev_17737b5da91808982065359ace36c6561a14dcd565361bfcee2a8f6525fbe4d2` | releasePlayer，7 条指令，完整 |
| E8 | `ev_478e891d1b25cecd185d58e3f07dd71a4c6e3e7aa5732456e51dd1bae1a25409` | 候选 host2 brokenTrial，91 条指令，完整 |
| E9 | `ev_6d091053630cae393f77023a73bb50135357441b39e27f30e0c19996fd4378cb` | 候选 seedBundled 前 38/173 条，证明新 marker 和十插件门控；原完整序列见 E12 |
| E10 | `ev_1e99bc6d7d2278676911be345cb8dfe316c2f7e2c6b994d1b0d29719c0b17cb0` | 候选 MpvPlayer 实际类与公开方法 ABI |
| E11a / E11b | `ev_ef9a96308f929f9766026b9da675ceaecf71ac3505f76a9d972c39c9cc03ea75` / `ev_b5845bb88645fa00d5460cf7f422c9d8134b42b4cc555f633620976c6a4c0aaf` | core 两类的真实字段/方法 |
| E12 | `ev_3e9e165b07817111d25ed781aba52e96602d1a5f31d5a62062a525dc652da88a` | 基础 seedBundled 完整 173 条指令及异常处理 |

Verdict: Ship. 仅指本次静态合同审查可进入候选封包/验证；没有剩余已证实的 Must fix / Should fix。

Not checked: 完整最终签名包验包、Android 类验证/首次启动迁移、真实多轨媒体切换、暂停面板重绘，以及存储故障和中断恢复；本轮跳过设备与构建写入，风险仍以这些待验收项为准。
