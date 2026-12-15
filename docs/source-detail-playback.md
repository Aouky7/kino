# 详情、选集和播放历史的源码范围

2026-12-15。S1-13 已完成并进入 `release13-s1-13c`，选择 `VodInfo` 的四个方法处理剧集排序和播放历史中的视频资料转换；完整结果见 [S1-13 报告](<../reports/source-s1-13-20261215/README.md>)。详情请求、选集后的地址解析和渲染继续使用原实现。

## 调用方

静态分析使用 [S1-12 绑定](<../reports/source-s1-12-20261214/release13-s1-12e-binding.json>) 中的 Core `9bcf0a3f…` 与 UI `11843b3d…`。表中位置是相应方法内的 DEX 指令偏移。只计直接引用。反射、JNI 和运行时装载不在统计内。

| 目标 | 调用方和位置 | 本批处理 |
| --- | --- | --- |
| Core `SourceViewModel.getDetail` | UI 的 `DetailViewModel$fetch$1$xml$1$1`、`DetailViewModel$loadLinkedDisplayDetail$3$xml$1$1`、`TmdbDetailViewModel$loadInlineVod$2$xml$1$1` 各自的 `invokeSuspend`，依次为 `0010`、`0014`、`0018` | 保留三个入口与原有回调 |
| Core `SourceViewModel.getPlay` | UI 的 `DetailViewModel$resolveEpisode$2$result$1$1`、`TmdbDetailViewModel$resolvePlay$result$1$1` 各自的 `invokeSuspend`，依次为 `0022`、`0016` | 保留两个入口及五个字符串参数 |
| Core `VodInfo.setVideo` | UI `PlaybackHistoryKt.playbackHistoryInfo`，`0014` | 保留调用方，改由 Java 编译生成方法体 |
| Core `VodInfo.isReverse` | Core `VodInfo.setVideo` | 同一批编译，保留原字段、类型和引用 |
| Core `SourceViewModel.hasPlayableDetail` | Core `postDetailResponse` 和 `resolvePushDetail` | 保留。下批可独立验证此判断 |

静态引用证据按表中顺序为 `ev_fdfb32ca76dded3a4b2b8258baf271edda6088b884f5b1d318170301bfd5bd73`、`ev_8bc6381ae1b43c6afd352411fb96ca5288d8bc550b365cc933b5237a0b45147a`、`ev_739f8f52e0210bf2573ed37917634a78049462025fb76e4dae5c02c4363ce81e`、`ev_86b58dbc091159789d0e88d022dcfb70292e9693f46860988fe128a53dd93b51` 和 `ev_cec6e58ab16d2a05522ceec4203ed98f3b67b1c9d47ef042ad6e786c9329fcb8`。

## S1-13 的行为约束

[业务源码](<../core-src/java/com/github/tvbox/osc/bean/VodInfo.java>)使用原 `RegexUtils`、`Movie` 数据结构与 `VodInfo` 内部类。编译时只提供七个依赖类的声明。[回放](<../host/tests/core_vodinfo_check.py>)则从两份 Core DEX 分别提取九个真实类，在独立 JVM 中执行 [Java 测试程序](<../host/tests/core_vodinfo_jvm/VodInfoHarness.java>)，逐类核对实际装载位置。

| 方法 | 保留行为 | 试装用例数 |
| --- | --- | ---: |
| `extractNumber` | 找首段数字，无匹配返回 0。保留空引用和整数溢出的异常。全角数字的观察限于本轮 JVM | 12 |
| `isReverse` | 最多看六对相邻剧集。升序或降序累计先达到两次即决定，数值相同不计 | 17 |
| `reverse` | 依次原地反转每条线路。两个键引用同一个列表时会反转两次。中途遇空值时保留已完成的修改 | 6 |
| `setVideo` | 先写入 14 个资料字段。缺少线路列表或列表长度为零时保留旧剧集。有线路但每条都无剧集时清空旧剧集。重复线路保留位置并使用最后一组。有效线路最多五条时才自动判断倒序 | 13 |

试装的[校准、双端结果和拒收记录](<../reports/source-s1-13-20261215/vodinfo-pilot.json>)与最终封包分开保存；最终 `release13-s1-13c` 在 [S1-13 报告](<../reports/source-s1-13-20261215/README.md>)中重新通过 48 用例 / 869 断言、7 组负控和 16 项构建门禁。核对范围包括 28 个实例字段、原静态字段、两种初始化方法、类注解和其余 511 个类；规范化对比显示最终 Core 只改变 `VodInfo`，UI 无变化。宿主、UI 的上层调用、网络请求、真实播放器及设备历史库均未在此回放中执行。

## 后续可独立验证的范围

`hasPlayableDetail` 的 48 条指令显示，它只检查第一条视频的线路，URL 非空时即可通过，未见去空格处理。证据 `ev_4c8b86bf1ce09843058782618f67e56ab1b5fa7b6c2820633a05ed58adbd4cc1`。后续先做空对象、空列表、首条不可播但后续可播、空白 URL、混合有效与无效线路的双端回放。再评估两个调用方的副作用和回退搜索。现有搜索入口和搜索回调测试仍需独立保留。
