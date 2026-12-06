# 开发记录归档（截至 2026-12-06）

保存仓库整理前的完整首页，保留各次交付、候选和历史验收说明。下文的“当前”“最新”等字样指当时的记录，不作为后续版本入口。

当前状态请从[项目首页](<../../README.md>)、[最新版本记录](<../../LATEST.json>)和[文档导航](<../README.md>)进入；日常构建使用[P2-D 入口](<../p2d-build.md>)。

---

## 整理前首页

固定 Koreplay 1.6.0 / 10009 的自有签名改造工程，保存可审阅的构建脚本、兼容实现、定向测试与验收记录。第一阶段已验收；后续 MPV、音轨、字幕及开放插件构建见当前基线，完整业务源码工程与新品牌界面尚未恢复/实现。

## 最新版本：Hotfix2（2026-12-05）

用户已确认：移除全部插件、只保留本体后可以成功进入，并指定此版本为最新基线。完整身份和验收范围见 [最新版本记录](<../../LATEST.json>)、[实机验收](<../../mpv-channel/open-plugins/reports/empty-host-acceptance.json>)。

- 本体：`Kore-Own-Open-Hotfix2-arm64-20261205-120535-529249.apk`，15,547,128 字节；SHA-256 `9828a8c5a9bdbde42c76e844aeb1ac3cd9c5186ed65ecf192fe8cbc5136f89e5`。
- 包名 `com.koreplay.ownapp`、版本 `1.6.0` / `10009`、原自有证书保持，覆盖安装保留数据。APK、插件二进制及重建 ZIP 按仓库约定保存在本机交付/归档目录。
- 保留 MPV 音轨、字幕与动态播放器注册；四类插件按元数据发现和展示，新独立播放器从编号 100 起注册。
- 本体零内嵌插件，启动不播种、不补装、不覆盖插件；十个配套插件独立交付，当前组合 UI 1.0.23、MPV 1.0.8。
- 修正插件页默认参数类型冲突，以及无 UI 插件启动时播放器检测读取空 Context 的 NPE。Hotfix1 和首次开放版仅作历史复现输入。
- 新上下文场景 53 项、原播放器 46 项和分离封包 6 项检查通过；正式 DEX、APK v2/v3、保护清单及交付摘要验证通过。本体首启与后续 P0/P1 分别由用户确认，反馈来源及设备/媒体覆盖以 [验收记录](<../../docs/acceptance.md>) 为准。
- [协议与实现](<../../mpv-channel/open-plugins/README.md>)、[安装说明](<../../mpv-channel/open-plugins/INSTALL.md>)、[Hotfix2 修正](<../../mpv-channel/open-plugins/HOTFIX2.md>)、[重建方式](<../../mpv-channel/open-plugins/BUILD.md>)、[验包记录](<../../mpv-channel/open-plugins/reports/empty-host-verification.json>)。

本体交付目录为 `/sdcard/Download/DSH-Go/kore/`，独立插件为 `/sdcard/Download/DSH-Go/kore插件/`。无 UI 时进入宿主插件管理/导入页，正常首页由 UI 插件提供。后续开发以 Hotfix2 为基线；v11 APK 保留作定向重放输入。

2026-12-06 用户再次明确：**后续本体和插件始终分开，不做一体包**，见 [固定分发约定](<../../docs/distribution.md>)。原生音频同步面板发布为独立 **UI 1.0.23**，复用播放器原生侧栏、返回/关闭与列表组件，见 [实现与验证](<../../mpv-channel/native-panel/README.md>)；本体 Hotfix2、MPV 1.0.7 保持原文件。用户随后整体确认“已完成p2之前”，P0/P1 记录为完成，后续按 [P2 计划](<../../docs/p2-plan.md>) 推进；反馈来源和覆盖范围见 [验收记录](<../../docs/acceptance.md>)。本次只更新计划与进度记录，没有构建新版本。

随后针对用户反馈的“重新选择同一本地文件仍从头播放”，已交付独立 **MPV 1.0.8**，见 [修复、复跑与验收说明](<../../mpv-channel/local-resume/README.md>)。只修改适配器起播位置等待和提交确认，本体 Hotfix2、UI 1.0.23、native 库保持；原 MPV 1.0.7 保留。7 组共 431 项 JVM/夹具断言及封包验证通过；用户于 2026-12-06 确认“成功，返回打开是记忆进度”，该场景记录为通过，见 [用户验收](<../../mpv-channel/local-resume/reports/user-acceptance.json>)。当时的下一项是 P2-C；其后对照发现原始大小模式字幕越界，现见下方 UI 1.0.24 + MPV 1.0.9 候选记录。

2026-12-06 原始大小非全屏字幕首轮候选为独立 **UI 1.0.24 + MPV 1.0.9**，见[首轮记录](<../../mpv-channel/portrait-subtitles/README.md>)。用户随后反馈“默认可以，MPV 原始不行”，因此该候选未通过此场景实测。

当前追加候选为 **UI 1.0.25，继续配合 MPV 1.0.9**：补上渲染 View 布局完成后的字幕视口刷新。已交付 UI1.0.24 的真实缩放方法在跨插件回放中先红；只更新字幕桥后同一检查通过。38,185 个既有方法仅1个变化，Hotfix2、本体身份、MPV、native 与用户数据保持。见[修复与验收说明](<../../mpv-channel/viewport-refresh/README.md>)及[构建记录](<../../mpv-channel/viewport-refresh/reports/build-record.json>)。用户随后反馈“没有，算了就这样吧”，此字幕场景仍未解决，按用户要求暂停；候选源码和检查保留，不列为已验收版本。已验收组合继续记为 UI 1.0.23 + MPV 1.0.8，记录变更不代表已替用户回退安装。详见 [2026-12-06 成果汇总](<../../docs/daily-summary-2026-12-06.md>)与[最新用户反馈](<../../mpv-channel/viewport-refresh/reports/user-feedback.json>)。

随后已交付独立 **UI 1.0.26**，修正“仅全屏时隐藏”模式展开控制层却缺少可拖动进度条与时间的问题；用户反馈“已修复”，见[进度条实现与验收](<../../mpv-channel/progress-controls/README.md>)。这条反馈只覆盖进度条场景，原始大小非全屏字幕问题继续未解决、暂停。

## 统一构建入口（P2-D）

宿主 Hotfix2、UI 1.0.26 和 MPV 1.0.9 分别构建，复用同一锁定输入、工具链预检和验证记录。用 `python3 -B tools/build.py check all` 预检，`python3 -B tools/build.py build host|ui|mpv|all` 按目标构建；实际命令中选择一个目标名。输入可用本机配置迁移路径，身份摘要保持固定。详见[构建说明与源码边界](<../../docs/p2d-build.md>)。

工程重建沿用版本号，产物留在 `out/p2d/`，设备验证与原已交付文件分开记录；仍保留固定宿主/UI/native 二进制依赖及私有签名归档，不等于完整原作者 Gradle 工程恢复。

以下为历史记录。

## 历史开发基线（2026-12-04，MPV 解码候选 v8）

以下描述 v8 当时的播种和打包行为；当前版本采用上节的独立插件机制。

- APK：`Kore-Own-MPV-arm64-20261204-151948.apk`，SHA-256 `8de5f5173426f5d7fee7ca82c3bcd0d540219d89583b0661f7f7bd1dd9ece405`。
- 三通道播放：IJK / EXO(media3) / MPV；MPV 承载 `自动 / mediacodec 硬件 / FFmpeg 软件` 三档独立持久化解码偏好。
- 播放器“更多设置”的“播放与解码”入口条件为 `engine >= 2`，EXO 与 MPV 显示、IJK 不显示。
- 插件播种改为内容寻址：启动时按长度 + SHA-256 比对 `assets` 与已解压插件，不一致就覆盖，覆盖安装本体即自动更新插件。
- UI 插件 1.0.18，MPV 插件 1.0.3，`ownBuild.feature = mpv-decoder-seed-v3`。
- 细节与重建入口见 [MPV 通道基线](<../../mpv-channel/docs/decoder-baseline.md>)。
- 内核已具备但壳未释放的能力见 [MPV 能力清单](<../../mpv-channel/docs/capability-inventory.md>)（v8，含复跑方式）。

## 仓库导航

- [最终验收](<../../docs/acceptance.md>)：区分用户手测与本机静态验证。
- [播放器结构](<../../docs/player-architecture.md>)：EXO/Media3、IJK及当前固定两路的选择逻辑。
- [回滚说明](<../../docs/rollback.md>)：宿主与插件匹配、数据和版本限制。
- [静态验证记录](<../../reports/static-verification.json>)、[实机验收记录](<../../reports/device-verification.json>)、[产物身份](<../../reports/delivery-verification.json>)。
- `NativeIdentity.java.in`：自有身份兼容实现模板，签名及载荷材料由本机归档在构建时注入。
- `rebuild.py` / `verify_build.py` / `export_stage1.py`：重建、独立验包及固定基线导出。

原始RAR、签名私钥/密码、自有载荷root、APK与插件二进制分别保存在本机附件、独立归档及交付目录。仓库不包含这些文件。私钥归档需另行备份，公开证书不能代替私钥发布更新。

本工程当前依赖既有 Ubuntu/Android 工具链；日常重建使用上节统一入口和[固定清单](<../../tools/build-inputs.json>)，本机配置只覆盖路径，不覆盖身份摘要。历史脚本仍保留当时路径作复现依据，不声明任意机器克隆后即可编译。`contract-analysis/` 与 `native-recovery/` 的历史研究笔记保留当时记录；其中临时路径可能已清理，DEX 修改以当前 smali 重组流程为准。

## 第一阶段构建材料

当前修正版：`com.koreplay.ownapp`，显示名 `Kore Own`，基于固定 Koreplay 1.6.0 / 10009。

## 当前结果

- 修正版APK：`Kore-Own-stage1-arm64-20261203-105344.apk`。
- SHA-256：`a2768dbb3645f97cb2af6934088d458233ed0c00737a37eb3b8c5a0ef535207a`。
- 2026-12-03 18:55前后，经同签名覆盖安装返回 Success，用户随后确认安装成功且成功进入App。
- 用户于2026-12-03反馈冷启动、播放与切集、续播、独立字幕、配置/历史/收藏、全新数据首启均通过；原界面与基础搜索播放亦已有确认。以上作为用户手测结果记录，未附每项独立运行日志。
- 用户截图确认内核界面名为EXO/IJK，EXO对应media3插件；用户现已单独确认源配置导入生效，以及插件覆盖导入、重开后EXO播放与原数据保留均通过。
- 第一阶段固定ARM64基线验收通过。自动设备操作保持停止；定向功能结果由用户手测，静态验证独立记录。当前仍是从固定APK恢复并改造的构建工程，尚非原作者完整Gradle源码或所有业务/设备覆盖。

## 本阶段变化

1. 新建并归档自有签名，宿主信任根、插件签发者、保护清单均改为同一自有证书。
2. 原生身份API使用标准Java兼容实现；保留真实包名/证书、清单RSA签名、AES-GCM认证及文件摘要校验。
3. 恢复核心和9个ARM64插件的完整明文后，重新封装/签名；首次启动部署到当前独立包的私有插件目录。
4. 独立包名/Provider/签名权限；实际公共写根改为 `KoreOwn_`，默认WebDAV备份文件亦隔离。
5. 保留原界面、接口和播放器生态；本阶段未融合影视新功能。

## 已验证

- 原样本：10份清单RSA签名、GCM标签、明文摘要、105个成员hash均通过。
- 修正版：APK v2/v3签名、808个宿主保护文件、核心和9配套插件、105载荷成员、12份DEX校验及严格字符串排序全部通过。
- 负例：修改清单、GCM tag或AAD被校验检出。
- 真实编译身份类：公开ABI与原版一致、Python/Java密钥与token派生向量一致。
- 真实编译seed函数：12案例、108断言，含首次复制、坏UI定向迁移、未知更新与配置保留、IO故障不留part。
- 实机：覆盖安装Success；进入App、搜索、冷启动、播放切集、续播、独立字幕、配置/历史/收藏保留及全新数据首启均由用户报告通过。视频画面、原界面与EXO/IJK选项有截图观察。插件覆盖安装已由用户确认通过，各引擎完整覆盖及长时间稳定性另记。

## 闪退修复

首轮版本只做DEX二进制等长替换，虽然校验和正确，但破坏了string_ids排序/唯一性。本地回归对原包0错误，对旧候选3处错误；修正版在smali层改字符串后完整重组，全部相关DEX严格排序0错误。后续禁止直接修改DEX字节；`binary_patch.py`现对DEX输入直接报错。实际崩溃日志选定窗口内未获取到目标栈；结构缺陷与用户报告的闪退关联，经修正版可启动得到支持，仍不表述为已读取原崩溃栈。

## 重建

所需现有工具：Python3（Crypto、cryptography、androguard）、JDK、apktool、smali/baksmali、dalvik-exchange、Android23类库、apksigner、zipalign、aapt、libarchive。

```bash
python3 /root/workspace/kore-own-stage1/rebuild.py
```

`extract_input.py`先验证原RAR和主APK哈希；原件保持用户附件路径不变。工作解包/反汇编均进入 `/tmp/rev-kore-stage1/`，产物进入 `/sdcard/Download/DSH-Go/kore-own-stage1/out/`。

`rebuild.py`依次恢复样本、恢复原载荷、构建兼容层、两份宿主DEX重组、载荷重封/签名、APK签名与独立验包。AES-GCM每次生成新IV，故可重复构建流程不承诺每次APK字节hash相同。

## 导出当前实测基线

```bash
python3 /root/workspace/kore-own-stage1/export_stage1.py
```

该脚本只接受105344固定哈希：核对APK、静态记录、实机记录和9个导出插件一致后，生成 `Kore-Own-stage1-materials-105344-final.zip`、公开证书、构建环境记录和 `delivery-verification.json`。ZIP含重建脚本、兼容实现、匹配插件、验收和回滚材料；不含签名私钥、密码、自有载荷root及整个反编译树。APK单独交付，并在 `/root/archive/kore-own-stage1/releases/` 保留同字节回滚副本。

新一次重建会生成新IV并更新工作输出；请先保存实测基线APK与材料ZIP，新构建的实测结果另行记录。本导出脚本不会把其他构建冒充105344，当前ZIP已存在且内容变化时会中止供检查。

## 签名与归档

自有证书SHA-256：`dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d`。

私钥、密码和自有载荷root只在 `/root/archive/kore-own-stage1/`，不包含在本交付材料或公开APK中。继续更新现有安装必须复用该归档签名；交付目录只包含公钥证书、构建脚本和验证报告。载荷root作为应用解密材料会存在兼容类中，它不是APK签名私钥。

## 使用与回滚

- 安装修正版APK即可初始部署9个匹配插件，无需先安装官方版。
- 后续单独安装插件时，使用本交付的自有签名 `.koreplugin`；官方签名包不是此分支的签发身份。
- 卸载自有版会删除其私有设置/历史；已有数据先经App导出再操作。本阶段不执行清数据或卸载。
- 原版包名 `com.koreplay.mobile` 独立保留；本分支与它不是同签名升级关系。
- 上一份102424为已发现DEX结构缺陷的试包，仅作问题回溯，不作为正常回滚推荐。正式后续版本应保留最近一份实机验证通过版本。

## 待验证及已知限制

- 源配置导入和插件覆盖安装后的EXO运行已由用户确认通过；每个播放器内核和九插件全部功能未逐一列出，完整逐步实机日志未附。
- 配套插件为ARM64，不承诺32位设备可用。
- 首装seed当前用进程内同步，跨进程首次种包尚有并发窗口；`:restore_restart`进程按原逻辑跳过Bootstrap。
- `contentSha256`原生成公式未恢复；当前分支以新明文hash作内容ID，已观察加载器校验原始签名和各成员hash，不依赖旧公式。
- 未在源码层恢复所有业务类；仍保留原依赖、原许可证/NOTICE和原API类名。
