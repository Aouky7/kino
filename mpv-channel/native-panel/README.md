# 原生音频同步面板 · UI 1.0.23

本轮只发布独立 UI 插件。本体 Hotfix2 和 MPV 1.0.7 保持原文件，沿用 [分离交付约定](<../../docs/distribution.md>)。

2026-12-06 用户整体确认“已完成p2之前”，P0/P1 据此记录为完成，后续进入 [P2 计划](<../../docs/p2-plan.md>)。详见 [新增用户反馈](<../../docs/acceptance.md>)；下方保留原构建时的实现与验证记录，不将用户反馈改写成助理设备日志。

## 实现

- 经典/现代设置中原“音频同步”位置保留，仅 MPV 显示。
- 追加真正的 `PlayerSheet.MpvAudioSync` 枚举常量，保留原 0–16 编号；统一分派在旧 switch 之前处理新页。
- 直接调用播放器既有 `PlayerPanel`、`PanelInfo`、`PanelRow`、`PanelSection`、`PanelDivider`。标题栏、返回、关闭、主题、横竖屏布局和滚动均由原组件处理。
- 三条操作行：声音提前 −50 ms、声音延后 +50 ms、归零。当前实际回读与请求分开显示，下方显示源音频/MPV 输出参数/音调校正和错误，多行自动换行。
- 新观察桥由 Compose `remember` + `DisposableEffect` 托管，每 250 ms 读取现有缓存；值未变化时不触发新快照。退出取消任务；切集、换播放器或播放 token 变化时失效并关闭旧页。
- 旧音频桥、延时写入、PlayerSession 和字幕代码保留原指令；旧系统弹窗方法保留作 ABI 兼容，但经典/现代入口都已切到新原生页。

## 验证

- 完整 UI DEX 组装成功。
- [专项测试](<tests/check.py>)：7 个用例通过，包括导航、25 项真实新桥/原音频状态源码 JVM 断言、可见性参数和所有新 Compose 条件路径分组平衡。
- 既有生产适配器 JVM 回归：播放 151 项、音轨 58 项、解码 37 项、音频 57 项。JNI 使用确定性替身，这些不是 Android 实播结果。
- [DEX 隔离](<reports/dex-isolation.json>)：原 38,154 个方法中 38,149 个保留相同解析后指令；仅双入口、枚举初始化/数组与统一派发共 5 个方法变化。原公开/私有声明全部保留。
- 无新增外部插件 ABI 引用；新增标准字符串/数组 API 已核对 Android SDK 声明。签名、GCM、26 个成员摘要、DEX 表排序通过；资源/导入合同保持，载荷仅修改 `classes.dex`。
- [定位与独立只读审阅](<reports/native-route.md>) 未见必修缺陷。
- 本轮未安装或操作设备；真实侧栏截图、横竖屏触感和真机音画仍待导入新版 UI 后验收。未提交或推送。

## 安装

在 Kore Own 的插件管理中导入 `ui-arm64-v8a-own-1.0.23.koreplugin`，按应用提示重新打开。播放时选择 MPV，再进入音频同步。

本体无需重装。旧 UI 1.0.22 保留作回退输入；插件导入与本体覆盖安装是两件独立操作。

## 重建

复用当前本机 Python/JDK/Android SDK/smali 工具链与归档签发身份。固定输入为 UI 1.0.22：容器 SHA-256 `c896499f429a95f3908d8a5b50827724efa34c80c931e9c9a85f9a40e4733010`，DEX SHA-256 `23432797d0b42b16b7484ae88d10acb74b47b4e89632e46aeeef0df77a6b050b`。完整反编译树位于项目专用临时目录，交付后清理。

从仓库根执行，先验证并恢复固定 DEX：

```bash
python3 mpv-channel/native-panel/prepare.py
baksmali d --jobs 2 \
  /tmp/rev-kore-native-panel/input/ui/classes.dex \
  -o /tmp/rev-kore-native-panel/smali/ui
python3 mpv-channel/native-panel/patch.py --check
python3 mpv-channel/native-panel/patch.py --assemble
python3 mpv-channel/native-panel/tests/check.py
python3 mpv-channel/native-panel/verify.py
python3 mpv-channel/tests/audio_adapter_check.py
python3 mpv-channel/native-panel/package.py --out mpv-channel/out/native-panel-rebuild
```

[准备脚本](<prepare.py>) 校验原始插件和输入摘要；[补丁脚本](<patch.py>) 对部分/漂移应用失败早退，原四类备份到临时目录的 `build/baseline`；[封包脚本](<package.py>) 仅发布 UI 并递增版本，不写本体或其他插件，不输出私钥材料。封包采用新 GCM IV，重封容器摘要可不同；验证以解封后的 DEX、资源和合同为准。
