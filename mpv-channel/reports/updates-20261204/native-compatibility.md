# MPV 运行时 1.1.4：与 Kore 当前闭包的静态兼容性

日期：2026-12-04，Asia/Shanghai。分析对象为新影视 5.9.1 / MPV runtime 1.1.4 APK 与已保留的 P0 1.1.3 原始四库。本轮离线读取 ELF/DEX；没有动态加载 Android 库、构建或安装。原始库和当前别名库保持原字节。

## 来源与层次

- 新 runtime APK：`com.fongmi.runtime.mpv` 1.1.4 / 114，SHA-256 `93451ea4b91fc22a7d0e1f9d767f7748b17c0df4b645d8702d140586f8e1c17b`；无 DEX、无 Android 组件，包含 ARM64 的 libmpv.so 与 libplayer.so。Craft 包证据 `ev_09a4106533548e26a531921338dca257e19b95cbec2c8e308e4bfa61a178363d`、文件摘要证据 `ev_4dfe4518d7cddfe9602f742ad67727f8a0d71a63206fe1b36645b99df5b7a0dc`。
- 新影视 APK：`com.fongmi.android.tv` 5.9.1 / 591，SHA-256 `c6a0f1fe16701d6ea9a7ebe60ded1b9457d5d336d4061f5c8ec4eccd4ff00d1c`，提供 MPVLib 门面和 libffmpeg.so / libc++_shared.so。包证据 `ev_76bbc2494500cf61011a048efc96f7d366c227d34c97c9100db9b110552cf4d3`。
- runtime.json 声明 `compatibilityId=mpv-jni-ffmpeg-shared-v1`；这是包的兼容标识，不替代 ABI 和运行验证。
- 1.1.4 是运行时 APK 的版本，不是已经核定的上游 mpv 版本。

## 四库逐字节对比

| 原始库 | 旧 bytes | 新 bytes | 结论 |
|---|---:|---:|---|
| libmpv.so | 18,196,144 | 18,323,960 | 哈希改变；新增导出 mpv_set_audio_pcm_callback |
| libplayer.so | 56,648 | 60,232 | 哈希改变；新增三项 PCM JNI 导出，原有 JNI 导出无删除 |
| libffmpeg.so | 24,708,632 | 24,762,552 | 哈希改变；仍与播放器组成共享 FFmpeg 闭包 |
| libc++_shared.so | 1,423,696 | 1,423,696 | 原始 SHA-256 完全相同 |

旧库经原项目 SONAME/NEEDED 别名处理后哈希本来就会变化；本表用的是 P0 中仍保留的**原始旧库**与新 APK 原始成员比较，未混用别名后的哈希。

新 libmpv.so SHA-256：`ce100787a2ac8eb95adefc4e00cc8f0b1d1bc3e05ca8b4c893b6f789a185cac4`。

新 libplayer.so SHA-256：`0fcaca5bf16db4f1f25679afaad691785572b39443d09c05b6924423634db392`。

新 libffmpeg.so SHA-256：`9ea0c94db7d9cdbe6be1efa1082ccefba33fb053fc091f03296018ad1e7a33d5`。

原始 libc++_shared.so SHA-256：`b5d97c38a728afe28d341cda3369f512d35eaf9c680c1b0563cd6a63e395230f`。

以上本地静态解析记录保存在 [static-probe.json](static-probe.json)。没有用文件增大推断性能或编解码功能改善。

## JNI 名称、签名与回调

1. 当前 Kore MPVLib 的 18 个 native 声明，方法名和 DEX 描述符与新版影视 MPVLib 中相应 18 项全部一致。
2. 新版 Java 门面和 libplayer.so 同时增加：

```text
supportsAudioPcm()Z
setAudioPcmCapture(Z)I
readAudioPcm(Ljava/nio/ByteBuffer;[J)I
```

3. 使用本机 readelf 和 Capstone 只读解析 `_Z18init_methods_cacheP7_JNIEnv`，按 JNI 表 `GetStaticMethodID` 偏移 0x388 定位每一调用的名称/描述符。新桥该函数地址 0xab3c，长度 1312；新旧九个 MPV 事件/日志回调集合完全相同：

```text
eventProperty(Ljava/lang/String;)V
eventProperty(Ljava/lang/String;Z)V
eventProperty(Ljava/lang/String;J)V
eventProperty(Ljava/lang/String;D)V
eventProperty(Ljava/lang/String;Ljava/lang/String;)V
event(I)V
eventCommandReply(JIJ)V
eventEndFile(IILjava/lang/String;)V
logMessage(Ljava/lang/String;ILjava/lang/String;)V
```

新桥 `create` 的 0x5cf4 调用该方法缓存函数（经 PLT 0xd5b0）；本次检查未发现新增的 MPV Java 强制事件回调。PCM 新接口是可选功能入口，新增导出本身不要求当前门面立即声明或使用它们。

这三项结果支持“新桥可作为当前适配器的静态兼容候选”，不等同于已经通过 Android 上的装载、生命周期、选轨和混载测试。JNI 函数导出也不是完整 native 行为等价证明。

## 依赖闭包与接入方式

新 libmpv.so / libplayer.so 均依赖 `libffmpeg.so` 和 `libc++_shared.so`；libplayer.so 还依赖 libmpv.so。runtime APK 本身不携带 FFmpeg，而是借用影视宿主提供的版本。

Kore 复用现有方案时，建议保持一组匹配原生闭包：新 runtime 的 MPV/JNI + 新影视的 FFmpeg + 已核定相同的 C++。继续使用现有等长别名：

```text
libc++_shared.so → libmpv_cxx_rt.so
libffmpeg.so     → libmpvffm.so
libplayer.so     → libmpvjni.so
libmpv.so        → libmpv.so
```

只把 MPV APK 安装到影视使用的包名，不会更新 Kore 的签名加密插件。Kore 必须重新封装自己的匹配插件与元数据，再按既有迁移规则交付。

## 最小后续升级与验收

1. 从新样本生成独立候选原生闭包，核对 SONAME/NEEDED 改写前后代码段和符号；保留现有可回滚版本。
2. 对当前 18 native / 九回调 / Stream 五方法进行 ABI 检查；若要接入 PCM，单独增加其 Java/JNI 合同和验证，不将它混入解码模式的必需改动。
3. 用新闭包复跑 create→init→播放→暂停/seek→destroy 完成屏障，再测 EXO→MPV→IJK→MPV。
4. 接入模式 UI 和偏好后，分别确认请求模式、实际解码器/回退、输出后端；不以“有画面”冒充硬解通过。

这些是下一阶段步骤，本报告未修改当前 Kore 插件或默认 hwdec=no。
