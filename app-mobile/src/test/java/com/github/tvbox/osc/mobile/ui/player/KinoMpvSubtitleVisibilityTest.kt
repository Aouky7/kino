package com.github.tvbox.osc.mobile.ui.player

import org.junit.Assert.*
import org.junit.Test

class KinoMpvSubtitleVisibilityTest {
    class NativeSubtitles {
        val primaryId = 2
        val secondaryId = 7
        var visible = true
        fun setSubtitleEnabled(enabled: Boolean) { visible = enabled }
    }

    class Wrapper(private val player: NativeSubtitles) {
        fun getMediaPlayer() = player
    }

    class FailingPlugin {
        fun setSubtitleEnabled(enabled: Boolean) { error("Unsupported: $enabled") }
    }

    @Test fun importedTextHidesBothSlotsWithoutChangingSelectedIdsAndCanRestore() {
        val player = NativeSubtitles()
        assertTrue(KinoMpvBridge.setSubtitleEnabled(player, false))
        assertFalse(player.visible)
        assertEquals(2, player.primaryId)
        assertEquals(7, player.secondaryId)
        assertTrue(KinoMpvBridge.setSubtitleEnabled(player, true))
        assertTrue(player.visible)
        assertEquals(2, player.primaryId)
        assertEquals(7, player.secondaryId)
    }

    @Test fun supportsTheSamePlayerWrapperAsExistingTrackSelection() {
        val player = NativeSubtitles()
        assertTrue(KinoMpvBridge.setSubtitleEnabled(Wrapper(player), false))
        assertFalse(player.visible)
        assertTrue(KinoMpvBridge.setSubtitleEnabled(Wrapper(player), true))
        assertTrue(player.visible)
    }

    @Test fun oldMissingAndFailingPluginMethodsStayOptional() {
        assertFalse(KinoMpvBridge.setSubtitleEnabled(null, false))
        assertFalse(KinoMpvBridge.setSubtitleEnabled(Any(), false))
        assertFalse(KinoMpvBridge.setSubtitleEnabled(FailingPlugin(), false))
    }
}
