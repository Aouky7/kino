package com.github.tvbox.osc.mobile.cache

/**
 * 按总字符预算淘汰的线程安全 LRU：access-order 链表，超预算时从链表头淘汰最久未用条目。
 * get 与 put 会顺手清理超过 [ttlMs] 的过期项；单条超过 [maxEntryChars] 或总预算时移除同 key 旧值但不缓存新值。
 */
internal class CharBudgetLru<V>(
    private val maxTotalChars: Long,
    private val ttlMs: Long,
    private val maxEntryChars: Int = maxTotalChars.coerceIn(0L, Int.MAX_VALUE.toLong()).toInt(),
    private val maxEntries: Int = Int.MAX_VALUE,
    private val charCount: (V) -> Int,
    private val nowMs: () -> Long = { System.currentTimeMillis() },
) {
    private data class Entry<V>(val value: V, val chars: Int, val storedAtMs: Long)

    private val lock = Any()
    private val map = LinkedHashMap<String, Entry<V>>(32, 0.75f, true)
    private var totalChars = 0L

    val size: Int get() = synchronized(lock) { map.size }
    val currentChars: Long get() = synchronized(lock) { totalChars }

    fun get(key: String): V? = synchronized(lock) {
        val entry = map[key] ?: return@synchronized null
        if (isExpired(entry, nowMs())) {
            removeLocked(key, entry)
            null
        } else {
            // accessOrder=true：get 已将 entry 移到链表尾（最近使用）
            entry.value
        }
    }

    fun put(key: String, value: V) {
        val chars = charCount(value).coerceAtLeast(0)
        synchronized(lock) {
            if (maxTotalChars <= 0L || maxEntries <= 0 || chars > maxEntryChars || chars.toLong() > maxTotalChars) {
                map.remove(key)?.let { totalChars -= it.chars }
                return
            }
            val now = nowMs()
            purgeExpiredLocked(now)
            map.remove(key)?.let { totalChars -= it.chars }
            map[key] = Entry(value, chars, now)
            totalChars += chars
            val it = map.entries.iterator()
            while (it.hasNext() && (totalChars > maxTotalChars || map.size > maxEntries)) {
                val eldest = it.next()
                it.remove()
                totalChars -= eldest.value.chars
            }
        }
    }

    fun remove(key: String): V? = synchronized(lock) {
        val removed = map.remove(key)
        if (removed != null) totalChars -= removed.chars
        removed?.value
    }

    fun purgeExpired(): Int = synchronized(lock) { purgeExpiredLocked(nowMs()) }

    fun clear() = synchronized(lock) {
        map.clear()
        totalChars = 0L
    }

    private fun isExpired(entry: Entry<V>, now: Long): Boolean =
        ttlMs >= 0L && now - entry.storedAtMs >= ttlMs

    private fun purgeExpiredLocked(now: Long): Int {
        var removed = 0
        val it = map.entries.iterator()
        while (it.hasNext()) {
            val entry = it.next()
            if (isExpired(entry.value, now)) {
                it.remove()
                totalChars -= entry.value.chars
                removed++
            }
        }
        return removed
    }

    private fun removeLocked(key: String, entry: Entry<V>) {
        if (map.remove(key) != null) totalChars -= entry.chars
    }
}
