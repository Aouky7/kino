# E3：第二环境恢复清单

更新于 2026-12-15。**已在恢复的 ARM64 隔离用户空间完成 S1-12 基线的预检、工具测试、宿主双 DEX 回读、完整构建和绑定核验；环境与本机共享内核及 PRoot 挂载，不是第二台机器或独立 VM。** 本轮以 [S1-12](<../reports/source-s1-12-20261214/release13-s1-12e-binding.json>) 为工程基线，目标为 `release13`。先核对[本机准备结果](<#本机准备结果>)与[本次重建记录](<../reports/source-e3-20261215/README.md>)，再按下文恢复。

## 先确定本轮证明什么

| 情况 | 证明范围 | 当前证据 |
| --- | --- | --- |
| E1 同机替代路径 | 路径配置贯通完整构建与九套子回归，固定身份不变 | [已通过](<../reports/source-e1-20261208/validation.json>)，使用同机硬链接和既有运行时 |
| E2 干净源码副本 | 自包含单测脱离历史输出，真实宿主夹具可从源码生成 | [本次复测通过](<../reports/source-e3-20261215/readiness.json>)，沿用本机工具链与两份外部 APK |
| E3 独立运行环境 | 恢复隔离用户空间、工具与依赖，再完成同一基线的检查和构建 | [同机隔离用户空间重建通过](<../reports/source-e3-20261215/README.md>)；共享同一内核/PRoot 挂载，未在第二台设备运行 |

第二环境可以是独立机器或独立 rootfs/VM；若共享宿主内核，应如实记录这一层共享。运行所需的 Python/JDK/系统库/工具从材料恢复，在隔离环境内解析；记录指向原工作树、原 `/usr` 工具目录或原运行时的链接/挂载就仍有宿主依赖。源码换一个目录、建立 venv 或复用宿主工具目录，只证明相应范围的隔离。

## 恢复材料：按来源分开准备

[构建输入清单](<../tools/build-inputs.json>)锁定目标输入、工具和依赖。[Core 构建器](<../tools/patch_core13.py#L260-L287>)另行锁定参考 DEX 和历史规范记录。路径配置仅覆盖 [load_settings](<../tools/build.py#L34-L48>) 接受的字段。`check release13` 不检查这组 Core 基线，须在启动完整构建前另行核对。

| 材料 | 准备动作 | 完成条件 |
| --- | --- | --- |
| 完整源码 | 记录提交、树和实际补丁，包括 `core-src/`、`ui-src/`、`host/`、测试、工具及构建依赖的历史脚本 | 本次干净副本取自 `2e8bb26`。除[顶层源码快照](<../tools/build.py#L114-L125>)外，单独核对 [UI 源码与构建记录](<../tools/build_release13.py#L1303>)，顶层遍历未包含 `ui-src/` |
| release13 固定输入 | 按清单 `targets.release13.inputs` 准备 15 项：原始 RAR、官方 host/UI/Media3、Own 对照 host/UI/Media3/MPV 及七个 provider | 每项 SHA-256 与清单一致。公开 RAR 作为固定输入处理，与下表的签名归档内容分开 |
| Core 基线 | 在源码根的 `tools/baselines/` 恢复 `core-route-s1.dex`、`core-history-s1.dex`、`core-sourcebean-s1.dex`、`core-appdata-s1.dex`、`core-historyhelper-s1.dex`、`core-roomdata-s1.dex`；从 S1-13 起另加 `core-vodinfo-s1.dex` | 七份 DEX 均在 Git 外。[历史规范记录](<../tools/baselines/history-s1-canonical.json>)随 Git 提供。八项 SHA-256 均须与 Core 构建器一致，不能用新编候选代替参考文件 |
| E2 真实装配 | [宿主检查器](<../tools/check_host13_roundtrip.py#L23-L25>)需要 `host` 和 `host_base` | `host` 已在 `release13` 输入内，另补 `host_base`（Hotfix1）。两份 APK 在装配前后均须符合锁定摘要 |
| 历史三目标 | 恢复 `host`、`ui`、`mpv` 或 `all` 时按对应目标追加材料 | `all` 是旧三目标的组合。旧版 `ui_base`（UI 1.0.25）仅供 `ui` 和 `all` 使用 |
| 固定工具与 JAR | 恢复清单的 11 个工具入口、8 项库、完整 dex2jar 目录，并保留可执行位与相对布局 | 单文件摘要一致；dex2jar 的 23 个 JAR 按“文件名 + NUL + 摘要字节”聚合身份一致，规则见 [preflight](<../tools/build.py>) 第 68 行 |
| Python | 恢复清单指定的解释器版本和四个 distribution 版本；同时保管适合目标平台的依赖/wheel 材料及其校验记录 | 本轮锁定 Python3.12.15、cryptography50.0.2、pycryptodome4.6.0、androguard4.1.4、loguru0.8.0；解释器、原生扩展与传递依赖另有启动/import 证据 |
| 运行环境 | 恢复完整 JDK、系统动态加载器/共享库、Java wrapper 布局、libarchive 和项目使用的本地辅助命令 | 见下一节逐项检查；固定入口文件摘要相同不代表运行时已恢复 |
| 本机路径配置 | 以 [local-paths.example.json](<local-paths.example.json>) 为起点，在新环境填写实际绝对路径 | 除 inputs/archive 外，工具搬迁时补充 tools、libraries、dex2jarLibraries。样例没有列这些工具字段；允许键名以锁定清单为准 |

私有归档按代码要求列文件身份，不在本文或盘点附件保存内容、私有摘要或存在性断言。来源见 [build.py](<../tools/build.py>) 第 18、90、95 行：

| 归档内文件名 | 构建中的角色与后续核验 |
| --- | --- |
| `payload-root.key` | 既有载荷身份；预检要求 32 字节，实际封包使用同一备份材料 |
| `kore-own.keystore` | 既有 PKCS12 私钥/证书；预检验证可加载私钥及证书身份 |
| `keystore-password.txt` | 上述材料的口令输入文件；仅由实际恢复执行者交给既有预检/签包链 |
| `signer-public.json` | 归档内公开证书摘要/签包 alias 元数据；与既有签名身份成套恢复 |

签名证书的预期公开身份仍取自锁定清单 `signerSha256`。公开证书用于身份对照，实际恢复还需既有私钥与载荷 root。恢复材料包与源码备份分开管理；本次未读取这四个文件，也未验证它们是否存在。

## 清单之外，必须显式补证的运行依赖

下表列出在第二环境需要核对的运行时依赖。旧版盘点中的 `IDENTITY_ONLY` 仅表示已观察到本机文件身份。

| 依赖 | 确认依据 | 第二环境所需动作与完成证据 |
| --- | --- | --- |
| 完整 JDK / ELF 运行时 | 清单仅锁定 java/javac/javap 入口摘要。Context 设置 JAVA_HOME/PATH/JAVA_TOOL_OPTIONS，但继承外部环境，见 [build.py](<../tools/build.py>) 第 144 行；回归 Runner 也继承外部环境，见 [compatibility_check.py](<../host/tests/compatibility_check.py>) 第 270 行 | 按完整 JDK 目录恢复 lib/modules、libjli、libjvm、配置及所需系统共享库，不只复制 bin 下三个文件。记录 OS/架构、JDK release、入口解析路径和动态库解析/启动结果。当前公开 JDK release 为 Ubuntu21.0.13.1、AArch64 GNU；异构工具版本/摘要变化属于另行审阅的工具基线迁移 |
| Java wrapper 与额外 JAR | 已读取的 smali/baksmali 入口引用 `/usr/lib/java-wrappers/java-wrappers.sh`；它继续加载 jvm-list，默认从 `/usr/share/java` 查找 JAR。入口还要求 antlr3-runtime、guava、jcommander、smali-util，未逐项进入固定清单 | 将 wrapper、链接目标和实际搜索到的 JAR 作为恢复材料；保留 JAVA_JARPATH 等受控配置及解析结果。仅给 `libraries.smali` 换路径不会改变 wrapper 的搜索逻辑 |
| apksigner 的真实库位置 | 已读取的当前固定入口优先取 `/usr/share/java/apksigner.jar`，并通过 PATH 调 java | 在新环境确认实际使用的 JAR 与锁定字节一致。`libraries.apksigner` 的配置值与 wrapper 消费路径应同时核对 |
| D8 / dex2jar 的相对目录 | 已读取的固定 D8 入口查找旁边或 `lib/` 下的 d8.jar；dex2jar 入口使用其脚本旁 `lib/*.jar`，都通过 PATH 调 java | 保持完整脚本/库目录关系，确认实际消费的库集合等于清单；单独设置 dex2jarLibraries 不会重写 dex2jar shell 脚本内的搜索路径 |
| libarchive 的 RAR5 支持 | [prepare_build13.py](<../tools/prepare_build13.py>) 第 38 行使用 ctypes 查找 `archive`，并调用 RAR5 API；清单没有锁定该系统库 | 先验证动态库解析及所需符号，再在实际构建中验证固定 RAR 可读取。仅存在 libarchive 或导出 RAR5 符号，还不证明固定 RAR 已成功解压 |
| `keep-latest` 及 shell 基础命令 | [package_build13.py](<../tools/package_build13.py>) 第 401 行通过继承 PATH 调用 keep-latest，清单未列它。本机该脚本使用 bash、ls、du、cut、rm；Java 入口另用 which/expr/dirname/basename/uname/grep 等 | 由恢复执行者保存/审阅该辅助脚本及摘要，检查所需基础命令与执行位。名称存在只证明可定位；不要通过在原产物目录执行清理来做探测 |
| Python 传递依赖和原生扩展 | [preflight](<../tools/build.py>) 第 78 行只检查解释器版本与四个 distribution 版本，没有锁定 wheel 哈希、传递闭包或共享库。公开盘点仅列出元数据中的依赖名称，包含条件/可选项 | 保存目标平台实际启用的依赖闭包及来源/摘要，验证实际使用的 Crypto、cryptography、androguard、loguru 可导入。按条件求值，不把元数据内所有测试/文档 extra 都当作构建必需项 |
| 环境变量、工作路径与资源 | Context 保留继承 PATH、LD_LIBRARY_PATH 等，仅显式移除两类 Java 注入选项；部分回归工作目录固定为新 `/tmp/rev-kore-*`，原始证据另写本源码根下的 regression 目录 | 记录与构建有关的变量及解析结果，检查 PYTHONPATH/JAVA_CLASSPATH/JAVA_JARPATH/LD_PRELOAD 等残留是否改变依赖来源；记录工作目录权限、符号链接、可用空间与内存。避免整份环境变量转储和口令输出 |

[E1 的 JDK 记录](<source-e1.md#当前环境与边界>)显示，相同锁定字节经别名和 JDK 实际路径启动时结果可能不同。E3 需记录新环境自身的解析路径和启动结果。

## 恢复执行顺序

在独立环境的源码根目录执行。以下命令均需为该环境重新运行。每轮选用全新的工作和产物目录。

1. **冻结源码与材料。** 记录提交和实际变更，按上表备齐目标输入、Core 基线和 E2 的额外输入。核对每项身份，记录缺失项所属的目标。
2. **准备独立环境。** 在新环境恢复解释器、完整工具链与上表运行依赖，填写本地路径配置。记录独立用户空间/挂载来源、CPU/OS/运行时信息，以及各工具解析路径。完成条件：没有隐含回指原环境工具/源码的依赖；声明了共享内核等剩余共享层。
3. **先检查公开材料。** 核对所选 target 固定文件、JAR 集合、Python 版本及辅助路径；缺项、摘要或架构失配先保留报告，补齐后重查。读取签名材料留到第 5 步。完成条件：公开材料身份匹配，且将静态存在、启动成功、功能执行三类证据分开。
4. **检查启动与运行闭包。** 在受控 PATH/JAVA_HOME 下保存 java/javac/javap、smali/baksmali、D8/dex2jar、签包工具的版本/帮助输出和退出码；检查 libarchive RAR5 API 与动态库解析。此处只做工具启动/能力探测。完成条件：脚本实际选用的解释器/JAR/共享库来自已声明的恢复材料，无未解释的原环境回退。
5. **由实际恢复执行者恢复既有签名归档，然后执行正式预检。** [check](<../tools/build.py>) 第 95 行起会读取私钥、口令及载荷 root；它不属于“不接触私有内容”的公开盘点步骤。完成条件：预检退出码 0、固定输入与签名身份通过，持久保存脱敏的检查记录。

   ```bash
   python3 -B tools/build.py check release13 --config local-paths.json
   ```

6. **运行单测、宿主装配和全量构建。** 先执行以下两项。第二条命令的三个路径必须是绝对路径，产物目录须尚不存在。

   ```bash
   python3 -B -m unittest discover -s tools -p 'test_*.py'
   python3 -B tools/check_host13_roundtrip.py \
     --source "$PWD" --config "$PWD/local-paths.json" \
     --out "$PWD/out/source-e3/host13-new-run"
   ```

   核对 `host13-roundtrip.json` 的 `status=PASS`、两个 `canonicalRoundtrip=true`、`canonicalGateRejected=true` 和 `sourceHashesStable=true`。通过后另开目录运行完整构建。

   ```bash
   python3 -B tools/build.py build release13 \
     --config local-paths.json \
     --work /tmp/rev-kore-e3-new-run \
     --out out/source-e3/release13-new-run
   ```

   检查顶层及 `release13` 的 `build-record.json` 均为 `passed`，前后源码快照一致。当前 S1-13 基线要求 16 项门禁通过（宿主九套、Core 八项及 UI 七项）。按[构建说明](<build13.md#封包门禁>)核对资源、引用、签名和封包。
7. **核对新结果并形成恢复记录。** 重算本轮 APK、UI、Media3、MPV 和实际 DEX 摘要，与本轮记录逐件核对。保留实际解析路径、共享层、工具和源码摘要、[本轮回归](<../tools/build_release13.py#L296>)及差异说明。旧构建记录只作对照。

外层加密封包使用随机 IV，其 SHA-256 可与另一环境产物不同；按各门禁规定比较实际 DEX、canonical/非目标内容、资源及合同，参见 [构建相等性说明](<p2d-build.md>)。最终验收结论应写“独立环境恢复并重建通过”及共享层，不由此扩展为 Android/ART、Compose、真实 JNI、播放或 native 源码重编验收。

## 本机准备结果

2026-12-15 在同一台 AArch64 主机上完成[准备检查](<../reports/source-e3-20261215/readiness.json>)。使用 `git archive` 导出 `2e8bb26`，没有带入历史 `out/`、`build/` 或六份外部参考 DEX。

- 干净副本通过 397 项工具测试。另以本机两份 APK 生成宿主夹具，主 DEX 11/11、次 DEX 37/37 个类回读通过，寄存器数量变异被拒，源码摘要稳定。
- 在原工作树按默认路径核对，`release13` 的 15 项输入、11 个工具入口、8 项库、23 个 dex2jar JAR 的集合、Python 与四包版本均匹配。六份外部 Core DEX 和 Git 内历史规范记录也与锁定值一致。
- 2026-12-08 全清单曾有 37/37 个文件匹配。本次为 36/37，默认位置缺少旧目标的 `ui_base`，故全清单状态为 `MISMATCH`。这不影响 `release13` 或 E2。复现旧 `ui` 或 `all` 前须恢复该输入。
- **E3 本次已在同机隔离用户空间执行。** 恢复运行时、执行正式预检、397+399 项工具测试、两次宿主回读、完整 `release13` 重建、15 项门禁、修正搜索补验和独立产物绑定通过；实际构建摘要与共享层见[本次记录](<../reports/source-e3-20261215/README.md>)。该结果仍共享本机内核/PRoot 挂载，不等同独立设备或 Android/ART 验收。本轮未安装、联网测试或执行设备验收。

本次使用的本机辅助脚本 `out/source-e3-20261208/inventory_public.py` 不随 Git 提供。若有该脚本，可在相同相对位置复用它核对全清单公开文件与 Python 包元数据。

```bash
python3 -B out/source-e3-20261208/inventory_public.py \
  --config local-paths.json \
  --out out/source-e3-20261208/public-materials-new-env.json
```

输出路径使用全新文件。退出码 0 只表示盘点结束，需按目标检查逐项结果，并单独核对 Core 基线。独立环境完成上述七步且证据可核对后，才可将 E3 标记为通过。
