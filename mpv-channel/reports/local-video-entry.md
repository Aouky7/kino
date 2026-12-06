# 本地视频入口核对（2026-12-06）

结论：**当前 UI 1.0.23 已有本地视频入口，位于“推送”弹窗的“本地视频”按钮**。已有系统 OpenDocument 选择器、URI 可读性/持久许可处理及播放项生成调用，不应把“本地视频入口从零开发”列入 P2-B。

## 固定输入

- UI 插件：1.0.23；容器 SHA-256 `f3f6e132f598a4d2fb1b2f1244ab31e6342adc246760d4f1b52658b0b85308d0`。
- UI DEX SHA-256 `eeb6b80dabbdd5248f05e5fc7e8e36d93ea8a32e8fbf41ec3f4a9aaf974ce3d7`，8,329 类。
- 本体 Hotfix2，SHA-256 `9828a8c5a9bdbde42c76e844aeb1ac3cd9c5186ed65ecf192fe8cbc5136f89e5`。
- 插件/核心提取前核验原 RSA、GCM 和成员摘要；只分析必要 DEX，没有整树反编译。

## 已观察的链路

1. `HomeTopBarKt.HomeTopBar` 和 `ModernHomeBarsKt.ModernHomeHeader-pFndNuU` 均有“推送”入口；`FloatingHomePushKt` 有“打开推送”。`HomePushSettings` 提供首页顶部/悬浮入口设置。
2. `PushDialogKt.PushDialog$lambda$7$0$0$0$5$1` 绘制 FolderOpen 图标和“本地视频”文字，忙时显示“正在打开”。
3. `MobileRootKt` 传入该弹窗的第三个 Function0 捕获视频 launcher/context；其合成回调最终调用 `MobileRoot$lambda$164$9$0`，以 `video/*` 启动选择器。MobileRoot 注册的合同为 `ActivityResultContracts.OpenDocument`。
4. `LocalVideoKt.localVideoItem(Context,Uri)` 接受 content/file URI，以 ContentResolver.openAssetFileDescriptor 检查可读性，并对 content URI 尝试持久读取许可；读取文件名并生成 `push_fallback` 播放项。
5. `MobileRoot$18$1` 处理选定 URI 的异步结果，关闭推送窗后调用 `openPlaybackItem`。

## 能力边界

入口存在与 MPV 对输入的支持要分别验证。[当前适配器 AFD 入口](<../src/com/koreplay/player/mpv/MpvPlayer.java#L317-L325>) 仍报告缺少有界流适配；这是 MPV 这一入口的源码状态，不等于全部播放器都缺少本地视频功能，也不足以断言所有经原 UI 路由的 URI 都必然失败。

本次未运行设备、未选择或播放实际文件。下一步应从既有“推送 → 本地视频”入口核对实际输入路径和各引擎行为，修复具体缺口，避免新造重复入口。

## Craft 证据

- `ev_3fc49bcc7f4daa4d8db6107c4d5a721228be6ea27dd78edb270878371a6b89a9`：真实按钮文本与 FolderOpen 图标。
- `ev_895b7edfd0cc34e8acd4d096ab9a4d6c37b3effbae01111de9585057edd6434f`：video/* 文件选择回调。
- `ev_d54d2e3528f0aef0ae4d67ac15d84e239e86b080060fca890a908755f56ffeb9`：content/file URI 检查与播放项生成完整方法。
- `ev_712e32157bfa9df3b2b6a093f664ab1405fad0e4aa9fcfc6621f1749ee13e9bc`：本地视频项生成的真实调用方。
- `ev_abbb82dd2ef5e746f0305724dcc3b40e529894a9598e81ee5d8b5ea059659914`：MobileRoot 到 PushDialog 的实际调用。
- `ev_1d1b528e7bc3833f2594a70262aabc35afe614f5f1e58b4851f0d8bfbbf00d55`：当前本体 manifest；没有通用 video/* 的 ACTION_VIEW 注册，外部文件管理器的“打开方式”入口不能与应用内选择器混为一谈。

完整工具证据与补充绑定扫描保存于[证据目录](<../../out/local-entry/>)，本轮临时输入已核对进程占用后清理；源码、应用及用户数据均未改动。

## 后续兼容性与续播复核

### 用户实测反馈（非助理设备运行记录）

用户反馈其余检查正常，即本轮普通文件的播放、拖动正常；退出再点“本地视频”会重新要求选择，并附当前“播放视频”弹窗截图。未提供重新选中同一文件后的起播位置，故不把这次反馈记为“进度恢复失败”或“续播已通过”。

### 静态观察

- `MobileRoot$lambda$164$9$0` 的12条指令直接启动 `video/*` 选择器，没有“再次点击时直接打开上次文件”的分支。证据 `ev_551ed2e3f6e31530f31100800a91200087e77b22dccd8549295a227ddd010e3a`。
- `MobileRoot$18$1.invokeSuspend` 在生成播放项后清空 `pendingLocalVideo` 并关闭弹窗，再调用 `openPlaybackItem`。这里是消费本次选择，不是持久化“最近本地文件”。证据 `ev_42358b1e5edd173d30ebeea683bbdee3b0847c7374a5fda20c91bff53ba774af`。
- `DetailViewModel.saveHistory` / 对应协程与 `updateHistoryProgress` 协程已有通用历史读写：通过 `historyApi + sourceKey + infoId` 读 `VodInfo`，写 `playPosition`。保存入口要求有效详情/播放源/lastVodInfo；进度更新若查不到记录则返回。这不证明每一个本地文件路径已经创建并恢复记录。证据 `ev_3e45b3d18db581c685602f5a9fdd1bb13b53842e1366c14a776adaecb3fad789`、`ev_5d90a220bf03c8c397faced4de287253467992801ae38689542219a5c271ec5c`、`ev_d06a772aa5c7c14406368bd06dc0bf9b694e401735f8528bc661ca331e1cc7c4`。

### 决策

普通文件的主要播放链已有用户实测，不以未实现AFD/openStream接口为由重写输入链。P2-B新视频输入桥暂不作为必做项；只有具体输入读取失败才启用适配任务。“再次选文件”和“记住同文件播放进度”分别属于入口体验与历史恢复，前者符合当前实现，后者本轮仍是未定行为。未测全部SAF/provider、大文件或非seek流，不外推全覆盖。

本轮只做静态核对与记录，没有改包、构建、手机操控或故障修复；因此没有将设计核对包装成已完成的复现/修复回归闭环。补充输入身份与窄扫描位于上述证据目录。
