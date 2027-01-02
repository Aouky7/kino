package com.github.tvbox.osc.mobile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/** 纯 JVM 测试：磁盘缓存稳定键与海报尺寸档换算。 */
class PosterUrlKeyTest {

    @Test
    fun stableKeyStripsSignatureButKeepsProcessingDirectives() {
        val a = "https://cdn.example.com/poster/a.jpg?imageView2/2/w/400&sign=s1&t=100"
        val b = "https://cdn.example.com/poster/a.jpg?imageView2/2/w/400&sign=s2&t=200"
        assertEquals("https://cdn.example.com/poster/a.jpg?imageView2/2/w/400", StableImageKeys.stableKey(a))
        assertEquals(StableImageKeys.stableKey(a), StableImageKeys.stableKey(b))
    }

    @Test
    fun stableKeyHandlesVolatileOnlyParamsAndFragments() {
        assertEquals(
            "https://cdn.example.com/a.webp",
            StableImageKeys.stableKey("https://cdn.example.com/a.webp?token=abc&t=1"),
        )
        assertEquals(
            "https://cdn.example.com/a.jpg?w=300",
            StableImageKeys.stableKey("https://cdn.example.com/a.jpg?t=9&w=300#frag"),
        )
    }

    @Test
    fun stableKeyReturnsNullWhenNothingVolatileOrNotImage() {
        assertNull(StableImageKeys.stableKey("https://cdn.example.com/a.jpg"))
        assertNull(StableImageKeys.stableKey("https://cdn.example.com/a.jpg?w=300&h=400"))
        assertNull(StableImageKeys.stableKey("https://api.example.com/pic.php?t=1&id=2"))
        assertNull(StableImageKeys.stableKey("file:///sdcard/a.jpg?t=1"))
        assertNull(StableImageKeys.stableKey("data:image/jpeg;base64,abcd"))
    }

    @Test
    fun posterUrlSupportsWiderSizeSegmentsOnAllowedHosts() {
        val base = "https://image.tmdb.org/t/p"
        assertEquals("$base/w342/a.jpg", PosterNetworkClient.posterUrl("$base/w1280/a.jpg", 300, 450))
        assertEquals("$base/w342/a.jpg", PosterNetworkClient.posterUrl("$base/original/a.jpg", 300, 450))
        assertEquals("$base/w780/a.jpg", PosterNetworkClient.posterUrl("$base/w1280/a.jpg", 600, 900))
        // 不放大已有更小图
        assertEquals("$base/w185/a.jpg", PosterNetworkClient.posterUrl("$base/w185/a.jpg", 300, 450))
        // 镜像域同样支持
        assertEquals(
            "https://images.tmdb.org/t/p/w342/a.jpg",
            PosterNetworkClient.posterUrl("https://images.tmdb.org/t/p/w1280/a.jpg", 200, 300),
        )
    }

    @Test
    fun posterUrlLeavesQueriesHeadersForeignHostsAndLandscapeAlone() {
        val base = "https://image.tmdb.org/t/p"
        for (raw in listOf(
            "$base/original/a.jpg?sig=1",
            "$base/w780/a.jpg@Cookie=x",
            "https://other.org/t/p/w780/a.jpg",
        )) {
            assertEquals(raw, PosterNetworkClient.posterUrl(raw, 300, 450))
        }
        assertEquals("$base/w1280/a.jpg", PosterNetworkClient.posterUrl("$base/w1280/a.jpg", 1000, 1200))
        assertEquals("$base/w1280/a.jpg", PosterNetworkClient.posterUrl("$base/w1280/a.jpg", 300, 200))
    }
}
