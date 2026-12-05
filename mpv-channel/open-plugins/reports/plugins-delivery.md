# 独立插件清单

本目录包含十个独立 ARM64 插件，无本体 APK。已安装的兼容插件可以保留；要启用新版动态播放列表，请导入 UI 1.0.22 后重新打开应用。

[本体安装说明](</sdcard/Download/DSH-Go/kore/安装说明.md>)

| 插件 | 分类 | 版本 | 硬依赖 |
|---|---|---|---|
| [ui 1.0.22](</sdcard/Download/DSH-Go/kore插件/ui-arm64-v8a-own-1.0.22.koreplugin>) | ui | 1.0.22 | 无 |
| [java 1.0.2](</sdcard/Download/DSH-Go/kore插件/java-arm64-v8a-own-1.0.2.koreplugin>) | runtime | 1.0.2 | 无 |
| [node 1.0.2](</sdcard/Download/DSH-Go/kore插件/node-arm64-v8a-own-1.0.2.koreplugin>) | runtime | 1.0.2 | 无 |
| [python 1.0.3](</sdcard/Download/DSH-Go/kore插件/python-arm64-v8a-own-1.0.3.koreplugin>) | runtime | 1.0.3 | 无 |
| [quickjs 1.0.2](</sdcard/Download/DSH-Go/kore插件/quickjs-arm64-v8a-own-1.0.2.koreplugin>) | runtime | 1.0.2 | 无 |
| [ijk 1.0.3](</sdcard/Download/DSH-Go/kore插件/ijk-arm64-v8a-own-1.0.3.koreplugin>) | player | 1.0.3 | 无 |
| [media3 1.0.6](</sdcard/Download/DSH-Go/kore插件/media3-arm64-v8a-own-1.0.6.koreplugin>) | player | 1.0.6 | 无 |
| [mpv 1.0.7](</sdcard/Download/DSH-Go/kore插件/mpv-arm64-v8a-own-1.0.7.koreplugin>) | player | 1.0.7 | 无 |
| [nodeprojects 1.0.2](</sdcard/Download/DSH-Go/kore插件/nodeprojects-arm64-v8a-own-1.0.2.koreplugin>) | extension | 1.0.2 | ui, node |
| [zhuiju 1.0.7](</sdcard/Download/DSH-Go/kore插件/zhuiju-arm64-v8a-own-1.0.7.koreplugin>) | extension | 1.0.7 | ui |

需要 Node.js 项目管理器时，一并安装 UI 和 Node；追剧需要 UI。新插件代码和原生库在重新打开应用后启用。移除插件后，本体启动不会自动补回。

各文件 SHA-256 与大小见本目录的 plugins.json 清单。现有插件仍按接口范围、签名身份及实际导入/导出合同检查；本轮未执行设备安装或播放。
