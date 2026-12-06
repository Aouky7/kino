# 全屏控制层底部进度条修复 — UI 1.0.26

2026-12-06。基于已交付 UI 1.0.25 的独立增量；用户随后反馈“已修复”，本进度条场景记为用户反馈通过，见[验收记录](<reports/user-acceptance.json>)。原始大小非全屏字幕问题继续保持未解决、暂停状态。

## 本轮目标

选择“仅全屏时隐藏”后，全屏沉浸观影隐藏底部常驻细条；点击画面展开控制层时，显示可拖动进度条及时间；控制层收起后再次隐藏。经典与影院两套界面同时修正。

| 底部进度条设置 | 非全屏展开控制层 | 全屏展开控制层 | 全屏收起控制层的常驻细条 |
| --- | --- | --- | --- |
| 总是显示（0） | 显示 | 显示 | 显示 |
| 仅全屏时隐藏（1） | 显示 | 显示 | 隐藏 |
| 总是隐藏（2） | 隐藏 | 隐藏 | 隐藏 |

常驻细条原有的时长、锁定和控制层状态门控继续生效。上表展示已知时长且未锁定的视频场景。

## 根因与最小修改

发行代码中，经典 `FullscreenChrome-4y9YqzQ` 和影院 `CinemaFullscreenChrome-JLIJb5c` 把展开控制层的进度显示条件写为 `bottomProgress == 0`，导致模式 1 也跳过进度条。对应非全屏分支已经使用 `bottomProgress != 2`。

只在这两个全屏方法中，把读取结果减 2 后判断零值，等价于 `bottomProgress != 2`，不借用其他寄存器。该临时结果在后续使用前被覆盖。没有增加方法、设置或 ABI 引用。

沉浸细条的完整 `showPlayerMiniProgress(IZZZJ)Z` 谓词、非全屏入口、控制层显隐/锁定、拖动回调、播放器会话、字幕、音频和续播代码均保持逐指令一致。此次基于 1.0.25 继续构建；此前暂停的字幕问题仍未解决。

## 验证结果与边界

- `path_check.py --label red`：提取发行包四处真实显示分支和完整常驻细条谓词，经 smali → DEX → JVM 执行。84 项中只有经典/影院全屏模式 1 的两项失败。
- 修改后同样检查 84 项全部通过；最终封包解密后的 DEX 再次反汇编提取执行，84 项全部通过。
- `verify.py`：38,190 个方法中仅上述两个全屏方法变化，另外 38,188 个方法指令与寄存器信息一致；类、字段、方法声明及引用集合一致，DEX 校验和、标识符顺序通过。故意修改常驻细条的方法会被隔离检查拦截。
- 封包使用归档原证书；RSA 签名、AES-GCM、每个载荷成员、交付副本摘要回读检查通过。载荷中只替换 `classes.dex`，插件兼容声明不变。
- 这是实际分支的 JVM 执行与静态隔离验证。构建时没有自动安装或操作手机，没有提交或推送。用户随后确认本进度条问题“已修复”；该整体反馈不扩写为经典/影院、每种设置与锁定操作均有逐项设备日志。后续 P2-D 工程重建沿用版本号，其新文件的设备验证另记。

`reports/` 中的构建、补丁、隔离与路径回放报告是 UI 1.0.26 首次交付时的快照；其中 `patcherSha256`、`harnessSha256` 对应当时的脚本。随后 P2-D 对脚本做了路径参数化等调整，保留旧报告及其原始摘要，不回写成当前源码摘要。当前工程重建的范围和结果见[统一构建说明](<../../docs/p2d-build.md>)及[验证记录](<../../docs/p2d-validation.json>)。

## 交付与设备验收

只更新 UI 插件到 **1.0.26**；保持现有本体及其他插件。

交付目录：`/sdcard/Download/DSH-Go/kore插件/`。

文件：`ui-arm64-v8a-own-1.0.26.koreplugin`，5,109,645 字节。

SHA-256：`514ba5ef991fd3175fe1cee57028bc6446ca1d74f8bdee9933814a8f27bee132`。

安装后用有时长、可拖动的视频检查：

1. 设置“仅全屏时隐藏”，进入全屏并等控制层收起：常驻细条隐藏。
2. 点击画面唤出控制层：显示可拖动进度条与当前/总时长；拖动应继续正常。
3. 控制层收起后：细条再次隐藏；退出全屏后：展开控制层仍有进度条。
4. 切换“总是显示”“总是隐藏”，确认各自既有行为；经典与影院界面分别复核。

## 从固定输入复现

依赖现有 smali/baksmali、Java、dex2jar、Python 打包依赖、归档签名材料和已交付 UI 1.0.25。临时构建路径为 `/tmp/rev-kore-progress-controls`；最终保留产物和本目录报告，临时反编译及测试夹具可重建。

```bash
python3 mpv-channel/progress-controls/prepare.py --disassemble
python3 mpv-channel/progress-controls/path_check.py --label red
# 上一步预期退出 1，恰有两项 mode=1 全屏失败。
python3 mpv-channel/progress-controls/patch.py
python3 mpv-channel/progress-controls/path_check.py \
  --tree /tmp/rev-kore-progress-controls/build/ui-smali --label green
python3 mpv-channel/progress-controls/verify.py
python3 mpv-channel/progress-controls/package.py
```

`patch.py` 和 `package.py` 对已有候选目录/交付文件采取停止而非覆盖；复跑前先核对旧状态。精确摘要与验证记录见 `reports/`。
