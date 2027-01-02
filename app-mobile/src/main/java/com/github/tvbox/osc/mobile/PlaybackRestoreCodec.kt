package com.github.tvbox.osc.mobile

import com.github.tvbox.osc.mobile.data.VodItem

/** 详情页可恢复锚点容器（rememberSaveable 需要非空 Saver 类型，用 item=null 表示无锚点）。 */
data class VodHolder(val item: VodItem? = null)

/** 详情恢复时的小体积线路/集号提示，不保存完整 DetailUiState，避免 Bundle 过大。 */
data class DetailResumeData(
    val playFlag: String = "",
    val episodeIndex: Int = -1,
    val autoplay: Boolean = false,
)

/** TMDB 栈元素的纯 Kotlin 序列化模型，不依赖 Android Parcelable 或 org.json。 */
data class TmdbRouteData(
    val type: String,
    val id: Int = 0,
    val isMovie: Boolean = false,
    val seasonNumber: Int = 0,
    val text: String? = null,
    val sourceKey: String? = null,
    val vodId: String = "",
    val vodName: String? = null,
    val pic: String? = null,
)

/**
 * 纯 Kotlin 长度前缀字符串编解码：字段内含 ':'、换行、emoji、分隔符都安全；
 * 不依赖 org.json / Android，纯 JVM 单元测试可直接运行。任何损坏或多余尾部数据都解码为 null。
 */
object PlaybackRestoreCodec {
    private const val VERSION = 1
    private const val MAX_STACK = 32

    fun encodeVodHolder(holder: VodHolder): String = buildString {
        Writer(this).apply {
            str(VERSION.toString())
            holder.item?.let { item ->
                str("1")
                str(item.id)
                str(item.name)
                str(item.pic)
                str(item.note)
                str(item.year.toString())
                str(item.type)
                str(item.area)
                str(item.sourceKey)
                str(item.tag)
                str(item.yearText)
                str(item.action)
            } ?: str("0")
        }
    }

    fun decodeVodHolder(raw: String): VodHolder? = runCatching {
        val r = Reader(raw)
        if (r.str() != VERSION.toString()) return null
        val hasItem = r.str()
        if (hasItem == "0") {
            return if (r.finished()) VodHolder(null) else null
        }
        if (hasItem != "1") return null
        val item = VodItem(
            id = r.nonNull(),
            name = r.nonNull(),
            pic = r.nonNull(),
            note = r.nonNull(),
            year = r.str()?.toIntOrNull() ?: return null,
            type = r.nonNull(),
            area = r.nonNull(),
            sourceKey = r.nonNull(),
            tag = r.nonNull(),
            yearText = r.nonNull(),
            action = r.str(),
        )
        if (!r.finished()) return null
        VodHolder(item)
    }.getOrNull()

    fun encodeVodItem(item: VodItem?): String = encodeVodHolder(VodHolder(item))

    fun decodeVodItem(raw: String): VodItem? = decodeVodHolder(raw)?.item

    fun encodeDetailResume(data: DetailResumeData): String = buildString {
        Writer(this).apply {
            str(VERSION.toString())
            str(data.playFlag)
            str(data.episodeIndex.toString())
            str(if (data.autoplay) "1" else "0")
        }
    }

    fun decodeDetailResume(raw: String): DetailResumeData? = runCatching {
        val r = Reader(raw)
        if (r.str() != VERSION.toString()) return null
        val flag = r.nonNull()
        val idx = r.str()?.toIntOrNull() ?: return null
        val auto = when (val v = r.str()) {
            "1" -> true
            "0" -> false
            else -> return null
        }
        if (!r.finished()) return null
        DetailResumeData(flag, idx, auto)
    }.getOrNull()

    fun encodeTmdbRoutes(routes: List<TmdbRouteData>): String = buildString {
        Writer(this).apply {
            str(VERSION.toString())
            val capped = routes.take(MAX_STACK)
            str(capped.size.toString())
            capped.forEach { item ->
                str(item.type)
                str(item.id.toString())
                str(if (item.isMovie) "1" else "0")
                str(item.seasonNumber.toString())
                str(item.text)
                str(item.sourceKey)
                str(item.vodId)
                str(item.vodName)
                str(item.pic)
            }
        }
    }

    fun decodeTmdbRoutes(raw: String): List<TmdbRouteData>? = runCatching {
        val r = Reader(raw)
        if (r.str() != VERSION.toString()) return null
        val count = r.str()?.toIntOrNull() ?: return null
        if (count !in 0..MAX_STACK) return null
        val out = ArrayList<TmdbRouteData>(count)
        repeat(count) {
            val type = r.nonNull()
            if (type != "detail" && type != "person" && type != "season") return null
            val id = r.str()?.toIntOrNull() ?: return null
            val isMovie = when (val v = r.str()) {
                "1" -> true
                "0" -> false
                else -> return null
            }
            val season = r.str()?.toIntOrNull() ?: return null
            out.add(
                TmdbRouteData(
                    type = type,
                    id = id,
                    isMovie = isMovie,
                    seasonNumber = season,
                    text = r.str(),
                    sourceKey = r.str(),
                    vodId = r.nonNull(),
                    vodName = r.str(),
                    pic = r.str(),
                ),
            )
        }
        if (!r.finished()) return null
        out
    }.getOrNull()

    /** 只有系统恢复（rememberSaveable 带回 page/item）且详情尚未加载、本 VM 未尝试过恢复时才触发重新拉取。 */
    fun shouldAttemptDetailRestore(
        pageIsDetail: Boolean,
        hasAnchor: Boolean,
        detailLoaded: Boolean,
        alreadyAttempted: Boolean,
    ): Boolean = pageIsDetail && hasAnchor && !detailLoaded && !alreadyAttempted

    private class Writer(private val out: StringBuilder) {
        fun str(value: String?) {
            if (value == null) {
                out.append("-1:")
            } else {
                out.append(value.length).append(':').append(value)
            }
        }
    }

    private class Reader(private val input: String) {
        var pos: Int = 0
            private set

        fun str(): String? {
            val colon = input.indexOf(':', pos)
            if (colon < 0) throw IllegalArgumentException("missing length delimiter")
            val len = input.substring(pos, colon).toIntOrNull() ?: throw IllegalArgumentException("bad length")
            pos = colon + 1
            if (len < 0) {
                if (len != -1) throw IllegalArgumentException("negative length")
                return null
            }
            val end = pos + len
            if (end > input.length) throw IllegalArgumentException("truncated value")
            val value = input.substring(pos, end)
            pos = end
            return value
        }

        fun nonNull(): String = str() ?: throw IllegalArgumentException("null where non-null expected")

        fun finished(): Boolean = pos == input.length
    }
}
