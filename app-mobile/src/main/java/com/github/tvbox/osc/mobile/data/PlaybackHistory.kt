package com.github.tvbox.osc.mobile.data

import com.github.tvbox.osc.bean.Movie
import com.github.tvbox.osc.bean.VodInfo
import com.github.tvbox.osc.cache.RoomDataManger
import kotlinx.coroutines.asCoroutineDispatcher
import kotlinx.coroutines.withContext
import java.util.concurrent.Executors

/** Keep the displayed identity when a source's detail response only contains episode URLs. */
internal fun playbackHistoryInfo(
    video: Movie.Video,
    sourceKey: String,
    fallbackId: String,
    fallbackName: String,
    fallbackPic: String,
): VodInfo = playbackHistoryInfo(video, sourceKey, fallbackId, fallbackName, fallbackPic, false)

internal fun playbackHistoryInfo(
    video: Movie.Video,
    sourceKey: String,
    fallbackId: String,
    fallbackName: String,
    fallbackPic: String,
    isPushSource: Boolean,
): VodInfo = VodInfo().apply {
    setVideo(video)
    this.sourceKey = sourceKey
    id = id.orEmpty().ifBlank { fallbackId }
    name = resolveVodDisplayName(name, fallbackName, isPushSource)
    pic = pic.orEmpty().ifBlank { fallbackPic }
}

internal fun VodInfo.recordEpisode(source: PlaySource, index: Int) {
    playFlag = source.flag
    playIndex = index
    watchedEpisodeName = source.episodes.getOrNull(index)?.name.orEmpty()
    watchedEpisodeIndex = index
    watchedEpisodeCount = source.episodes.size
    playNote = watchedEpisodeName
}

internal object PlaybackHistory {
    private val queue = Executors.newSingleThreadExecutor()
    private val dispatcher = queue.asCoroutineDispatcher()
    private val owners = java.util.WeakHashMap<Session, Triple<String, String, String>>()
    private val writeCoalescer = PlaybackWriteCoalescer(queue, ::executeWrite)

    private class WriteContext(
        val owner: Session,
        val api: String,
        val entry: VodInfo,
    )

    suspend fun read(api: String, key: String, id: String): VodInfo? = withContext(dispatcher) {
        try {
            RoomDataManger.getVodInfo(api, key, id)
        } catch (error: Exception) {
            android.util.Log.e("PlaybackHistory", "History read failed", error)
            null
        }
    }

    class Session(private val request: PlayRequest) {
        private var started = false
        private var lastCheckpoint = 0L

        fun start() {
            if (started || request.isLive || request.historyEntry == null) return
            started = true
            lastCheckpoint = android.os.SystemClock.elapsedRealtime()
            write(request.startPositionMs.takeIf { it > 0 }, 0, true)
        }

        fun checkpoint(position: Long, duration: Long) {
            val now = android.os.SystemClock.elapsedRealtime()
            if (!started || position <= 0 || now - lastCheckpoint < 10000L) return
            lastCheckpoint = now
            save(position, duration)
        }

        fun save(position: Long, duration: Long) {
            if (started) write(position.coerceAtLeast(0), duration, false)
        }

        private fun write(position: Long?, duration: Long, initial: Boolean) {
            val entry = request.historyEntry ?: return
            val api = request.historyApi
            if (entry.id.isNullOrBlank() || entry.name.isNullOrBlank()) return
            val coalesceKey = listOf(this, api, entry.sourceKey, entry.id, entry.playFlag, entry.playIndex)
            writeCoalescer.submit(coalesceKey, WriteContext(this, api, entry), position, duration, initial)
        }
    }

    private fun executeWrite(context: Any, position: Long?, duration: Long, initial: Boolean) {
        val ctx = context as WriteContext
        val entry = ctx.entry
        try {
            val key = Triple(ctx.api, entry.sourceKey, entry.id)
            if (initial) {
                owners.entries.removeAll { it.value == key }
                owners[ctx.owner] = key
            } else if (owners[ctx.owner] != key) return
            val previous = RoomDataManger.getVodInfo(ctx.api, entry.sourceKey, entry.id)?.takeIf {
                it.playFlag == entry.playFlag && it.playIndex == entry.playIndex &&
                    (it.watchedEpisodeName.isNullOrBlank() || it.watchedEpisodeName == entry.watchedEpisodeName)
            }
            if (!initial && previous == null) return
            entry.playPosition = position ?: previous?.playPosition?.coerceAtLeast(0L) ?: 0L
            entry.totalDuration = duration.takeIf { it > 0 } ?: previous?.totalDuration ?: 0L
            RoomDataManger.insertVodRecord(ctx.api, entry.sourceKey, entry)
        } catch (error: Exception) {
            android.util.Log.e("PlaybackHistory", "History write failed", error)
        }
    }
}

/**
 * 单线程写队列的同键合并器：同一 key 的前一笔尚未出队执行时，直接覆盖其 position/duration，
 * 不重复往 Executor 投递任务；已出队执行或正在执行的任务不受影响，新值另起一笔。
 * 纯 JVM 实现，便于单测验证积压收敛与参数最新性。
 */
internal class PlaybackWriteCoalescer(
    private val executor: java.util.concurrent.Executor,
    private val runWrite: (context: Any, position: Long?, duration: Long, initial: Boolean) -> Unit,
) {
    private class Pending(
        val context: Any,
        @Volatile var position: Long?,
        @Volatile var duration: Long,
        @Volatile var initial: Boolean,
        @Volatile var closed: Boolean = false,
    )

    private val pending = java.util.concurrent.ConcurrentHashMap<Any, Pending>()

    val pendingCount: Int get() = pending.size

    fun submit(key: Any, context: Any, position: Long?, duration: Long, initial: Boolean) {
        while (true) {
            val existing = pending[key]
            if (existing != null) {
                val merged = synchronized(existing) {
                    if (!existing.closed) {
                        existing.position = position
                        existing.duration = duration
                        existing.initial = existing.initial || initial
                        true
                    } else {
                        false
                    }
                }
                if (merged) return
            }
            val created = Pending(context, position, duration, initial)
            if (pending.putIfAbsent(key, created) == null) {
                executor.execute {
                    val snapshot: Triple<Long?, Long, Boolean> = synchronized(created) {
                        created.closed = true
                        Triple(created.position, created.duration, created.initial)
                    }
                    pending.remove(key, created)
                    runWrite(created.context, snapshot.first, snapshot.second, snapshot.third)
                }
                return
            }
        }
    }
}
