package com.github.tvbox.osc.mobile

import com.github.tvbox.osc.mobile.data.VodItem
import com.github.tvbox.osc.mobile.data.live.liveUrlHasExpiryParam
import com.github.tvbox.osc.mobile.data.live.shouldRefreshLiveUrls
import com.github.tvbox.osc.mobile.ui.player.BackgroundServiceStateMachine
import com.github.tvbox.osc.mobile.ui.player.PlaybackNotificationSignature
import com.github.tvbox.osc.mobile.ui.player.shouldRebuildMediaNotification
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class BackgroundRestoreFixesTest {

    @Test
    fun promoteFailureClearsActiveTargetAndPendingFlags() {
        val sm = BackgroundServiceStateMachine()
        sm.onServiceCreated()
        assertEquals(BackgroundServiceStateMachine.StartDecision.START_FOREGROUND_SERVICE, sm.onEnable())
        assertTrue(sm.pendingForegroundStart)
        assertTrue(sm.hasActiveTarget)

        sm.onPromoteFailed()

        assertFalse(sm.inForeground)
        assertFalse(sm.pendingForegroundStart)
        assertFalse(sm.hasActiveTarget)
        assertTrue(sm.canStopNow(forceStop = true))
        assertTrue(sm.shouldStopAfterCommand(isStopAction = false))
    }

    @Test
    fun explicitStopPlaybackClearsPendingStartUnlikeUserToggleDisable() {
        val toggleOff = BackgroundServiceStateMachine()
        toggleOff.onServiceCreated()
        toggleOff.onEnable()
        // 用户主动关后台开关（onDisable）在 pending 时只推迟停止；划通知 STOP 则立即取消本次播放。
        assertEquals(BackgroundServiceStateMachine.DisableDecision.DEFER_UNTIL_STARTED, toggleOff.onDisable())

        val stop = BackgroundServiceStateMachine()
        stop.onServiceCreated()
        stop.onEnable()
        assertEquals(BackgroundServiceStateMachine.DisableDecision.STOP_RUNNING, stop.onStopPlayback())
        assertFalse(stop.pendingForegroundStart)
        assertFalse(stop.hasActiveTarget)
        assertTrue(stop.canStopNow(forceStop = true))
        assertTrue(stop.shouldStopAfterCommand(isStopAction = false))
        assertTrue(stop.shouldStopAfterCommand(isStopAction = true))
    }

    @Test
    fun mediaNotificationRebuildOnlyOnStateOrQueueChangeOrForce() {
        val base = PlaybackNotificationSignature(
            title = "剧名 · 第1集",
            playing = true,
            duration = 120_000L,
            speed = 1f,
            actions = 1L or 2L,
        )
        assertTrue(shouldRebuildMediaNotification(null, base, force = false))
        assertFalse(shouldRebuildMediaNotification(base, base.copy(), force = false))
        assertTrue(shouldRebuildMediaNotification(base, base, force = true))
        assertTrue(shouldRebuildMediaNotification(base, base.copy(playing = false, speed = 0f), force = false))
        assertTrue(shouldRebuildMediaNotification(base, base.copy(title = "剧名 · 第2集"), force = false))
        assertTrue(shouldRebuildMediaNotification(base, base.copy(actions = base.actions or 4L), force = false))
        assertTrue(shouldRebuildMediaNotification(base, base.copy(speed = 0f), force = false))
    }

    @Test
    fun vodHolderRoundTripsSpecialCharactersAndNullableFields() {
        val original = VodHolder(
            VodItem(
                id = "id:1;2\n😀|tail",
                name = "标题：含 空格 与 | 分隔符",
                pic = "https://pic.example.com/a:b?x=1&y=2",
                note = "",
                year = 2027,
                type = "电视剧",
                area = "内地",
                sourceKey = "src:key",
                tag = "tag\nline",
                yearText = "爆剧",
                action = "action=play:1",
            ),
        )
        assertEquals(original, PlaybackRestoreCodec.decodeVodHolder(PlaybackRestoreCodec.encodeVodHolder(original)))
        val nullAction = original.copy(item = original.item!!.copy(action = null, year = 0))
        assertEquals(nullAction, PlaybackRestoreCodec.decodeVodHolder(PlaybackRestoreCodec.encodeVodHolder(nullAction)))
        assertEquals(VodHolder(null), PlaybackRestoreCodec.decodeVodHolder(PlaybackRestoreCodec.encodeVodHolder(VodHolder(null))))
        assertEquals(original.item, PlaybackRestoreCodec.decodeVodItem(PlaybackRestoreCodec.encodeVodItem(original.item)))
        assertNull(PlaybackRestoreCodec.decodeVodItem(PlaybackRestoreCodec.encodeVodItem(null)))
    }

    @Test
    fun vodHolderCodecRejectsCorruptInputSafely() {
        val encoded = PlaybackRestoreCodec.encodeVodItem(
            VodItem("1", "a", "", "", 0, "", "", "s", "", action = null),
        )
        assertNull(PlaybackRestoreCodec.decodeVodItem(""))
        assertNull(PlaybackRestoreCodec.decodeVodItem("garbage"))
        assertNull(PlaybackRestoreCodec.decodeVodItem(encoded.dropLast(3)))
        assertNull(PlaybackRestoreCodec.decodeVodItem(encoded + "x"))
        assertNull(PlaybackRestoreCodec.decodeVodItem(encoded.replaceFirst(':', "999:")))
        assertNull(PlaybackRestoreCodec.decodeVodHolder("99:"))
    }

    @Test
    fun detailResumeRoundTrip() {
        val hint = DetailResumeData(playFlag = "flag:4k|vip", episodeIndex = 17, autoplay = true)
        assertEquals(hint, PlaybackRestoreCodec.decodeDetailResume(PlaybackRestoreCodec.encodeDetailResume(hint)))
        val paused = DetailResumeData(playFlag = "", episodeIndex = -1, autoplay = false)
        assertEquals(paused, PlaybackRestoreCodec.decodeDetailResume(PlaybackRestoreCodec.encodeDetailResume(paused)))
        assertNull(PlaybackRestoreCodec.decodeDetailResume("broken"))
    }

    @Test
    fun tmdbRoutesRoundTripAndGuardBounds() {
        val routes = listOf(
            TmdbRouteData(
                type = "detail", id = 42, isMovie = true,
                text = null, sourceKey = "src:a", vodId = "v:1", vodName = "名字\nA", pic = null,
            ),
            TmdbRouteData(type = "person", id = 99),
            TmdbRouteData(type = "season", id = 7, seasonNumber = 2, text = "第二季"),
            TmdbRouteData(type = "detail", id = 88, isMovie = false, sourceKey = null, vodId = ""),
        )
        assertEquals(routes, PlaybackRestoreCodec.decodeTmdbRoutes(PlaybackRestoreCodec.encodeTmdbRoutes(routes)))
        assertEquals(emptyList<TmdbRouteData>(), PlaybackRestoreCodec.decodeTmdbRoutes(PlaybackRestoreCodec.encodeTmdbRoutes(emptyList())))
        assertNull(PlaybackRestoreCodec.decodeTmdbRoutes("1:1 1:4oops"))
        assertNull(PlaybackRestoreCodec.decodeTmdbRoutes(PlaybackRestoreCodec.encodeTmdbRoutes(routes).dropLast(5)))
        // 构造超大 count 直接拒绝，避免损坏输入造成大数组分配
        assertNull(PlaybackRestoreCodec.decodeTmdbRoutes("1:12:99"))
    }

    @Test
    fun detailRestoreConditionExcludesFreshDesktopLaunchAndDuplicateCalls() {
        assertTrue(PlaybackRestoreCodec.shouldAttemptDetailRestore(true, true, detailLoaded = false, alreadyAttempted = false))
        // 桌面图标全新冷启动：page 未恢复为 Detail
        assertFalse(PlaybackRestoreCodec.shouldAttemptDetailRestore(false, false, detailLoaded = false, alreadyAttempted = false))
        assertFalse(PlaybackRestoreCodec.shouldAttemptDetailRestore(false, true, detailLoaded = false, alreadyAttempted = false))
        assertFalse(PlaybackRestoreCodec.shouldAttemptDetailRestore(true, false, detailLoaded = false, alreadyAttempted = false))
        assertFalse(PlaybackRestoreCodec.shouldAttemptDetailRestore(true, true, detailLoaded = true, alreadyAttempted = false))
        assertFalse(PlaybackRestoreCodec.shouldAttemptDetailRestore(true, true, detailLoaded = false, alreadyAttempted = true))
    }

    @Test
    fun liveUrlExpiryDetectionAndRefreshPolicy() {
        assertTrue(liveUrlHasExpiryParam("https://live.example.com/a.m3u8?t=1700000000"))
        assertTrue(liveUrlHasExpiryParam("https://live.example.com/a.m3u8?foo=1&token=abc"))
        assertTrue(liveUrlHasExpiryParam("https://live.example.com/a.flv?expires=1700&auth_key=zz"))
        assertTrue(liveUrlHasExpiryParam("https://live.example.com/a.m3u8?TOKEN=abc"))
        assertFalse(liveUrlHasExpiryParam("https://live.example.com/token.m3u8"))
        assertFalse(liveUrlHasExpiryParam("https://live.example.com/a.m3u8?notoken=abc"))
        assertFalse(liveUrlHasExpiryParam("https://live.example.com/a.m3u8?token="))

        val plain = "https://live.example.com/a.m3u8"
        val signed = "https://live.example.com/a.m3u8?auth_key=xyz"
        // 连续第 3 次卡顿即使无时效参数也触发一次刷新
        assertTrue(shouldRefreshLiveUrls(consecutiveStalls = 3, elapsedSinceLoadMs = 1_000L, currentUrl = plain))
        assertFalse(shouldRefreshLiveUrls(consecutiveStalls = 2, elapsedSinceLoadMs = 1_000L, currentUrl = plain))
        // 时效参数超过 18 分钟 TTL 触发；未超 TTL 或无时参数不触发
        assertTrue(shouldRefreshLiveUrls(consecutiveStalls = 1, elapsedSinceLoadMs = 18 * 60_000L, currentUrl = signed))
        assertFalse(shouldRefreshLiveUrls(consecutiveStalls = 1, elapsedSinceLoadMs = 10 * 60_000L, currentUrl = signed))
        assertFalse(shouldRefreshLiveUrls(consecutiveStalls = 1, elapsedSinceLoadMs = 30 * 60_000L, currentUrl = plain))
        assertFalse(shouldRefreshLiveUrls(consecutiveStalls = 5, elapsedSinceLoadMs = 30 * 60_000L, currentUrl = ""))
    }
}
