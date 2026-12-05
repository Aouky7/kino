# 开放分类插件与独立分发（协议 1）

本轮以 v11 音频/字幕候选为输入：APK SHA-256 `3da37746040b8f96224b737cd4867affde06c36a7655b48f2ffd5919c205cec8`。保留包名、自有签名、用户数据位置以及现有 IJK / EXO / MPV 的稳定编号。

## 分离方式

本体只交付 APK，插件分别交付 `.koreplugin`。APK 不再携带两种历史路径下的插件容器，启动不自动安装、补装或覆盖私有插件目录。升级本体保留当前插件；更新插件由用户导入对应文件。兼容性根据接口范围、ABI、依赖和导入/导出合同判断，不以某一份 APK 的文件摘要或整套插件版本为匹配条件。

宿主基础代码、认证 core 载荷、通用 Android 资源和既有宿主原生支持库仍属于本体。UI、脚本运行环境、播放器和功能扩展作为独立插件交付。本轮 ARM64 插件沿用自有发布证书；“开放”指新插件 ID 和分类注册协议，不代表跳过签名校验。第三方作者的签发身份授权不在本轮变更中。

## 清单字段

既有加密三成员容器、`schema=2`、包身份、ABI、证书、`compatibility`、`payload` 和 `files` 保留。新增下列顶层字段：

| 字段 | 内容 |
|---|---|
| `category` | `ui`、`runtime`、`player`、`extension`；分别进入界面、运行环境、播放引擎、扩展功能板块 |
| `displayOrder` | 整数，同板块排序；同序按 ID 稳定排列 |
| `title` | 展示名，最多 40 字符 |
| `description` | 展示说明，最多 200 字符 |
| `requires` | 硬依赖的插件 ID 数组；缺少时该插件不启用并显示原因 |
| `player` | 播放器专用的 `engineId` 和 `factoryClass` |

`category` 决定展示分类，`kind` 保留原有加载含义。实现 `MobileExtension` 的扩展继续使用 `kind=extension`，但可以在任一板块展示。注册设置项、页面、导航项、详情页扩展等继续使用原来的 `ExtensionRegistry`。

旧包没有 `category` 时，通过旧协议兼容识别已知内置 ID 和原 `kind=extension` 插件；新 ID 的常规插件应显式提供分类。宿主把未识别/失败项目放到可诊断的列表，不让错误分类隐形。

新增播放器示意（仅展示需要作者填写的部分，其余认证字段仍必须完整）：

```json
{
  "pluginId": "exampleplayer",
  "pluginVersion": "1.0.0",
  "category": "player",
  "displayOrder": 50,
  "title": "示例播放器",
  "description": "作者提供的播放器适配",
  "requires": [],
  "player": {
    "engineId": 100,
    "factoryClass": "example.player.ExamplePlayerFactory"
  }
}
```

`engineId` 是持久化的稳定编号。IJK=1、EXO=2、MPV=3；10–14 为原外部播放器入口；新的独立引擎从 100 起。重复编号应显示冲突并拒绝覆盖。工厂应继承宿主 Doikki `PlayerFactory`，提供 `public static create()` 零参数方法，返回可赋值为 `PlayerFactory` 的实例。类及工厂方法须纳入所属插件的导出合同。三个旧引擎保持原有分发路径，尤其 IJK 的匿名工厂和硬软解初始化。

## 兼容和可选依赖

宿主发布 `hostApi`、`categoryApis`、`extensionApi` 与符号/资源合同。插件声明 `hostApiMin` / `hostApiMax`、`pluginApi`、`keyId`、实际使用的 `imports`、提供的 `exports` 和使用的宿主资源。旧 `apis` 映射仅用于旧协议兼容，不再作为安装文件的发现白名单。

`requires` 表达必须同时安装的插件；对已安装 provider 仍检查导入/导出精确匹配。缺少可选 provider 不等于该插件必然不可用。例如 UI 可以与 EXO 单独安装，不应因 MPV 可选功能未安装而整体失效；实际调用可选能力前仍需要检查能力是否已加载。

未知 ID 也必须经过原签名、密钥身份、GCM 认证、文件集合/长度/摘要和 ABI 检查。一个可选插件损坏时隔离到其失败记录，保留其他有效插件；虚拟机致命错误不吞掉。

## 安装和更新

当前本体修正版为 **Hotfix2**，详见 [修正与安装说明](<HOTFIX2.md>)。在上一轮插件页参数修复上，新增空上下文早退，修正无 UI 插件时宿主管理摘要的播放器检测 NPE；十个独立插件无需重新导入。仅本体的初始入口是宿主插件管理/导入页，正常首页由独立 UI 插件提供。

- 覆盖安装新本体后，原有私有设置、历史、收藏及已安装插件目录保留。
- 本轮新增动态播放器选择等 UI 行为由新版 UI 插件提供。需要使用该入口时导入新版 UI，然后重新打开应用；仅更新 APK 不会偷偷替换旧 UI。
- 全新安装没有任何插件时进入宿主插件管理入口。先导入 UI 插件，再导入所需播放器/运行环境，按提示重新打开应用。
- 导入后管理状态刷新；新代码、功能入口和原生库在重新打开应用后启用。
- 用户移除插件后，启动不会自动补装。界面插件移除后可回到宿主管理入口重新导入。
- 回滚前保留最近实测 APK 和对应插件；同一插件 ID 的兼容范围可能不同，不强行降级跨接口插件。

## 构建和验证

本目录保存重放补丁、Java 桥和针对性测试。中间件使用 `/tmp/rev-kore-open-plugins` 及各 worker 的独立临时目录；二进制构建产物使用 [open-plugins 输出目录](<../out/open-plugins/>)。独立封包入口是 [package_split.py](<package_split.py>)，停用播种补丁为 [patch_no_seed.py](<patch_no_seed.py>)。

最终交付：

```text
/sdcard/Download/DSH-Go/kore/       本体 APK、验包记录与安装说明
/sdcard/Download/DSH-Go/kore插件/   独立插件文件、插件清单与说明
```

最终版本与测试结果以本轮生成的验包记录为准。本轮没有设备安装、重启、播放或界面操作；合同测试与本机静态检查不能替代实机验收。
