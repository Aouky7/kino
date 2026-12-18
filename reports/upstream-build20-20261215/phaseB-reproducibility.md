# build.20 阶段 B：装配可复现性缺陷与修复

更新于 2026-12-18。本文记录 B2 门禁重跑时暴露的一个构建缺陷：**smali 并行装配（`-j 2`）不确定**，同一份 smali 树会产出不同 DEX 字节。由于本项目所有批次报告都以 DEX 的 SHA-256 作为证据绑定，这个缺陷使「重建一次就该得到同一份产物」的前提失效。本文给出测量、根因判断、修复与重跑证据。

## 1. 现象

B2 门禁此前通过（52 用例 / 260 断言、5 项负控），报告绑定候选 Core DEX `439ff8a7…`。随后按相同输入（`tools/patch_core20.py` 源码摘要 `176b20be…`、prepared 记录 `aa27b013…`、批次 `B1a+B1b+B2`、S1 十批）重建，得到的却是 `9cc29011…`，同字节数（838,508）但不同 SHA。

同一 smali 树的重复装配（`/tmp/det-test`，树为 525 个类的 merged-smali）：

| 装配方式 | 输出 SHA-256（前 12 位） | 来源 |
| --- | --- | --- |
| `-j 2` | `9cc29011…` | 第 3 次重建（`/tmp/rev-kore-b2v3`） |
| `-j 2` | `8d2ccdff…` | 第 2 次重建（`/tmp/rev-kore-b2v2`） |
| `-j 2` | `439ff8a7…` | 第 1 次重建（`/tmp/rev-kore-b2s1`，也是门禁实际消费的那份） |
| `-j 2` | `89b782a9…` | 直接对该树装配（测试 1） |
| `-j 2` | `2eb773ab…` | 直接对该树装配（测试 2） |
| `-j 1` | `e8bce446…` | 同一树 4 次（原路径 2 次 + 另一路径副本 2 次）全部一致 |

结论：`-j 2` 下五份输入完全相同的产物得到五个不同 SHA；`-j 1` 下逐字节一致。

## 2. 影响的只是布局，不是内容

把串行装配得到的 `e8bce446…`（838,508 字节）用 `baksmali -j 1` 反汇编，与参与过门禁的 merged-smali 树逐文件比较：**0 处差异**（`diff -rq` 无输出）。也就是说并行装配改变的只是 DEX 内部布局顺序（类型/字符串池等），类的集合、方法集合与方法体正文都未改变。

因此此前批次的门禁结论仍然成立，只是它们绑定的 SHA 是「某一次的采样」，无法重建。本修复不改变任何已交付产物的内容。

## 3. 修复

1. **装配一律串行**：`tools/`、`host/tests/`、`rewrite_dex.py`、`mpv-channel/open-plugins/` 中 35 个文件、51 处 `smali assemble` 调用从 `-j 2` 改为 `-j 1`。反汇编（`baksmali disassemble`）保持并行，因为它只写逐类文本文件，不影响字节。
2. **回归测试**：新增 [tools/test_assemble_serial.py](<../../tools/test_assemble_serial.py>)，三组断言：
   - 扫描全仓库，任何 `smali assemble` 语句出现并行度大于 1 即失败（防止回归）；
   - 串行装配同一小树两次，要求 DEX 字节完全相同；
   - 把树复制到另一路径再装配一次，要求仍与第一次逐字节相同（排除路径依赖）。
3. **固定参考 SHA 更新**：`host/tests/core_summary_check.py` 的 `REFERENCE_SHA` 改为重建后的 B1a 产物 `15867a76…`，`host/tests/core_detail_check.py` 的改为重建后的 B1a+B1b 产物 `923c82de…`。B1a 门禁的参考（phase 2 交付基线 `db15885a…`）是不可变输入，保持不变。

## 4. 重跑证据

### 4.1 批次链重建（每个阶段独立目录重建两次）

| 阶段 | 批次 | 第 1 次 | 第 2 次 | 字节数 |
| --- | --- | --- | --- | --- |
| B1a | `B1a` | `15867a768fbd38e704d1dc139eaaef3142b40b573fb5373d66c873f6887f50a6` | 同左 | 838,896 |
| B1a+B1b | `B1a+B1b` | `923c82dedf87c889fae27dad94501a4073b690bc332d2e7e9d83a6a6e21e16f9` | 同左 | 838,760 |
| B2（阶段 B 当前累积） | `B1a+B1b+B2` | `e8bce446438d48ca239ffda70264edbc826df0a7583a2ef73c954c10dc000c05` | 同左 | 838,508 |

六个工作目录互不相同、路径也不同，输入与工具相同，两两字节一致。三次构建的 merged-smali 均为 525 个类（original 483 / own 483 / upstream 523）。

### 4.2 三门禁（全部串行装配后重跑）

| 门禁 | 参考 DEX | 候选 DEX | 结果 |
| --- | --- | --- | --- |
| B1a `core_sourcelist_check.py --negatives` | `db15885a…`（phase 2 交付） | `15867a76…` | PASS：77 用例 / 1001 断言、9/9 负控 |
| B1b `core_summary_check.py --negatives` | `15867a76…` | `923c82de…` | PASS：70 用例 / 210 断言、11/11 负控 |
| B2 `core_detail_check.py --negatives` | `923c82de…` | `e8bce446…` | PASS：52 用例 / 260 断言、5/5 负控；稳定性 5×2 次回放共 10 份观察文件逐字节一致（`a99c3431…`） |

报告存档：`out/upstream-build20-20261217/phaseB-replay/{B1a,B1b,B2}/`（`out/` 不入库，与既有做法一致）。B2 报告同时记录 `changedOwners` 5 个、`changedMethodCount` 18，且非目标类逐字节相同。

### 4.3 工具自测

- `tools/test_assemble_serial.py`：3 项通过。
- `tools/test_core_detail_check.py`：14 项通过（含线程角色分组的字段汇总两种形态）。
- `tools/test_b_core20.py`：7 项通过。

## 5. 边界与遗留

- 本修复只影响装配字节序，不改任何方法体、字段或类集合；已交付产物（`phase1-final2`、`phase2-final1`）的文件不变，但它们是用 `-j 2` 产出的，**其 SHA 无法通过重建复现**，只能作为不可变输入使用（B1a 门禁参考即如此）。阶段 B 及之后的交付应从串行装配链产出。
- `baksmali` 并行仍保留；如后续发现其输出对并行度敏感，再单独收紧。
- 构建耗时略增（Core 单次装配约 40 s，原约 7 s）；相对「证据可重建」的收益可以接受。