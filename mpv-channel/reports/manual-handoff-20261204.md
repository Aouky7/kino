# MPV 第三通道：交接人工测试

时间：2026-12-04 09:31（Asia/Shanghai）。用户明确表示“还是我来测吧”，已停止自动设备测试，不再自动启动、安装、切换或停止设备应用，等待人工结果。目标尚未结项。第6轮自动续跑中运行时显示目标active；暂停请求被工具以“requires a direct human turn on a top-level agent”挡下，未重试，继续遵守用户手测安排。

## 当前已知

- 用户报告：只安装 MPV 引擎时播放似乎正常。记录为用户人工初步观察，不扩大为三内核共存通过。
- 实机宿主仍是 SHA-256 `7b58cf083986e0fd0af15c5b05f485df650709504e84f76389f3f8d7d1a16b7f` 的 MPV 通道构建；本轮没有更新宿主或 MPV 插件。
- 当前启动日志只加载8个插件，未加载 media3/IJK，与用户只保留 MPV 的描述一致。
- 首轮测试 PID 15633 的系统退出记录为 2026-12-04 00:26:45 被 single-cleaner FORCE STOP，先前的 `Process crashed` 不足以证明 MPV 或宿主自身崩溃。
- 新增定向 runner `mpv-channel/run_integration.py`，保存目标UID日志、事件、退出前后记录与明确超时结论。
- 三次启动复现均未进入播放调用。`startup-foreground-20261204-0927` 的日志观察到 MainActivity 到达 onResume，但测试线程仍停在 startActivitySync。
- 已仅修改独立测试包：使用 callActivityOnResume 捕获实际 Activity 并带12秒超时等待，移除 startActivitySync/waitForIdleSync。修正后的测试APK SHA-256 `1934ca0e18613c61209aba467b0e8cd6701ff42169d82622bae0982fb05bc7ad`，同签名构建与覆盖安装均成功；用户交接前尚未运行该修正版，不能记为修复通过。
- 未修改/清空用户配置、历史、收藏；未安装或恢复用户移除的 media3/IJK。
- 当前所有本轮后台构建/测试任务均已完成，没有仍运行的测试任务。无提交、推送。

## 最短手测

1. MPV：同一视频检查音画、暂停/继续、拖动进度、1.5倍速，退出后再打开。
2. 三内核：如需要共存验收，先在原插件管理中装回配套的自有签名 EXO/Media3 与 IJK，再用同一视频依次 EXO → MPV → IJK → MPV。逐次记录实际内核、音画和闪退/卡住。
3. 重建：退出播放后重新进入或切换视频，重复3至5次，检查黑屏、无声与应用退出；检查原配置、历史、收藏仍在。

更新于2026-12-04 09:47（Asia/Shanghai）：用户确认单MPV播放、暂停、快进、快退暂未发现问题；原版EXO/IJK插件安装失败，当前分支需要自有签名的匹配包。详细人工反馈记录在 reports/device-verification.json。

已生成并逐成员校验完整匹配备份：/sdcard/Download/DSH-Go/kore-own-mpv/backup-20261204-0942/Kore-Own-MPV-arm64-matched-backup-20261204.zip，SHA-256为619635dcc6e6d06edd8f16b9163e64869b7a44d42e8f7f49dfcea690ed1c6c0a。ZIP含宿主、10插件、公开证书与验收/校验材料，共18个成员；不含用户数据或签名私钥。全部插件RSA签名、包名/keyId与宿主嵌入副本哈希已重新核验。相同目录已单独导出自有签名media3与IJK插件供用户导入，未对手机应用进行操作。

## 第8轮更新：用户切换反馈与能力缺口

2026-12-04：用户进一步报告“播放中切换引擎播放无问题”，同时指出 MPV 音/视轨0条、缺解码选择、播放略卡顿。已将切换正常记为用户手测结果，不再笼统写成全部切换待测；完整 EXO→MPV→IJK→MPV 顺序、次数、EOF和释放重建压力尚未明示。

静态复核已确认：PlayerSession.tracks/selectTrack仅识别EXO/IJK，MPV适配器未接轨道接口，因此0条不是媒体无轨的证据。Session.start固定hwdec=no；卡顿根因仍未知，没有实机性能测量。详细定位见track-contract-gap.md和decoder-gap.md。当前是基础播放接入版，轨道与解码模式UI本轮未实施；未把已存在的通用外挂文本字幕路径写成完全缺席。

适配器151项JNI double检查已在项目内保留并重新通过，32次create/destroy均完成32次释放屏障。这仍不是原生播放或新轨道能力证明。源码/补丁、五份固定DEX和四份原生库的材料交付及恢复说明本轮整理；材料导出结果见materials-export.json。全源码隔离重建、轨道功能及性能对照仍在后续范围。用户主导设备验证安排继续有效：本轮没有安装、启动、停止或操控手机应用，未清数据，未提交推送。

暂停点：目标保持active。优先补齐轨道列表和真实选择；解码能力先建立实际解码身份/丢帧/缓存反馈再做单变量对照；保留当前已手测基本播放与引擎切换的基线。目标完成前仍需最终中文结果说明、验收缺项和空间审计。
