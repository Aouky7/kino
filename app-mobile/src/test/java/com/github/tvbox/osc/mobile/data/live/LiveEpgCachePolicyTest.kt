package com.github.tvbox.osc.mobile.data.live

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.Date

class LiveEpgCachePolicyTest {
    private fun programs(count: Int): List<LiveEpgProgram> = (0 until count).map {
        LiveEpgProgram("p$it", Date(it * 60_000L), Date((it + 1) * 60_000L))
    }

    @Test
    fun crossDayEntryMissesAndIsRemoved() {
        var today = "2027-01-02"
        val cache = LiveEpgMemoryCache(dayProvider = { today })
        val list = programs(20)
        cache.put("CCTV1", list)
        assertEquals(list, cache.get("CCTV1"))

        today = "2027-01-03"
        assertNull(cache.get("CCTV1"))
        assertEquals(0, cache.size)
        assertEquals(0, cache.programCount)
    }

    @Test
    fun channelLruEvictsLeastRecentlyUsedBeyondMaxChannels() {
        val cache = LiveEpgMemoryCache(maxChannels = 3, maxPrograms = 10_000, dayProvider = { "2027-01-02" })
        cache.put("c1", programs(5))
        cache.put("c2", programs(5))
        cache.put("c3", programs(5))
        assertTrue(cache.get("c1") != null)

        cache.put("c4", programs(5))
        assertNull(cache.get("c2"))
        assertEquals(3, cache.size)
        assertTrue(cache.get("c1") != null)
        assertTrue(cache.get("c3") != null)
        assertTrue(cache.get("c4") != null)
        assertEquals(15, cache.programCount)
    }

    @Test
    fun programBudgetEvictsOldestAndKeepsCountConsistentOnReplace() {
        val cache = LiveEpgMemoryCache(maxChannels = 40, maxPrograms = 100, dayProvider = { "2027-01-02" })
        cache.put("c1", programs(60))
        cache.put("c2", programs(60))
        assertNull(cache.get("c1"))
        assertEquals(60, cache.programCount)

        cache.put("c2", programs(30))
        assertEquals(30, cache.programCount)
        cache.put("c3", programs(80))
        assertNull(cache.get("c2"))
        assertEquals(80, cache.programCount)

        cache.put("huge", programs(101))
        assertNull(cache.get("huge"))
        assertTrue(cache.get("c3") != null)
        cache.clear()
        assertEquals(0, cache.size)
        assertEquals(0, cache.programCount)
    }
}
