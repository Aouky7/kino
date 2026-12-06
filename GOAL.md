# Kore Own 阶段目标与历史基线

当前宿主基线为 **Hotfix2**（2026-12-05），P0/P1 已有用户整体确认；2026-12-06 完成 **P2-D 统一构建与首批源码模块工程化**，入口、固定依赖与验证边界见[构建说明](<docs/p2d-build.md>)及[验证记录](<docs/p2d-validation.json>)。后续计划以 [P2 计划](<docs/p2-plan.md>) 为准，当前状态见 [README](<README.md>)、[验收记录](<docs/acceptance.md>)和[最新版本记录](<LATEST.json>)。

MPV 音轨、字幕接口、开放独立插件和宿主入口修正已纳入现有实现；UI 1.0.26 的全屏进度条修复已有用户确认，原始大小非全屏字幕问题仍未解决、暂停。完整业务源码、native 源码恢复与新品牌界面仍不属于完成声明，工程重建结果不代表新增设备验收。

以下保留第一阶段的原目标与验收作为历史。

状态：第一阶段验收通过。静态验证与用户手测分别记录；全功能覆盖、完整源码恢复及新播放器接入不在本阶段完成声明内。

## 完成目标

基于用户上传 KORE-1201.rar 中 Koreplay 1.6.0/10009，建立可重复修改、构建和自有签名流程，保留原核心、界面及插件能力。此阶段未融合影视新功能。

## 原始样本

- RAR：/root/archive/kore-own-stage1/originals/KORE-1201.rar
- RAR SHA-256：e8114277bd8ea5c96d4ec3c3192c7348fc31606030f2c9846936db181ddbbe50
- 宿主 SHA-256：d4dcb8a080a7affb338371beff90df01ebeaf9860a02225c69b9c28b0aa8b795
- 原分析：/sdcard/Download/DSH-Go/kore-vs-ys-20261203-1256/out/

## 文件约定

- 本目录保存脚本、补丁与记录；临时反编译目录已按进程占用检查后清理，可由原RAR和脚本重新生成。
- 交付：/sdcard/Download/DSH-Go/kore-own-stage1/out/。
- 签名归档：/root/archive/kore-own-stage1/，私钥/密码/载荷root未进入材料ZIP。
- 已实测APK的同字节备份：上述归档的releases子目录。

## 阶段与验收

1. [x] 原生身份及密钥派生恢复；核心与9插件的原签名、GCM认证和105成员摘要通过。
2. [x] 自有身份构建；12份DEX严格字符串排序、宿主保护清单及APK v2/v3验证通过，3个篡改负例通过。
3. [x] 全新数据首启及进程冷启动：用户反馈通过。
4. [x] 原UI、源配置导入、搜索、播放切集、独立字幕及续播：用户反馈通过。
5. [x] 重启后配置、历史、收藏保留：用户反馈通过。
6. [x] 自有Media3插件覆盖导入、重开后EXO实际播放与数据保留：用户在验收问答中确认通过。
7. [x] 实测APK、9个匹配插件、重建材料、公开证书、独立验包记录及回滚说明已导出并核对。

功能结论以用户手测为依据；包签名与内容完整性由本机验证。未逐一运行九插件的全部功能，未附完整逐步实机日志，隔离首启具体设备/系统用户方法未详述。自动手机操作一直保持停止，本轮没有清数据、卸载或自动安装。

## 固定基线

- 包名：`com.koreplay.ownapp`；显示名：`Kore Own`；配套插件：ARM64。
- APK：`Kore-Own-stage1-arm64-20261203-105344.apk`，82,161,245字节。
- APK SHA-256：`a2768dbb3645f97cb2af6934088d458233ed0c00737a37eb3b8c5a0ef535207a`。
- 自有证书SHA-256：`dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d`。
- 宿主保护文件808项，核心及插件105成员，DEX12份。
- 身份类公开ABI及跨语言密码向量通过；真实seed函数12案例/108断言通过。
- 本轮交付APK从同字节本地签名备份恢复，未重新构建或改变其字节。
- 材料包：`Kore-Own-stage1-materials-105344-final.zip`；内容与校验结果见交付目录的验证记录。
- 临时目录由749,790KiB清理至103,006KiB；已实测APK、签名归档、原附件与其他项目目录均保留。

## 已知关键链

MobileApp.attachBaseContext → CapabilityBootstrap.install → NativeIdentity.verify/keyId/pluginKey/decryptPayloadToFile → core.kpg / UI及播放器插件 → ReleaseIntegrity.initialize → UI/业务。

后续增加MPV、改名图标、Git远端等工作另行确定，不属于本目标的已实施功能。
