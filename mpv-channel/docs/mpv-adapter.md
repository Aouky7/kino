# Kore MPV Doikki 适配器

本文件记录 task-11 的 Java 层实现与验证边界。实现为 [MpvPlayer.java](../src/com/koreplay/player/mpv/MpvPlayer.java)、[MpvPlayerFactory.java](../src/com/koreplay/player/mpv/MpvPlayerFactory.java) 和 [MPVLib.java](../src/is/xyz/mpv/MPVLib.java)。宿主路由、插件认证元数据、原生别名与签名打包由其他任务负责。

## 已核对的宿主合同

静态输入为 Lead 认证并提取的 DEX：

| 输入 | SHA-256 |
| --- | --- |
| 宿主第二 DEX | `fbaf3b4ed3a39d5f512225c3381a9d2aef5d91b5f741e323c01f9b8c1f40899a` |
| Media3 插件 DEX | `cb4dc32e9dc70e8dae8731a554e62ce9c27ae2b4b6bf1e9bd2f09321efba0fc4` |
| IJK 插件 DEX | `38b260e000d42b28abfc0bc3fc5813dbd19e5bf6825981770f22e767a9f5dfaa` |

精确外层合同来自 Craft `android_class_show`，未按开源版本猜签名：

- `AbstractPlayer` 位于宿主第二 DEX；包含 21 个抽象操作，涵盖初始化、准备、控制、数据源、Surface 与缓存 getter。没有抽象 `stop()`。证据 `ev_d24ebc201b1d18c90a9703654dde2f4b3be14b0a5ccaff2f871a6049b929e328`。
- `PlayerFactory.createPlayer(Context): AbstractPlayer`；工厂静态入口固定为 `com.koreplay.player.mpv.MpvPlayerFactory.create(): MpvPlayerFactory`，Java 编译生成协变返回值桥。原工厂合同证据 `ev_ad477d2aa2b57372b71d55c15bbb3cf463481d394a2f391bb91f8dc24ec2af3f`，EXO 工厂对照 `ev_5bdf20bcd069a03e828ad3f92eae4b8d8b3f51cc880a4269316aec22f8d35bdf`。
- `PlayerEventListener` 五方法为 `onPrepared()`、`onCompletion()`、`onError()`、`onInfo(int,int)`、`onVideoSizeChanged(int,int)`；`mPlayerEventListener` 为 protected。证据 `ev_71951edab2383207556487a928ad5a087b283c0c3ec4443d71d3ffb668d76347`。
- 四个内联常量已回读认证 smali：渲染开始 `3`、缓冲开始 `701`、缓冲结束 `702`、旋转变化 `10001`。编译 stubs 使用相同值。VideoView 的实际分发证据 `ev_f19e1007e9b7547678f4f87db920cb28abfaa5db5f20aa332a103c933302f1aa`。
- 宿主先注册 listener、设置 live/选项，再 `initPlayer()`。准备媒体前调用 `setStartPosition(long)`。MPV 在加载就绪时应用续播 seek，并调用 `markStartPositionApplied()`，避免 VideoView 二次 seek。宿主顺序与回调证据 `ev_b3a74c0ead52853f22326e20de7c4a301f9ece0e421d94f7d35eaaabe3d77b6c`、`ev_1281da8f06d1c3f58401ded790dd249ce68e7955e16dc70dc352840d156bb76b`、`ev_496991bca70671eb8de3c95958441649e48f589c2c3608295399856856f20a12`；现有 IJK 起点处理对照 `ev_14bdbae2d72c232fe35e98394d517d2a20f6e5dd07aa60c8871a832b5eaadc13`。

## 原生装载与 JNI

`MPVLib.loadLibraries()` 为唯一装载位置，执行顺序：

```java
System.loadLibrary("mpv_cxx_rt");
System.loadLibrary("mpvffm");
System.loadLibrary("mpv");
System.loadLibrary("mpvjni");
```

contract-analysis 已核实 Bootstrap 将认证插件的库提取到共享 libraries 目录，并追加到宿主 ClassLoader 的 `nativeLibraryPathElements`；库名映射也使用 `System.mapLibraryName`。因此装载依赖插件注入后的类加载路径。不会从宿主 `Context.nativeLibraryDir` 推导插件路径。四份 ELF 的 SONAME/NEEDED 改写与验证见 [native-aliases.json](../reports/native-aliases.json)。此路径是共享命名空间，三内核实际共存仍需运行验证。

JNI facade 保留 P0 的 18 个 native 声明：`create/init/destroy`，视频/OSD 各三项 Surface 操作，两项 enqueueCommand，observeProperty、setOptionString 和五种 getter。保留 native 查找的九个强制回调描述符，以及 Java 的双参数 command-reply 转发重载。`Stream` 保留 `read(ByteBuffer):int`、`seek(long):long`、`size():long`、`cancel()`、`close()`。

facade 将 native 线程回调投递到主线程；registration 身份变化会撤销已排队的旧回调。适配器随后把事件回送到共享 WORK 线程，native 调用从不发生在回调线程或主线程。

## 会话与释放

只有一个静态 WORK HandlerThread 和一个 native owner，所有 MpvPlayer 对象共享。`initPlayer()` 不提前创建 native；`prepareAsync()` 保存当前 URL/headers/续播起点，等待有效 Surface 后创建。未建立会话时，速度、音量、loop 和播放意图先保存。

新准备请求占用单个 pending 槽，最后一个请求生效。原 owner 先进入 STOPPING；新 owner 仅在旧会话释放完成后创建。该桥只支持一个实际播放会话，不做双视频同时播放。

释放路径：

1. public reset/release 立即递增对象 lifecycle，撤销当前准备 token 和已排队的 UI 通知。
2. WORK 屏蔽旧 EOF、属性和 command reply；保留旧 MPVLib Listener，解除 Surface 绑定，调用 destroy。
3. 已 init 会话的 destroy 非负返回只表示接纳；仅 native `event(1)` 允许清 listener、释放 owner、创建下一会话。
4. create 成功但尚未 init 的失败分支，在同步 destroy 成功后直接释放 owner。
5. destroy 返回负值、抛错或等待超过 8 秒，报告错误并保留 STOPPING/Listener。pending 请求取消；超时后也不强制 create。若迟到的 event(1) 最终抵达，清理旧 owner；随后可显式重新 prepare。

这保留了 P0 已定位的异步释放门槛；P0 event(1) 窄证据与修正运行记录为 `ev_a6c88da793941942863f70e54ac48f64ab78d61fa3bab4f7f04d2fc026bbd25e`、`ev_24ac88779addabb9543cbc5405bc824190bc123c3741817655001d8c590696a3`、`ev_b3bb7073b9b6c3175061f7636f7978b0af03c69b4820f5737f75bfeb8b368c08`。P0 结果不替代 Kore 插件共存验证。

## 操作与回调映射

| Doikki 项目 | MPV 行为 |
| --- | --- |
| URL / headers | 每次准备创建新 session；URL 以 loadfile 参数数组传入；headers 复制并按 string-list 转义逗号和反斜杠；校验 header 名、CR/LF/NUL 和 64 KiB 上限 |
| start / pause | `set pause no/yes`；EOF 后 start 重新准备，仍经 event(1) 屏障 |
| seek / 续播 | 毫秒转换为 locale 无关的浮点秒，`seek … absolute+exact`；有时长时限制在 `[0,duration-1ms]` |
| 倍速 | `set speed`；只接受正有限数 |
| 音量 | 两声道各限制在 `[0,1]`，平均映射为 MPV `[0,100]`；不改变 Android 系统音量 |
| 循环 | `loop-file inf/no` |
| Surface / holder | 借用 renderer 的 Surface；attach/replace/detach；reset 保留 render view；从不 release 调用方 Surface |
| prepared | native FILE_LOADED `8`，先采元数据、处理续播，再回调 |
| rendering | PLAYBACK_RESTART `21` 首次映射到 onInfo(3,0)；这是 native 播放重启信号，不是像素采集证明 |
| buffering | paused-for-cache 的变化映射 701/702 |
| size / rotation | width、height、video-params/rotate，映射 size 回调和 onInfo(10001,angle) |
| EOF / error | 正常 reason=0 只完成一次；负错误或 reason=4 映射 onError 并释放；停止期间忽略旧 EOF/reply |

position、duration、speed、pause、seekable、cache-time、cache-speed 等通过属性观察更新 volatile 缓存。所有 public getter 只读缓存，不调用 native、不等待 Handler、不轮询阻塞主线程。缓冲百分比由当前进度和 demuxer-cache-time 估算。

## 验证与复跑

构建使用既有 Android 37 jar、javac `--release 8 -Xlint:all`、D8 min API 24，无新增依赖。编译 stubs 仅提供已观察的宿主 ABI；产出 jar/DEX 中不打包 Doikki 基类。Java 8 obsolete-option 提示来自当前 JDK，编译和 D8 均成功。

项目内自检脚本：[adapter_check.py](../tests/adapter_check.py)。最终输出归档在 [reports/tracks/adapter-check.json](../reports/tracks/adapter-check.json) 与旁边的原始控制台日志；编译 stubs 仅提供已观察的宿主 ABI，插件 jar/DEX 中不打包 Doikki 或 TrackInfo 类。

```sh
python3 mpv-channel/tests/adapter_check.py
```

最终结果：`ADAPTER_CHECK_PASS checks=151 creates=32 destroys=32 barriers=32`；轨道扩展：`TRACKS_CHECK_PASS checks=58 creates=3 destroys=3 barriers=3`。场景覆盖：

- native 调用都在 WORK，UI 回调都在 MAIN；getter 不进入 native。
- headers 复制/转义、CRLF 拦截、续播/seek 毫秒换算、缓存值、暂停恢复/倍速/音量、701/702/size/渲染/EOF。
- Surface 替换、解除/恢复、无 Surface 延后创建、无效 Surface 过滤，借用对象保持有效。
- 跨对象 release/create、同对象 reset、EOF 重播、最后 pending 请求覆盖、旧 session 回调与已排队 prepared 隔离。
- destroy 负值、8 秒无 event(1)、迟到 event(1)、pre-init 同步释放、加载错误与正常 EOF 区分、无效新源停止旧 session。
- 十轮连续接续；全部 32 个模拟 native create 对应完成的释放屏障。

这些是确定性 JNI double、实际宿主 smali 边界执行和编译验证，不是 Android 原生执行证据。轨道回归覆盖非连续 MPV ID、音/视轨选择、selected 底层回读、异步错误与旧会话隔离；仍需在实际 MyVideoView + PlayerHelper 入口验证四库装载、真实多轨媒体选择与 EXO→MPV→IJK→MPV 切换。

最终源码 SHA-256：

```text
9beae642484bef7278b2f5fabc0facdaaf135753fb326b935174d0567f3763a2  src/com/koreplay/player/mpv/MpvPlayer.java
20194036f0b290294c8d3088a19ef2f5bfe053b0c80167d75dda233c8f3f22f4  src/com/koreplay/player/mpv/MpvPlayerFactory.java
8a759fbad6981d5069d40914d24a0fda355e057138de2971495fd583c6d6cd31  src/is/xyz/mpv/MPVLib.java
```

## 当前边界

沿用 P0 已验证的 `vo=gpu / gpu-context=android / gpu-api=opengl / ao=audiotrack / hwdec=no`，本次不增加解码模式 UI。软件解码的大码率/高分辨率性能待实际测量。

当前实现直接 URL/文件播放；音轨/视轨已接入枚举和选择，MPV 字幕轨道/字幕渲染、独立字幕、content URI、ISO 自定义 Stream 与 DRM 尚未接入。AFD 通过异步 onError 明确报出。Stream 五方法合同仍完整，`openStream` 暂返回空。轨道选择不等于底层解码能力选择：仍固定 `hwdec=no`，卡顿原因未测量。

播放器成员提交的三份 Java 源码和本文档构成适配器主体；随后轨道候选新增宿主 smali 补丁、配套升级规则、构建/验包入口和回归材料。该候选未在本轮安装或启动；没有用户数据读写、提交或推送。
