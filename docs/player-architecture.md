# 原版播放器内核与插件对应关系

固定基线：用户提供的Koreplay 1.6.0 / 10009。以下是原版已认证UI载荷的静态代码结论，用户截图另确认了EXO/IJK界面标签。自有签名改造没有增加第三种播放器。

## 当前已确认

| 界面选项 | 存储编号 | 播放前检查的插件能力 |
|---|---:|---|
| EXO | 2 | media3 |
| IJK | 1 | ijk |

Media3在本应用中对应EXO播放路径，IJK使用独立ijk插件。EXO与Media3不是两个并列的播放器选项。

原版设置页直接创建两个Pair，逻辑等价于：

```kotlin
listOf(2 to "EXO", 1 to "IJK")
```

原版PlayerSession.play的能力检查逻辑等价于：

```kotlin
val capability = if (engine == 1) "ijk" else "media3"
```

因此，点播设置的两个选项及当前这一能力分发分支由代码固定，菜单不是根据已安装插件动态生成。往插件目录额外放一个新播放器包，本身不会增加第三个按钮或第三条选择分支。

直播的固定文案为“IJK 硬解 / IJK 软解 / EXO”，前两项是同一IJK播放路径的解码方式，不能按文案个数算成三种独立播放器。

用户截图里的SurfaceView/TextureView是渲染方式；系统/FFmpeg是EXO视频解码设置。它们与播放器内核选项分别计数。九个配套插件中还包括UI和Java/Node/Python/QuickJS等功能，不代表九个播放内核。

## 对后续改造的含义

新增第三种内核应同时接入选择列表、稳定编号与持久化、播放器创建/切换分支、插件接口与能力注册，并回归字幕/轨道/进度/渲染等接口。这是改造方向，不是已经实施的功能。

本结论界定的是当前UI与播放调用链；不把它扩大成底层插件装载器只容许两个插件，也不据此断言底层所有扩展接口均缺少播放器入口。具体播放器创建工厂另行记录。

## 证据

- 原版UI：`contract-worker/ui-smali/com/github/tvbox/osc/mobile/ui/settings/PlaybackSettingScreenKt.smali`，5878–5905行；固定EXO/IJK两个Pair。Evidence：`ev_a489f0c6a71fe86ba2e3f5ea2bba4b2d510b2f1335a199196a041255f3f77050`。
- 原版UI：`contract-worker/ui-smali/com/github/tvbox/osc/mobile/ui/player/PlayerSession.smali`，6621–6638行；engine编号到ijk/media3能力的二分支。Evidence：`ev_216dea3b3859a5c2af56e5e5edb25944ebce5eb173b0c4ba33d93e16f46904b4`。
- 原版UI：`contract-worker/ui-smali/com/github/tvbox/osc/mobile/ui/live/LivePlayerKt.smali`，65–80行；三个固定直播文案。
- 用户截图SHA-256：`ff081100bfd68fa8b15d6657eded0c94c33192285dbaa742c5a754c30fd691c5`。截图确认EXO/IJK标签和EXO选中状态，不单独证明每种播放器都已实际运行。

以上反汇编路径均相对 `/tmp/rev-kore-stage1/`；原始载荷与构建源可按项目脚本重建。
