package com.github.tvbox.osc.mobile.ui.player

import com.github.tvbox.osc.bean.VodInfo
import com.github.tvbox.osc.mobile.data.DetailInfo
import com.github.tvbox.osc.mobile.data.DetailUiState
import com.github.tvbox.osc.mobile.data.PlayRequest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class PlaybackCompletionTest {
    private fun state(id: String = "vod-1", sourceKey: String = "src-a") = DetailUiState(
        info = DetailInfo(
            id = id,
            tid = "",
            name = "测试剧集",
            pic = "https://img.example/poster.jpg",
            year = 2025,
            area = "",
            type = "",
            remarks = "",
            actor = "",
            director = "",
            content = "",
            sourceKey = sourceKey,
            sourceName = "测试源",
            historyApi = "https://api.example/config",
        ),
    )

    private fun request(id: String = "vod-1", sourceKey: String = "src-a") = PlayRequest(
        title = "测试剧集 · 第1集",
        url = "https://media.example/episode-1.mp4",
        headers = emptyMap(),
        historyApi = "https://api.example/config",
        historyEntry = VodInfo().apply {
            this.id = id
            this.sourceKey = sourceKey
            watchedEpisodeName = "第1集"
            watchedEpisodeIndex = 0
            playIndex = 0
        },
    )

    @Test fun completionFlagAndEpisodeComeFromPlaybackRequest() {
        val completed = state().playbackProgress(request(), position = 5_400, duration = 6_000, completed = true)!!
        assertTrue(completed.completed)
        assertEquals("第1集", completed.episodeName)
        assertEquals(0, completed.episodeIndex)
        assertEquals(5_400L, completed.position)
        assertEquals(6_000L, completed.duration)

        assertFalse(state().playbackProgress(request(), 5_000, 6_000, completed = false)!!.completed)
    }

    @Test fun mismatchedCurrentPageIsNotReportedAsThisPlayback() {
        assertNull(state(id = "vod-2").playbackProgress(request(), 5_400, 6_000, completed = true))
        assertNull(state(sourceKey = "src-b").playbackProgress(request(), 5_400, 6_000, completed = true))
    }
}
