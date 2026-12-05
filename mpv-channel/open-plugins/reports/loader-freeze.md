# 开放插件加载器冻结交接

时间：2026-12-05 18:20（Asia/Shanghai）。状态：生产补丁可冻结；Lead 已接手整树组装与独立封包，本报告不触发重新编译。

## 冻结范围

- 生产补丁：[patch_loader.py](../patch_loader.py)。
- 生产桥：[OpenPluginLoader.java](../loader-src/com/koreplay/plugins/open/OpenPluginLoader.java)。
- 合同测试：[loader_check.py](../tests/loader_check.py)。
- 真实通过记录：[loader-contract.json](loader-contract.json)。
- Lead 实施记录：[loader-lead-apply.json](loader-lead-apply.json)。
- OpenPlayers 的注册/工厂校验由播放器 worker 提供，具体冻结值及其 46 项检查见 [player-delivery.json](player-delivery.json)。该代码不是本 worker 的写入范围。

输入为 v11 音轨/字幕/MPV 候选，APK SHA-256：`3da37746040b8f96224b737cd4867affde06c36a7655b48f2ffd5919c205cec8`。

## SHA-256

| 文件 | SHA-256 |
|---|---|
| patch_loader.py | `73a329570c5e013b073049bc9687f21031227aafcb3fa004912b995bc6eb333b` |
| OpenPluginLoader.java | `acb619fed66d6c4545e90ac9cceeae8c733e87ef38573bf873775e268812302b` |
| tests/loader_check.py | `2b02deba2323461b4fe2c96a2f451e390fd13bf03624704f93c1f653aa7259df` |
| reports/loader-contract.json | `12b57977e8957fcef44358bb1ff9bd2ffcc42a2f27a5c14756ee3dbf2658cd9e` |
| Lead host / CapabilityBootstrap.smali | `a53ce40b4e13b93e9828bd865f220f4744cff54861d9cdb9f7f29238d5d53bcb` |
| Lead host2 / PluginCompatibility.smali | `677b407a5a51c36488382f86359eb41cb809484b6fba82992e118587706c7d1d` |
| Lead host2 / OpenPluginLoader.smali | `ed633832ad2fac15d1fc414a4a7328cf98e74b85554b8e49ece8eb0f135c5eb8` |

后三项均从 Lead 的 `/tmp/rev-kore-open-plugins/smali` 集成树读取计算；其中 Bootstrap、Compatibility 的 SHA 与实施记录一致。主 DEX 已组装成功、method_ids=65531 为 Lead 的确认结果；本 worker 没有重复组装。主 DEX 仅引入 scan/prune 两个桥方法引用；其余新增逻辑留在 host2。Bootstrap 和 Compatibility 的类/父类/接口/字段/方法声明均保持。

## 实施内容

1. 从私有 plugins 目录扫描当前 ABI 的 `ID-ABI.koreplugin`；发现不再依赖宿主固定 ID 清单或仅 extension 的筛选。
2. 每个候选继续进入原 `PluginPackageInstaller.validate`，再核对文件名、manifest ID 和单 ABI 身份。签名、schema、keyId、hostApi 范围、符号与资源合同仍由原安装/兼容路径校验。
3. 新 ID 用 categoryApis 协议；旧 extension 及已知旧 ID 保留协议回退。分类、顺序与 requires 字段在加载边界验证；播放器元数据交给 OpenPlayers 校验。
4. `requires` 是显式硬依赖，按全部分类级联移除。仅声明 imports 不把缺席的可选 provider 变为硬依赖；provider 实际存在时仍执行原 checkPair 精确合同。
5. 同名原生库以已认证 manifest 的摘要和长度比较：完全相同可共享，内容不同则隔离全部冲突 owner 并记录原因。载荷内真实成员检查仍留在原 stage 流程。
6. 单个候选验证或 stage 准备发生 Exception / LinkageError 时记录失败并保留其他有效项；没有扩展到吞掉 VirtualMachineError 等致命错误。

## 已通过验证

后台任务 `bash-139e4e701ee045ee` 完成，退出码 0，输出 `LOADER_CONTRACT_PASS checks=30`。报告包含 16 个实际 DEX 类的转换集合；它们来自原 Installer 及 patched Compatibility 相关实现。该计数是纳入 dex2jar 转换的类数，不代表逐类覆盖率。

30 项断言包括：

- 5 个接受：新 runtime、新 ui、旧 extension、旧 builtin、独立 builtWithHostVersion。
- 15 个拒绝：签名、ABI、schema、hostApi 范围、keyId、host 符号、provider 符号、分类 API、未知分类、新 ID 缺分类、顺序类型、requires 类型、成员路径、guard、载荷长度。
- 5 个扫描场景：空目录、坏可选包与新 ID 共存、相同原生库共享、异内容库双方隔离、文件名身份不匹配。
- 2 个依赖场景：UI + EXO 且缺 MPV 保留、跨分类 requires 级联移除。
- 2 个真实 checkPair 场景：既有合同成功、provider 导出缺失失败。
- 1 个共享元数据入口场景：installedManifests 返回已认证有效项。

另外，dry-run 原文件不变、二次应用终止、锚点漂移终止三项补丁护栏通过。生产 Java 桥使用实际 OpenPlayers 源码参与 JVM 合同测试；原 Installer 和 patched Compatibility 通过 DEX → dex2jar 执行，不是重写一份校验器来替代。

## pair 不匹配的隔离证据

原始 Bootstrap 的 checkPair 循环位于基线 smali 4706–4785 行：调用单独由 `catch Exception :catch_657` 包围；异常时把 consumer（v6 的 entry key）加入待移除 Set，并将异常消息写入 pluginFailures；循环完成后从 manifest map 移除这些 consumer，再执行 dropMissingExtensions（现转调 prune）处理硬依赖。该区块在本补丁 discovery 替换范围之外，保持原样。

因此，普通 provider ABI/导出不匹配在这个循环中隔离 consumer，不直接抛全局 StartupFailure。若双方互相消费不匹配合同，两方向检查可分别移除双方。30 项合同测试只动态执行 checkPair 的接受/拒绝；完整 Bootstrap 循环的降级结论来自上述静态锚点，不冒称 Android 启动实测。

## 验证边界与交接

- Android Context、Build、Process、NativeIdentity 通过平台 shim 提供；JVM 测试使用 JSR-353 支撑的 org.json 适配层。
- RSA 签名使用已有归档签发身份真实签发与验证；报告不包含密钥、密码或身份私有材料。NativeIdentity 的设备/宿主身份校验与密钥派生本轮没有真实执行。
- GCM 解密和载荷成员实际字节的长度/摘要检查保留原实现，本次 JVM 合同没有执行 Android stage；原生库冲突用已认证元数据夹具覆盖。
- 主体无插件首启、导入 UI+EXO 后重开、安装/卸载与页面刷新、损坏可选插件的真实进程启动、JNI 播放和切换仍待设备验收。
- Lead 继续负责整树 host2/core/ui 组装、保护清单与应用层签名重封、APK 签名及最终目录交付。此报告之后本 worker 仅整理记录，不改生产文件。
- 本轮没有手机操作、清数据、安装、git commit 或 push，也没有修改共享 Craft target / brief / plan / mode。

生产补丁和已有通过检查可 freeze；以上设备验收仍需在最终验包记录中单列。

## 临时目录保留与复跑

本 worker 唯一专属可清理目录是 `/tmp/rev-kore-open-loader`，当前 178807 KiB（约 174.6 MiB），包含 bridge、contract、host.dex 和 smali。cwd/fd 占用检查未发现活跃进程；编译和合同后台任务均已完成。按 Lead 要求，目录暂保留至最终封包通过后统一清理。

生产 patch_loader.py 会重新编译 bridge，不依赖上述目录的旧内容。loader_check.py 会重建该目录中的 Java、JAR、签名夹具等文件，清理这个专属目录后仍可复跑，但它另依赖共享基线 `/tmp/kore-host1-smali/out` 和 `/tmp/rev-kore-audio/smali/host2`；这两处不在本 worker 清理清单。若也删除共享基线，需先从固定 SHA 的候选 APK 的 classes.dex / classes2.dex 恢复对应 baksmali 输入。测试还需要固定候选 APK、归档签发身份和已有本机工具链，这些均按现有项目约定保留。
