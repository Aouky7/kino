package com.github.tvbox.osc.mobile.cache

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

class CharBudgetLruTest {
    @Test
    fun budgetEvictsLeastRecentlyUsedAndGetTouchesOrder() {
        val cache = CharBudgetLru<String>(maxTotalChars = 100L, ttlMs = 60_000L, charCount = { it.length })
        cache.put("a", "a".repeat(40))
        cache.put("b", "b".repeat(40))
        cache.put("c", "c".repeat(40))
        assertNull(cache.get("a"))
        assertEquals(80L, cache.currentChars)

        cache.clear()
        cache.put("a", "a".repeat(30))
        cache.put("b", "b".repeat(30))
        cache.put("c", "c".repeat(30))
        assertEquals("a".repeat(30), cache.get("a"))
        cache.put("d", "d".repeat(30))
        assertEquals("a".repeat(30), cache.get("a"))
        assertNull(cache.get("b"))
        assertEquals("c".repeat(30), cache.get("c"))
        assertEquals("d".repeat(30), cache.get("d"))
        assertEquals(90L, cache.currentChars)
    }

    @Test
    fun ttlExpiresOnGetAndIsPurgedOnPut() {
        var now = 1_000L
        val cache = CharBudgetLru<String>(maxTotalChars = 100L, ttlMs = 100L, charCount = { it.length }, nowMs = { now })
        cache.put("a", "a".repeat(40))
        now += 99L
        assertEquals("a".repeat(40), cache.get("a"))
        now += 1L
        assertNull(cache.get("a"))
        assertEquals(0L, cache.currentChars)

        cache.put("b", "b".repeat(60))
        now += 100L
        cache.put("c", "c".repeat(60))
        assertNull(cache.get("b"))
        assertEquals("c".repeat(60), cache.get("c"))
        assertEquals(60L, cache.currentChars)
    }

    @Test
    fun maxEntriesAndPurgeExpiredBoundEntryCount() {
        var now = 0L
        val cache = CharBudgetLru<String>(
            maxTotalChars = 1_000L,
            ttlMs = 50L,
            maxEntries = 2,
            charCount = { it.length },
            nowMs = { now },
        )
        cache.put("a", "a")
        cache.put("b", "b")
        cache.put("c", "c")
        assertNull(cache.get("a"))
        assertEquals(2, cache.size)

        now += 51L
        assertEquals(2, cache.purgeExpired())
        assertEquals(0, cache.size)
        assertEquals(0L, cache.currentChars)
    }

    @Test
    fun purgeExpiredRemovesUntouchedExpiredEntries() {
        var now = 100L
        val cache = CharBudgetLru<String>(maxTotalChars = 1_000L, ttlMs = 50L, charCount = { it.length }, nowMs = { now })
        cache.put("a", "abc")
        cache.put("b", "defg")
        now += 60L
        assertEquals(2, cache.purgeExpired())
        assertEquals(0, cache.size)
        assertEquals(0L, cache.currentChars)
    }

    @Test
    fun oversizedEntryIsNotCachedAndEvictsStaleSameKey() {
        val cache = CharBudgetLru<String>(
            maxTotalChars = 100L,
            ttlMs = 60_000L,
            maxEntryChars = 60,
            charCount = { it.length },
        )
        cache.put("k", "small")
        assertEquals("small", cache.get("k"))
        cache.put("k", "x".repeat(61))
        assertNull(cache.get("k"))
        assertEquals(0L, cache.currentChars)

        cache.put("other", "ok")
        cache.put("huge", "x".repeat(101))
        assertNull(cache.get("huge"))
        assertEquals("ok", cache.get("other"))
        assertEquals(1, cache.size)
    }

    @Test
    fun concurrentGetPutAndClearDoNotThrowOrBreakBudget() {
        val cache = CharBudgetLru<String>(maxTotalChars = 2_000L, ttlMs = 50L, maxEntries = 128, charCount = { it.length })
        val threads = 8
        val pool = Executors.newFixedThreadPool(threads)
        val start = CountDownLatch(1)
        val futures = (0 until threads).map { t ->
            pool.submit {
                start.await()
                for (i in 0 until 2_000) {
                    val key = "k${(t * 31 + i) % 200}"
                    if (i % 11 == 0) cache.clear()
                    else {
                        cache.put(key, "v".repeat((i + t) % 120))
                        cache.get(key)
                        cache.get("k${(i * 7) % 200}")
                    }
                    if (i % 97 == 0) cache.purgeExpired()
                }
            }
        }
        start.countDown()
        futures.forEach { it.get(20, TimeUnit.SECONDS) }
        pool.shutdownNow()
        assertTrue(cache.currentChars <= 2_000L)
        assertTrue(cache.size <= 128)
    }
}
