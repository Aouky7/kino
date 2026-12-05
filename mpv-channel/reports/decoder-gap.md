# MPV 解码与轨道缺口：只读核对

> 范围已被 [MPV 能力清单](../docs/capability-inventory.md) 接管：本文保留当时的定位过程与证据，功能范围与排期以清单为准。

日期：2026-12-04，Asia/Shanghai。范围：当前 Java 适配器、已保留的影视/P0 静态证据与构建记录。本轮只新增本文；未联网、未操作设备、未修改源码、未构建安装、未提交推送、未写共享 Craft investigation memory。没有运行性能复现回路，因此这是接入边界核对和待执行诊断方案，不是卡顿根因报告。

## 结论

当前实现可以准确称为“基础接入版”：已接通第三内核路由、基本音画控制、Surface 和串行释放/重建；轨道列表/选择及 MPV 解码模式 UI 尚未接入。它不是靠空壳模拟播放；也没有证据表明使用了一个商业意义上的“精简 MPV 原生库”。

**当前默认明确为软件解码配置。** `MpvPlayer.Session.start()` 在 init 前无条件执行 `option("hwdec", "no")`。GPU/OpenGL 负责视频输出的配置与硬件视频解码是两个维度，`vo=gpu` 本身不证明已硬解。软件解码可能增加负载，但本轮没有问题媒体、CPU/GPU、丢帧、缓存/网络和温度的同步测量，“略卡顿由软解导致”仍是待测假设。

“音轨/视轨 0 条”与“运行库实际探测不到音视频轨”应分开。当前适配器未向 Kore UI 提供 MPV 轨道枚举/选择，也没有观察/解析 `track-list`；因此 UI 显示 0 条不构成实际媒体零轨道的证据。该 UI 具体哪个计数分支返回 0，本成员本轮未重新反查，交由宿主/UI 路径核对。

## 当前实现的精确位置

根目录为 `/root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel/mpv-channel`。

| 位置 | 已观察事实 |
| --- | --- |
| [MpvPlayer.java:60](../src/com/koreplay/player/mpv/MpvPlayer.java#L60) `initPlayer/setOptions` | initPlayer 仅复位 released；setOptions 为固定选项在 Session.start 应用的占位入口。没有 MPV 模式 setter。 |
| [MpvPlayer.java:301](../src/com/koreplay/player/mpv/MpvPlayer.java#L301) `Session.start()` | `config=no`、`msg-level=all=warn`、`vo=gpu`、`gpu-context=android`、`gpu-api=opengl`、`ao=audiotrack`、`hwdec=no`；随后 init/attach/loadfile。 |
| [MpvPlayer.java:319](../src/com/koreplay/player/mpv/MpvPlayer.java#L319) 属性观察 | 仅 time-pos/duration/speed/demuxer-cache-time/cache-speed、pause/paused-for-cache/seekable、width/height/video-params/rotate。没有实际解码器或丢帧观测。 |
| [MpvPlayer.java:466](../src/com/koreplay/player/mpv/MpvPlayer.java#L466) `Session.sampleMetadata()` | 采 duration、seekable、width、height；没有轨道清单或解码器身份。 |
| [MpvPlayer.java:424](../src/com/koreplay/player/mpv/MpvPlayer.java#L424) `Session.onEvent()` | FILE_LOADED=8、视频重配=17、PLAYBACK_RESTART=21 触发既有准备/尺寸/渲染通知；未在轨道变化时形成轨道快照。 |
| [MPVLib.java:20](../src/is/xyz/mpv/MPVLib.java#L20) `Listener` / [107](../src/is/xyz/mpv/MPVLib.java#L107) `logMessage` | facade 有 onLog 分发，Session 未实现 onLog；目前没有把原生日志转成解码诊断。 |
| [MPVLib.java:69](../src/is/xyz/mpv/MPVLib.java#L69) native API | 已有 enqueueCommand、observeProperty、setOptionString 和 Boolean/byte[]/Double/Integer/String getter；扩展已确认属性的诊断/选择通常可沿现有桥，不先增加 native 声明。 |
| [host-routing.md:44](../docs/host-routing.md#L44) | 既有 EXO 专属解码/缓存 UI 保持 engine==2，MPV 只新增引擎入口，没有对应硬解配置通路。 |

当前 [plugin-build.json](plugin-build.json) 将 DEX SHA `f3e80f3d3b9c414d04bce3f7b94ea4f76bdf447d9179249de7f10fe1fe3e4da8` 绑定到三份源码；MpvPlayer SHA 为 `4c3c48503f143185e3276addedfa7d5048d1c94fa3c59cd8fd84d772402f670b`。[build-record.json](build-record.json) 记录宿主构建 SHA `7b58cf083986e0fd0af15c5b05f485df650709504e84f76389f3f8d7d1a16b7f`。这些是既有构建身份，本轮没有读取设备来重证当前安装身份。

## 原生闭包：已证明到哪里

[原 P0 provenance](/root/workspace/kore-mpv-p0/build/provenance.json) 与 [native-aliases.json](native-aliases.json) 共同记录四库来源及等长 SONAME/NEEDED 别名。代码段哈希、动态符号与 program headers 保持，库文件大小保持；因此没有通过这个别名步骤删掉解码实现。

| 当前文件 | 原始文件 SHA-256 | 当前 SHA-256 |
| --- | --- | --- |
| libmpv_cxx_rt.so | `b5d97c38a728afe28d341cda3369f512d35eaf9c680c1b0563cd6a63e395230f` | `5aa8934d9dfb63ee7090029114ab8a5ac8be762e2d778800ca13b46b1ce981f9` |
| libmpvffm.so | `5ef13f12c573e2a6ac9a851c9ceee46763ef297a771988f83e89ecdbfa2d63c5` | `929f7231c7b41f9d32342e90ff414f85663fa7396110dfd1b4a8af2d304534e8` |
| libmpv.so | `18b830e83563a648104791033026549820a540c9be869760b0ef097aa5dfc71f` | `041db02ce10ff46c7a62628018f73cce27ba8c9556e977ddd7616a01353cde74` |
| libmpvjni.so | `a5483debe6d8629c11b863a9b5c5a9388882c6b76fbda08bd3109f5e383f82d8` | `98ce8659b26c8491b401cf36e51a2cb227d17b3f259f4eee8f4c9e8d0206de02` |

原闭包的 FFmpeg 对 `libmediandk.so` 和 `libandroid.so` 有 DT_NEEDED 声明；MPV 对 Android/EGL/GLES/Vulkan 等有依赖。它们证明静态链接依赖，不单独证明哪个 MediaCodec 解码后端已编入、候选 hwdec 值被接受、目标设备支持某编码/profile，或播放中实际用了硬解。

已保留 P0 运行结论只覆盖固定 640×360 H.264/AAC、AudioTrack 48kHz 和明确 `hwdec=no` 的软件路径；该样片不代表用户所播高码率/高分辨率媒体的负载。源证据索引见 [适配文档](../docs/mpv-adapter.md)。本轮不扩大为全格式硬解支持，也不重新扫描原生库来推断。

## 原影视硬解映射：已有证据的上限

原 APK 身份：`影视_5.9.0.APK`，SHA `93a7924a5d1c58333e620e24d2925a92d36540f642392a6612e15ba631b53f40`。本轮读取既有 [Craft evidence bundle](/sdcard/Download/DSH-Go/kore-mpv-assessment/craft-evidence.json)，没有重做分析或写共享 memory。

1. `Lsk2;->d()V`，DEX code-unit offsets `02a7..02c6`：将模式整型写入 `Lil2;->g:I`。模式等于 2 时，`hwdec` 取 `Lil2;->e()Ljava/lang/String;` 的返回值，同时 `hwdec-software-fallback="no"`；其他模式也从 `il2.e()` 取 hwdec，但 fallback 为字符串 `"3"`。这是条件和参数传递的静态事实，**尚未把模式数字映射为具体 UI 标签**。证据 `ev_f2d29d3f935b138a7c05128f81fb76291a12b5c35b7fe5e3c680db336b8b23e4`，bundle 行 23254–23346（原方法只保留 instruction 330–429/453，但该相关分支在保留区内完整）。
2. `Lwy1;->h(Lx82;Landroid/net/Uri;JLjava/util/Map;)Lt12;`，offsets `0048..007b`：每文件 option 构造也读 `il2.g`，采用同样“模式 2→fallback no，其余→3，hwdec 来自 il2.e()”分支。证据 `ev_94309a83b6a802862634ac5e248cd492be0ea4ec353d456a05175e5d5d00f16c`，bundle 行 10244–10385。
3. 既有 bundle 未含 `Lil2;->e()` 的方法体，故其最终字符串、关联偏好项与默认值仍未核实。**本轮不推荐 auto/mediacodec 或任何其他字符串作为默认值**；上述数字分支也不是 Kore 模式配置的可复制合同。
4. 轨道方面，原影视已有 `im2.z2(h84)` → `gb2` 分支16 → `na.n` 的选择链，`ya1.p(int)` 映射 `1→aid`、`2→vid`、`3→sid`；另有 `track-list` 事件/查询。既有证据 `ev_f8c7ebaca07604e65518c6c85ffab0015a7005f0ecb954d773c52c5fdadb8b84`、`ev_905235ff71283c8e06fb84cb905e4cb10e4f50a287e77314d829cefd4413a129`、`ev_10b577cd8226e0de7f1c290499ebae2ffef45ebf2a218423710018be6179cd55`、`ev_a9d8969a46797702e31f8656b4e6f04dd4e493473198634e5e162ca283744220`，完整索引见 [player-findings.md](/sdcard/Download/DSH-Go/kore-mpv-assessment/player-findings.md)。这是证明原宿主另有接入层，不表示当前 Kore 适配器已继承这些功能。

## 最小下一步：先诊断，再选择硬解默认值

以下仅是后续方案，本轮没有执行或改码。

1. **形成同一问题媒体的可重复基线。** 固定媒体/编码/profile/分辨率/帧率、播放段、倍速、渲染方式和音量；先测当前 no 路径。同步记录实际解码身份、播放进度与墙钟、解码/显示丢帧、音画偏差、缓存暂停、吞吐、进程 CPU 与温度。属性名/类型先在固定运行库确认；缺项保留 unsupported，避免诊断代码把缺项解释为 0。
2. **最小诊断补点放到现有 WORK。** 在 `Session.onEvent(8/17/21)` 与 `sampleMetadata()` 附近按需采样，把 `hwdec` 请求值、option 返回码、运行库实际报告的解码身份/硬解状态、有限的性能计数缓存成快照。用 `Session.onLog` 收集与解码初始化/回退有关的短日志；不记录 URL token 或 headers。保持 getter 非阻塞、旧 session generation 隔离，禁止主线程循环 JNI 查询。
3. **先补完可接受值证据。** 后续若允许静态分析，定向读取同 SHA 原 APK 的 `Lil2;->e()`、其构造/模式来源和直接调用点；运行时核对这份固定 native 接受哪些模式及实际选择结果。setOptionString 返回成功仅证明 option 接纳，需另外确认实际硬解/回退身份。
4. **只改一个变量做对比。** 在确认候选值后，以同一媒体和渲染链对比 no 与一个候选，记录接纳、实际解码身份、起播、seek、切集、跨内核切换、丢帧/CPU/热情况。没有身份与性能证据前不更改发布默认值，也不把“有画面”当硬解通过。
5. **真正接入再增加最小配置链。** UI 只增加固定库实际支持且验证过的模式；配置通过 engine3 路由传给 MpvPlayer，在 `Session.start()` 的现有 hwdec 设置点应用。已运行 session 如需重建，复用 destroy→event(1) 屏障；不要在 STOPPING 期间更换 listener 或抢建。重建失败仍保留错误/回退信息。
6. **轨道 UI 独立接入。** 在当前 MPV 会话 WORK 上查询已确认的 track-list 结构，保留 native ID、类型、语言/标题和 selected；映射到 Kore 轨道模型并在 UI 读取缓存。选择时沿既有 enqueueCommand 下发 aid/vid/sid，再读回确认。先实现枚举与稳定 ID，避免按 UI 下标误选；这一项与选择硬解默认值分别验收。

可区分的待测方向为：解码负载、渲染/同步、网络/缓存。对应证据分别是解码身份+CPU/丢帧、显示丢帧+音画时钟、paused-for-cache+吞吐；本轮没有排名或宣称哪一项已导致卡顿。

## 执行记录与保留项

本轮调用声明的 `mcp__craft__core_session_show` 返回 `unknown tool`。只读 craft_status 显示 CLI 0.6.1 和运行中的 deep bridge；两者不能等同该代理已获得可调用的分析工具。随后依 Lead 指示停止连接探测，使用旧 bundle 的完整相关片段；未重启、切模式、安装服务或导入/清空共享证据。

已证实：固定 hwdec=no、轨道/解码模式接入缺口、四库未由别名步骤删代码、旧影视的 hwdec 参数转发和 fallback 分支。待核：il2.e() 最终取值及 UI 映射、native 后端清单/设备硬解能力、实际解码身份、用户媒体卡顿根因、UI 0条的确切计数分支。用户最新“播放中切换引擎正常”按人工反馈记录，不冒充本轮自动切换证据。

## 后续候选状态（2026-12-04）

本审计之后，MPV 请求模式、独立持久化、播放内设置入口和缓存状态行已加入 decoder 候选。入口、三档与 v3 迁移的源码/回归/签名包摘要见 [playback-entry.md](decoder/playback-entry.md)。本节只更新功能接入状态；本文关于实际硬解能力、目标视频负载、卡顿归因和轨道缺口的证据边界仍有效。
