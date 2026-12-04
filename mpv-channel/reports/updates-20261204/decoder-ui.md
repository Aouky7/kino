# 影视 5.9.1：MPV 解码设置界面与模式映射

日期：2026-12-04，Asia/Shanghai。范围是当前设备导出 APK 的静态调用链与资源；未运行该界面或改变应用偏好。

## 明确结论

新版影视 APK 包含真实的“解码设置”弹窗及播放中点击接线。MPV 视频选项是“自动”“硬件”“软件”；其中“软件”说明为“使用 FFmpeg 软件解码”。共享枚举的 SOFTWARE 代表系统 MediaCodec 软解，MPV 排除这一项。

这证明原影视已接线该界面；不代表本轮已将其加入 Kore，也不代表这些选项都是 5.9.1 才新增。

## 精确映射

| 中文标签 | 保存枚举 | MPV 内部模式 | hwdec | hwdec-software-fallback |
|---|---|---:|---|---|
| 自动 | AUTO | 1 | 读取初始化后保存的配置；空串才改用 auto | 3 |
| 硬件 | HARDWARE | 2 | 保存的硬解候选；初始 builder 候选为 mediacodec,mediacodec-copy，仍可能受配置影响 | no |
| 软件 | FFMPEG | 3 | no | 3；视频硬解此时关闭 |

- `x9we.<clinit>`：枚举 AUTO、HARDWARE、SOFTWARE、FFMPEG。证据 `ev_4c3e65cbf3c634bd4cad06157276b1957d0b2967510fb7577d055ae2149e1cb0`。
- `x6ky.xtyy(2)`：仅返回 AUTO、HARDWARE、FFMPEG。证据 `ev_81bcc051607852ccd02d51513507ef8f8d1032dabdadb934a801272c4c2c76a8`。
- `xk8e.xto4`：AUTO→1、HARDWARE→2、FFMPEG→3；SOFTWARE 走不适用分支。证据 `ev_d8989d42d3733ac7b254a0b3b4287f4dfb41c4c18ec087add8e209938cae8b3d`。
- `xdag.xzsa` 和 `x6uu.xuad` 决定最终 hwdec 与回退参数。证据 `ev_637b2614cf702eee4434d56d927ef0f28c7f049feec6fce056c7c47968c14ee2`、`ev_369580d856387f8474ec26e4ec8aaa80db2538ac0daf2eacc9bbc9d9538ea615`。

## 持久化与播放器调用

```text
播放中解码选项点击
  x3pt.onClick (0x0a0e..0x0a4d)
  → xsq1.run
    → x84p.x6mt(trackType=2, enum)
      → x6ky.x6mt → xk8e.xto4
        → xbh7.run → xbrx.xr7z → xdag.xqaz
          → hwdec / hwdec-software-fallback
    → Prefers.put("decode_mpv_video_mode", enum.name())
```

`xsq1.run` code-unit `001e..003a` 是保存点，证据 `ev_fc5df4911ff051ff771ae7b3e48ee4f01ddcfedb38dd6c61c21879a6766af5eb`；播放器 setter 证据 `ev_c6b8092cebe6552a068edfb2f63c740b8f8a4921d442ec4022404b9e24a67835`。

`xkrj.xmi7(1,2)` 读取 `decode_mpv_video_mode`；无值、无效值或 MPV 不接受的 SOFTWARE 均回退 AUTO。`x6ky.<init>` 在创建 xbrx 前调用它并转成内部模式。因此 `xdag` 构造时出现的临时模式 3，不应被当成用户最终默认软解。证据 `ev_487f4234537b05d78040a273f68ae0fe91473ae6d77148b4c66b64fa208d1912`、`ev_0a25a9121ebc4101e559cfacaab4a339feb0c428f48a97180e632f2e5361d019`。

## 界面入口和资源

- 布局：`@layout/dialog_decoder_mode`，资源 ID `0x7f0d0063`，压缩成员 `res/Ez.xml`。
- 标题：`@string/decoder_setting` / `0x7f130110` = “解码设置”。
- 自动：`0x7f130107` / `decoder_mode_auto` = “自动”；说明 `0x7f130108` = “由播放器自动选择解码器”。
- 硬件：`0x7f13010b` / `decoder_mode_hardware` = “硬件”；说明 `0x7f13010c` = “仅使用硬件 MediaCodec 解码”。
- 软件：`0x7f130109` / `decoder_mode_ffmpeg` = “软件”；说明 `0x7f13010a` = “使用 FFmpeg 软件解码”。
- 另一共享行 `decoder_mode_software` = “软解”，说明为系统软件 MediaCodec；MPV 下隐藏这一行。
- `xfu6.xto4` 将上述标题/说明写到卡片；当 `xqqh.x5sm()==1`（本样本 MPV 引擎）时隐藏音频/视频切换条，并固定 trackType=2。`xfu6.xqaz` 与 `xwdz` 根据 `xtyy` 返回列表显示/隐藏卡片和选中状态。证据 `ev_02ad6383bf9b88f6a414615155163d28240acfbed7ad840bf84e8dfb0e2f7d18`、`ev_08f6149572603fc04e86514b0a5c00ee320911aceb7a54e912cdcb905efcaca9`。
- `xyjp.onClick` 在 LiveActivity 分支创建 `xdki/xtcn`；`xzzy.onClick` 在 VideoActivity 分支创建同一对适配设备形态的弹窗。入口证据 `ev_fc84dca377ea4131e6f18932a7b309af51d8c76a5daa4c1f3afc432c8bd946d0`、`ev_d38325b74bd8e8d3e1ca0b648cb55de2ecf0118d4e15375f0a75375e4c2a2c30`，离线指令进一步确认 Activity 类型。

因此，应在播放中查找“解码”入口；用户截图的全局播放/输出设置页不是这套弹窗。实际设备上的按钮位置和可见状态仍应通过界面观察核对。

## mpv.conf 与实际解码

构造器设置 `config=yes` 和 `config-dir`，初始化后又保存 `hwdec` 配置用于自动模式；不是简单将 AUTO 永久硬编码为某个 hwdec 字符串。具体设备私有 mpv.conf 未读取，本轮没有替用户修改它。

解码模式是请求策略。实际硬解后端、失败回退、丢帧、耗电和字幕兼容性不由本次静态 UI 核对证明。
