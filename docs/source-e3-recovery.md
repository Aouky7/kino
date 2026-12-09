# E3：第二环境恢复清单

更新：2026-12-08。**状态：恢复材料盘点完成；第二环境恢复、预检与构建尚未执行。** 当任务是迁移机器、恢复独立 rootfs/VM 或验证工具链备份时使用本文；当前机器改路径见 [E1](<source-e1.md>)，仅去掉历史生成目录的源码副本验证由 E2 负责。

## 先确定本轮证明什么

| 情况 | 证明范围 | 当前证据 |
| --- | --- | --- |
| E1：同机替代路径 | 父配置贯通到完整构建与九套子回归，固定身份不变 | 已通过；[替代位置记录](<../out/source-e1-20261208/relocation-record.json>)明确使用同机硬链接，私有材料未复制 |
| E2：干净源码副本 | 当前源码/自包含测试及显式生成入口脱离历史 `out/` 夹具 | 并行实施中；具体命令、计数与最终报告由主控在 E2 回报后补入；仍使用本机工具链 |
| E3：独立运行环境 | 从声明的材料恢复独立用户空间、工具与依赖，再完成同一基线的检查和构建 | 待执行；本文件及本批公开材料身份盘点不计作 E3 通过 |

第二环境可以是独立机器或独立 rootfs/VM；若共享宿主内核，应如实记录这一层共享。运行所需的 Python/JDK/系统库/工具从材料恢复，在隔离环境内解析；记录指向原工作树、原 `/usr` 工具目录或原运行时的链接/挂载就仍有宿主依赖。源码换一个目录、建立 venv 或复用宿主工具目录，只证明相应范围的隔离。

## 恢复材料：按来源分开准备

固定身份的唯一来源是 [build-inputs.json](<../tools/build-inputs.json>)；本机 JSON 仅改变路径，[load_settings](<../tools/build.py>) 第 34 行限定其字段。本文不复制全部摘要，避免形成第二份锁定清单。

| 材料 | 准备动作 | 完成条件 |
| --- | --- | --- |
| 当前完整源码 | 冻结提交及未提交补丁、当前新增源码和文件清单；保留完整根目录历史 helper、host、mpv-channel、native-recovery 中实际参与构建的脚本 | 源码快照摘要一致；仅有 Git HEAD 不足以代表当前未提交的 E1/E2 状态。构建采用 [source_inventory](<../tools/build.py>) 第 114 行记录源码 |
| release13 固定输入 | 按清单 `targets.release13.inputs` 准备 15 项：原始 RAR、官方 host/UI/Media3、Own 对照 host/UI/Media3/MPV 及七个 provider | 每项 SHA-256 与清单一致。公开 RAR 作为固定输入处理，与下表的签名归档内容分开 |
| 历史三目标输入 | 仅在恢复 `host` / `ui` / `mpv` / `all` 时按对应 target 追加，例如 Hotfix1、Hotfix2 快照、UI1.0.25 | 以所选 target 的输入集合为准；`all` 仍是历史三目标，不是 release13 |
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

以下是静态确认的消费路径或清单边界，不等于已在第二环境验证。当前环境的部分公开文件身份记在[盘点结果](<../out/source-e3-20261208/public-materials-current.json>)，其中 `IDENTITY_ONLY` 表示本机观测，没有升级为生产锁定项。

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

JDK 同机别名问题直接复用 [java-environment-check.json](<../out/source-e1-20261208/java-environment-check.json>)：相同锁定字节经别名和实际 JDK 路径启动有不同结果；E1 的显式 JDK 环境测试已通过。该记录不是第二环境测试，也不是完整动态库/环境锁定清单。E3 应记录新环境自己的解析与启动结果，而非仅沿用“显式环境=true”的布尔标记。

## 恢复执行顺序

下面的预检、测试和构建命令是**待执行步骤**。本次只做了最后一节列出的盘点操作。

1. **冻结源码与材料。** 由主控记录本批源码身份、未提交补丁/新增文件和材料身份；按所选 target 收齐固定文件。恢复后的源树以这份快照为准。完成条件：源码和所需固定字节均可核对，E2 最终入口与报告引用已由主控补齐。
2. **准备独立环境。** 在新环境恢复解释器、完整工具链与上表运行依赖，填写本地路径配置。记录独立用户空间/挂载来源、CPU/OS/运行时信息，以及各工具解析路径。完成条件：没有隐含回指原环境工具/源码的依赖；声明了共享内核等剩余共享层。
3. **先检查公开材料。** 核对所选 target 固定文件、JAR 集合、Python 版本及辅助路径；缺项、摘要或架构失配先保留报告，补齐后重查。读取签名材料留到第 5 步。完成条件：公开材料身份匹配，且将静态存在、启动成功、功能执行三类证据分开。
4. **检查启动与运行闭包。** 在受控 PATH/JAVA_HOME 下保存 java/javac/javap、smali/baksmali、D8/dex2jar、签包工具的版本/帮助输出和退出码；检查 libarchive RAR5 API 与动态库解析。此处只做工具启动/能力探测。完成条件：脚本实际选用的解释器/JAR/共享库来自已声明的恢复材料，无未解释的原环境回退。
5. **由实际恢复执行者恢复既有签名归档，然后执行正式预检。** [check](<../tools/build.py>) 第 95 行起会读取私钥、口令及载荷 root；它不属于“不接触私有内容”的公开盘点步骤。完成条件：预检退出码 0、固定输入与签名身份通过，持久保存脱敏的检查记录。

   ```bash
   python3 -B tools/build.py check release13 --config local-paths.json
   ```

6. **先测试入口，再完整构建。** 执行 E2 最终确认的自包含工具测试，以及从当前源码生成真实装配检查的入口；此处不猜测并行代理尚未冻结的命令或计数。通过后，以全新且互不嵌套的 work/out 运行：

   ```bash
   python3 -B tools/build.py build release13 \
     --config local-paths.json \
     --work /tmp/rev-kore-e3-new-run \
     --out out/source-e3-20261208/new-run
   ```

   每轮使用新的 run 名，构建目录与固定输入、签名归档保持分离。完成条件：build-record 的总状态/目标状态通过，源码快照保持，组件构建及 fresh 九套回归通过，再通过签名、资源/合同和最终回读。九套只证明它们标注的受控 JVM 边界，core/S1 新目标按届时独立门禁另验。
7. **核对新结果并形成恢复记录。** 逐件重算最终文件摘要，与本轮构建记录一致；保留实际 DEX/源码/配置、依赖路径与摘要、套件原报告和工作归档。回归原始输出仍会生成在新源码根下历史命名的 regression 目录，其目录名不代表复用了旧观察，见 [run_regression](<../tools/build_release13.py>) 第 53 行。完成条件：新环境消费路径与来源完整可追溯；失配已解释，没有用旧报告代替新执行。

外层加密封包使用随机 IV，其 SHA-256 可与另一环境产物不同；按各门禁规定比较实际 DEX、canonical/非目标内容、资源及合同，参见 [构建相等性说明](<p2d-build.md>)。最终验收结论应写“独立环境恢复并重建通过”及共享层，不由此扩展为 Android/ART、Compose、真实 JNI、播放或 native 源码重编验收。

## 本次已执行与待执行

| 项目 | 本次状态 | 记录 |
| --- | --- | --- |
| 清单、Context、前置准备与封包调用静态审查 | 已执行 | 源码位置与确认依据见上表；未修改生产工具 |
| 本机全部清单公开文件身份 | 已执行，37 条单文件匹配；另有 23 个 dex2jar JAR 集合匹配 | [public-materials-current.json](<../out/source-e3-20261208/public-materials-current.json>)；单文件为 inputs18/tools11/libraries8，覆盖整个清单，较 release13 必需集合更广 |
| Python 解释器/四包版本元数据 | 已执行，均与清单匹配 | 同一盘点记录；仅元数据身份，不是完整 import/原生库启动测试 |
| 包装脚本、部分额外 JAR/JDK 支持文件及 helper 身份 | 已读取/记录本机路径和公开摘要 | `baselineKnownSupportPaths` / `pathHelpers`；这部分未成为生产锁定项，也未证明闭包完整 |
| JDK 别名实际启动差异 | 复用 E1 既有已实测记录；本次未重跑 | [JDK 环境记录](<../out/source-e1-20261208/java-environment-check.json>) |
| 签名归档存在、内容、私有摘要、签名身份 | 本次未检查 | 仅按代码列出所需文件与角色 |
| 第二环境、工具 smoke/import、RAR5 功能、正式 check、E2 新入口及完整构建 | 待执行 | 无本次通过记录；安装、联网和手机操作均未执行 |

本批本地附带的[公开材料盘点脚本](<../out/source-e3-20261208/inventory_public.py>)只调用路径解析、公开文件摘要及 Python 包元数据，不调用 preflight/构建。若以后要在第二环境复用，先将它随本批恢复材料带入相同 `out/source-e3-20261208/` 位置，再执行：

```bash
python3 -B out/source-e3-20261208/inventory_public.py \
  --config local-paths.json \
  --out out/source-e3-20261208/public-materials-new-env.json
```

输出路径使用全新文件；读取 `publicPinnedMaterialsStatus` 和逐项状态，进程退出码 0 本身只表示盘点完成。该脚本盘点整个清单，历史目标的缺项与 release13 所选目标的缺项应分别解释。它位于忽略的本地 `out/`，不是克隆仓库后自带的生产入口；本机的 `MATCH` 以及脚本内部分支持路径都不代替第二环境的重新盘点。

E3 的通过条件是恢复执行顺序第 1 至 7 步在声明的独立环境形成可核验记录。当前只完成本文件和本机公开材料盘点，**E3 仍待执行**。其他文档的导航与 E2 精确引用由主控更新。
