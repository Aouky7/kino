# 交付后空间核查

2026-12-05，本轮最终本体和十个插件的独立验包为 PASS 后完成清理。先验证重建包、扫描目标目录的进程 cwd/fd 和密钥扩展名，再删除本项目生成的十个临时构建/反编译目录；详细列表见 [cleanup.json](<cleanup.json>)。

- 清理前目标目录累计：1,247,167 KiB（约 1.19 GiB；按目录统计，包含硬链接可能不等同实际磁盘释放量）。
- 清理后 `space-audit` 完成，退出码 0；磁盘可用约 29 GiB。
- `/tmp` 全部约 809 MiB，剩余大项主要属于其他已有任务，例如 diag-host、moepal、native-src 和历史日志，未扩大清理范围。
- workspace 总量约 4.0 GiB；本轮主要新增约 109 MiB 的开放版交付副本和重建包，未新增反编译树到 workspace。原有各阶段基线保留。
- 原签发私钥/密码和载荷 key 的归档未动，原始输入、已实测回滚包、最终交付、源码/测试与报告保留。

本轮反编译树、签名夹具和编译缓存均已清理。历史合同测试的基线恢复方法见 [BUILD.md](<../BUILD.md>)，最终可复封 DEX 留在 [rebuild-inputs.zip](<../../out/open-plugins/rebuild-inputs.zip>)。
