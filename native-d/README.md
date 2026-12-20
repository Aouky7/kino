# 阶段 D：MPV JNI 桥源码构建

本目录是[源码化总计划](<../docs/source-master-plan.md>)阶段 D（S3 native / JNI）的首个库工作区：把 mpv 插件内的 JNI 桥 `libmpvjni.so`（上游名 `libplayer.so`）从锁定源码构建，并做 JNI 合同检查与封包回读。记录见[阶段 D 报告](<../reports/upstream-build20-20261215/phaseD-libmpvjni.md>)，盘点见[阶段 D 盘点](<../reports/upstream-build20-20261215/phaseD-inventory.md>)。

## 文件

| 文件 | 作用 |
| --- | --- |
| `source-lock.json` | 锁定来源：FongMi/mpv-android `1d94206…`（MIT，JNI 源码 19 文件摘要）、FongMi/mpv `5d296a70…`（头文件）、FongMi/FFmpeg `e28f0167…`（头文件）、工具链与编译参数、基线插件/库摘要 |
| `build_jni.py` | 从锁定提交导出 JNI 源码、核对源文件与头文件摘要、从基线插件取三库作链接输入、用 NDK sysroot + 宿主 clang 交叉编译并 strip |
| `check_jni.py` | JNI 合同：18 门面 native、27 JNI 导出、9 回调、5 Stream 方法、四库装载顺序、16 KB 对齐与闭包解析；4 组真实字节负控 |
| `package_mpv.py` | 把构建产物封入 MPV 插件（1.0.9 → 1.0.10），用 `verify_plugin` 回读核对 |
| `upgrade_mpv120.py` | 把 MPV 插件同步到官方 runtime-mpv 1.2.0（+ TV 5.9.7 FFmpeg 闭包）：别名改写、JNI 合同、重建 DEX、封包回读（见[同步报告](<../reports/upstream-build20-20261215/phaseD-mpv120.md>)） |
| `package_mpvconf.py` | 封入 mpv.conf 功能：UI 1.0.29（设置页 mpv.conf 块）与 MPV 1.1.1（读 mpv.conf），见[mpv.conf 记录](<../reports/upstream-build20-20261215/mpvconf.md>) |

## 复跑

在仓库根目录：

```bash
python3 -B native-d/build_jni.py
python3 -B native-d/check_jni.py
python3 -B native-d/package_mpv.py
# 同步官方 runtime-mpv 1.2.0（输入放 /tmp/rev-kore-mpv120/）
python3 -B native-d/upgrade_mpv120.py
```

`build_jni.py` 默认在 `/tmp/rev-kore-d` 放置克隆与中间件（`mpv-android`、`mpv`、`ffmpeg`），可用 `--work` 改；产物与记录写到 `out/upstream-build20-20261217/phaseD/`。

## 环境前提

- NDK：`/root/android-sdk/ndk/28.2.13676358`（只用其 sysroot、`clang/19` 资源目录与系统库桩）。
- 编译器：宿主 aarch64 `clang++ 18.1.3`、`ld.lld 18.1.3`（`apt-get install clang lld`）。
- 网络：首次运行会 `git clone` 三个上游仓库并检出锁定提交。
- 签名与密钥：`/root/archive/kore-own-stage1/` 下的 `payload-root.key`、`signer-public.json`、`kore-own.keystore`、`keystore-password.txt`。

## 边界

只重建 JNI 桥一库；`libmpv.so`、`libmpvffm.so`、`libmpv_cxx_rt.so` 仍为已发布固定输入。未做 Android 设备装载与播放验证。
