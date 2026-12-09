# S1-2：源码与验证归档

2026-12-09。本批生产源码、测试与构建入口收录于提交 `66b4933`，承接 `48c40d3`；本目录保存同一批已通过结果的精简摘要，完整运行材料保留在本地 `out/`。

- [验证摘要](<validation.json>)：fresh release13 构建、173 项工具测试、宿主 651/3858、收藏 70/104 与 5 项负控、历史 41/792 与 6 项负控，以及最终交付的 1 APK / 10 插件摘要。
- [构建源码快照](<source-snapshot.json>)：实际已通过构建绑定的 382 份代码输入摘要；当前代码逐文件复核相同。
- [最终容器核验](<final-container-verification.json>)：source build、收藏/历史执行、封包记录与 APK 内 core 的 SHA 一致；APK v2/v3 和 zipalign 通过。
- [实施说明](<../../docs/source-s1-2.md>)与[当日日报](<../../docs/daily-summary-2026-12-09.md>)：接管范围、完成项和待办。

核验时另重新计算了手机交付文件摘要，并检查清理后的持久证据副本：历史 43 份 JAR/Smali、收藏 21 份 JAR/Smali 身份相符。原始报告中的临时路径仅表示运行时来源；原工作目录已清理，保留副本位置列于摘要 `retainedEvidence`。

既有业务边界不变：Android/ART、真实 Room DAO_Impl、LiveData/Flow/Compose、JNI 装载及实际播放均未执行，字幕专项继续暂停。GET 返回值视图遗漏 `pic` 等一般元数据是一项已记录 P2 覆盖限制，未观察到当前候选存在对应行为缺陷。APK、插件、原始 DEX、工具二进制、完整反编译树与私有签名材料均留在 Git 外。
