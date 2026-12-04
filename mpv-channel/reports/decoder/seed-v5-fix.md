# v5 迁移未生效与本体校验失败的修复记录

日期：2026-12-04（Asia/Shanghai）。最终候选：`Kore-Own-MPV-arm64-20261204-144922.apk`，SHA-256 `b02984fbc05280ea9ff006b405af4ca2be21a4ac0fdf5cde7127b5830b2d7f4f`。

## 问题一：MPV 下看不到“播放与解码”

v5 沿用 v4 的种子标记 `.own-mpv-decoder-v4`，而 `NativeIdentity.seedBundled` 的逻辑是：标记文件存在就立即 `return`，整段迁移跳过。设备此前已装过 v4，标记已写入，因此 v5 安装后旧 UI 插件保持不变，入口仍按 EXO 条件显示。

同时 v5 的 UI 与 MPV 容器摘要（`022865ad…`、`f0c86289…`）与设备上 v4 的（`3defeed3…`、`dd69e92b…`）不同，而迁移白名单里没有 v4 这两个值，即使标记推进也会把 v4 插件当成未知插件保留。

修复：

- 标记推进到 `.own-mpv-decoder-v5`，使设备重新执行一次迁移。
- `brokenTrial` 的 MPV 分支补入 `dd69e92b79ed7de47179126834669a485bf1c8ed8fd29cbf8cb44b2daf5cd541`。
- UI 分支补入 `3defeed3898b26c841a401eb7bbe2b538d184e540361319707aa1b2c7fd8d775`。

只替换这两个精确命中的旧容器，其他插件仍按原样保留。

## 问题二：安装后“软件完整性校验失败 / 安装包文件已改变”

`ReleaseIntegrity` 在“校验本体完整性”阶段要求：APK 内条目名集合（排除目录、`protection.json`、`protection.sig`、`META-INF/MANIFEST.MF` 与 `META-INF/*.SF|RSA|DSA|EC`）必须与保护清单 `files` 的路径集合完全相等。

首次重封时跳过了整个 `META-INF/`，丢掉了约 100 个非签名条目（androidx 版本标记、LICENSE、`META-INF/services/*` 等），集合不相等，于是被判定为安装包被改变。

修复：只跳过 apksigner 会重建的签名条目，其余 `META-INF` 文件原样保留。

## 验证

- 条目集合与源包完全一致；保护清单 809 项的大小与 SHA-256 逐项匹配。
- `protection.sig` 用归档证书公钥验签通过；`classes2.dex` 的清单条目已同步更新。
- `classes2.dex` 含 v5 标记、不含 v4 标记，两个 v4 容器哈希均已写入白名单。
- 全部插件载荷与源包逐字节相同。
- `apksigner verify`：v2、v3 通过，签名身份 `dc00781f…` 与既有候选一致。
- 设备上 `adb install -r` 返回 `Success`；重启后不再出现完整性校验错误，应用正常进入影视详情页。

## 待确认

入口是否在 MPV 播放时出现在“更多设置”，以及三档选择的持久化和实际解码状态，仍需在播放界面确认。本轮只验证到应用可正常启动并进入详情页。
