# 开放插件目录桥冻结交接

状态：catalog overlay 冻结；Lead 已预检合并并完成 host2 整树组装。本报告仅记录交接，不触发重新组装或生产代码修改。

## 固定输入与验证

- 基线 APK SHA-256：`3da37746040b8f96224b737cd4867affde06c36a7655b48f2ffd5919c205cec8`。
- 目录桥测试：[catalog-tests.json](reports/catalog-tests.json)：23 assertions，PASS，使用未插桩 Android `org.json` 字节码。
- ABI 回放：[catalog-replay-check.json](reports/catalog-replay-check.json)：3 个宿主管理器类的 public ABI 保持。
- 类别/摘要回归包含 `ui` 分类扩展不能替代根 `ui` 插件：`uiaddon` 仍触发缺根界面摘要，只有成功安装且无失败记录的真实 `ui` ID 满足根界面条件。该项纳入23断言。
- Lead 整树组装记录：[assembly.json](reports/assembly.json)：最终 host2 SHA-256 `e40fe5fe81d280e368f28a3e79f63848b11dbdc4f5deb2ff16c38e42e4fe3fa7`，6,964,176 bytes，51,970 methods；Lead 报告整树 host2 通过。

## 最终可复制的 7 文件 overlay

下列 SHA-256 与 [catalog-lead-apply.json](reports/catalog-lead-apply.json) 中的 `afterSha256` 一致；文件大小来自 [catalog-freeze.json](reports/catalog-freeze.json)。Lead 已完成 SHA 预检合入。源目录为 `/tmp/rev-kore-open-catalog/overlay/`。

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `com/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt.smali` | 552,920 | `f2c7428d5ab3fa4e01cdc923c35dc47a40b138b8d8ab8d293f0bf7de4ac85e2e` |
| `com/github/tvbox/osc/mobile/plugins/manager/PluginManagerViewModelKt.smali` | 3,331 | `06259a303852a0fc507d1f683cd295c7cda8dcf79676071055e72619442bc0c5` |
| `com/github/tvbox/osc/mobile/plugins/manager/PluginManagerViewModel.smali` | 33,507 | `d16057a065a82c32793e78d87a8e6d12ce3a786183dbec8f45aec80c03ec8469` |
| `com/koreplay/plugins/open/OpenPluginCatalog.smali` | 54,652 | `e022e1088cbe003fe7204bab5c10c53dd761b13fc742b2261df8a374da924625` |
| `com/koreplay/plugins/open/OpenPluginCatalog$1.smali` | 3,169 | `bc02ff51c7ccf79a05f49e6618f997a1251d1237a8bc53f77a6446b8cdee9b2f` |
| `com/koreplay/plugins/open/OpenPluginCatalog$Cached.smali` | 1,394 | `2fd873bfb73bc23b7b31076d955c2ca4da7c71f8ee76ad28e11a649a6915e1d4` |
| `com/koreplay/plugins/open/OpenPluginCatalog$Entry.smali` | 1,342 | `88d1c9745dc58a60d2626809596675259a875f169776681e7791cb7bc60c1861` |

Overlay helper bridge DEX SHA-256：`d8afe3829422944f162ef1c6296ce25ec7a98d9173f1b91930f4d8ee2444ba03`。

## 本 worker 的独占临时目录与任务

- 唯一独占临时目录：`/tmp/rev-kore-open-catalog/`；最近实测 `du -sk` 为 **141,369 KiB（约 138.1 MiB）**。包含 overlay、独立 host2 组装验证树、反组装验证输出及 bridge。
- 本 worker 的独立组装/反组装验证任务 `bash-4291cd70e2264b86` 和目录占用测量任务 `bash-7d21995c70624d55` 均已完成，exit code 0；未有本 worker 的任务继续运行。
- 独立验证产物 `catalog-host2.dex` SHA-256 为 `da0b4402071608de3e3b4d4724f5fd1a8c55a3c37456f8ee1991edfb9b107999`，6,964,176 bytes，反组装确认目录桥、OpenPlayers 和 OpenPluginLoader 类存在。它是本 worker 的隔离验证输出；最终集成结果以 Lead 的 `assembly.json` 为准。
- 未写入 Lead 共享树 `/tmp/rev-kore-open-plugins/`，未启动额外整树组装，未改生产代码。临时目录按 Lead 指示保留，待最终统一清理。

## 冻结结论

7 个 overlay 文件已按 SHA 预检，可复制；类别扩展摘要回归、目录/缓存/失败项逻辑测试及 bridge 验证通过。设备端安装与 UI 实际呈现由最终包验收记录负责，本报告不代表实机结果。
