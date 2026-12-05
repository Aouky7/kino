# 本轮构建材料与复核

当前为空本体启动修正版 **Hotfix2**，见 [empty-host-build.json](<reports/empty-host-build.json>)；用户已确认仅本体成功进入并指定为最新版本，见 [验收记录](<reports/empty-host-acceptance.json>)。其固定输入是 Hotfix1 `de54c7b1c7eadfd8575e8cce1d99ae0969974e1a7574127b02e5981acc6706c7`，入口为 [empty_host_hotfix.py](<empty_host_hotfix.py>)。本轮只替换 `OpenPlayers.installed()`，新增空 Context 早退并保持原扫描/缓存逻辑；公开声明和引用集合保持，所有其他方法原始指令保持。真实设备栈与已安装包身份见 [崩溃记录](<reports/empty-host-device-crash.json>)、[包身份](<reports/empty-host-installed-identity.json>)；生产 JVM 红绿为 [players-context-red.json](<reports/players-context-red.json>) / [players-context-green.json](<reports/players-context-green.json>)，实际 DEX 隔离记录见 [empty-host-dex.json](<reports/empty-host-dex.json>)。

后续默认从 [rebuild-inputs-hotfix2.zip](<../out/open-plugins/rebuild-inputs-hotfix2.zip>) 复封，摘要见 [Hotfix2 重建记录](<reports/empty-host-rebuild.json>)。旧两份重建快照只用于历史复现；从 v11 重放时也应使用当前含判空的 OpenPlayers 源码。以下首次分离版及 Hotfix1 记录保留作溯源。

固定输入为已存在的 v11 候选，SHA-256 `3da37746040b8f96224b737cd4867affde06c36a7655b48f2ffd5919c205cec8`。首次开放版构建摘要见 [package-build.json](<reports/package-build.json>) 和 [final-verification.json](<reports/final-verification.json>)；首次插件页入口修正版见 [catalog-hotfix-build.json](<reports/catalog-hotfix-build.json>)，该 Hotfix1 仍有空上下文启动缺陷，当前安装使用 Hotfix2。

Hotfix1 复封快照为 [rebuild-inputs-hotfix1.zip](<../out/open-plugins/rebuild-inputs-hotfix1.zip>)：恢复了插件页默认参数的 null marker，但尚未修正空上下文检测。原 [rebuild-inputs.zip](<../out/open-plugins/rebuild-inputs.zip>) 是更早的修复前快照；两份旧快照仅用于问题复现。

热修仅在真实 host2 DEX 的 `$r8$lambda$0xoomyUPxj9aOPGcJt-EbnMkk5c` 方法中增加一个 code unit；其余方法原始指令、声明及引用集合保持原样。重新生成保护清单/签名及 APK v2/v3 签名，插件系统合同、core 载荷与十个独立插件文件保持原样。寄存器类型对照和封包隔离记录见 [入口回归](<reports/catalog-hotfix-entry.json>)、[DEX 对照](<reports/catalog-hotfix-dex.json>) 和 [交付核验](<reports/catalog-hotfix-delivery.json>)。设备运行未参与本轮验证。

[rebuild-inputs.zip](<../out/open-plugins/rebuild-inputs.zip>) 保存首次开放版四份 DEX、输入索引和当时的补丁/Java 桥源码快照，未包含归档签发私钥、密码或载荷 root key。压缩包 SHA-256 为 `7c430c8fc88a5a2502475e66f2e1457b5a3689d928df584f4c73304ddad933ed`；其中的 prepared-dex.json 给出历史 DEX 的摘要。当前 Hotfix1 重建包的四 DEX 摘要另存 [热修重建记录](<reports/catalog-hotfix-rebuild.json>)。

生成的反编译树和本轮中间件在最终验包后清理；脚本、报告、固定输入 APK、交付和上述重建包保留。密钥继续位于项目既有归档中。

## 使用已验证 DEX 复封

在当前 checkout 根目录操作，使用新的输出目录，避免覆盖本轮已交付文件：

```bash
unzip mpv-channel/out/open-plugins/rebuild-inputs-hotfix2.zip \
  -d /tmp/rev-kore-open-rebuild

python3 mpv-channel/open-plugins/package_split.py \
  --work /tmp/rev-kore-open-rebuild \
  --check-only

python3 mpv-channel/open-plugins/package_split.py \
  --work /tmp/rev-kore-open-rebuild \
  --out mpv-channel/out/open-rebuild \
  --host-delivery /sdcard/Download/DSH-Go/kore-rebuild \
  --plugin-delivery /sdcard/Download/DSH-Go/kore插件-rebuild
```

复封沿用本机归档签发身份；GCM 使用新随机 IV，所以复封后的 APK/UI 容器摘要可能变化。再发布新内容时应增加对应插件版本。

## 从基线重放补丁

[patch_no_seed.py](<patch_no_seed.py>)、[patch_loader.py](<patch_loader.py>)、[patch_catalog.py](<patch_catalog.py>)、[patch_players.py](<patch_players.py>) 分别保留停用播种/空宿主入口、开放加载与兼容、分类目录、播放器入口补丁。输入应从固定 v11 APK 恢复，不能对已经补丁的树重复应用。Loader/Catalog 自带生产桥编译；播放器生产桥及其独立工厂检查位于 [players_check.py](<tests/players_check.py>)，最终 APK 仅纳入三个 OpenPlayers 生产类。

历史合同测试显式使用的原始宿主查询树为 `/tmp/kore-host1-smali/out` 和 `/tmp/rev-kore-audio/smali/host2`；播放器定向测试读取同一个固定 v11 的 core/UI DEX。清理后，要复跑这些历史合同测试，应先从固定输入恢复这些基线查询树和 DEX。目录 JVM 测试和独立分发测试可自行创建夹具。源码快照与固定基线可以重建这些输入，旧临时目录不是交付依赖。

本轮仅允许管理目录两个私有 static 字段 allPlugins/pluginGroups 去掉 final。其他宿主/core/UI 原声明严格保留，新增桥留在第二 DEX；主 DEX 方法编号已达 65531，后续功能应避免继续往第一 DEX 添加引用。

设备首启、插件导入/移除后的页面、真实音画与切换待实机验收。Craft 的 v2 汇总提示与官方 apksigner 输出存在工具差异：数学签名和内容摘要均成功，官方 apksigner 的 v2/v3 均通过；差异保存在 [最终验包记录](<reports/final-verification.json>)，没有为此更改 APK。
