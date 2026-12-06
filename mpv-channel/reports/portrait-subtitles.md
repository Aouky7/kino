# 主界面非全屏字幕缺失：原始大小模式

## 用户实测与问题收敛

2026-12-06，用户先报告比例／缩放本身正常，但同一句有字幕台词在全屏显示、回到主界面／详情页非全屏消失，并说明各内核表现相同；随后澄清这不是悬浮小窗，而是常规主界面与全屏的差异。

本轮针对缩放选项追问后，用户新反馈：**“原始，刚才实测，默认是有字幕的，原始没有”**。见[反馈记录](<../portrait-subtitles/reports/user-scaling-confirmation.json>)。因此不再泛称所有非全屏都不显示，也不再修改默认缩放；当前修复对象是原始大小模式。

[用户 Kore 截图](</root/.dsh/attachments/v1/objects/87/8727ad16e066bd9834f9082728944ff1179b428f65b841fcfaea2217d508a60b>)为 1080×2400，详情页顶部播放区域未见字幕；[哔哩哔哩参考截图](</root/.dsh/attachments/v1/objects/5c/5cb837a2755fd079ec4f56d3a254f7fcad2937b23af3be4d3e1b00c6c726cfbe>)用于说明期望的非全屏字幕显示，不复制对方资源。单帧本身不证明轨道或 cue 状态，上述对照来自用户手工实测。

## 已证实的缺口

- 固定输入是已验收的 Hotfix2 + UI 1.0.23 + MPV 1.0.8；[输入摘要](<portrait-subtitles-inputs.json>)没有更换。
- 原始大小（scale 4）使视频 RenderView 与 Media3 字幕输出按源分辨率测量，在较小的非全屏宿主中居中裁剪。
- 真实发行测量方法体回放：1920×1080 视频、1080×608 宿主时，字幕区域为 `(-420,-236,1500,844)`，底部越出宿主；相同视频的全屏宿主能放下输出。默认 fit 则是 1080×607，位于宿主内。
- [实际 red 回放](<../portrait-subtitles/reports/measure-red.json>)对原始模式越界断言失败，Java 退出码 1；不是仅检查“没有抛异常”。

这与用户“默认有、原始没有”的新对照一致。证据：Craft `ev_98cfb2c1db6942c5009af35a67afbb39199a9930e4f41fcbcd8218627fee4e0f`、`ev_62769ce23e2de38c939b7399eaab623dc2d62a10d0ab0fdf2a0e7b6701585763`。

## 最小修改

保留原始视频的 1:1 缩放和已有比例、选项、续播，不把“原始”改成“默认”。

1. Media3 字幕输出过大时单独按比例缩入宿主；正常放下或其它缩放模式保留旧行为。
2. 新[几何桥](<../portrait-subtitles/src/com/github/tvbox/osc/mobile/ui/player/CaptionViewport.java>)按真实渲染 View 的宿主坐标计算可见区域。既有布局和视频尺寸刷新接缝调用它，不新建字幕 renderer、不改开关和选轨。
3. MPV 字幕合成在视频 Surface 内，需要配套的原生字幕视口映射；完整视口恢复后还原临时参数，使用旧的 native／资源，不另加外置绘制层。

UI 候选已[通过 145 项检查](<../portrait-subtitles/reports/measure-green.json>)。同一原始视频仍为 1920×1080，字幕改为位于宿主内的 1080×607；[指令隔离](<../portrait-subtitles/reports/ui-isolation.json>)确认原 38,181 个方法中仅 3 个字幕接缝变化、38,178 个不变，既有声明全部保留。MPV 配套及最终封包记录见[实现与交付说明](<../portrait-subtitles/README.md>)。

## 验证边界

测量／布局是实际发行字节码方法体，Android View、JNI 与媒体边界是受控夹具；没有执行 Android 原生像素比对。原字幕开关和清理路径未见方向 gate，先前的只读排除不是根因本身。

原始模式非全屏、全屏切回、字幕开关／选轨与已验收的返回续播都需在候选导入后手工回归；复杂 ASS 绝对定位、PGS／DVD 图片字幕和第二字幕的像素效果不由属性回读替代。本轮不操作手机、不安装、不读取个人视频、真实播放地址或历史数据库，不提交或推送。
