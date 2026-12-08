# Koreplay build.13 接入前核对（2026-12-07）

2026-12-08 后续状态：已接入当前宿主/core/UI迁移链，兼容UI封包通过，九套宿主实际DEX回归9PASS（651场景 / 3858断言）；统一入口新增 `release13`，完整当前构建与分发范围见 [build.13说明](<build13.md>)。下面保留12月7日“接入前核对”当时的输入和差异结论，不追改为设备通过。本文指向 `out/` 的链接为本地历史证据，Git 内当前可读记录见[报告索引](<../reports/build13-20261208/README.md>)。

## 当前决定

用户将专项实机验收挂起，后续按个人日常使用反馈定向排查；专项验收不再是后续开发的前置任务。尚未发生的设备测试继续记为未执行。原始大小非全屏字幕事项保持暂停。

本轮只完成新版输入下载、身份核对、离线包比较和声明合同分析；尚未将 build.13 合入自有工程，也未产生 build.13 自有签包。当前已发布工程候选、十一模块生产源码、固定构建输入、自有包身份、UI/MPV 和签名材料保持原状态。

## 官方发行与固定输入

- 用户指定发行：`https://github.com/ingriddaleusag-dotcom/Koreplay-site/releases/tag/v1.6.0-build.13`。
- Release ID：470881764；API 的发布时间为 `2026-12-07T00:50:36Z`（北京时间 2026-12-07 08:50:36）。更新日志自身标注 2026-12-06，二者分别记录。
- 官方更新说明包含：预告片、多平台评分、IMDb 家长指导、“百变 Emby”横屏通透风格；详情页样式二改用原生界面，以及首页、缓存、进度条、收藏和页面切换修复。这些是发行方声明，非本轮设备运行结论。
- 多平台评分的发行说明要求在 TMDB 配置中填写 MDBList API Key；本轮没有读取或写入用户的 API Key。

| 所选输入 | 字节数 | SHA-256 |
| --- | ---: | --- |
| 本体 Koreplay-mobile-universal-v1.0.10.apk | 16,566,374 | `7579635d411e4713425cf6743a51459ee45254d8994977c3963291dde1fa35a4` |
| ARM64 UI 插件 1.0.12 | 5,121,321 | `79a8a82fcdc95c7f48995c40057405c67db74db0e4088794376bb370e117d868` |

本体、UI 和校验文件均已下载；两份二进制的大小和摘要同时符合 GitHub asset digest 与官方 SHA256SUMS。文件及原始元数据存放在 [输入与证据目录](<../out/upstream-build13-20261207/>)，下载记录见[检查点](<../out/upstream-build13-20261207/download-checkpoint.json>)。其余架构和其他插件本轮未下载。

## 实际 APK 身份与成员变化

本体二进制 Manifest 为 `com.koreplay.mobile`、`versionName=1.6.0`、`versionCode=10010`；文件名中的 `v1.0.10`、发行标签的 `build.13` 和 Android 内部版本分别保留，不按名字猜测版本号。当前自有基线为 `com.koreplay.ownapp / 1.6.0 / 10009`。

新本体有 2 个 DEX，共 18,326 个类；主 DEX 方法引用表已达 65,535，后续重建应继续关注引用上限与分区。Craft 的 v3 摘要/签名检查有效，独立 `apksigner verify --verbose --print-certs` 退出码为 0；以[完整签名日志](<../out/upstream-build13-20261207/apksigner.log>)保留各签名方案的准确结果。

以当前固定 Hotfix2 APK 为左侧、新官方 APK 为右侧的 ZIP 成员比较：7 项新增、2 项移除、8 项变化、794 项相同。变化包含两份 DEX、core 载荷、保护清单/签名、AndroidManifest 和资源表；五份字体新增。8 个 native 库的路径与 SHA-256 逐项相同，包含两个 ABI 的 mobile_guard。

上述左右比较包含既有自有包身份、认证和插件改造的差异，不是两个纯官方版本之间的净增量；受控 JVM 或完整逐方法语义比较本轮均未运行。成员摘要和 native 哈希见[包摘要](<../out/upstream-build13-20261207/package-summary.json>)；Craft 包身份与归档比较原始记录见[证据归档](<../out/upstream-build13-20261207/evidence.json>)（APK身份 `ev_fe5d8db06aa3ea74005f1e6fed78c051424f586f6cedb6e44f439ca73db35e8e`、归档比较 `ev_bd792f27cbb2f512fda0d0ee89794c66c7637feb19df60185d016ed85f430af7`、UI归档 `ev_d3888673630d06072e6beb33c9574c622fe2eb7eb97d0333361e6718fc7cb876`）。

## 声明接口核对

依据现有生产 [PluginCompatibility.java](<../host/src/com/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility.java>) 的 Base64 + GZIP 按行符号格式解码清单，再做集合比较。清单声明不等同于实际 DEX 方法存在性、行为或 ART 兼容证明；新 UI 的 plugin.sig 本轮未单独验签。

- 两侧 `hostApi=1`、UI `pluginApi=1`，UI 接受的宿主 API 区间均为 `[1,1]`，但实际导入/导出符号已经变化。
- 新 UI 的 4,339 条 host 导入中，有 42 条未出现在当前自有宿主导出清单；当前自有 UI 对新官方宿主则有 7 条缺口。两侧各自配套组合在本轮声明的 host/UI/resource 子集检查中缺口为 0。
- 跨自有/官方组合的 applicationId、签名指纹和 keyId 也不一致；这些是独立分支身份差异，不能只改 UI 插件版本号后混装。
- 自有 UI 当前声明 22 条 MPV 导入；官方 UI 未包含这个自有接入。迁移新版 UI 时需保留自有播放引擎注册、选择与面板调用。
- 新 UI 对 Media3 的声明导入由当前自有 UI 的 27 条增至 35 条，新增 8 条，涉及预告片缓存与首帧等接口。这里只证明依赖声明增加；现有 Media3 插件是否满足这些接口仍需后续核对。
- IJK、Node、QuickJS 的 UI 导入声明集合在本轮两份清单间相同，不据此外推插件全量实现或运行行为相同。

完整数字、交叉矩阵和有限示例见[声明合同比较](<../out/upstream-build13-20261207/declared-compatibility.json>)；脚本仅输出清单的静态差异，不生成运行通过记录。

## 后续接入顺序

1. 先建立 build.13 与当前自有工程的类/资源级差异，核对需要补齐的宿主依赖及新增主 DEX 容量；将已接管的管理、认证、下载和构建模块逐一移植到新版基线。
2. 再恢复新 UI 载荷的目标化可编辑输入，保留 MPV 引擎和原生面板接入，并对照官方同类修复处理进度条等改动，避免重复叠补丁。
3. 核对新版 UI 与 Media3 的新增依赖，按实际变化选择是否配套更新其他插件；维持本体、UI、MPV 独立分发。
4. 执行必要的静态/受控回归与签包核验后再交付。设备专项验收维持挂起，后续由用户实际使用反馈触发排查。

本轮没有安装、清数据、改用户插件、提交或推送，也没有重开字幕事项。
