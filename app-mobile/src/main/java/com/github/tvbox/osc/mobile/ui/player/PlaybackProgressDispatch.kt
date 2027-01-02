package com.github.tvbox.osc.mobile.ui.player

import com.github.tvbox.osc.mobile.data.DetailUiState
import com.github.tvbox.osc.mobile.data.PlayRequest
import com.github.tvbox.osc.mobile.extension.MobileExtensions
import com.github.tvbox.osc.mobile.extension.PlaybackProgress
import java.util.concurrent.Executors

/** 插件 onProgress 可能做网络/磁盘同步，统一在守护后台线程串行派发，避免占用主线程。 */
private val progressCallbackExecutor = Executors.newSingleThreadExecutor { runnable ->
    Thread(runnable, "playback-progress-dispatch").apply { isDaemon = true }
}

/** 切集时页面可能已选中下一集，季集信息始终取自播放请求。 */
internal fun DetailUiState.dispatchPlaybackProgress(
    media: PlayRequest,
    position: Long,
    duration: Long,
    completed: Boolean,
) {
    val progress = playbackProgress(media, position, duration, completed) ?: return
    val listeners = MobileExtensions.registry.playbackListeners.toList()
    if (listeners.isEmpty()) return
    progressCallbackExecutor.execute {
        listeners.forEach { listener ->
            runCatching { listener.onProgress(progress) }
                .onFailure { android.util.Log.e("PlayerSession", "Playback listener failed", it) }
        }
    }
}

internal fun DetailUiState.playbackProgress(
    media: PlayRequest,
    position: Long,
    duration: Long,
    completed: Boolean,
): PlaybackProgress? {
    val info = info ?: return null
    val entry = media.historyEntry ?: return null
    if (info.historyApi != media.historyApi || info.id != entry.id || info.sourceKey != entry.sourceKey) return null
    return PlaybackProgress(
        tmdbId = tmdb?.tmdbId?.toString(),
        title = info.name,
        sourceKey = info.sourceKey,
        sourceName = info.sourceName,
        vodId = info.id,
        pic = info.pic,
        position = position,
        episodeName = entry.watchedEpisodeName,
        episodeIndex = entry.playIndex,
        duration = duration,
    ).apply { this.completed = completed }
}
