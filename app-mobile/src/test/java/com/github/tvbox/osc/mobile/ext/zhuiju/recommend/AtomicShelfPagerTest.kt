package com.github.tvbox.osc.mobile.ext.zhuiju.recommend

import java.util.concurrent.atomic.AtomicInteger
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.async
import kotlinx.coroutines.cancelAndJoin
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withTimeout
import org.junit.Assert.*
import org.junit.Test

class AtomicShelfPagerTest {
    @Test fun keepsEverySuccessfulUpstreamRow() = runBlocking {
        val rows = listOf((1..20).toList(), (21..40).toList(), (41..46).toList(), (47..52).toList())
        val sources = rows.map { row ->
            val source: suspend (Int) -> ShelfRows<Int>? = { ShelfRows(row, false) }
            source
        }
        val pager = AtomicShelfPager(sources, Int::toString)
        val page = pager.load()!!
        assertEquals((1..52).toList(), page.items.sorted())
        assertEquals(listOf(1, 21, 41, 47, 2), page.items.take(5))
        assertFalse(page.hasMore)
    }

    @Test fun partialFailureDoesNotCommitCursorSeenOrExhaustion() = runBlocking {
        var fail = true
        val calls = mutableListOf<Pair<String, Int>>()
        val pager = AtomicShelfPager(listOf<suspend (Int) -> ShelfRows<String>?>(
            { page -> calls += "short" to page; ShelfRows(listOf("a"), false) },
            { page -> calls += "long" to page; if (fail) null else ShelfRows(listOf("b"), true) },
        ), { it })
        assertNull(pager.load())
        assertEquals(0, pager.nextPage)
        fail = false
        assertEquals(listOf("a", "b"), pager.load()!!.items)
        assertEquals(1, pager.nextPage)
        assertEquals(2, calls.count { it == ("short" to 0) })
        assertEquals(2, calls.count { it == ("long" to 0) })
    }

    @Test fun throwingProviderDoesNotBecomeAnEmptyEndPage() = runBlocking {
        var failProvider = true
        val pager = AtomicShelfPager(listOf<suspend (Int) -> ShelfRows<String>?>(
            { ShelfRows(listOf("ready"), false) },
            { if (failProvider) throw IllegalStateException("unauthorized") else ShelfRows(listOf("recovered"), false) },
        ), { it })
        try {
            pager.load()
            fail("Provider error must propagate")
        } catch (expected: IllegalStateException) { assertEquals("unauthorized", expected.message) }
        assertEquals(0, pager.nextPage)
        failProvider = false
        assertEquals(listOf("ready", "recovered"), pager.load()!!.items)
    }

    @Test fun exhaustedProviderIsNotRequestedWhileAnotherRetries() = runBlocking {
        var shortCalls = 0
        var failSecond = true
        val longPages = mutableListOf<Int>()
        val pager = AtomicShelfPager(listOf<suspend (Int) -> ShelfRows<String>?>(
            { shortCalls++; ShelfRows(listOf("short"), false) },
            { page ->
                longPages += page
                if (page == 1 && failSecond) null else ShelfRows(listOf("long$page"), page < 1)
            },
        ), { it })
        assertTrue(pager.load()!!.hasMore)
        assertNull(pager.load())
        assertEquals(1, pager.nextPage)
        failSecond = false
        assertEquals(listOf("long1"), pager.load()!!.items)
        assertEquals(1, shortCalls)
        assertEquals(listOf(0, 1, 1), longPages)
    }

    @Test fun allExhaustedMeansNoFurtherProviderRequests() = runBlocking {
        var calls = 0
        val pager = AtomicShelfPager(listOf<suspend (Int) -> ShelfRows<String>?>(
            { calls++; ShelfRows(emptyList(), false) },
            { calls++; ShelfRows(listOf("last"), false) },
        ), { it })
        assertFalse(pager.load()!!.hasMore)
        val end = pager.load()!!
        assertEquals(emptyList<String>(), end.items)
        assertFalse(end.hasMore)
        assertEquals(2, calls)
    }

    @Test fun emptyOrDuplicatePageIsNotAnEndSignalAndCrossPageDuplicatesAreRemoved() = runBlocking {
        val pager = AtomicShelfPager(listOf<suspend (Int) -> ShelfRows<String>?>(
            { page -> ShelfRows(when (page) { 0, 1 -> listOf("a"); 2 -> emptyList(); else -> listOf("a", "b") }, page < 3) },
            { page -> ShelfRows(if (page == 0) listOf("a", "c") else emptyList(), page < 3) },
        ), { it })
        assertEquals(listOf("a", "c"), pager.load()!!.items)
        repeat(2) { val page = pager.load()!!; assertTrue(page.items.isEmpty()); assertTrue(page.hasMore) }
        val last = pager.load()!!
        assertEquals(listOf("b"), last.items)
        assertFalse(last.hasMore)
    }

    @Test fun cancellationDuringFetchDoesNotCommitOldState() = runBlocking {
        val waiting = CompletableDeferred<Unit>()
        val finish = CompletableDeferred<Unit>()
        var slow = true
        val pager = AtomicShelfPager(listOf<suspend (Int) -> ShelfRows<String>?>(
            { ShelfRows(listOf("fast"), false) },
            { if (slow) { waiting.complete(Unit); finish.await() }; ShelfRows(listOf("slow"), false) },
        ), { it })
        val job = launch { pager.load() }
        waiting.await()
        job.cancelAndJoin()
        assertEquals(0, pager.nextPage)
        slow = false
        assertEquals(listOf("fast", "slow"), pager.load()!!.items)
    }

    @Test fun cancellationDuringArtworkPreparationAlsoDoesNotCommit() = runBlocking {
        val waiting = CompletableDeferred<Unit>()
        val finish = CompletableDeferred<Unit>()
        val pager = AtomicShelfPager(listOf<suspend (Int) -> ShelfRows<String>?>(
            { ShelfRows(listOf("artwork"), false) },
        ), { it })
        val job = launch { pager.load { waiting.complete(Unit); finish.await(); it } }
        waiting.await()
        job.cancelAndJoin()
        assertEquals(0, pager.nextPage)
        assertEquals(listOf("artwork"), pager.load()!!.items)
    }

    @Test fun fiveCountryRequestsHaveAtMostFourInFlight() = runBlocking {
        withTimeout(3_000) {
            val inFlight = AtomicInteger()
            val maximum = AtomicInteger()
            val fourStarted = CompletableDeferred<Unit>()
            val finish = CompletableDeferred<Unit>()
            val sources = (1..5).map { country ->
                val source: suspend (Int) -> ShelfRows<Int>? = {
                    val current = inFlight.incrementAndGet()
                    maximum.updateAndGet { maxOf(it, current) }
                    if (current == 4) fourStarted.complete(Unit)
                    finish.await()
                    inFlight.decrementAndGet()
                    ShelfRows(listOf(country), false)
                }
                source
            }
            val pager = AtomicShelfPager(sources, Int::toString)
            val page = async { pager.load() }
            fourStarted.await()
            assertEquals(4, inFlight.get())
            finish.complete(Unit)
            assertEquals((1..5).toList(), page.await()!!.items)
            assertEquals(4, maximum.get())
        }
    }

    @Test fun callerCannotSkipAFailedPage() = runBlocking {
        val pager = AtomicShelfPager(listOf<suspend (Int) -> ShelfRows<String>?>({ null }), { it })
        assertNull(pager.load(0))
        try {
            pager.load(1)
            fail("A failed batch must be retried")
        } catch (_: IllegalArgumentException) { }
        assertEquals(0, pager.nextPage)
    }

    @Test fun mappedAliasesPreventDuplicatesWhenMetadataRecoveryChangesThePrimaryKey() = runBlocking {
        data class Item(val primary: String, val aliases: List<String> = emptyList())
        val pager = AtomicShelfPager(listOf<suspend (Int) -> ShelfRows<Item>?>(
            { page -> ShelfRows(when (page) {
                0 -> listOf(Item("tmdb:movie:7"))
                1 -> listOf(Item("tmdb:movie:7", listOf("douban:movie:123")))
                else -> listOf(Item("douban:movie:123"), Item("tmdb:movie:8"))
            }, page < 2) },
        ), { it.primary }, aliasesOf = { it.aliases })
        assertEquals(listOf(Item("tmdb:movie:7")), pager.load()!!.items)
        assertTrue(pager.load()!!.items.isEmpty())
        assertEquals(listOf(Item("tmdb:movie:8")), pager.load()!!.items)
    }

    @Test fun previewAndGalleryNeverShareDedupOrExhaustionState() = runBlocking {
        val sources = listOf<suspend (Int) -> ShelfRows<String>?>({ ShelfRows(listOf("same"), false) })
        val preview = AtomicShelfPager(sources, { it })
        val gallery = AtomicShelfPager(sources, { it })
        assertEquals(listOf("same"), preview.load()!!.items)
        assertEquals(listOf("same"), gallery.load()!!.items)
    }
}
