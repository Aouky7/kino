package com.github.tvbox.osc.mobile.ui.player

import com.github.tvbox.osc.player.TrackInfo
import com.github.tvbox.osc.player.TrackInfoBean
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class KinoMpvInfoTest {
    class FakeMpv {
        private val tracks = TrackInfo().apply {
            addAudio(TrackInfoBean().apply {
                trackId = 1
                renderId = 1
                name = "Audio 1"
                selected = true
            })
            addVideo(TrackInfoBean().apply {
                trackId = 2
                renderId = 2
                name = "Video 1"
                selected = true
            })
        }
        var selected: Pair<Int, Int>? = null
        fun getTrackInfo(): TrackInfo = tracks
        fun getAudioInfo(): String = "源音频：编码：aac；采样率：48000 Hz"
        fun getVideoInfo(): String = "像素格式：yuv420p10；色域：bt.2020"
        fun selectTrack(kind: Int, id: Int) { selected = kind to id }
    }

    class LegacyMpv {
        fun getTrackInfo(): TrackInfo = TrackInfo()
    }

    class Wrapper(private val player: FakeMpv) {
        fun getMediaPlayer(): FakeMpv = player
    }

    @Test fun readsPublishedPluginTracksWithoutRequiringNewMethods() {
        val info = KinoMpvBridge.trackInfo(LegacyMpv())
        assertNotNull(info)
        val audio = info!!.audio
        val video = info.video
        assertTrue(audio.isEmpty())
        assertTrue(video.isEmpty())
        assertNull(KinoMpvBridge.audioInfo(LegacyMpv()))
        assertNull(KinoMpvBridge.videoInfo(LegacyMpv()))
    }

    @Test fun readsTracksAndDiagnosticsFromPlayerOrVideoViewWrapper() {
        val player = FakeMpv()
        val wrapper = Wrapper(player)
        val info = KinoMpvBridge.trackInfo(wrapper)
        assertNotNull(info)
        assertEquals(listOf(1), info!!.audio.map { it.trackId })
        assertEquals(listOf(2), info.video.map { it.trackId })
        assertTrue(info.audio.single().selected)
        assertEquals("源音频：编码：aac；采样率：48000 Hz", KinoMpvBridge.audioInfo(player))
        assertEquals("像素格式：yuv420p10；色域：bt.2020", KinoMpvBridge.videoInfo(wrapper))
    }

    @Test fun selectsMpvTrackByMpvKindAndRejectsUnsupportedKinds() {
        val player = FakeMpv()
        assertTrue(KinoMpvBridge.selectTrack(player, 1, 3))
        assertEquals(1 to 3, player.selected)
        assertFalse(KinoMpvBridge.selectTrack(player, 0, 3))
        assertFalse(KinoMpvBridge.selectTrack(player, 4, 3))
        assertNull(KinoMpvBridge.trackInfo(null))
    }
}
