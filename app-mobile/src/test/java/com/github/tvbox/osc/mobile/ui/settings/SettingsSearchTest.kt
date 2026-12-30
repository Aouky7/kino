package com.github.tvbox.osc.mobile.ui.settings

import com.github.tvbox.osc.mobile.ui.Page
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** 只调用字符串匹配和静态目录，不启动 Composable、Android、Hawk 或插件运行时。 */
class SettingsSearchTest {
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
