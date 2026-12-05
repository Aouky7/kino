# 音频延时写入通道（设备实测结论）

日期：2026-12-05
运行时：Kore v9 基线（mpv 插件 1.0.4 → 1.0.5）

## 现象

面板回读行显示 `Audio delay rejected (-4)`，`音频延迟` 一直停在 0 ms，±50 ms 不生效。
-4 = MPV `MPV_ERROR_INVALID_PARAMETER`。

## 定位

写入当时走的是命令通道：

```
MPVLib.enqueueCommand(id, new String[]{"set", "audio-delay", "0.05"})
```

同一形状的命令在字幕上是通的（`set sub-delay`），所以不是 JNI 编组或命令白名单问题；
差异只在属性名。`audio-delay` 在这版运行时可以用属性读回，但命令通道写入被拒。

探针（reports/audio/audio-properties-v9.json）早已确认另一条通道可用：

```
MPVLib.setOptionString("audio-delay", value)   // 0.25 → 0.250000，-0.25 → -0.250000，0 归零
```

## 处理

- 写入改走 `setOptionString`，同步返回码即结果；随后 `refreshAudio()` 用 `getPropertyDouble("audio-delay")` 读回确认，
  不再依赖异步 command reply。
- 连点合并：`applyAudioDelaySoon()` 用一个排队标志把一串 ±50 ms 合并成一次原生写入，最后一次生效（保留原契约）。
- 错误仍然只落在音频侧（`audioError`），不影响视频会话。

## 未验证

- 物理听觉见证（`physicalAudioWitness: false`）：读回确认的是运行时值，不是耳朵听到的偏移。
  需要人耳确认时把延时调到 ±500 ms 再听口型。
