package com.github.tvbox.osc.mobile.ui

import com.github.tvbox.osc.mobile.data.VodItem
import com.github.tvbox.osc.mobile.data.isGenericPushTitle
import com.github.tvbox.osc.mobile.data.mergeFavoriteTmdbMetadata
import com.github.tvbox.osc.mobile.data.resolveVodDisplayName
import java.util.Locale
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class FavoriteTmdbRoutingTest {
    private fun sampleItem(id: String = "vod-1001", sourceKey: String = "src_a") = VodItem(
        id = id,
        name = "测试剧集",
        pic = "",
        note = "",
        year = 2025,
        type = "电视剧",
        area = "中国大陆",
        sourceKey = sourceKey,
        tag = "",
    )

    @Test fun resolvesTmdbWhenEnabledForNormalFavorite() {
        assertTrue(
            shouldResolveFavoriteTmdb(
                item = sampleItem(),
                tmdbConfigured = true,
                integrationEnabled = true,
                sourceMatchEnabled = true,
                isPushSource = false,
            ),
        )
    }

    @Test fun skipsTmdbWhenDisabledOrInvalidId() {
        assertFalse(shouldResolveFavoriteTmdb(sampleItem(), false, true, true, false))
        assertFalse(shouldResolveFavoriteTmdb(sampleItem(), true, false, true, false))
        assertFalse(shouldResolveFavoriteTmdb(sampleItem(), true, true, false, false))
        assertFalse(shouldResolveFavoriteTmdb(sampleItem().copy(name = "推送播放"), true, true, true, true))
        assertFalse(shouldResolveFavoriteTmdb(sampleItem(id = ""), true, true, true, false))
        assertFalse(shouldResolveFavoriteTmdb(sampleItem(id = "msearch:abc"), true, true, true, false))
    }

    @Test fun pushFavoritesChooseSavedMatchRealTitleOrManualPrompt() {
        val generic = sampleItem("https://push.example/video", "push_agent").copy(name = "推送播放")
        for (title in listOf("推送播放", "", "https://push.example/video")) {
            assertEquals(FavoriteTmdbRoute.PromptPushSearch,
                favoriteTmdbRoute(generic.copy(name = title), true, true, true, true))
            assertEquals(FavoriteTmdbRoute.OpenVod,
                favoriteTmdbRoute(generic.copy(name = title), true, true, true, true, allowMatchPrompt = false))
            assertEquals(FavoriteTmdbRoute.Resolve,
                favoriteTmdbRoute(generic.copy(name = title), true, true, true, true, hasSavedMatch = true, allowMatchPrompt = false))
        }
        assertEquals(FavoriteTmdbRoute.Resolve,
            favoriteTmdbRoute(generic.copy(name = "自定义真实片名"), true, true, true, true))
        assertTrue(shouldResolveFavoriteTmdb(generic.copy(name = "自定义真实片名"), true, true, true, true))
    }

    @Test fun configurationAndInvalidIdsOverrideEvenASavedPushMatch() {
        val push = sampleItem().copy(name = "推送播放")
        for (flags in listOf(Triple(false, true, true), Triple(true, false, true), Triple(true, true, false))) {
            assertEquals(FavoriteTmdbRoute.OpenVod,
                favoriteTmdbRoute(push, flags.first, flags.second, flags.third, true, hasSavedMatch = true))
        }
        for (id in listOf("", " ", "msearch:test")) {
            assertEquals(FavoriteTmdbRoute.OpenVod,
                favoriteTmdbRoute(push.copy(id = id), true, true, true, true, hasSavedMatch = true))
        }
    }

    @Test fun genericPushTitlesIncludeLinksButNotRealTitlesInAnyLocale() {
        val previous = Locale.getDefault()
        try {
            Locale.setDefault(Locale.forLanguageTag("tr-TR"))
            for (title in listOf(null, "", " \n", "推送", "推送播放", "HTTPS://push.example/a", "FILE:///video.mp4",
                "push://https://push.example/a", "magnet:?xt=test", "ed2k://test", "thunder://test", "content://test")) {
                assertTrue("Expected generic: $title", isGenericPushTitle(title))
            }
            assertFalse(isGenericPushTitle("推送侠"))
            assertFalse(isGenericPushTitle("自定义真实片名"))
        } finally {
            Locale.setDefault(previous)
        }
    }

    @Test fun pushDisplayNamePreservesCustomTitleAgainstPlaceholderOnly() {
        for (remote in listOf(null, "", "推送播放", "https://push.example/a")) {
            assertEquals("自定义片名", resolveVodDisplayName(remote, " 自定义片名 ", true))
        }
        assertEquals("真实站源名", resolveVodDisplayName("真实站源名", "自定义片名", true))
        assertEquals("推送播放", resolveVodDisplayName("推送播放", "自定义片名", false))
        assertEquals("推送播放", resolveVodDisplayName("推送播放", "推送播放", true))
    }

    @Test fun firstMatchFillsOnlyPlaceholderTitleAndEmptyPoster() {
        assertEquals("新片名" to "new.jpg", mergeFavoriteTmdbMetadata("推送播放", "", "新片名", "new.jpg"))
        assertEquals("自定义片名" to "new.jpg", mergeFavoriteTmdbMetadata("自定义片名", "", "新片名", "new.jpg"))
        assertEquals("自定义片名" to "source.jpg", mergeFavoriteTmdbMetadata("自定义片名", "source.jpg", "新片名", "new.jpg"))
        assertEquals("自定义片名" to "manual.jpg", mergeFavoriteTmdbMetadata("自定义片名", "manual.jpg", "新片名", "new.jpg"))
    }

    @Test fun rematchUpdatesOldAutomaticValuesButPreservesCustomValues() {
        assertEquals("新片名" to "new.jpg",
            mergeFavoriteTmdbMetadata("旧片名", "old.jpg", "新片名", "new.jpg", "旧片名", "old.jpg"))
        assertEquals("自定义片名" to "new.jpg",
            mergeFavoriteTmdbMetadata("自定义片名", "old.jpg", "新片名", "new.jpg", "旧片名", "old.jpg"))
        assertEquals("自定义片名" to "manual.jpg",
            mergeFavoriteTmdbMetadata("自定义片名", "manual.jpg", "新片名", "new.jpg", "旧片名", "old.jpg"))
    }

    @Test fun incompleteMatchNeverErasesExistingMetadata() {
        assertEquals("旧片名" to "old.jpg", mergeFavoriteTmdbMetadata("旧片名", "old.jpg", null, " ", "旧片名", "old.jpg"))
        assertEquals("" to "", mergeFavoriteTmdbMetadata(null, null, null, null))
    }
}
