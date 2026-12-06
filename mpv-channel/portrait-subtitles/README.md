# 原始大小模式的非全屏字幕修复

目标是 **主界面／详情页非全屏播放**，不是悬浮窗或画中画。用户已补充对照实测：“原始，刚才实测，默认是有字幕的，原始没有”。见[反馈记录](<reports/user-scaling-confirmation.json>)。

## 根因与处理

“原始大小”按源分辨率一对一显示视频。以 1920×1080 视频、1080×608 播放区域为例，视频和原 Media3 字幕输出一起居中，字幕矩形是 `(-420,-236,1500,844)`，底部落到可见区域外。默认缩放没有这项越界。

- **视频原始缩放保留**，没有把“原始”换成“默认”，也没有改宿主 `MeasureHelper`、视频 RenderView、画面比例或缩放偏好。
- Media3 字幕输出过大时单独按比例收进可见区域；原始输出已能完整放下、以及其它缩放模式保持原逻辑。
- [字幕几何桥](<src/com/github/tvbox/osc/mobile/ui/player/CaptionViewport.java>) 按真实渲染 View 在宿主中的位置计算可见矩形，通知 MPV。使用现有布局变化与视频尺寸同步接缝，不新建字幕引擎。
- MPV 原生主、副字幕临时映射到可见区域；恢复完整视口时还原参数。字幕开关、选轨、延时、用户保存的样式、音频和续播仍走既有通道。

## 交付与导入

本轮候选是 **UI 1.0.24 + MPV 1.0.9** 两个独立插件；原 Hotfix2 APK、core、native 库与其它插件保持原文件。不做一体包、不清用户数据、不自动安装。

**顺序：先导入 MPV 1.0.9，再导入 UI 1.0.24，最后按应用提示重新打开。** UI 新的字幕视口接缝需要 MPV 新增方法，封包时会交叉核对导入／导出合同。两份旧包保留，不自动覆盖或移除。

[构建记录](<reports/build-record.json>) 记录最终插件、DEX 摘要及修改边界。用户随后反馈“默认可以，MPV 原始不行”；追加 UI 1.0.25 后仍反馈“没有，算了就这样吧”，现按用户要求暂停排查。两轮均未通过该字幕场景的实测，详见[后续记录](<../viewport-refresh/README.md>)。下方保留当时交付与手工验收步骤。

## 已执行与边界

- [修复前检查](<reports/measure-red.json>)：真实发行的 `MeasureHelper`、`TextureRenderView` 和 `MobileSubtitleView` 测量／布局方法体，在原始模式非全屏产生字幕区域越界断言，Java 退出码 1。
- [修复后检查](<reports/measure-green.json>)：同一路径与生产几何桥 145 项 JVM 断言通过，覆盖默认／原始、全屏／非全屏、反复切换、其它缩放模式不变、未布局与临时移出原父层等边界。视频仍为 1920×1080，字幕改为 1080×607。
- [UI 指令隔离](<reports/ui-isolation.json>)：38,181 个既有方法中，仅字幕测量和两个刷新接缝共 3 个方法变化；38,178 个方法的解析后指令不变，既有声明全部保留。
- [MPV 视口专项](<reports/mpv-viewport-check.json>) 66 项断言通过，覆盖主副字幕、样式／全视口恢复、重置与旧回调隔离、关闭状态不变，且不写视频和 seek 属性。
- [全量回归](<reports/regression.json>) 的适配器 151、轨道 58、解码 37、字幕 102、音频 57、续播时序 16、真实进度方法体 10 项检查全部通过；这 7 组共 431 项，重复基础检查不重复计数。
- [MPV 指令隔离](<reports/mpv-isolation.json>) 对等价的 javac 访问桥与 D8 Runnable 编号作精确归一化后，448 个既有方法中 443 个不变，仅 5 个字幕初始化／应用／错误回调方法变化；修改无关播放方法、删除方法、修改访问桥的 3 个负向检查均被拦住。
- 最终封包只替换两份插件的 DEX；签名、GCM、成员摘要、实际 DEX 声明和 UI→MPV 方法合同通过。[既有消费者合同](<reports/consumer-contracts.json>) 对已分发的宿主及各版插件元数据签名和 MPV 导入逐项核对；已移除编译器重编号后的过期内部导出，不把不存在的方法留在合同中。

以上 View、JNI 与媒体边界是受控夹具，**不是 Android 设备像素或用户影片播放日志**。没有操作手机或读取个人媒体、播放地址、历史数据库。复杂 ASS 绝对定位、PGS／DVD 图片字幕及第二字幕的像素效果仍需对应素材实测；不将 native 属性回读当作像素成功。

## 用户验收

1. 用刚才同一视频、同一句台词，在主界面选择“原始”，确认字幕出现且原始画面缩放保持。
2. 切到全屏，再回主界面，确认字幕继续显示；切“默认”再切“原始”也应正常。
3. 关闭／打开字幕、切换字幕轨，确认不会自动重开已关闭的字幕或丢掉选择。
4. 返回后重开，确认已验收的记忆进度仍正常。有第二字幕或图片字幕时再分别核对。

## 复跑

使用现有 Android SDK、Java、smali 和归档签发材料；私有签发文件不交付。

```bash
python3 mpv-channel/portrait-subtitles/prepare.py
python3 mpv-channel/portrait-subtitles/measure_check.py --expect-gap
python3 mpv-channel/portrait-subtitles/patch.py --assemble
python3 mpv-channel/portrait-subtitles/measure_check.py \
  --candidate /tmp/rev-kore-portrait-subtitles/build/ui-smali
python3 mpv-channel/portrait-subtitles/verify.py
python3 mpv-channel/portrait-subtitles/mpv_viewport_check.py
python3 mpv-channel/tests/adapter_check.py
python3 mpv-channel/tests/subtitle_adapter_check.py
python3 mpv-channel/tests/audio_adapter_check.py
python3 mpv-channel/local-resume/mpv_timing_check.py
python3 mpv-channel/local-resume/progress_path_check.py \
  --work /tmp/rev-kore-portrait-subtitles
python3 mpv-channel/portrait-subtitles/package_check.py
python3 mpv-channel/portrait-subtitles/package.py
```

MPV 参数语义参考[官方 `sd_ass.c`](<https://github.com/mpv-player/mpv/blob/master/sub/sd_ass.c>)、[官方 `sd_lavc.c`](<https://github.com/mpv-player/mpv/blob/master/sub/sd_lavc.c>)与[选项手册](<https://mpv.io/manual/stable/>)。上游源码解释定位／样式覆盖机制，不代表本机 native 构建的所有格式已经运行验证。
