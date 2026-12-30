package com.github.tvbox.osc.mobile.ui.tmdb

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class TmdbInlineSourceKeyTest {
    @Test fun actualVideoSourceWinsOverResponseOwner() {
        assertEquals("push_fallback", resolvedInlineSourceKey("push_fallback", "push_agent", "push_agent"))
    }

    @Test fun responseSourceWinsWhenVideoSourceIsAbsent() {
        assertEquals("response", resolvedInlineSourceKey(null, "response", "requested"))
        assertEquals("response", resolvedInlineSourceKey(" ", "response", "requested"))
    }

    @Test fun originalReferenceIsTheLastNonblankFallback() {
        assertEquals("requested", resolvedInlineSourceKey(null, "", "requested"))
        assertNull(resolvedInlineSourceKey(null, " ", ""))
        assertNull(resolvedInlineSourceKey(null, null, null))
    }

    @Test fun playbackFallbackDoesNotMutateTheBindingOwner() {
        val ref = TmdbVodRef("push_agent", "https://push.example/a.mp4", "自定义片名", "manual.jpg")
        val original = TmdbPlaybackBinding.from(42, true, ref)
        assertEquals("push_fallback", resolvedInlineSourceKey("push_fallback", ref.sourceKey, ref.sourceKey))
        assertEquals("push_agent", ref.sourceKey)
        assertEquals(original, TmdbPlaybackBinding.from(42, true, ref))
    }
}
