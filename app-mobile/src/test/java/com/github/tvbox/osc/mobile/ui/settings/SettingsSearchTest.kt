package com.github.tvbox.osc.mobile.ui.settings

import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Tune
import com.github.tvbox.osc.mobile.extension.ExtensionSettingsSearchLink
import com.github.tvbox.osc.mobile.extension.SettingsEntry
import com.github.tvbox.osc.mobile.ui.Page
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** 只调用字符串匹配和静态索引，不启动 Composable、Android、Hawk 或插件运行时。 */
class SettingsSearchTest {
    private val actions = SettingsSearchActions(
        onSearchPage = { _, _ -> }, onExtensionSearch = { _, _ -> }, onExtensionEntry = {},
        onPluginManager = {}, onAbout = {}, onDisclaimer = {},
    )

    @Test
    fun exactTitleRanksAheadOfLongerTitlesAndAliases() {
        val entries = listOf(
            SettingsSearchResult("默认内核", "播放设置", "EXO 视频解码") {},
            SettingsSearchResult("EXO 视频解码方式", "播放设置") {},
            SettingsSearchResult("EXO 视频解码", "播放设置") {},
        )

        assertEquals(entries.reversed(), searchSettings("　ｅｘｏ  视频解码　", entries))
    }

    @Test
    fun matchesMultipleTermsAcrossTitlePathAndStaticDescription() {
        val expected = SettingsSearchResult("自动画中画", "设置 › 播放设置", "PiP 悬浮小窗") {}
        val entries = listOf(
            expected,
            SettingsSearchResult("小窗控制按钮", "设置 › 播放设置") {},
            SettingsSearchResult("底部导航栏", "设置 › 个性化", "PiP") {},
        )

        assertEquals(listOf(expected), searchSettings("播放 ｐｉｐ 小窗", entries))
    }

    @Test
    fun blankAndUnknownQueriesHaveNoResults() {
        val entries = listOf(SettingsSearchResult("播放设置", "设置", "缓冲") {})
        assertTrue(searchSettings("找不到的内容", entries).isEmpty())
        assertTrue(searchSettings("　 \t\n", entries).isEmpty())
        assertTrue(searchSettings("播放 不存在", entries).isEmpty())
    }

    @Test
    fun equalRanksKeepCatalogOrder() {
        val entries = listOf(
            SettingsSearchResult("自动画中画", "播放设置", "小窗") {},
            SettingsSearchResult("后台播放", "播放设置", "小窗") {},
        )
        assertEquals(entries, searchSettings("小窗", entries))
    }

    @Test
    fun highlightRangesMatchCaseFullWidthAndOverlappingTerms() {
        assertEquals(listOf(0..2, 6..7), findSearchHighlightRanges("EXO 视频解码", "　ｅｘｏ 解码"))
        assertEquals(listOf(0..5), findSearchHighlightRanges("WebDAV 备份与恢复", "webdav"))
        assertEquals(listOf(0..2, 4..6), findSearchHighlightRanges("MPV MPV", "mpv mp"))
        assertTrue(findSearchHighlightRanges("播放设置", "   ").isEmpty())
    }

    @Test
    fun catalogRoutesNestedPagesAndPanels() {
        val episodeRules = settingsSearchLinks.getValue(Page.PlaybackSetting).single { it.title == "自定义规则" }
        assertEquals(Page.EpisodeRuleSetting, episodeRules.page)
        assertEquals("自定义规则", episodeRules.location?.anchor)

        val iconSize = settingsSearchLinks.getValue(Page.NavigationSetting).single { it.title == "图标大小" }
        assertEquals(NavSection.ICONS.name, iconSize.location?.section)
        assertEquals("图标大小", iconSize.location?.anchor)

        val epg = settingsSearchLinks.getValue(Page.LiveConfig).single { it.title == "节目单 EPG" }
        assertEquals(LiveEditorSearchPanel, epg.location?.section)
        val dav = settingsSearchLinks.getValue(Page.BackupSync).single { it.title == "WebDAV 目录地址" }
        assertEquals(WebDavSearchPanel, dav.location?.section)
    }

    @Test
    fun catalogIncludesKinoMpvAndSharedBufferSettings() {
        val titles = settingsSearchLinks.getValue(Page.PlaybackSetting).map { it.title }.toSet()
        assertTrue("点播缓冲策略" in titles)
        assertTrue(titles.containsAll(setOf(
            "MPV 视频解码", "MPV 渲染器", "MPV 杜比视界输出", "MPV 杜比视界 · Profile 7",
            "MPV 常规视频输出", "MPV 杜比视界转 HDR10+", "MPV 音频解码", "mpv.conf",
        )))
        val direct = settingsSearchLinks.getValue(Page.PlaybackSetting).single { it.title == "MPV 常规视频输出" }
        assertTrue("优先直出" in direct.keywords)
        assertEquals(direct.title, direct.location?.anchor)
    }

    @Test
    fun searchIndexReflectsMpvPluginCapabilitiesWithoutHidingSharedOptions() {
        fun mpvTitles(installed: Boolean, dolby: Boolean, advanced: Boolean): Set<String> {
            val titles = actions.buildEntries(emptyList(), installed, dolby, advanced).map { it.title }.toSet()
            assertTrue("点播缓冲策略" in titles)
            assertTrue("Dolby Vision 输出" in titles)
            return titles.intersect(mpvOptionTitles)
        }

        val basic = setOf("MPV 视频解码", "MPV 渲染器", "mpv.conf")
        assertEquals(emptySet<String>(), mpvTitles(false, false, false))
        assertEquals(basic, mpvTitles(true, false, false))
        assertEquals(basic, mpvTitles(true, false, true))
        assertEquals(basic + mpvDolbyOptionTitles, mpvTitles(true, true, false))
        assertEquals(mpvOptionTitles, mpvTitles(true, true, true))
    }

    @Test
    fun indexedActionsOpenTopLevelNestedPanelAndSpecialDestinations() {
        val opened = mutableListOf<String>()
        val entries = actions.copy(
            onSearchPage = { page, location -> opened += "$page:${location?.anchor}:${location?.section}" },
            onPluginManager = { opened += "plugins" },
            onDisclaimer = { opened += "disclaimer" },
            onAbout = { opened += "about" },
        ).buildEntries(emptyList(), true, true, true)

        assertTrue(opened.isEmpty())
        assertEquals("播放 › 播放设置 › 集号匹配规则", entries.single { it.title == "自定义规则" }.path)
        listOf("播放设置", "自定义规则", "图标大小", "插件管理", "免责声明", "关于 Kino").forEach { title ->
            entries.single { it.title == title }.open()
        }
        assertEquals(listOf(
            "${Page.PlaybackSetting}:播放设置:null", "${Page.EpisodeRuleSetting}:自定义规则:null",
            "${Page.NavigationSetting}:图标大小:${NavSection.ICONS.name}", "plugins", "disclaimer", "about",
        ), opened)
    }

    @Test
    fun extensionAliasesShareOneRowAndPanelLinksUseTheirOwnAnchorsWithoutReadingValues() {
        val extension = SettingsEntry(
            "demo", "扩展", "扩展入口", Icons.Rounded.Tune, SettingsTint.Green,
            value = { error("搜索不得读取用户设置值") }, onClick = { error("索引不应执行插件操作") },
        ).apply {
            searchLinks = listOf(
                ExtensionSettingsSearchLink(title, "别名甲"),
                ExtensionSettingsSearchLink(title, "别名乙"),
                ExtensionSettingsSearchLink("子项", "子项描述", "真实锚点", "面板"),
            )
        }
        val opened = mutableListOf<String>()
        val entries = actions.copy(
            onExtensionEntry = { opened += it.id },
            onExtensionSearch = { entry, location -> opened += "${entry.id}:${location?.anchor}:${location?.section}" },
        ).buildEntries(listOf(extension), false, false, false)

        assertEquals(1, entries.count { it.title == extension.title })
        assertTrue(opened.isEmpty())
        searchSettings("别名甲 别名乙", entries).single().open()
        val nested = searchSettings("子项描述", entries).single()
        assertEquals("扩展 › 扩展入口", nested.path)
        nested.open()
        assertEquals(listOf("demo", "demo:真实锚点:面板"), opened)
    }

    @Test
    fun catalogExcludesUnavailableAndUnrequestedFeatures() {
        val titles = settingsSearchLinks.values.flatten().map { it.title }.toSet()
        listOf("小说", "漫画", "听书", "VPM", "AI 字幕", "站源健康排序", "清除站源健康数据",
            "播放失败自动换源", "自动换源等待时间", "恢复已删除的自定义站源", "跨站源共享播放记录",
            "网盘链接有效性检测", "跨区域小窗").forEach { unavailable ->
            assertFalse("Unexpected catalog item: $unavailable", titles.any { unavailable in it })
        }
        settingsSearchLinks.values.forEach { links ->
            assertEquals(links.size, links.map { it.title }.distinct().size)
        }
        assertFalse("匹配失败提示" in titles)
        val sourceMatch = settingsSearchLinks.getValue(Page.TmdbConfig).single { it.title == "站源匹配管理" }
        assertTrue("匹配失败提示" in sourceMatch.keywords)
    }
}
