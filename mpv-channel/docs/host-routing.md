# MPV 第三通道：宿主路由与加载合同（task-10）

固定输入为 Kore Own 105344，APK SHA-256 `a2768dbb3645f97cb2af6934088d458233ed0c00737a37eb3b8c5a0ef535207a`。已完成 9 个类、21 处精确补丁，核心/UI/宿主主 DEX 均重组成功。静态检查覆盖类及成员 ABI、DEX 校验和与严格字符串排序；真实播放验证交给 Lead。

实现：[patch_host.py](../host/patch_host.py)。机器记录：[host-routing.json](../reports/host-routing.json)。

## 工厂、能力与稳定编号

| 入口 | 实际合同与补丁 |
|---|---|
| core `PlayerHelper.getPlayersInfo()` | 保留1=IJK、2=EXO、10–14既有外部入口；增加3=MPV |
| core `updateCfg(VideoView)` | 读取Hawk `play_type`；增加3→`ExecutionGuard.require("mpv")`→`MpvPlayerFactory.create()`→原`VideoView.setPlayerFactory` |
| core `updateCfg(VideoView,JSONObject,int)` | 同样增加3→MPV；保留JSON和全局回退 |
| host `PlayerFactory` | `createPlayer(Context):AbstractPlayer`，新工厂继承既有Doikki类型 |
| core `MyVideoView` | `VideoView`子类，`getMediaPlayer():AbstractPlayer`，沿用现有渲染与回调 |

```text
Lcom/koreplay/player/mpv/MpvPlayerFactory;
  create()Lcom/koreplay/player/mpv/MpvPlayerFactory;
  createPlayer(Landroid/content/Context;)Lxyz/doikki/videoplayer/player/AbstractPlayer;
```

`PlayerFactory`、`AbstractPlayer`在host第二DEX；`PlayerHelper`、`MyVideoView`和`LivePlayerManager`在认证core载荷。Doikki监听器字段为protected，回调为`onPrepared()`、`onCompletion()`、`onError()`、`onInfo(int,int)`、`onVideoSizeChanged(int,int)`；信息码3为开始渲染，701/702为缓冲开始/结束。起播位置与应用标记沿用AbstractPlayer既有实现。

## 第三参数与无持久化实测

`PlayerHelper.updateCfg(view, config, forcedEngine)`第三参数为强制编号：非负直接覆盖，负值采用JSON `pl`；JSON失败时保留Hawk回退。JSON另含`pr`渲染方式、`ijk`配置名、`sc`比例。该方法仅读Hawk/JSON并设置factory/render/scale，未写入所选编号。

Lead可在已初始化的target进程中创建`MyVideoView`，使用局部JSON按2→3→1→3调用真实分发：

```java
JSONObject cfg = new JSONObject();
cfg.put("pl", 2);
cfg.put("pr", 1);
cfg.put("ijk", "硬解码");
cfg.put("sc", 0);
PlayerHelper.updateCfg(view, cfg, forcedEngine);
```

每轮按真实VideoView生命周期释放上一实例，再设置媒体并start。MPV native destroy完成屏障由适配器协调。`PlayerSession.updateEngine`会写Hawk `play_type`，不是此无持久化检查的入口。两条PlayerHelper路径在选择工厂前仍查询ApiConfig的IJK配置，因此测试应运行在已完成应用初始化的真实target进程。

## UI与直播覆盖

- `PlaybackSettingScreenKt`默认列表增加`(3,MPV)`，设置摘要支持MPV；EXO专属解码/缓存块收窄为engine==2。跳过分支位于Compose `startReplaceGroup`之前，直接进入既有公共join，保持分组平衡。
- `PlayerSettingsSheetKt`经典面板实际两Pair列表增加第三项，并支持当前MPV标签。
- `PlayerSheetsKt`现代面板原先只筛编号1/2；现允许3，从core名称表取MPV并沿用原updateEngine调用链。
- `ModernPlayerSettingsKt`当前内核摘要支持MPV。
- `PlayerSession`播放前按3→mpv检查能力，缺包提示及导出诊断/播放信息标签同步。
- 直播UI保留索引0=IJK硬解、1=IJK软解、2=EXO，新增3=MPV；`LivePlayerManager`将索引3写为`pl=3`，读取返回3；轮换为1→2→3→1，原配置键保持。

PlaybackPrefs对engine没有1/2 clamp。播放中EXO专属设置原有engine==2保护继续保留。短剧是独立固定EXO通路，本次未扩展。

## Bootstrap与可选失败

认证/兼容性检查/解密之后，Bootstrap收集插件DEX，并把各插件原生库合并至共享libraries目录。`install`取`Context.getClassLoader().pathList`：addDexPath成功则追加nativeElements；回退则以同一个libraries构造临时DexClassLoader，再把dex/native元素追加回宿主。两路均更新`nativeLibraryPathElements`。

`libraryPath("mpvjni")`经`System.mapLibraryName`查共享目录并返回绝对路径。这里是共享原生路径；Lead的四库SONAME/NEEDED别名用于保留原IJK和宿主C++。适配器按`mpv_cxx_rt`→`mpvffm`→`mpv`→`mpvjni`加载。

host主DEX仅修改`rejectOptionalPlayer`：ID为ijk或mpv且异常属于原IOException/SecurityException/LinkageError集合，才走既有降级分支。pluginFailures继续保存具体ID、异常和消息，相应能力缺席。签名、摘要、GCM、文件集合及其他错误规则保持。该方法覆盖stage准备失败；稍后播放器加载JNI的错误仍由真实播放路径处理。

## catalog与重封交接

Installer.hostCatalog读取APK `assets/koreplay/protection.json`。Lead负责`pluginSystem.apis.mpv=1`、内置kind、hostApi1/兼容区间1–1/pluginApi1/原keyId，以及host.imports.mpv和新插件的精确符号合同。

符号格式为gzip+base64的UTF-8换行集合：`C|descriptor|flags|super|interfaces`、`M|descriptor->signature|flags`、`F|...`。host.imports.mpv须与新factory实际exports原文一致；plugin.imports.host必须是host.exports精确子集。无Android资源引用可使用gzip空文本集合。flags以适配器实际DEX为准。

完整已补丁树和DEX：

| 组件 | 完整树 | 输出 |
|---|---|---|
| core | `/tmp/rev-kore-mpv-channel/routing-worker/core-classes` | [core DEX](</tmp/rev-kore-mpv-channel/routing-worker/assembled/core/classes.dex>) |
| UI | `/tmp/rev-kore-mpv-channel/routing-worker/ui-classes` | [UI DEX](</tmp/rev-kore-mpv-channel/routing-worker/assembled/ui/classes.dex>) |
| host主DEX | `/tmp/rev-kore-mpv-channel/routing-worker/host-full` | [host DEX](</tmp/rev-kore-mpv-channel/routing-worker/assembled/host/classes.dex>) |

`host-classes`、`host-classes2`、`pristine-touched`为窄查询/重放树，非完整组装输入。原第二DEX未由本补丁修改；Lead另行补seed迁移。

core/UI需更新ZIP的classes.dex成员、容器明文摘要、IV/GCM/密文摘要、files和应用层签名；UI由Lead升级。主DEX及嵌入插件变更需进入宿主保护files表和签名，最后完成APK签名。

## 函数与CLI

```python
patch_trees(core_tree, ui_tree, dry_run=False, host_tree=None)
```

输入为未经此补丁处理的默认baksmali输出，保留调试行号和参数寄存器：

```bash
python3 mpv-channel/host/patch_host.py \
  --core-smali CORE_TREE \
  --ui-smali UI_TREE \
  --host-smali FULL_HOST_TREE \
  --check --report PLAN_JSON
```

去掉`--check`实施。21个锚点在首个写入前预检，失配/重复或二次应用报错；逐文件临时文件+替换以避开硬链接污染。返回各文件前后SHA和修改清单。预检不等同于文件系统故障下的跨文件事务回滚。

验证：预检只读、后段锚点漂移在任何写入前终止、重复应用终止且输出不变；完整DEX组装成功。core/UI/host分别483/8301/10727类，原后全部类/父类/接口、字段/方法签名和access flags保持；checksum/签名/长度有效，string_ids严格排序0违规。最后guard调整仅改UI同一既有方法，core/host哈希保持。

| DEX | 字节 | SHA-256 |
|---|---:|---|
| core | 804424 | `205cf61cef6953ba8b9087176c55d8f5150a7762b6caab63df0aad2d66864d73` |
| ui | 8730028 | `3f1912e8669268f4e0b407a3c27eb4bdc5c897aae9e3cc48a788111f224758aa` |
| host | 9287344 | `cdc518b13fee2d95899bfb0989b018cdb025f7c454c956a93ab687f3c87f3ca3` |

## 原seed升级条件

实际105344第二DEX与当前[NativeIdentity.java.in](../../NativeIdentity.java.in:108)相符：marker `.own-baseline-v2`存在直接返回；无marker固定要求9个内嵌包；已存在且非3个旧试包SHA的目标保留，不比较pluginVersion。直接加入第10包会破坏首次seed，覆盖APK或只换marker也不会升级正常UI1.0.11。

Lead已接手独立seed迁移：新增[patch_seed.py](../patch_seed.py)，新marker `.own-mpv-channel-v1`、数量10，并仅把已验收基线UI容器SHA加入替换集合以升级至1.0.12，其他用户插件保留。此项不在本补丁内，Lead更新host第二DEX后仍应复核ABI与清单。

## Evidence与边界

- `ev_ad477d2aa2b57372b71d55c15bbb3cf463481d394a2f391bb91f8dc24ec2af3f`：实际host PlayerFactory。
- `ev_8a3c60d73e523aebcbba058ae3ce5a9d50e779a884db5729051a566c7ddca31d`：实际core MyVideoView。
- `ev_2095979dc2ad155b6ff2071f1ed395144a05add04d7b0e2cbd7f3b812de14865`：原PlayerHelper默认分发。
- `ev_c14078bb68fb7f2e5aff96fe33c2d324f9661ddb4b692ab49485f4f57a576817`：原显式分发/第三参数。
- `ev_7ecd538f5283aaa74c93ecda34bb6d99b5498c0d1a406bf0d92bee6c7dbcd4a1`：原Bootstrap的native路径拼接。
- `ev_bf845278293485bc45bde76b6db2ee66fa8be3cb9d2aa0926d743b47c4fb25d6`：已组装core的MPV分支。
- `ev_36980e1edc1cd1c7fc3c2ee9854ee7365efbaa89fecfa779056f68345a2930d9`：已组装host的可选失败分支。
- `ev_ed36df496ada8462e50cda14faa8040da25ae7bab655b7c5dc3d95722f0f0444`：真实105344 seed条件。

原认证输入保持原字节。未操作手机、未改全局Craft target/brief/plan/mode、未提交或推送。静态结果尚不覆盖真实Kore进程的MPV播放、混载及三路切换，最终以Lead的封包与Instrumentation证据为准。
