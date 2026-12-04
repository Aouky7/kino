# 影视 5.9.1：MPV 实际解码状态读取核对

日期：2026-12-04，Asia/Shanghai。只读静态分析；本轮没有启动播放、安装应用或修改 Kore 源码。

## 样本

- 影视：`com.fongmi.android.tv` 5.9.1 / 591，APK SHA-256 `c6a0f1fe16701d6ea9a7ebe60ded1b9457d5d336d4061f5c8ec4eccd4ff00d1c`。
- MPV 运行时：`com.fongmi.runtime.mpv` 1.1.4 / 114，APK SHA-256 `93451ea4b91fc22a7d0e1f9d767f7748b17c0df4b645d8702d140586f8e1c17b`。
- 1.1.4 是 Android 运行时包版本；本轮未据此推断 libmpv 的上游版本号。

## 配置值与实际状态

1. `Lx6ky;-><init>(Lx7oj;)V`，code-unit `01a2..01b5`：向 builder 写入 `hwdec=mediacodec,mediacodec-copy` 和 `hwdec-codecs=h264,hevc,mpeg4,mpeg2video,vp8,vp9,av1,vc1`。证据 `ev_bfbff788f3b4530a967e30450d6dcca577c1ddc5c22accd5e3e3079168eb33c2`。
2. `Lx6uu;->xuad()V`，`0272..02b3`：读取的是 `hwdec`，保存配置字符串，再按模式重写它及 `hwdec-software-fallback`。此处未读取 `hwdec-current`。证据 `ev_369580d856387f8474ec26e4ec8aaa80db2538ac0daf2eacc9bbc9d9538ea615`。
3. `Lxdag;->xzsa()Ljava/lang/String;`：模式 3 返回 `no`；模式 1 返回保存的配置；其余返回保存的硬解候选；空字符串返回 `auto`。证据 `ev_637b2614cf702eee4434d56d927ef0f28c7f049feec6fce056c7c47968c14ee2`。
4. `Lxg74;->xkvg(Ljava/lang/String;)Ljava/lang/String;` 直接调用 `MPVLib.getPropertyString`。不存在“零引用因此走反射”的结论；早先空方法名查询只返回了该查询条件下的空结果。证据 `ev_f5b197082f1ea2d707a7c48882bb98566e00350aacb17e5d3e1f5d5046c9a6b5`。

构造器候选值不代表最终模式，更不代表某个影片已经实际使用硬件解码。

## 有边界的属性检索

使用现有 Androguard 离线读取该 APK 全部 3 个 DEX 的字符串表，并定位 `const-string` / `const-string/jumbo` 的精确匹配使用点。

- 找到：`hwdec`、`current-vo`。
- 未找到精确字符串：`hwdec-current`、`hwdec-interop`、`video-codec`、`video-codec-name`、`video-dec-params`、`audio-codec`、`audio-codec-name`、`audio-dec-params`、`decoder-list`、`decoder-frame-drop-count`、`frame-drop-count`、`vo-drop-frame-count`、`avsync`。
- `current-vo` 使用点包括 `x4x6.<clinit>`、`x6uu.xuad`、`x066.xqaz`、`xt31.xpbz`、`xx3z.run`；它描述视频输出后端，和实际视频解码器是两项数据。

检索边界：只证明当前 DEX 中这些精确常量的存在与使用；不覆盖动态字符串拼装、外部配置/脚本、原生内部查询或从日志推导状态。没有把有边界的阴性结果表述为“所有界面永远没有解码信息”。

## 原生日志路径

- `x6uu.xwdz` 在 create 接纳后注册 `MPVLib.addLogObserver`。证据 `ev_94a931d18e82c862af119acdd23188b52207d72bcf3d6f8580b873b2edfe1ec8`。
- `MPVLib.logMessage` 向 `LOG_OBSERVERS` 逐一分发；`xg74.xdfo(prefix,level,text)` 保存最近日志，并在 level<=30 时保存较高级别日志，随后转发可选订阅者。证据 `ev_41b37ca652c99cf9aeb19950245412727b15f5d73d2b4e813027087f246c00cf`、`ev_df85c9b1e6a6f4cd370ddff374fc205d6df7e059709bceedcfd7c676edbee026`。
- `xg74.xqaz()` 读取保存日志/异常信息；`x4vr.xdfo` 只将 level<=20 的回调投递到 Handler。证据 `ev_0308e009d931192dd041ea9cc33e0b8ea8b12bdddc71c9b235bde17ab5d8cd32`、`ev_6fce950c55035d79ba2a5a8c5292537ec193e331baaf584be5193204f66e1dd5`。

这些路径证明日志接入，尚未证明存在持续展示实际解码器的面板。

## 对 Kore 的具体建议

将“请求模式”“实际解码状态”“视频输出后端”分别缓存和显示；请求硬解成功只表明参数被接纳。后续受控测试应核实固定运行库支持的状态属性、实际硬解/回退、seek、暂停恢复和释放重建，再调整默认值。当前 Kore 的 `hwdec=no` 配置仍保持，本轮没有把新库或新默认值写入插件。
