package com.github.tvbox.osc.mobile

import coil3.decode.DataSource
import coil3.request.ErrorResult
import coil3.request.ImageResult
import coil3.request.SuccessResult
import java.util.concurrent.CancellationException
import java.util.concurrent.atomic.AtomicLong

/** 宿主只保留本次进程的计数，不存请求、图片地址或异常。 */
object ImageLoadStats {
    private val counter = Counter()

    fun record(result: ImageResult) {
        when (result) {
            is SuccessResult -> counter.success(result.request.data, result.dataSource)
            is ErrorResult -> counter.failure(result.request.data, result.throwable)
        }
    }

    fun snapshot(): Snapshot = counter.snapshot()

    data class Snapshot(val memoryHits: Long, val diskHits: Long, val network: Long, val failures: Long) {
        val hits: Long get() = memoryHits + diskHits
        val successes: Long get() = hits + network
        val hitRate: Float? get() = if (successes == 0L) null else hits.toFloat() / successes
    }

    internal class Counter {
        private val memoryHits = AtomicLong()
        private val diskHits = AtomicLong()
        private val network = AtomicLong()
        private val failures = AtomicLong()

        fun success(data: Any, source: DataSource) {
            if (!isNetworkImage(data)) return
            when (source) {
                DataSource.MEMORY_CACHE -> memoryHits.incrementAndGet()
                DataSource.DISK -> diskHits.incrementAndGet()
                DataSource.NETWORK -> network.incrementAndGet()
                DataSource.MEMORY -> Unit // 直接传入的内存数据，不是缓存命中
            }
        }

        fun failure(data: Any, error: Throwable) {
            if (error !is CancellationException && isNetworkImage(data)) failures.incrementAndGet()
        }

        fun snapshot() = Snapshot(memoryHits.get(), diskHits.get(), network.get(), failures.get())

        // Coil 的 DISK 也包括本地文件和应用资源，不能把它们当作网络图片的缓存命中。
        private fun isNetworkImage(data: Any): Boolean {
            val value = when (data) {
                is String -> data
                is coil3.Uri, is android.net.Uri -> data.toString()
                else -> return false
            }
            return value.startsWith("https://", ignoreCase = true) || value.startsWith("http://", ignoreCase = true)
        }
    }
}
