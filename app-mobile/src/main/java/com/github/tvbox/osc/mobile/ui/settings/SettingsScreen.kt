package com.github.tvbox.osc.mobile.ui.settings

import android.content.Context
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import com.github.tvbox.osc.mobile.ui.adaptive.readableWidth
import com.github.tvbox.osc.mobile.ui.adaptive.tabContentPadding

import androidx.compose.material.icons.rounded.CleaningServices
import androidx.compose.material.icons.rounded.DashboardCustomize
import androidx.compose.material.icons.rounded.BugReport
import androidx.compose.material.icons.rounded.Backup
import androidx.compose.material.icons.rounded.Movie
import androidx.compose.material.icons.rounded.VideoLibrary
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.asPaddingValues
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Gavel
import androidx.compose.material.icons.rounded.History
import androidx.compose.material.icons.rounded.Info
import androidx.compose.material.icons.rounded.Link
import androidx.compose.material.icons.rounded.Palette
import androidx.compose.material.icons.rounded.LiveTv
import androidx.compose.material.icons.rounded.Subtitles
import androidx.compose.material.icons.rounded.SmartDisplay
import androidx.compose.material.icons.rounded.Tune
import androidx.compose.material.icons.rounded.Wallpaper
import androidx.compose.material.icons.rounded.ViewWeek
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap
import com.github.tvbox.osc.mobile.extension.SettingsEntry
import com.github.tvbox.osc.mobile.ui.Page
import com.github.tvbox.osc.mobile.ui.player.KinoMpvBridge
import androidx.compose.ui.unit.dp
import com.github.tvbox.osc.mobile.ui.theme.ThemeState
import com.github.tvbox.osc.mobile.ui.wallpaper.hasValidWallpaper
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** 设置页：大标题 + 分组列表（内容源 / 播放 / 个性化 / 服务与存储 / 其他） */
@Composable
fun SettingsScreen(
    onEditApi: () -> Unit,
    onLiveConfig: () -> Unit = {},
    onAbout: () -> Unit,
    onTmdbConfig: () -> Unit = {},
    onExtensionEntry: (com.github.tvbox.osc.mobile.extension.SettingsEntry) -> Unit = {},
    onWallpaperSetting: () -> Unit = {},
    onShortDramaSources: () -> Unit = {},
    onThemeSetting: () -> Unit = {},
    onRfwTheme: () -> Unit = {},
    onNavigationSetting: () -> Unit = {},
    onDanmakuStyleSetting: () -> Unit = {},
    onPlaybackSetting: () -> Unit = {},
    onChangelog: () -> Unit = {},
    onCacheCleared: () -> Unit = {},
    onCacheManage: () -> Unit = {},
    onLogSettings: () -> Unit = {},
    onPluginManager: () -> Unit = {},
    onBackupSync: () -> Unit = {},
) {
    // 保留已发布的 Composable 参数顺序及默认参数桥接，旧调用方仍可打开顶层设置。
    SettingsScreenWithSearch(
        onSearchPage = { destination, _ ->
            when (destination) {
                Page.ApiList -> onEditApi()
                Page.LiveConfig -> onLiveConfig()
                Page.TmdbConfig, Page.TmdbSourceMatch -> onTmdbConfig()
                Page.ShortDramaSources -> onShortDramaSources()
                Page.ThemeSetting -> onThemeSetting()
                Page.RfwTheme -> onRfwTheme()
                Page.NavigationSetting -> onNavigationSetting()
                Page.DanmakuStyleSetting -> onDanmakuStyleSetting()
                Page.PlaybackSetting, Page.EpisodeRuleSetting -> onPlaybackSetting()
                Page.WallpaperSetting, Page.WallpaperLibrary -> onWallpaperSetting()
                Page.Changelog -> onChangelog()
                Page.CacheManage -> onCacheManage()
                Page.LogSettings -> onLogSettings()
                Page.BackupSync -> onBackupSync()
                else -> Unit
            }
        },
        onExtensionSearch = { entry, _ -> onExtensionEntry(entry) },
        onEditApi = onEditApi, onLiveConfig = onLiveConfig, onAbout = onAbout, onTmdbConfig = onTmdbConfig,
        onExtensionEntry = onExtensionEntry, onWallpaperSetting = onWallpaperSetting,
        onShortDramaSources = onShortDramaSources, onThemeSetting = onThemeSetting, onRfwTheme = onRfwTheme,
        onNavigationSetting = onNavigationSetting, onDanmakuStyleSetting = onDanmakuStyleSetting,
        onPlaybackSetting = onPlaybackSetting, onChangelog = onChangelog, onCacheCleared = onCacheCleared,
        onCacheManage = onCacheManage, onLogSettings = onLogSettings, onPluginManager = onPluginManager,
        onBackupSync = onBackupSync,
    )
}

@Composable
internal fun SettingsScreenWithSearch(
    onSearchPage: (Page, SettingsSearchLocation?) -> Unit,
    onExtensionSearch: (com.github.tvbox.osc.mobile.extension.SettingsEntry, SettingsSearchLocation?) -> Unit,
    onEditApi: () -> Unit,
    onLiveConfig: () -> Unit = {},
    onAbout: () -> Unit,
    onTmdbConfig: () -> Unit = {},
    onExtensionEntry: (com.github.tvbox.osc.mobile.extension.SettingsEntry) -> Unit = {},
    onWallpaperSetting: () -> Unit = {},
    onShortDramaSources: () -> Unit = {},
    onThemeSetting: () -> Unit = {},
    onRfwTheme: () -> Unit = {},
    onNavigationSetting: () -> Unit = {},
    onDanmakuStyleSetting: () -> Unit = {},
    onPlaybackSetting: () -> Unit = {},
    onChangelog: () -> Unit = {},
    onCacheCleared: () -> Unit = {},
    onCacheManage: () -> Unit = {},
    onLogSettings: () -> Unit = {},
    onPluginManager: () -> Unit = {},
    onBackupSync: () -> Unit = {},
) {
    // 首页DIY 的主题文件读取与解析提前在后台做掉，第一次点进去不用现场解析十几套主题
    val rfwPrewarmContext = androidx.compose.ui.platform.LocalContext.current
    androidx.compose.runtime.LaunchedEffect(Unit) {
        kotlinx.coroutines.delay(600)
        com.github.tvbox.osc.mobile.ui.home.rfw.RfwThemeStore.prewarm(rfwPrewarmContext)
    }
    val context = LocalContext.current
    val themeConfig by ThemeState.config.collectAsStateWithLifecycle()
    // 从弹幕外观页返回时设置页重新组合，读一次当前快照版本刷新副标题
    val danmakuStyleVersion = com.github.tvbox.osc.player.danmu.DanmuStyle.current().version
    val wallpaperState by com.github.tvbox.osc.mobile.ui.wallpaper.WallpaperStore.state
        .collectAsStateWithLifecycle()
    var cacheSize by remember { mutableStateOf<String?>(null) }
    var showDisclaimer by remember { mutableStateOf(false) }
    val tmdbConfigured = remember { com.github.tvbox.osc.mobile.tmdb.TmdbApi.isConfigured }
    var installedPluginCount by remember { mutableStateOf<Int?>(null) }

    LaunchedEffect(Unit) {
        // 和「存储与缓存」页同一份统计（同样的目录归类、同样的单位换算），两边数字对得上
        cacheSize = runCatching {
            formatBytes(com.github.tvbox.osc.mobile.cache.CacheCenter.scan(context).total)
        }.getOrNull()
        installedPluginCount = withContext(Dispatchers.IO) {
            com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.installedPlugins(context).size
        }
    }

    // 扩展插件登记的设置项：order < 0 排在该组本体行前面，其余排在后面；
    // 不认识的分组标题各自成组，放在「其他」前面
    val extensionEntries = remember { com.github.tvbox.osc.mobile.extension.MobileExtensions.registry.settingsEntries }
    val knownGroups = setOf("内容源", "播放", "个性化", "服务与存储", "其他")
    fun extensionRows(group: String, before: Boolean) = extensionEntries.filter { it.group == group && (it.order < 0) == before }
    /** 本体最后一行后面还有扩展行时，它要画分隔线 */
    fun hasTrailing(group: String) = extensionRows(group, before = false).isNotEmpty()
    @Composable
    fun ExtensionRows(group: String, before: Boolean) {
        val entries = extensionRows(group, before)
        entries.forEachIndexed { index, entry ->
            SettingsRow(
                icon = entry.icon,
                iconColor = entry.iconColor,
                title = entry.title,
                value = entry.value(),
                onClick = { onExtensionEntry(entry) },
                divider = before || index < entries.lastIndex,
            )
        }
    }

    SettingsMenuContent(
        showDisclaimer = showDisclaimer,
        extensionEntries = extensionEntries,
        actions = SettingsSearchActions(
            onSearchPage, onExtensionSearch, onExtensionEntry, onPluginManager, onAbout,
            onDisclaimer = { showDisclaimer = true },
        ),
    ) { twoColumns ->
        val contentGroups: @Composable () -> Unit = {
            SettingsGroup("内容源") {
                ExtensionRows("内容源", before = true)
                SettingsRow(icon = Icons.Rounded.Link, iconColor = SettingsTint.Blue, title = "接口配置", onClick = onEditApi)
                SettingsRow(icon = Icons.Rounded.LiveTv, iconColor = SettingsTint.Red, title = "直播配置", onClick = onLiveConfig)
                SettingsRow(icon = Icons.Rounded.VideoLibrary, iconColor = SettingsTint.Orange, title = "短剧源归类", onClick = onShortDramaSources)
                SettingsRow(icon = Icons.Rounded.Movie, iconColor = SettingsTint.Teal, title = "TMDB 配置",
                    value = if (tmdbConfigured) "已配置" else "未配置",
                    onClick = onTmdbConfig,
                    divider = hasTrailing("内容源"),
                )
                ExtensionRows("内容源", before = false)
            }

            SettingsGroup("播放") {
                ExtensionRows("播放", before = true)
                SettingsRow(icon = Icons.Rounded.SmartDisplay, iconColor = SettingsTint.Green, title = "播放设置", value = playbackSubtitle(), onClick = onPlaybackSetting)
                SettingsRow(icon = Icons.Rounded.Subtitles, iconColor = SettingsTint.Pink, title = "弹幕外观",
                    value = remember(danmakuStyleVersion) { com.github.tvbox.osc.mobile.ui.danmaku.danmakuStyleSubtitle() },
                    onClick = onDanmakuStyleSetting,
                    divider = hasTrailing("播放"),
                )
                ExtensionRows("播放", before = false)
            }
        }
        val otherGroups: @Composable () -> Unit = {
            SettingsGroup("个性化") {
                ExtensionRows("个性化", before = true)
                SettingsRow(icon = Icons.Rounded.Palette, iconColor = SettingsTint.Purple, title = "主题与外观", value = themeSubtitle(themeConfig), onClick = onThemeSetting)
                SettingsRow(icon = Icons.Rounded.DashboardCustomize, iconColor = SettingsTint.Pink, title = "首页DIY",
                    onClick = onRfwTheme,
                )
                SettingsRow(icon = Icons.Rounded.ViewWeek, iconColor = SettingsTint.Teal, title = "底部导航栏",
                    value = if (themeConfig.navigation.enabled) {
                        "${themeConfig.navigation.layout.label} · ${themeConfig.navigation.material.label}"
                    } else {
                        "跟随主题"
                    },
                    onClick = onNavigationSetting,
                )
                SettingsRow(icon = Icons.Rounded.Wallpaper, iconColor = SettingsTint.Indigo, title = "壁纸背景", value = wallpaperSubtitle(wallpaperState), onClick = onWallpaperSetting,
                    divider = hasTrailing("个性化"),
                )
                ExtensionRows("个性化", before = false)
            }

            SettingsGroup("服务与存储") {
                ExtensionRows("服务与存储", before = true)
                SettingsRow(icon = Icons.Rounded.Backup, iconColor = SettingsTint.Blue, title = "备份与同步",
                    value = "本地备份 · WebDAV", onClick = onBackupSync)
                SettingsRow(icon = Icons.Rounded.CleaningServices, iconColor = SettingsTint.Teal, title = "存储与缓存",
                    value = cacheSize ?: "计算中…",
                    onClick = onCacheManage,
                )
                SettingsRow(icon = Icons.Rounded.BugReport, iconColor = SettingsTint.Red, title = "日志与诊断",
                    value = "崩溃日志 · 问题排查",
                    onClick = onLogSettings,
                    divider = hasTrailing("服务与存储"),
                )
                ExtensionRows("服务与存储", before = false)
            }

            extensionEntries.map { it.group }.distinct().filter { it !in knownGroups }.forEach { group ->
                SettingsGroup(group) {
                    val entries = extensionEntries.filter { it.group == group }
                    entries.forEachIndexed { index, entry ->
                        SettingsRow(
                            icon = entry.icon,
                            iconColor = entry.iconColor,
                            title = entry.title,
                            value = entry.value(),
                            onClick = { onExtensionEntry(entry) },
                            divider = index < entries.lastIndex,
                        )
                    }
                }
            }
        }
        val tailGroups: @Composable () -> Unit = {
            SettingsGroup("其他") {
                ExtensionRows("其他", before = true)
                SettingsRow(icon = Icons.Rounded.Tune, iconColor = SettingsTint.Green, title = "插件管理",
                    value = installedPluginCount?.let { "$it 个已安装 · 独立更新" } ?: "读取中…",
                    onClick = onPluginManager,
                )
                SettingsRow(icon = Icons.Rounded.History, iconColor = SettingsTint.Cyan, title = "更新日志",
                    value = "v${versionName(context)}",
                    onClick = onChangelog,
                )
                SettingsRow(icon = Icons.Rounded.Gavel, iconColor = SettingsTint.Brown, title = "免责声明", onClick = { showDisclaimer = true })
                SettingsRow(icon = Icons.Rounded.Info, iconColor = SettingsTint.Blue, title = "关于 Kino",
                    value = "v${versionName(context)}",
                    onClick = onAbout,
                    divider = hasTrailing("其他"),
                )
                ExtensionRows("其他", before = false)
            }
        }

        if (twoColumns) {
            // 右栏本来就比左栏长，「其他」挪到左边，两栏高度差不多
            Row(horizontalArrangement = Arrangement.spacedBy(20.dp)) {
                Column(Modifier.weight(1f)) {
                    contentGroups()
                    tailGroups()
                }
                Column(Modifier.weight(1f)) { otherGroups() }
            }
        } else {
            contentGroups()
            otherGroups()
            tailGroups()
        }
    }

    if (showDisclaimer) {
        DisclaimerDialog(onDismiss = { showDisclaimer = false })
    }
}

@Composable
private fun SettingsMenuContent(
    showDisclaimer: Boolean,
    extensionEntries: List<SettingsEntry>,
    actions: SettingsSearchActions,
    menu: @Composable (twoColumns: Boolean) -> Unit,
) {
    var searchQuery by rememberSaveable { mutableStateOf<String?>(null) }
    val focusManager = LocalFocusManager.current
    val keyboard = LocalSoftwareKeyboardController.current
    val closeSearch: () -> Unit = {
        focusManager.clearFocus()
        keyboard?.hide()
        searchQuery = null
    }
    val twoColumns = com.github.tvbox.osc.mobile.ui.adaptive.windowLayout().widthDp >= 720
    val settingsScroll = rememberScrollState()
    com.github.tvbox.osc.mobile.ui.adaptive.NavigationScrollToTop(settingsScroll)
    BackHandler(enabled = searchQuery != null && !showDisclaimer, onBack = closeSearch)
    val bottomPadding = com.github.tvbox.osc.mobile.ui.adaptive.bottomNavClearance(
        132.dp + WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding(),
    )
    Column(
        Modifier
            .fillMaxSize()
            .statusBarsPadding()
            .tabContentPadding()
            .imePadding()
            .then(if (twoColumns) Modifier else Modifier.readableWidth()),
    ) {
        SettingsSearchHeader(searchQuery, onQueryChange = { searchQuery = it }, onClose = closeSearch)
        val query = searchQuery.orEmpty()
        val entries = rememberSettingsSearchEntries(query, extensionEntries, actions)
        if (entries != null) {
            SettingsSearchResults(
                query, entries,
                Modifier.weight(1f).readableWidth().padding(horizontal = 16.dp),
                bottomPadding = bottomPadding,
            )
        } else {
            Column(
                Modifier.weight(1f)
                    .verticalScroll(settingsScroll)
                    .padding(start = 16.dp, top = 8.dp, end = 16.dp, bottom = bottomPadding),
            ) { menu(twoColumns) }
        }
    }
}

@Composable
internal fun rememberSettingsSearchEntries(
    query: String,
    extensionEntries: List<SettingsEntry>,
    actions: SettingsSearchActions,
): List<SettingsSearchResult>? {
    if (query.isBlank()) return null
    val mpvAvailable = remember { CapabilityBootstrap.hasCapability("mpv") }
    val mpvDolbyAvailable = remember(mpvAvailable) { mpvAvailable && KinoMpvBridge.supportsDolbyVisionSettings() }
    val mpvAdvancedAvailable = remember(mpvAvailable) { mpvAvailable && KinoMpvBridge.supportsAdvancedOutput() }
    // 扩展可在同一个入口上更新搜索链接。快照只含静态元数据，不读取右侧动态值。
    val links = extensionEntries.map { it.searchLinks.toList() }
    return remember(extensionEntries, links, mpvAvailable, mpvDolbyAvailable, mpvAdvancedAvailable, actions) {
        actions.buildEntries(extensionEntries, mpvAvailable, mpvDolbyAvailable, mpvAdvancedAvailable)
    }
}

internal data class SettingsSearchActions(
    val onSearchPage: (Page, SettingsSearchLocation?) -> Unit,
    val onExtensionSearch: (SettingsEntry, SettingsSearchLocation?) -> Unit,
    val onExtensionEntry: (SettingsEntry) -> Unit,
    val onPluginManager: () -> Unit,
    val onAbout: () -> Unit,
    val onDisclaimer: () -> Unit,
) {
    fun buildEntries(
        extensionEntries: List<SettingsEntry>,
        mpvAvailable: Boolean,
        mpvDolbyAvailable: Boolean,
        mpvAdvancedAvailable: Boolean,
    ): List<SettingsSearchResult> = buildList {
        val hiddenOptions = when {
            !mpvAvailable -> mpvOptionTitles
            !mpvDolbyAvailable -> mpvDolbyOptionTitles + mpvAdvancedOptionTitles
            !mpvAdvancedAvailable -> mpvAdvancedOptionTitles
            else -> emptySet()
        }
        fun page(title: String, group: String, icon: ImageVector, tint: Color, destination: Page, keywords: String = "") {
            add(SettingsSearchResult(title, group, keywords, icon, tint) { onSearchPage(destination, SettingsSearchLocation(title)) })
            settingsSearchLinks[destination].orEmpty().forEach { link ->
                if (link.title in hiddenOptions) return@forEach
                val path = "$group › $title" + (link.path?.let { " › $it" } ?: "")
                add(SettingsSearchResult(link.title, path, link.keywords, icon, tint) {
                    onSearchPage(link.page ?: destination, link.location)
                })
            }
        }
        page("接口配置", "内容源", Icons.Rounded.Link, SettingsTint.Blue, Page.ApiList, "接口 站源 API 订阅")
        page("直播配置", "内容源", Icons.Rounded.LiveTv, SettingsTint.Red, Page.LiveConfig, "直播源 IPTV m3u")
        page("短剧源归类", "内容源", Icons.Rounded.VideoLibrary, SettingsTint.Orange, Page.ShortDramaSources, "短剧 分类 手动归类")
        page("TMDB 配置", "内容源", Icons.Rounded.Movie, SettingsTint.Teal, Page.TmdbConfig, "电影 电视剧 元数据 刮削")
        page("播放设置", "播放", Icons.Rounded.SmartDisplay, SettingsTint.Green, Page.PlaybackSetting, "播放器 解码 缓冲")
        page("弹幕外观", "播放", Icons.Rounded.Subtitles, SettingsTint.Pink, Page.DanmakuStyleSetting, "弹幕 字体 颜色 特效")
        page("主题与外观", "个性化", Icons.Rounded.Palette, SettingsTint.Purple, Page.ThemeSetting, "界面 皮肤 主题")
        page("首页DIY", "个性化", Icons.Rounded.DashboardCustomize, SettingsTint.Pink, Page.RfwTheme, "首页布局 首页主题")
        page("底部导航栏", "个性化", Icons.Rounded.ViewWeek, SettingsTint.Teal, Page.NavigationSetting, "底栏 侧栏 标签栏 tab")
        page("壁纸背景", "个性化", Icons.Rounded.Wallpaper, SettingsTint.Indigo, Page.WallpaperSetting, "背景图片 渐变")
        page("备份与同步", "服务与存储", Icons.Rounded.Backup, SettingsTint.Blue, Page.BackupSync, "本地备份 WebDAV 恢复")
        page("存储与缓存", "服务与存储", Icons.Rounded.CleaningServices, SettingsTint.Teal, Page.CacheManage, "空间 清理 缓存")
        page("日志与诊断", "服务与存储", Icons.Rounded.BugReport, SettingsTint.Red, Page.LogSettings, "崩溃日志 问题排查")
        page("更新日志", "其他", Icons.Rounded.History, SettingsTint.Cyan, Page.Changelog, "版本记录 版本历史")
        add(SettingsSearchResult("插件管理", "其他", "安装插件 更新插件 卸载插件 插件市场", Icons.Rounded.Tune, SettingsTint.Green, onPluginManager))
        add(SettingsSearchResult("免责声明", "其他", icon = Icons.Rounded.Gavel, iconColor = SettingsTint.Brown, open = onDisclaimer))
        add(SettingsSearchResult("关于 Kino", "其他", "Koreplay 版本号 官网 反馈 许可 开源协议", Icons.Rounded.Info, SettingsTint.Blue, onAbout))
        extensionEntries.forEach { entry ->
            val aliases = entry.searchLinks.filter { it.title == entry.title }.joinToString(" ") { it.keywords }
            add(SettingsSearchResult(entry.title, entry.group, aliases, entry.icon, entry.iconColor) { onExtensionEntry(entry) })
            entry.searchLinks.filter { it.title != entry.title }.forEach { link ->
                add(SettingsSearchResult(link.title, "${entry.group} › ${entry.title}", link.keywords, entry.icon, entry.iconColor) {
                    onExtensionSearch(entry, SettingsSearchLocation(link.anchor, link.section))
                })
            }
        }
    }
}

/** 壁纸入口副标题：已启用 · 类型 / 未启用 */
private fun wallpaperSubtitle(
    state: com.github.tvbox.osc.mobile.ui.wallpaper.WallpaperState,
): String =
    if (state.enabled && state.hasValidWallpaper) "已启用 · ${state.type.label}" else "未启用"

private fun versionName(context: Context): String = runCatching {
    context.packageManager.getPackageInfo(context.packageName, 0).versionName.orEmpty()
}.getOrDefault("")
