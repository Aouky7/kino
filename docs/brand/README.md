# 品牌记录（P2-E，2026-12-20）

- **名称：Kino**（用户选定）。含义为德语「电影」，短、好记。
- **图标：不改**（用户 2026-12-20 决定）。此前生成的候选稿已删除，不放仓库；如以后启用，按 SVG 矢量重出多尺寸 launcher 图标与 adaptive icon。
- **名称已写入 APK（2026-12-20）**：`resources.arsc` 字符串池替换 `app_name` 为 `Kino`、`mobile_title` 为 `Kino 手机端`；包名 `com.koreplay.ownapp`、版本 1.6.0/1006001、签名证书不变，覆盖安装可用。

## 后续可选（未排期）

1. 名称进产物：宿主 `resources.arsc` 的 label 与 `AndroidManifest.xml` 显示名改为 `Kino`，覆盖更新后做数据保留实测。
2. 关于页与版本信息一致性核对。
3. 图标启用时再出全套尺寸。
