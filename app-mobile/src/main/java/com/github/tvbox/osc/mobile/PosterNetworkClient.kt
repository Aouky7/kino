package com.github.tvbox.osc.mobile

import coil3.network.NetworkClient
import coil3.network.NetworkHeaders
import coil3.network.NetworkRequest
import coil3.network.NetworkResponse
import com.github.tvbox.osc.mobile.tmdb.TmdbApi
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import java.net.SocketException
import java.net.SocketTimeoutException
import java.net.UnknownHostException

/** 在 Coil 查过缓存后才换线路。两次尝试共用原图的缓存键、尺寸与一次加载统计。 */
internal class PosterNetworkClient(
    private val normal: NetworkClient,
    private val thumbnails: NetworkClient,
) : NetworkClient {
    private class RetryableResponse : Exception()

    override suspend fun <T> executeRequest(request: NetworkRequest, block: suspend (NetworkResponse) -> T): T {
        val match = publicImage.matchEntire(request.url)
        if (match == null || match.groupValues[2] == "original" || !request.isPublicGet()) {
            return normal.executeRequest(request, block)
        }
        val base = match.groupValues[1]
        try {
            return thumbnails.executeRequest(request) { response ->
                // 在 Coil 写入磁盘之前处理代理错误，避免把代理的 404 当作永久缺图。
                if (response.code == 408 || response.code in 500..599 || (base == PROXY && response.code == 404)) {
                    response.body?.close()
                    throw RetryableResponse()
                }
                block(response)
            }
        } catch (_: RetryableResponse) {
            // 只处理上面认定的临时响应，不重放 Coil 对其它状态码的处理。
        } catch (e: java.io.IOException) {
            if (e !is SocketTimeoutException && e !is SocketException && e !is UnknownHostException) throw e
        }
        currentCoroutineContext().ensureActive()
        // 不把用户图源、请求头或签名转发到其它域。备用线路只选 TMDB 自己的域名。
        val other = if (base == OFFICIAL) MIRROR else OFFICIAL
        val retry = request.copy(url = other + request.url.removePrefix(base), headers = NetworkHeaders.EMPTY)
        return thumbnails.executeRequest(retry, block)
    }

    private fun NetworkRequest.isPublicGet(): Boolean = method == "GET" && body == null &&
        headers.asMap().all { (name, values) ->
            values.size == 1 && when (name) {
                "referer" -> values[0] == "https://www.themoviedb.org/" || values[0] == "https://img.nastool.org/"
                "cache-control" -> values[0] == "no-cache" || values[0] == "no-cache, no-store"
                else -> false
            }
        }

    companion object {
        private const val OFFICIAL = "https://image.tmdb.org/t/p"
        private const val MIRROR = "https://images.tmdb.org/t/p"
        private const val PROXY = "https://img.nastool.org/t/p"
        private val publicImage = Regex(
            "(${Regex.escape(OFFICIAL)}|${Regex.escape(MIRROR)}|${Regex.escape(PROXY)})/" +
                "(original|w780|w500|w342)/([a-zA-Z0-9_-]+\\.(?:jpe?g|webp|png))",
        )
        // 只给海报小卡缩尺寸用：接受任意 w<档> / original 尺寸段；域名在 posterUrl 里白名单校验
        private val sizingImage = Regex(
            "(https?://[^\\s?#@]+/t/p)/(original|w[0-9]{1,4})(/[a-zA-Z0-9_-]+\\.(?:jpe?g|webp|png))",
            RegexOption.IGNORE_CASE,
        )

        private fun sizingBases(): Set<String> {
            val bases = linkedSetOf(OFFICIAL, MIRROR, PROXY)
            runCatching { TmdbApi.imageUrlBase.trimEnd('/') }.getOrNull()?.let { configured ->
                if (configured.startsWith("http://") || configured.startsWith("https://")) bases.add(configured)
            }
            return bases
        }

        /** 只在海报格调用。不放大已有小图，也不改横图、带查询/请求头后缀或来源不明的 URL。 */
        fun posterUrl(raw: String, width: Int, height: Int): String {
            if (width !in 1..780 || height <= width) return raw
            val match = sizingImage.matchEntire(raw) ?: return raw
            val base = match.groupValues[1]
            if (base !in sizingBases()) return raw
            val size = match.groupValues[2].lowercase()
            val target = when {
                width <= 380 -> 342
                width <= 500 -> 500
                else -> 780
            }
            if (size != "original" && size.drop(1).toInt() <= target) return raw
            return "$base/w$target${match.groupValues[3]}"
        }
    }
}
