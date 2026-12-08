# P2-D：统一构建与首批源码模块

当前 build.13 成套更新使用同一个入口的 `release13` 目标，见 [build.13 构建与分发](<build13.md>)。本文保留 Hotfix2/UI1.0.26/MPV1.0.9 三目标的原工程复现范围；`all` 仍指这三个原目标。

## 范围

本轮把现有宿主 Hotfix2、UI 1.0.26、MPV 1.0.9 的工程重建收敛到同一入口。保持 `com.koreplay.ownapp`、自有签名、播放器编号和合同，以及本体/插件独立分发。工程重建沿用版本号，生成的文件用于复现验证，不自动安装，也不替换已交付、已实测的文件。

UI 1.0.26 的全屏进度条修复已有用户“已修复”反馈。原始大小非全屏字幕问题仍按用户要求暂停；本轮回归通过不改变该问题的实机结论。

这是同一已配置 Ubuntu/Android 工具链上的干净工作目录重建。仍依赖固定二进制输入与私有签名归档，不等于恢复了原作者完整 Gradle 工程，也不声明跨机器或 native 源码重编已完成。

## 入口

在项目根目录运行：

```bash
python3 -B tools/build.py check all
python3 -B tools/build.py build host
python3 -B tools/build.py build ui
python3 -B tools/build.py build mpv
python3 -B tools/build.py build all
```

`check` 只预检，不创建构建或产物目录。`host`、`ui`、`mpv` 可单独选择；`all` 顺序构建三者。只修改一个模块时，构建对应目标即可。

默认工作目录为 `/tmp/rev-kore-p2d/<UTC时间戳>/`，产物为 `out/p2d/<UTC时间戳>/`。也可显式指定两个全新、互不嵌套的目录：

```bash
python3 -B tools/build.py build ui \
  --work /tmp/rev-kore-p2d/my-ui \
  --out out/p2d/my-ui
```

已有目录会使构建停止，避免覆盖旧记录。项目树内的中间文件和产物分别限于 `build/`、`out/`；构建路径与固定输入、签名归档保持分离。

## 固定输入与工具链

机器可读锁定清单为 `tools/build-inputs.json`。输入身份由 SHA-256 固定，不把相似文件名当作相同基线：

| 目标 | 固定输入 | 用途 |
| --- | --- | --- |
| 宿主 | Hotfix1 APK | 最小重建底包 |
| 宿主 | Hotfix2 重建快照 ZIP | 正式 DEX、空 Context 修正和历史保护参考 |
| 宿主 | Hotfix2 APK | 已交付版本及保护/合同参考 |
| UI | UI 1.0.25 | 最小增量底包，避免重跑全部历史 UI 链 |
| UI | UI 1.0.26 | 已交付目标和封包参考 |
| MPV | MPV 1.0.9 | 保留 native 库与资源，比较重新编译的适配器 |
| MPV | Hotfix2、UI 1.0.26 | 宿主导出和 UI→MPV 导入合同检查 |

快照 ZIP 不是 APK。不得把 Hotfix2 快照与 Hotfix2 APK 混用。每个目标只检查自己的输入、工具及相关 Java 库；Python 环境和签名身份采用共同锁定。

清单记录当前 Python 与包版本、Java/编译和 DEX/签包工具摘要、Android 类库，以及相关工具 JAR 和 dex2jar 库集合。它锁定的是已配置环境中列出的工具和库，不是自动下载安装器或完整系统镜像。

迁移输入路径时，用本机 JSON 文件覆盖路径，保留清单中身份：

```json
{
  "inputs": {
    "host": "/absolute/path/Hotfix2.apk",
    "host_base": "/absolute/path/Hotfix1.apk",
    "host_snapshot": "/absolute/path/rebuild-inputs-hotfix2.zip",
    "ui_base": "/absolute/path/ui-1.0.25.koreplugin",
    "ui": "/absolute/path/ui-1.0.26.koreplugin",
    "mpv": "/absolute/path/mpv-1.0.9.koreplugin"
  },
  "archive": "/root/archive/kore-own-stage1"
}
```

```bash
python3 -B tools/build.py check all --config /path/local-paths.json
```

只需写发生变化的路径。可覆盖 `inputs`、`tools`、`libraries`、`archive`、`dex2jarLibraries` 的路径；未知字段和摘要覆盖会被拒绝。更换版本属于基线迁移，需要审阅清单和相关测试，不靠本机配置跳过摘要检查。

签名私钥、密码、自有载荷 root 保持在既有 `/root/archive/kore-own-stage1/`，由构建时读取；源码、日志和材料包不复制这些私有文件。首次预检验证签名证书身份。密码通过文件传给签包工具，不进入命令参数明文。

## 源码边界与复用

| 模块 | 当前可编辑源码/实现 | 保留的固定依赖 |
| --- | --- | --- |
| 统一入口 | `tools/build.py`、三个 `tools/build_*.py` 后端 | 已配置工具链、固定输入、签名归档 |
| 宿主播放器桥 | `mpv-channel/open-plugins/player-src/` 中的 Java 实现 | Hotfix1/Hotfix2 其他宿主代码和保护材料 |
| 宿主插件体系与能力引导 | `host/src/` 兼容、管理状态 15 类、下载器六类及 Group / Spec 两模型 Java、`host/smali/` 缓存及 `open-plugins/` 中的 Players / Loader / Catalog 共 32 个 Java class 与一个 Smali 编入 host2；安装器三类、UI / 扩展入口与 Bootstrap 五类，精确十类编入主 DEX；详见[模块说明](<../host/README.md>) | 原七个 R8 回调与 IA marker、外部身份/JNI、guard/synthetic 及其余宿主代码；ABI 夹具只供编译，非目标 Smali 逐项保持 |
| UI 全屏进度条 | `mpv-channel/progress-controls/` 中的定向 smali 修改及真实方法回放 | UI 1.0.25 的其他 Compose/业务代码与资源 |
| MPV 适配器 | `mpv-channel/src/` Java；测试和 compile-stubs 与正式 DEX 隔离 | 已签发 MPV 1.0.9 的 native 库和资源 |

不增加第二套播放器运行时，也不重写已有封包协议。目标后端复用 `package_split`、`package_channel`、`package_subtitles` 及现有 Hotfix2/UI 检查；历史脚本仍作为复现依据，日常构建入口改用 `tools/build.py`。

本轮只是把已拥有的修改整理成明确模块和可检查构建链。继续源码化时，应逐块迁移真实实现和同一接口上的测试，再移除对应二进制依赖；JNI/流输入等未实施的能力不在本轮记录为完成。

## 产物与验证记录

每个目标输出独立 APK 或 `.koreplugin`，以及 `build-record.json` 和持久化命令日志。总记录含：

- 输入/工具/库摘要与 Python 环境；本次源码摘要和清单摘要。
- 输出路径、版本、字节数、SHA-256 和目标兼容声明。
- 真实执行的回归、封包/签名/资源/合同检查与退出码。
- 工程重建、未递增版本、未自动安装、未执行设备测试的标记。

失败构建同样保留目标状态、错误和命令日志。中间反汇编目录可在核对记录并确认无进程占用后清理；日志留在 `out/`，不依赖已删除的临时目录。

载荷使用随机 IV 加密，重新签包后的外层 APK/插件 SHA-256 可以不同。比较目标是受控源码、DEX/方法、未改资源和合同，而非要求加密封包与旧文件字节相同。具体相等范围以目标报告为准。

UI 的 smali 重组还会出现 DEX 序列化字节差异：后端先验证非 DEX 成员、稳定顶层元数据及完整兼容声明相同（跳过派生内容摘要、成员表和单独验签解密的 payload 对象）；如 DEX 字节不同，用同一固定 baksmali 对参考与最终解密 DEX 做完整规范反汇编，要求全部文件的路径及全文摘要一致，覆盖指令、异常处理、注解和调试声明。报告分别记录字节一致性与规范一致性；不会把这类情况写成明文载荷字节相同。MPV 适配器仍要求重编 DEX 与 1.0.9 逐字节相同。

宿主下载器批次的独立 r4 与正式已签 APK 也分别记录两种相等性：主 DEX 有 45 个二进制字节不同、次 DEX 有 98 个，但同一固定 baksmali 输出的全部 10,727 / 7,566 个类逐文件全文摘要完全一致，包含指令、异常处理、声明、注解和调试数据；本批不宣称 DEX 字节相同。完整清单、命令日志及最终 APK 身份见[下载器验证](<downloader-validation.json>)的 candidateFormalEquivalence。

最新 Group / Spec 批次对独立累计候选与最终签包重复同一完整比较：主 DEX 差 35 字节、次 DEX 差 91 字节，全部 10,727 / 7,566 个类的路径及全文摘要一致。59 项后端测试与八套实际 DEX 回归共 520 场景 / 3328 断言通过；322 项输入和源码快照冻结，具体身份与边界见[模型验证](<models-validation.json>)。

管理界面后续批次新增五完整类 raw Smali，按原 1+4 DEX 分区读取当前源码；累计42个Java class与6个Smali class，原始Kotlin / Compose Gradle工程仍待恢复。67项后端测试、九套实际DEX回归共647场景 / 3842断言通过；与前序模型包及独立候选的完整canonical对照、源码快照、签名与清理见[界面验证](<screen-validation.json>)。

### 宿主旧合同的继承差异

固定 Hotfix2 的 171,370 条导出元数据与实际 DEX 并非逐行相同：37,982 条成员存在但标志位表示不同，另有 8 条 `NativeIdentity` 私有成员在 DEX 中缺失。这些差异在未修改的已签发 APK 上同样存在，不改写已签名合同，也不通过全局屏蔽标志位掩盖差异。

后端以已验签固定 Hotfix2 的实际声明为基准：合同中每个基线已存在的身份，在重建后必须保留完整声明行，包括访问标志、描述符、父类和接口；新增缺失或任何声明变化即失败。基线缺失仅允许原有私有条目，并在报告逐项列出。报告记录实际解析的 171,362 条导出、继承的 37,982 条元数据声明差异及 8 条缺失私有导出，不宣称旧元数据全部可直接从 DEX 解析。core 原样保留；主 DEX 仅替换已接管的安装器三类、两个运行入口与 Bootstrap 五类，其余主 DEX Smali 逐文件摘要保持。主 DEX 全部声明、host2 的源模块外声明/方法及公开 ABI 另外逐区验证，避免合并集合掩盖跨 DEX 搬移。

## 本次实际重建（2026-12-06）

当次独立快照的清单记录了 141 个文件，经 `build all` 在全新工作目录完成宿主、UI、MPV 三个目标。最终文件另行回读，3 个产物的字节数和 SHA-256 均与记录相符；当次清单在构建后保持相同。

仓库整理时发现，其中 15 项是不参与编译、按约定仅保留在本地的历史证据 JSON。随后修正 `source_inventory()` 排除 `evidence/`，源码/配置清单收敛为 126 项，并补充“本地证据不改变源码身份”的回归检查。UI 编排单测也改用临时载荷 / 身份夹具，避免依赖本机 `out/` 和私有归档；正式构建仍执行真实验签解密。原构建记录保留其当时的 141 项清单与产物摘要，不追溯改写；本次仓库整理检查与先前完整三目标重建分开记录。

| 目标 | 实际验证 |
| --- | --- |
| 宿主 Hotfix2 | 播放器注册 46 项、Context 场景 53 项；javac/D8 与 DEX 重组；APK v2/v3、对齐、保护、原合同及真实导出声明比较通过 |
| UI 1.0.26 | 旧版 84 项中预期失败 2 项；修复后与最终解密载荷各 84 项通过；38,188 个其他方法保持；全部 8,331 个规范 smali 文件相同，DEX 字节不同 |
| MPV 1.0.9 | 7 组共 487 项受控断言通过；重编 DEX、解密载荷成员与固定 1.0.9 完全相同；native/资源与合同保持 |
| 入口/后端测试 | 27 项通过，包含缺输入、禁止覆盖、路径隔离、失败记录、继承合同差异及真实声明变化的正反例 |

产物、精确摘要、日志入口与限制见[精简验证记录](<p2d-validation.json>)；完整命令和封包记录保留在该记录指向的 `out/p2d/` 目录。最终 UI 的 `payload.path` 也已在产物回读中独立核对与参考版相同。工程临时目录在核对无进程占用后清理；固定输入、已交付/已实测文件和私有签名归档保持。

## 继续宿主源码化（2026-12-06）

后续按用户“先编辑本体”选择，暂停其他插件开发，将 `PluginCompatibility` 的 3 字段、8 方法恢复为 Java，并把原 25 方法缓存辅助类纳入可编辑 Smali。两个兼容类与现有播放器桥共同由当前源码进入统一 `host` 构建；其余宿主代码及主 DEX 保持，未恢复完整原工程。

本轮仅重新构建宿主目标。32 项入口/后端测试通过；发行与源码候选的实际 DEX 差分覆盖 77 个场景、252 项比较，均一致；32→16 项缓存变异被测试检出。干净工作目录重建、APK v2/v3、自有签名、zipalign、保护清单、非目标 Smali、兼容类全部声明（含 private）、公开 ABI 和原插件合同检查通过。新增 JVM 回归使用锁定 Kotlin stdlib 及 dex2jar 库，夹具和测试转换不进入正式 DEX。

记录与产物身份见[宿主源码化验证](<host-source-validation.json>)，设计、调用边界与复现命令见[宿主模块说明](<../host/README.md>)。本次为保留 Hotfix2 版本号的工程候选，没有执行设备启动、安装、覆盖更新或 native 验证；不把已有已交付版本的用户验收记到本次候选。

## 回归与设备边界

```bash
python3 -B -m unittest discover -s tools -p 'test_*.py' -v
```

针对性测试覆盖预检失败、不覆盖已有目录、本机配置只改路径、构建隔离及失败记录；目标后端继续执行对应的正式方法/JVM/封包检查。构建本身会检测源码是否在执行期间变化。

本轮不自动安装 APK 或导入插件，也不清理用户数据、提交或推送。旧版本覆盖更新、缺可选插件、单插件更新等设备流程沿用既有验收记录，本次重建产物的设备验证另记，不把历史反馈写成本轮自动测试结果。
