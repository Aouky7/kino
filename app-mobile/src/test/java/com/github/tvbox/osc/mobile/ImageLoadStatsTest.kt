package com.github.tvbox.osc.mobile

import coil3.decode.DataSource
import coil3.toUri
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import java.io.IOException
import java.util.concurrent.CancellationException

class ImageLoadStatsTest {
    private val counter = ImageLoadStats.Counter()
    private val image = "https://example.com/poster.jpg"

    @Test
    fun noRateUntilAnImageLoadsSuccessfully() {
        assertNull(counter.snapshot().hitRate)
        counter.failure(image, IOException())
        assertEquals(1L, counter.snapshot().failures)
        assertNull(counter.snapshot().hitRate)
        counter.success(image, DataSource.NETWORK)
        assertEquals(0f, counter.snapshot().hitRate)
    }

    @Test
    fun onlySuccessfulLoadsContributeToHitRate() {
        counter.success(image, DataSource.MEMORY_CACHE)
        counter.success("http://example.com/backdrop.jpg".toUri(), DataSource.DISK)
        val cached = counter.snapshot()
        counter.success(image, DataSource.NETWORK)
        counter.failure(image, IOException())

        val result = counter.snapshot()
        assertEquals(1f, cached.hitRate)
        assertEquals(ImageLoadStats.Snapshot(1, 1, 1, 1), result)
        assertEquals(2L, result.hits)
        assertEquals(3L, result.successes)
        assertEquals(2f / 3f, result.hitRate)
    }

    @Test
    fun ignoresLocalImagesRawMemoryAndCancellations() {
        counter.success("file:///android_asset/icon.svg", DataSource.DISK)
        counter.success("content://media/item".toUri(), DataSource.MEMORY_CACHE)
        counter.success(123, DataSource.DISK)
        counter.success(image, DataSource.MEMORY)
        counter.failure("file:///wallpaper.jpg", IOException())
        counter.failure(image, CancellationException())
        assertEquals(ImageLoadStats.Snapshot(0, 0, 0, 0), counter.snapshot())
    }
}
