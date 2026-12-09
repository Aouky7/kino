# E1：路径配置贯通（已完成）

2026-12-08。源码基线 `48c40d3`；本批修改未提交。非默认位置完整构建、默认与非默认各九套实际 DEX 回归已通过，独立批次结果见[交叉核验记录](<../reports/source-e1-20261208/validation.json>)。

## 修改范围

- [新版构建后端](<../tools/build_release13.py>)将最终解析后的 inputs/tools/libraries/archive/dex2jarLibraries 写为持久路径配置，显式传给回归器。
- [实际 DEX 回归器](<../tools/regress_host13.py>)新增 `--config`，向全部九套已有测试入口继续传递；每套前后重载同一配置。
- 依赖快照记录实际解析路径及原锁定身份；共同依赖、Android JAR 和协程 JAR 在执行前后核对真实文件摘要。
- 每套报告的实际消费路径/摘要与父进程记录对照；续跑沿用同一组检查。
- 两份工具测试补充父构建配置输出、CLI 读取、快照变化、额外依赖及报告身份检查。现有九套 host 测试源码未修改。

## 已执行

| 检查 | 结果 | 记录 |
| --- | --- | --- |
| 修复前失败复现 | 20 项中新增配置相关检查按预期失败；回归 CLI 原来不接受 `--config` | [原始红灯日志](<../out/source-e1-20261208/red-unit.log>) |
| 全部工具测试 | 最终 128 项通过 | [最终工具测试](<../out/source-e1-20261208/all-tools-final.log>) |
| 默认 release13 预检 | 通过 | [默认预检](<../out/source-e1-20261208/default-preflight.log>) |
| 非默认位置预检 | 60 个固定输入/工具/类库的替代位置通过；摘要与原位置一致 | [替代位置记录](<../out/source-e1-20261208/relocation-record.json>)、[预检](<../out/source-e1-20261208/relocated-preflight.log>) |
| 默认回归入口 | 不传 `--config`，fresh 九套通过：651 场景 / 3858 断言、45 个目标类 | [默认完整回归](<../out/upstream-build13-20261207/regression/e1-default-20261208/summary.json>) |
| 续跑负向 CLI 检查 | 合成中断检查点的 archive 路径/协程库身份变化均停止，未启动套件，检查点保持 | [负向结果](<../out/source-e1-20261208/resume-negative.json>) |
| 非默认完整重建 | 通过，350 份源码快照；宿主、UI、Media3、MPV 四件产物摘要复核通过 | [构建记录](<../out/source-e1-20261208/release13-final/build-record.json>)、[构建日志](<../out/source-e1-20261208/final-build.log>) |
| 非默认实际 DEX 回归 | fresh 九套通过：651 场景 / 3858 断言、45 个目标类；每套命令及消费路径/摘要均与父进程一致 | [实际 DEX 报告](<../out/source-e1-20261208/release13-final/release13/reports/actual-dex-regression.json>) |
| 签名与封包回读 | Own RSA/AES-GCM、APK v2/v3、zipalign、最终载荷摘要及跨提供方合同通过 | [本体构建结果](<../out/source-e1-20261208/release13-final/release13/build-record.json>) |
| 独立交叉核验 | 两轮各九套子报告、命令配置、实际依赖、归档摘要及四件产物逐一核对通过 | [精简记录](<../reports/source-e1-20261208/validation.json>) |
| 独立源码审查 | 未发现阻塞问题；另复跑 20 项 E1 工具单测通过，18 份报告的完整依赖键集合复核通过 | [审查报告](<../out/source-e1-20261208/review/e1-review.md>) |

## 当前环境与边界

当前手机 proot 下 `/usr/bin/java` / `/usr/bin/javac` 别名启动会报告 `libjli.so` 缺失，而同一锁定文件经 JDK 实际路径启动正常。首次工具检查和首次完整构建的失败日志分别保留；显式设置固定 JDK 的 JAVA_HOME/PATH/LD_LIBRARY_PATH 后工具测试通过，完整构建已使用同一环境重跑。此处没有改变锁定工具摘要。具体观察见 [JDK 环境检查](<../out/source-e1-20261208/java-environment-check.json>)与[首次构建失败日志](<../out/source-e1-20261208/relocated-build.log>)。

替代位置在同一机器，部分运行时布局继续引用既有 JDK 公共目录；私有签名材料保持在原归档，未复制。此次验证计为同环境路径搬迁，E3 的第二环境恢复仍待实施。实际 DEX/JVM、签名与封包结果已绑定本批新构建；Android/ART、Compose 和播放的专项实机验收继续挂起，字幕暂停。产物留作工程验证，未自动安装或覆盖用户已验收组合。
