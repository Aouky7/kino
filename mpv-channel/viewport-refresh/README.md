# MPV 原始模式字幕：布局完成后的视口刷新

用户在 UI 1.0.24 + MPV 1.0.9 候选上反馈：**“默认可以，MPV 原始不行”**。这条反馈表示前版尚未解决该实测场景；前版夹具通过不记作设备验收。

## 本轮证据

以已交付容器为固定输入，先验证 RSA、GCM 与全部载荷成员，再取出真实 DEX。输入身份见[输入记录](<reports/inputs.json>)。

[跨插件回放](<path_check.py>)实际执行 UI 1.0.24 的 `PlayerSession.updateScale/syncVideoSize`、宿主 `VideoView.setScreenScaleType`、`TextureRenderView.setScaleType/onMeasure` 和 `CaptionViewport` DEX，再进入与已交付 MPV 1.0.9 指令一致的适配器源码。Android 遍历、状态存储、JNI 和媒体边界使用确定性夹具。

- 原实现先 `requestLayout`，随后立即读取旧 View 尺寸；原始模式新布局完成后没有对应的视口刷新。
- [原候选失败记录](<reports/path-red.json>)：1920×1080 视频、1080×608 宿主，从默认切到原始后，MPV `sub-pos` 仍为 `100`，断言要求 `78.14815`，Java 退出 1。
- [候选通过记录](<reports/path-green.json>)：真实渲染 View 布局完成后更新为可见区域；包含 40 轮全屏尺寸／非全屏尺寸往返、默认／原始切换、字幕关闭、样式、选轨保持、无 seek／会话重建、释放后晚到布局事件。

该回放确证一条可复现的遗漏刷新路径。它没有采集用户设备上的实际事件序列，也没有观察 Android 字幕像素。

## 最小改动与交付

只交付 **UI 1.0.25**，继续配合 **MPV 1.0.9**；本体 Hotfix2 保持原文件。已装 MPV 1.0.9 时，只需导入新的 UI 插件并按应用提示重新打开。

[字幕桥源码](<src/com/github/tvbox/osc/mobile/ui/player/CaptionViewport.java>)为宿主与当前渲染 View 绑定去重布局监听器，布局完成后重算裁切区域。监听器弱持有会话；MPV 的生命周期保护继续过滤释放后的更新。

[DEX 隔离检查](<reports/isolation.json>)核对 38,185 个既有方法：38,184 个指令不变，唯一变化为 `CaptionViewport.update`，另外新增监听器辅助方法。原 `PlayerSession`、视频测量、偏好、选轨、开关和进度代码保持原样。两项无关改动负向检查均被拦住。

[封包记录](<reports/build-record.json>)绑定容器、DEX、证书、红绿检查及[原有回归](<reports/regression.json>)。只替换 UI 的 `classes.dex`；资源、native、本体、MPV 插件、包名、自有签名与用户数据不变。UI→MPV 导入合同保持，并核对到 MPV 1.0.9 的实际 DEX 声明与导出。

## 手工验收与边界

1. 用原来同一视频、同一句台词，在主界面／详情页选择“原始”，确认字幕出现、视频仍保持原始缩放。
2. 切到全屏再返回；切“默认”再切“原始”，确认字幕位置继续合理。
3. 关闭／开启字幕、切换字幕轨，确认开关和选择保持；返回后重开，确认记忆进度。

2026-12-06 交付后，用户反馈 **“没有，算了就这样吧”**，并要求汇总成果、同步源码。当前状态为 **用户反馈仍未解决，按用户要求暂停排查**，见[反馈记录](<reports/user-feedback.json>)。本轮确定性回放的通过结果继续保留，但不据此宣称字幕实测通过。

全屏测试回放的是同一宿主的尺寸变化，未执行真实 Activity/Compose 重挂载、Surface 合成或 libass/图片字幕像素测试；复杂 ASS 绝对定位、图片字幕和副字幕的实际效果仍以对应素材为准。构建和后续收尾均未操作或安装手机、未读取个人媒体、播放地址或历史数据；源码同步按用户本次明确要求执行，见[当日汇总](<../../docs/daily-summary-2026-12-06.md>)。

## 复跑

在当前已配置的工具链及归档签发材料上执行；签发私钥不交付。新封包使用随机 IV，容器摘要随重建变化；已有输出会拦住覆盖，另指定新输出目录。

```bash
python3 mpv-channel/viewport-refresh/prepare.py
python3 mpv-channel/viewport-refresh/path_check.py --expect-gap
python3 mpv-channel/viewport-refresh/patch.py
python3 mpv-channel/viewport-refresh/path_check.py \
  --candidate /tmp/rev-kore-viewport-followup/build/ui/classes.dex
python3 mpv-channel/viewport-refresh/verify.py
# 原有回归命令见 reports/regression.json；封包前需全部通过。
python3 mpv-channel/viewport-refresh/package.py --out out/viewport-refresh-rebuild
```
