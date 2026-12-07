# 插件管理界面的源码边界

本批接管固定 Hotfix2 插件管理界面的五个完整类，采用可编辑、可装配的 **raw Smali**。这保留了 Compose 编译后的完整方法、协程状态机和桥接身份；原始 Kotlin 文件及对应 Gradle / Compose 高层工程仍待恢复。累计构建、实际 DEX 回归、安装包身份和清理结果以[本批验证记录](<screen-validation.json>)为准。

## 五类源码

源码位于 `host/smali-screen/`，按发行版原 DEX 分区保存。共 28 个字段、173 个方法、20,667 行；方法数包含 DEX 类初始化器，不直接等同于 JVM 反射的 declaredMethods 数量。

| 原分区 | 完整类 | 字段 | 方法 |
| --- | --- | ---: | ---: |
| 主 DEX | `ComposableSingletons$PluginManagerScreenKt` | 15 | 30 |
| 次 DEX | `PluginManagerScreenKt` | 2 | 132 |
| 次 DEX | `PluginManagerScreenKt$PluginManagerScreen$1$1` | 2 | 5 |
| 次 DEX | `PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1` | 7 | 5 |
| 次 DEX | `PluginManagerScreenKt$WhenMappings` | 2 | 1 |

生产文件没有额外解释注释。全部方法 identity、字段声明、源码行号、摘要和来源见本地[完整源码清单](<../out/host-screen-tests/source-manifest.json>)；定向恢复见[范围报告](<../out/host-screen-tests/scope-source.md>)，装配命令及日志见[执行记录](<../out/host-screen-tests/source-compile/extraction-commands.json>)。固定发行、前序模型累计包、独立装配回读和生产文件的五类完整 baksmali 文本逐字相同，包含注解、调试信息和 labels，没有归一化。

## 保留的依赖和入口

五类的原指令直接出站 helper 与调用它们的入站 helper 并集为 74 个 owner：73 个出站、58 个入站，其中一个仅入站。74 个 owner 中有 72 个 Function 包装器，实际回调目标仍在五类内；另两个是跨模块共享的抛异常工具。它们继续使用原分区和原字节码，不计入五个源码类。直接代码引用扫描不覆盖反射或动态装载。

`MainActivity.showPluginManager` 保持先设置宿主管理状态并刷新，再按 UI 插件是否存在分支：有插件时设置插件管理页可见状态，无插件时才通过原包装链调用宿主 Compose。宿主 Screen 参数维持原描述符和 `true` 标志；七项回调依次为返回、选择文件、下载 URL、取消下载、移除、清除消息、重启进程。

Screen 调用开始时先执行 `OpenPluginCatalog.groups(state)` 并写入 `pluginGroups`，再执行 `specs(state)` 并写入 `allPlugins`，随后才对 state / 回调判空并进入 `startRestartGroup`。这个顺序包含可观察副作用，不能挪到 Compose skip / restart 分支后。`PluginOperation` 和 `PluginStatus` 仍来自原发行实现；编译夹具中的枚举排列不提升为生产事实。

## 统一构建

继续使用项目根目录的唯一入口：

```bash
python3 -B -m unittest discover -s tools -p 'test_*.py' -v
python3 -B tools/build.py check host
python3 -B tools/build.py build host
```

构建器在完成原 Java 模块替换和原非目标检查后，分别从当前 `primary` / `secondary` 源目录精确覆盖 1 / 4 个类，再进行原 Smali 装配。源码文件缺失、额外类、错误 owner、跨 DEX 放置或声明 / 注解漂移都会终止构建。没有从基线重新提取缺失源码的回退路径。源码正文和摘要进入构建记录；原 42 个 Java class、缓存 Smali、Bootstrap 类型门禁和模型门禁继续独立检查。

完整成员声明保持不代表方法体已经执行；实际源码装配回读、非目标全文对比、受控 JVM 行为差分和最终签包验证分别记载。修改 Smali 后若改变原行为，发行独立预期或差分会报告相应差异，需要按变更目标明确调整验收，不能把行为差异解释为编译失败。

## 验证边界

行为回归从发行和候选的实际两份 DEX 提取完整五类，使用隔离 ClassLoader 和类来源检查；不会重新编译生产 Java 来代替目标。受控 JVM 可以验证字节大小格式化、状态优先级、MutableState 读写、URL 回调顺序和 Composer skip 交接。测试中的平台、Material、Composer 和目录边界须单独列明。

完整方法转换和受控 skip 执行不等于真实 Compose 渲染。Android / ART 类型链接、布局、点击、重组、协程与设备主线程时序、真实插件加载和覆盖安装仍需要实机验收。工程构建沿用 Hotfix2 的包名、版本号及自有签名，产物与原用户验收记录分别保存；本批不自动安装。
