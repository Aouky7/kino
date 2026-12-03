# seedBundled / brokenTrial 真编译类 JVM 回归

本回归直接反射调用已编译的 `NativeIdentity.class` 私有方法，没有重抄 seeding 实现；模板、宿主构建目录与设备保持原状。

## 已执行结果

- `javac --release 8`：exit 0；JVM：exit 0。
- **12 案例、108 断言全部通过**。
- 编译类 SHA-256：`a3455c7f0006a1b6b5469f8a00baef93abb96ce37594a5993aba100be131e80e`。
- 原类来源：`/tmp/rev-kore-stage1/identity-build/classes/com/github/tvbox/osc/mobile/security/NativeIdentity.class`。
- MCP `java_class_show`：`ev_3491fbf0ebcd91002a6f6ce89983cd9eaf9d3b3e87729733955e3829a85146a7`；`seedBundled` 534 字节、`brokenTrial` 149 字节。
- JVM classpath 先放最小 Context/AssetManager 桩，再放真实类的逐字节快照，Android23 JAR 最后。运行日志确认类从 `seed-check/identity/` 加载。

[完整日志](/root/workspace/kore-own-stage1/native-recovery/seed-check/run.log) · [机器可读结果](/root/workspace/kore-own-stage1/native-recovery/seed-check/result.json)

| 案例 | 核验内容 | 结果 |
|---|---|---|
| 首次复制 | 真实APK内9包逐字节SHA一致；marker2为空文件；无part | PASS |
| marker重复 | 替换成用户UI后再次运行；assets零访问、UI/配置保留 | PASS |
| 未知用户UI | 未知UI保留；只复制其余8包；两处配置和旧marker保留 | PASS |
| 已知坏UI迁移 | 真实102424旧UI命中brokenTrial；替换成真实bundled新UI；marker2落盘 | PASS |
| 8包列表 | 抛IOException；零复制；无marker2/part | PASS |
| null列表 | 抛IOException；无marker2/part | PASS |
| plugins路径为文件 | 抛IOException；占位文件不变；无marker2 | PASS |
| UI目标为目录 | 抛IOException；目录不变；无marker2/part | PASS |
| 非法assets名称 | 抛IOException；零打开assets；无marker2/part | PASS |
| 打开asset失败 | 抛IOException；新UI不落盘；无marker2/part | PASS |
| 读取64KiB后失败 | 抛IOException；新UI不落盘；无marker2/part | PASS |
| 替换坏UI读失败 | 抛IOException；原坏UI完整保留；无marker2/part | PASS |

## 固定真实夹具

旧 APK：`Kore-Own-stage1-arm64-20261203-102424.apk`。

其中 `assets/kore-own/plugins/ui-arm64-v8a.koreplugin` 为 5007341 字节，SHA-256：

```text
8ae72952818b5aedeab081b8dc5efab82f8bbcb2ac3b094741d8d9f25df5b124
```

bundled APK：`Kore-Own-stage1-arm64-20261203-105344.apk`。其中新 UI 为 5019464 字节，SHA-256：

```text
eb1c7b4969c6cf299e88034ab1be19e2fb1ae7c7326e4ede236bc199624a6a32
```

另确认真实class中同时存在 `5344d1…30087`、`c15650…16c4c` 两个迁移hash常量；本回归实际迁移使用上面的 `8ae729…5b124` 真实旧容器，未用伪造hash替代夹具。

## 复跑

```bash
python3 /root/workspace/kore-own-stage1/native-recovery/seed-check/run_seed_check.py
```

运行器只在本报告目录与 `/tmp/rev-kore-stage1/native-worker/seed-check/` 写入。每个成功/失败案例结束清理其测试目录；不留累计9包副本。模板和生产实现保持原样。

## 验证边界

这里执行的是完整真实 `seedBundled` 与 `brokenTrial` 方法；Context仅提供noBackup目录和AssetManager，签名相关方法若意外被调用会抛断言。AssetManager从真实APK读取9包，额外提供可复现的list/open/read故障。未执行公开 `keyId` 的证书校验，也未执行Android/JNI或手机操作。

文件写入、rename、sync在当前Ubuntu/proot文件系统上实际执行。已覆盖open/read故障清理；输出write/rename/fsync的独立故障与进程崩溃/断电不在本次实测中。当前12案例未检出缺陷。
