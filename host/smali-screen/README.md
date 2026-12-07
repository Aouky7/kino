# 插件管理界面：可编辑 Smali 模块

本目录接管固定 Kore Own Hotfix2 的完整 Screen 命名类族：五个类、28 个字段、173 个方法。生产构建直接读取这些 Smali 源文件，按原 DEX 分区替换；没有在运行时转发到另一份旧 Screen。该批次恢复的是可编辑的低层 Smali 实现，尚未恢复 Kotlin / Compose 高层源文件或原 Gradle 工程。

## 源文件与职责

| 分区 | 完整类 | 字段 / 方法 | 职责 |
| --- | --- | --- | --- |
| `primary/` | [ComposableSingletons$PluginManagerScreenKt](<primary/com/github/tvbox/osc/mobile/plugins/manager/ComposableSingletons$PluginManagerScreenKt.smali>) | 15 / 30 | Compose 单例 lambda 初始化、访问器与内容 |
| `secondary/` | [PluginManagerScreenKt](<secondary/com/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt.smali>) | 2 / 132 | 管理页、分组、行、状态、对话框与事件回调 |
| `secondary/` | [PluginManagerScreenKt$PluginManagerScreen$1$1](<secondary/com/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$1$1.smali>) | 2 / 5 | 原挂起 lambda 与桥方法 |
| `secondary/` | [PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1](<secondary/com/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1.smali>) | 7 / 5 | 原挂起 lambda 与捕获字段、桥方法 |
| `secondary/` | [PluginManagerScreenKt$WhenMappings](<secondary/com/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt$WhenMappings.smali>) | 2 / 1 | 原枚举 switch 映射与缺枚举常量的异常边界 |

`primary` 对应 APK `classes.dex`，`secondary` 对应 `classes2.dex`。完整方法身份和行号、外部生成 helper 清单由本轮源码清单记录。只按文件名包含 Screen 搜索会漏掉主 DEX 的 ComposableSingletons。

## 编辑入口

主类的 `PluginManagerScreen` 是既有入口，先刷新 `OpenPluginCatalog.groups/specs`，再执行参数检查与 Compose 分组。`PluginGroupCard`、`PluginRow`、`PluginSlot`、`ResultBanners`、`StatusPill-3IgeMak` 及其 lambda 保存现有显示和交互。`PluginManagerScreen$lambda$13$0` 决定失败 / 已安装 / 缺失状态，`formatPluginBytes` 决定字节文本。精确 identity 以文件中的 `.method` 为准。

修改时保持方法 / 字段描述符、父类、捕获字段、寄存器类型、宽值寄存器对、异常区间、Compose group key 和 dirty mask。原 R8 外部 helper、MainActivity 入口、平台 / Material / Compose 库及 Operation / Status 枚举仍是固定依赖；本批次保持其完整字节码，并在回归中区分目标与边界。编译夹具中的枚举顺序不代表生产枚举。

## 构建与验证

从项目根目录使用唯一宿主入口：

```bash
python3 -B -m unittest discover -s tools -p 'test_*.py' -v
python3 -B tools/build.py check host
python3 -B tools/build.py build host
```

工作目录和输出目录仍须全新。源码缺失、owner 或 DEX 分区错误、额外类、声明漂移、非目标 Smali 变化或回归失败均停止构建。源码正文与其他生产输入一起进入摘要快照。

Screen 回归从两侧实际 DEX 读取完整目标，再执行受控 JVM 场景，包含独立预期、类来源检查和真实 DEX 负控。完整类 / 非目标的规范反汇编比较证明本批静态保持范围；状态、回调或受控 Composer skip 探针只证明对应路径，不等于真实 Compose 画面已经渲染。

Android / ART、设备启动与覆盖更新、真实 Compose 渲染 / 重组 / 手势、插件网络和 JNI 装载仍需分别验收。本批构建不自动安装，不改用户数据或插件，不自动提交或推送。
