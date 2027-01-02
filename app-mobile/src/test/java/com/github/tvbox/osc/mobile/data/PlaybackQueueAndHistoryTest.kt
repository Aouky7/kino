package com.github.tvbox.osc.mobile.data

import android.content.Context
import com.github.tvbox.osc.mobile.ui.player.PlaybackPrefs
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.SupervisorJob
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executor
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger

class PlaybackQueueAndHistoryTest {

    private class ManualExecutor : Executor {
        val tasks = ArrayDeque<Runnable>()
        override fun execute(command: Runnable) {
            tasks.addLast(command)
        }
        fun runNext() {
            tasks.removeFirst().run()
        }
    }

    @Test
    fun writeCoalescerMergesPendingWritesKeepingLatestPositionAndInitialFlag() {
        val executor = ManualExecutor()
        val executed = ArrayList<List<Any?>>()
        val coalescer = PlaybackWriteCoalescer(executor) { ctx, pos, dur, initial ->
            executed.add(listOf(ctx, pos, dur, initial))
        }

        coalescer.submit("k1", "ctxA", 100L, 10_000L, initial = true)
        coalescer.submit("k1", "ctxA", 200L, 20_000L, initial = false)
        coalescer.submit("k1", "ctxA", 350L, 35_000L, initial = false)
        coalescer.submit("k2", "ctxB", 500L, 50_000L, initial = false)

        assertEquals(2, executor.tasks.size)
        assertEquals(2, coalescer.pendingCount)

        executor.runNext()
        assertEquals(1, executed.size)
        assertEquals(listOf<Any?>("ctxA", 350L, 35_000L, true), executed[0])
        assertEquals(1, coalescer.pendingCount)

        // 前一笔已执行后，新进度必须再次独立入队而不是被已执行任务吞掉
        coalescer.submit("k1", "ctxA", 800L, 80_000L, initial = false)
        assertEquals(2, executor.tasks.size)
        executor.runNext()
        executor.runNext()
        assertEquals(listOf<Any?>("ctxB", 500L, 50_000L, false), executed[1])
        assertEquals(listOf<Any?>("ctxA", 800L, 80_000L, false), executed[2])
        assertEquals(0, coalescer.pendingCount)
    }

    @Test
    fun writeCoalescerReentrantSubmitDuringExecutionCreatesFreshTask() {
        val executor = ManualExecutor()
        val positions = ArrayList<Long?>()
        lateinit var coalescer: PlaybackWriteCoalescer
        coalescer = PlaybackWriteCoalescer(executor) { _, pos, _, _ ->
            positions.add(pos)
            if (pos == 10L) {
                coalescer.submit("same", "ctx", 20L, 100L, initial = false)
            }
        }
        coalescer.submit("same", "ctx", 10L, 100L, initial = false)
        assertEquals(1, executor.tasks.size)
        executor.runNext()
        assertEquals(1, positions.size)
        assertEquals(1, executor.tasks.size)
        assertEquals(1, coalescer.pendingCount)
        executor.runNext()
        assertEquals(listOf<Long?>(10L, 20L), positions)
        assertEquals(0, coalescer.pendingCount)
    }

    @Test
    fun preloaderAsyncEvictionRunsOffCallerThreadAndSkipsKeyReactivatedBeforeDelete() {
        val stopEntered = CountDownLatch(1)
        val stopGate = CountDownLatch(1)
        val evictLatch = CountDownLatch(2) // "otherKey" 与强制清理的 "staleKey" 应执行删除
        val evictedKeys = java.util.Collections.synchronizedList(ArrayList<String>())
        val evictThreads = java.util.Collections.synchronizedList(ArrayList<String>())
        val stopThreads = java.util.Collections.synchronizedList(ArrayList<String>())
        val evictCalls = AtomicInteger(0)

        val env = object : PreloadEnvironment {
            override val preloadEnabled: Boolean = true
            override val precacheEnabled: Boolean = false
            override val seamlessEnabled: Boolean = false
            override val autoNextEnabled: Boolean = true
            override fun precacheBudget() = PlaybackPrefs.PrecacheBudget(30_000L, 32L * 1024 * 1024)
            override fun isEngineEligible(engine: Int): Boolean = true
            override fun canStartPrecacheNow(context: Context?, engine: Int): Boolean = true
            override fun startPrecache(
                context: Context?,
                episodeKey: String,
                url: String,
                headers: Map<String, String>,
                startPositionMs: Long,
                durationMs: Long,
                maxBytes: Long,
                onProgress: (String, Long) -> Unit,
                onCompleted: (String, Long) -> Unit,
                onFailed: (String, String) -> Unit,
            ) = Unit
            override fun stopPrecache(context: Context?) {
                stopThreads.add(Thread.currentThread().name)
                stopEntered.countDown()
                try {
                    stopGate.await(3, TimeUnit.SECONDS)
                } catch (_: InterruptedException) {
                    Thread.currentThread().interrupt()
                }
            }
            override fun evict(context: Context?, episodeKey: String?) {
                evictCalls.incrementAndGet()
                if (episodeKey != null) evictedKeys.add(episodeKey)
                evictThreads.add(Thread.currentThread().name)
                evictLatch.countDown()
            }
            override fun evictAllUnused(context: Context?) = Unit
            override fun cachedBytesFor(context: Context?, episodeKey: String?): Long = 0L
        }

        val preloader = NextEpisodePreloader(
            scope = CoroutineScope(SupervisorJob()),
            env = env,
        )
        try {
            preloader.onEpisodeActivated(null, "sharedKey")
            // 先用阻塞中的 stopPrecache 占住内部 IO 线程，构造“删除已入队但尚未执行”窗口
            preloader.cancelPending(null, evictReady = false)
            assertTrue(stopEntered.await(2, TimeUnit.SECONDS))

            preloader.onEpisodeActivated(null, "otherKey") // 调度删除 sharedKey
            preloader.onEpisodeActivated(null, "sharedKey") // 又切回 sharedKey：sharedKey 重新生效，删除应跳过
            preloader.recordPreloadFailure(null, "src", "flag", "staleKey") // 强制清理 staleKey 不跳过

            stopGate.countDown()
            assertTrue(evictLatch.await(3, TimeUnit.SECONDS))

            assertFalse(evictedKeys.contains("sharedKey"))
            assertTrue(evictedKeys.contains("otherKey"))
            assertTrue(evictedKeys.contains("staleKey"))
            assertTrue(stopThreads.isNotEmpty() && stopThreads.all { it.startsWith("precache-io") })
            assertTrue(evictThreads.isNotEmpty() && evictThreads.all { it.startsWith("precache-io") })
            assertEquals(2, evictCalls.get())
        } finally {
            stopGate.countDown()
            preloader.release()
        }
    }
}
