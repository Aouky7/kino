# prebuilt/libnode

这里放 ARM64 参考文件，不打包。正式构建使用 `src/main/jniLibs` 中两个 ARM 库，`x86_64` 不参与。构建前 `verifyArm64Node` 逐字节核对 ARM64 参考文件，并校验两份运行库和 ICU 数据包 SHA-256。

| 输入 | 来源 | SHA-256 |
| --- | --- | --- |
| `arm64-v8a/libnode.so` | [Android 标准包](https://github.com/digidem/nodejs-mobile/releases/tag/v24.24.0-0) `bin/arm64-v8a` | `e10ce5c1c6f1fdf47c28a7bb0aa60175fa0961163cb01611e8579e80bd3177a3` |
| `armeabi-v7a/libnode.so` | 同包 `bin/armeabi-v7a` | `7a0cf92b9fc8d3e9fac89fe0742820f12b1454691a082750f06952a167e564b5` |
| `assets/nodejs/icu-78.3.zip` | [Unicode ICU 78.3](https://github.com/unicode-org/icu/releases/tag/release-78.3) `icu4c-78.3-data-bin-l.zip` | `982619632b78887f1895b063e96e8c3cc7f99283337c8abbd05aa71635de613c` |

Android 构建来自 [digidem 移动端源码](https://github.com/digidem/nodejs-mobile/tree/416feaa899e909a1bfb4b1815ee31d5f3ae6e264)，不是 Node 官方 Android 二进制。`nodejs-mobile-android-24.24.0-0.zip` 的 SHA-256 为 `8d563b4b51c3308a5ae97553294c890725b0bd71d7a2d24a2ba77d74115dbbc7`。NDK r27d、API 24、16 KiB 页，桥接依赖 `node::Start(int, char**)`。上游保留调试符号，打包时由 AGP 裁剪。

**不能使用 lite 替换。** 标准包启用 small-icu；完整数据和许可证随 Node 插件分发。首次启动前，`NodeIcuData` 仅解出 `icudt78l.dat` 至应用私有目录并核对摘要。爬虫用 `--icu-data-dir`，项目和 npm 子进程用 `NODE_ICU_DATA`，不依赖系统 ICU 或首次联网。

## 恢复 ARM64 参考版本

```
cp app-mobile/prebuilt/libnode/arm64-v8a/libnode.so app-mobile/src/main/jniLibs/arm64-v8a/libnode.so
```

更新时须同步核对两 ABI、ICU 主次版本、完整地区数据和许可证。运行 `NodeProjectRuntimeTest` 验证 Intl、Unicode 属性正则、子进程和 npm；编译测试不等于设备实测。`tools/build-libnode.sh` 是直接编译 Node 官方源码的备用脚本，不复现上述移动端补丁或发行摘要。
