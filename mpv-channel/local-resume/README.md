# 本地视频重选续播：MPV 1.0.8

本轮只交付独立 **MPV 1.0.8**。本体 Hotfix2、UI 1.0.23 和原生库保持原文件。用户于 2026-12-06 确认“成功，返回打开是记忆进度”，此返回续播场景已通过，见 [用户验收](<reports/user-acceptance.json>)；未将该反馈外推为全部 provider 或所有持久化场景均已实测。构建/交付记录保留当时的候选状态，不重写历史。

- [MPV 1.0.8 插件](</sdcard/Download/DSH-Go/kore插件/mpv-arm64-v8a-own-1.0.8.koreplugin>)，20,752,402 字节。
- SHA-256：`67b614c4962fd93d02a5a00cfa003780a60fd3894a294ad5c24bf669f49a7164`。
- [封包记录](<reports/build-record.json>)、[交付副本校验](<reports/delivery.json>)。
- 原 [MPV 1.0.7](</sdcard/Download/DSH-Go/kore插件/mpv-arm64-v8a-own-1.0.7.koreplugin>) 保留作回退材料。

## 已确认的缺口

现有“推送 → 本地视频”每次仍启动文件选择器。本轮没有加入最近文件列表、自动记住文件入口或新视频输入桥。

宿主 `VideoView` 与 UI `ProgressManager` 已有独立于详情页历史的进度缓存链：同一 URI 生成稳定键，退出前保存，再次选择后把位置传给播放器。通过发行 DEX 中实际方法体的 JVM 检查，该链路在受控缓存夹具下通过同文件重选、异文件隔离、播完清零及关闭续播偏好；因此没有为本轮另造 Room 历史读写或 UI 补丁。

MPV 1.0.7 的适配器存在一个确定可复现的窗口：FILE_LOADED 到达时尚未具备 seek 能力，起播位置被消费，随后却标记为已应用；之后 seekable 变为 true 也不重试。这个错误能在真实适配器源码配合受控 JNI 事件的夹具中复现。**未捕获用户媒体的实际 native 事件顺序，不把这个窗口冒充为全部实机现象的已证实唯一原因。**

## 最小修复

[生产源码](<../src/com/koreplay/player/mpv/MpvPlayer.java>) 将待恢复的起播位置留在本次 Session；metadata 或 seekable 就绪后重试，只在 native 命令成功接收入队时清理并标记。

- 起播恢复和公开手动 seek 分开；手动操作取消旧的延迟起播，保留原来非 seek 输入的即时处理。
- 直播忽略保存起播位置，目标不越过当前时长；手动 `0`、完成后 replay 以及关闭/切源的生命周期保留。
- 旧 Session 或监听器不把延迟起播位置带入新 Session。
- `markStartPositionApplied` 表示 **enqueue accepted**，不是 native 已完成跳转或读回位置的确认。
- 另加失效时序回归，保证入口检查后、入队前 Session 失效时，不发布虚假的起播成功。

封包比对 447 个既有方法：**440 个不变、7 个定向修改、增加 1 个内部 enqueue 方法**。仅载荷中的 `classes.dex` 变化；native 库、资源、既有公开声明、导入合同、插件 ID 与自有签发证书保持。

## 自动检查

| 组 | 结果 | 验证边界 |
|---|---|---|
| [MPV 时序](<reports/mpv-timing-green.json>) | 16 项通过 | 真实生产 Java，JNI/事件与一次性失效 hook 为夹具 |
| [进度路径](<reports/progress-path.json>) | 10 项通过 | 发行 DEX 的实际方法体，Android/DAO/播放器边界为夹具 |
| [适配器生命周期](<reports/adapter-check.json>) | 151 项通过 | 确定性 JNI double |
| 轨道回归（同一适配器记录） | 58 项通过 | 确定性 JNI double |
| 解码回归（同一适配器记录） | 37 项通过 | 确定性 JNI double |
| [字幕回归](<reports/subtitle-check-output.txt>) | 102 项通过 | JVM 导入/生命周期夹具 |
| [音频回归](<reports/audio-check-output.txt>) | 57 项通过 | JVM 音频属性/控制夹具 |

合计 431 项断言；这不是 431 项 Android 真机播放测试。另有 [固定原版失败重放](<reports/mpv-timing-baseline.json>) 和 [接收确认修复前的失败记录](<reports/admission-red.json>)。JDK 的 Java 8 目标过时警告和既有 `scaledDensity` 弃用警告保留，编译及 D8 成功。

## 用户验收

1. 在插件管理中只导入候选 MPV 1.0.8，再退出并重新打开应用。本体及 UI 无需覆盖，保留现有配置和数据。
2. 确认使用 MPV，并打开现有续播/记忆进度选项。
3. 从“推送 → 本地视频”选择一个普通 MP4，播放约 30 秒，记下退出前位置。
4. 退出播放，再从相同文件提供方重新选择同一个文件，检查是否从原位置附近继续。
5. 换一个未播放文件，检查从头起播；播完前一个文件后重选，检查从头起播；顺手确认拖动、声音与字幕原有行为。

本轮未操控手机、未安装插件、未读取个人视频或用户历史数据库。文件提供方可能为同一个内容返回不同 URI；夹具证明的是同一 URI 的键稳定性，不承诺所有 provider 的跨 URI 身份合并。若候选仍未恢复，优先保留具体重选结果与当前续播选项，不清数据。

## 本机复跑与重建

依赖已有 Python3（cryptography、androguard）、JDK、smali/baksmali、dex2jar 2.4、Android SDK 37.0/D8，以及脚本中固定的 Kotlin 2.2.10 jar。签发所需私有材料继续只在 `/root/archive/kore-own-stage1/`，不加入交付材料。

在仓库根执行，旧版重放只读取固定 Git 提交并核对源码摘要，不覆盖当前源码：

```bash
python3 mpv-channel/local-resume/mpv_timing_check.py --baseline
python3 mpv-channel/local-resume/mpv_timing_check.py
```

第一条预期打印断言失败及 `BASELINE_TIMING_GAP_CONFIRMED`，脚本整体返回 0 表示精确复现；第二条须打印 `RESUME_TIMING_PASS checks=16`。

从固定发行包重新准备进度路径输入：

```bash
python3 mpv-channel/local-resume/prepare.py
baksmali d --jobs 2 --classes 'Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;,Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$progress$1;' /tmp/rev-kore-local-resume/input/ui.dex -o /tmp/rev-kore-local-resume/baseline/ui
baksmali d --jobs 2 --classes 'Lxyz/doikki/videoplayer/player/VideoView;,Lxyz/doikki/videoplayer/player/AbstractPlayer;,Lxyz/doikki/videoplayer/player/ProgressManager;' /tmp/rev-kore-local-resume/input/host2.dex -o /tmp/rev-kore-local-resume/baseline/host2
python3 mpv-channel/local-resume/progress_path_check.py
```

编译与回归按顺序执行：以下两个现有入口各自调用适配器检查并生成 DEX，不并行运行，避免共用输出目录冲突。

```bash
python3 mpv-channel/tests/subtitle_adapter_check.py
python3 mpv-channel/tests/audio_adapter_check.py
python3 mpv-channel/local-resume/package.py --out out/local-resume-rebuild
```

[封包脚本](<package.py>) 只接受摘要固定的 MPV 1.0.7，核对最终源码与测试记录一致、DEX 结构和定向方法变化后，以原自有身份签发。输出目录须为新的目录；同名产物存在时中止，避免覆盖已交付文件。GCM 使用新 IV，重建不承诺容器字节摘要完全相同。所有中间 DEX、smali 和 JVM 编译产物都在 `/tmp/rev-kore-*`，发布物在 `out/`，任务收尾清理专属临时目录。
