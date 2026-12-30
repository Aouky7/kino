package com.github.tvbox.osc.mobile.data

import com.github.tvbox.osc.bean.Movie
import org.junit.Assert.assertEquals
import org.junit.Test

class PlaybackHistoryInfoTest {
    @Test fun pushHistoryUsesCustomNameAndActualSource() {
        val video = Movie.Video().apply { name = "推送播放" }
        val info = playbackHistoryInfo(video, "push_fallback", "push-id", "自定义片名", "manual.jpg", true)
        assertEquals("自定义片名", info.name)
        assertEquals("push_fallback", info.sourceKey)
        assertEquals("push-id", info.id)
        assertEquals("manual.jpg", info.pic)
    }

    @Test fun oldOverloadKeepsOrdinarySourceTitle() {
        val video = Movie.Video().apply { name = "站源片名"; pic = "source.jpg"; id = "source-id" }
        val info = playbackHistoryInfo(video, "site", "fallback-id", "收藏片名", "manual.jpg")
        assertEquals("站源片名", info.name)
        assertEquals("source-id", info.id)
        assertEquals("source.jpg", info.pic)
    }

    @Test fun emptyMetadataRetainsFallbackWithoutChangingOriginalVideo() {
        val video = Movie.Video()
        val info = playbackHistoryInfo(video, "site", "fallback-id", "收藏片名", "fallback.jpg")
        assertEquals("收藏片名", info.name)
        assertEquals("fallback-id", info.id)
        assertEquals("fallback.jpg", info.pic)
        assertEquals(null, video.name)
    }
}
