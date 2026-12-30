package com.github.tvbox.osc.mobile.ext.zhuiju.recommend

import org.junit.Assert.assertEquals
import org.junit.Test

class ShelfRowsTest {
    @Test fun unequalRowsKeepAllItemsInRoundRobinOrder() {
        assertEquals(listOf(1, 3, 5, 2, 4), mergeShelfRows(listOf(listOf(1, 2), listOf(3, 4), listOf(5))) { it.toString() })
    }

    @Test fun invalidKeysAndRepeatedRowsDoNotHideLaterValidItems() {
        assertEquals(listOf("a", "b", "c", "d"), mergeShelfRows(listOf(emptyList(), listOf("", "b", "a"), listOf("a", "c", "d"))) { it.ifEmpty { null } })
    }
}
