# 影视 5.9.1 / MPV 运行时 1.1.4 核对结果

2026-12-04，Asia/Shanghai。已完成本轮离线分析；没有修改 Kore 源码、切换手机播放或覆盖安装。

## 核心结论

**新版影视有播放中的“解码设置”弹窗，MPV 可选“自动”“硬件”“软件”；软件指 FFmpeg 软件解码。** 用户截图中的全局“输出设置”属于另一组设置，单凭那里没有软硬解行，不代表 MPV 缺少这项能力。

| 显示项 | MPV 请求策略 |
|---|---|
| 自动 | 沿用初始化后的 hwdec 配置，允许原有软解回退策略 |
| 硬件 | 使用硬解候选，禁用 hwdec-software-fallback |
| 软件 | hwdec=no，走 FFmpeg 软件解码 |

模式选择写入独立偏好 `decode_mpv_video_mode`；没有有效值时默认自动。MPV 的列表排除了“系统 MediaCodec 软件解码”，并隐藏音频/视频切换条，保留视频模式选择。

这是当前 5.9.1 的静态事实；尚无新旧完整影视 APK 的逐方法比较，不将上述界面功能说成本次刚新增。

## 原生性与功能分层

```text
影视 App 5.9.1
  界面 / 偏好 / 播放控制 / MPVLib Java 门面
  FFmpeg 和 C++ 共享库
       ↓ JNI
MPV 运行时 APK 1.1.4
  ARM64 libplayer + libmpv
  无 DEX、无独立 Activity/Service
```

MPV 是真实原生运行库；设置、轨道面板与状态显示由 App 读取并接线。运行时 1.1.4 是包版本，本轮没有把它当成上游 mpv 版本号。

## 与 Kore 当前原生闭包的实际差异

在原工作区找到了旧版四份原生库，完成新旧原始字节对比：

- MPV、JNI 桥、FFmpeg 都改变；C++ 共享库字节相同。
- 新 MPV 核心增加 `mpv_set_audio_pcm_callback` 导出。
- JNI 桥新增 `supportsAudioPcm`、`setAudioPcmCapture`、`readAudioPcm`，支持 PCM 接口扩展；这不单独证明 App 中的某项上层音频功能已启用。
- Kore 当前使用的 18 个 native 方法名称/DEX 描述符与新版相应声明全部一致；原有 JNI 导出没有删除，九个事件/日志强制回调集合保持一致。

结论是**具备静态兼容依据，可进入独立升级候选验证**。实际装载、释放完成屏障、三内核混载和播放行为仍需实机测试；本轮没有用静态结果替代它们。

## 实际解码状态

当前 DEX 检索发现 `hwdec` 配置值及 `current-vo` 输出后端，未发现 `hwdec-current` 等指定精确属性常量。另有原生日志回调。

这一有边界检索尚未确认持续显示“当前实际解码器”的界面；不排除外部配置、脚本、动态字符串或其他日志路径。选择“硬件”是请求策略，不是某部影片已经实际硬解的证明。

## 对 Kore 的下一步

1. 用新 MPV/JNI 和配套新 FFmpeg 形成候选闭包，保留现有签名、加密、别名隔离、迁移与回滚机制。
2. 复用现有异步桥接，接入自动/硬件/FFmpeg 软件三种模式及各自持久化。
3. 将请求模式、实际解码器/回退状态、输出后端分别显示；再验证选轨、seek、暂停恢复、释放重建和 EXO→MPV→IJK→MPV。

当前已交付的 Kore 轨道候选仍固定 `hwdec=no`；影视与其独立 MPV 运行时更新，不会自动更新 Kore 自己封装的插件。

## 证据与留存

- [解码界面与模式映射](decoder-ui.md)
- [原生闭包与 JNI 对比](native-compatibility.md)
- [实际解码状态检索边界](decoder-status.md)
- [机器可读静态核对](static-probe.json)
- [样本归档与摘要](sample-archive.json)
- [Craft 证据记录](craft-evidence.json)

本轮原始 APK 已校验归档到项目 out/reference-20261204；只清理了本轮两个临时 APK 副本及专属提取目录，释放约 97.5 MB。较早的其他项目临时目录保持原状；没有为降低全局 /tmp 占用而删除不相关材料。
