package com.github.tvbox.osc.mobile

import coil3.network.NetworkClient
import coil3.network.NetworkHeaders
import coil3.network.NetworkRequest
import coil3.network.NetworkResponse
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertSame
import org.junit.Assert.assertThrows
import org.junit.Test
import java.net.SocketTimeoutException
import javax.net.ssl.SSLHandshakeException

class PosterNetworkClientTest {
    private val base = "https://image.tmdb.org/t/p"
    private val alternate = "https://images.tmdb.org/t/p"
    private val path = "/w342/abc123.jpg"
    private val url = base + path

    private class FakeClient(val respond: (Int) -> Int = { 200 }) : NetworkClient {
        val calls = mutableListOf<NetworkRequest>()

        override suspend fun <T> executeRequest(request: NetworkRequest, block: suspend (NetworkResponse) -> T): T {
            calls += request
            return block(NetworkResponse(code = respond(calls.size)))
        }
    }

    @Test fun onlyDownsizesKnownPortraitPosters() {
        fun resized(width: Int, height: Int = 1200, size: String = "original") =
            PosterNetworkClient.posterUrl("$base/$size/abc123.jpg", width, height)

        assertEquals(url, resized(380))
        assertEquals("$base/w500/abc123.jpg", resized(381))
        assertEquals("$base/w500/abc123.jpg", resized(500, size = "w780"))
        assertEquals("$base/w780/abc123.jpg", resized(501))
        assertEquals("$base/original/abc123.jpg", resized(1000))
        assertEquals("$base/original/abc123.jpg", resized(360, 200))
        assertEquals("$base/original/abc123.jpg", resized(0))
        assertEquals(url, resized(480, size = "w342"))
        for (raw in listOf("$base/original/a.jpg?sig=1", "$base/w780/a.jpg@Cookie=x", "https://other.org/t/p/w780/a.jpg")) {
            assertEquals(raw, PosterNetworkClient.posterUrl(raw, 300, 450))
        }
    }

    @Test fun successAndPermanentErrorsDoNotFanOut() = runBlocking {
        for (status in listOf(200, 401, 403, 404, 429)) {
            val fast = FakeClient { status }
            val client = PosterNetworkClient(FakeClient(), fast)
            assertEquals(status, client.executeRequest(NetworkRequest(url)) { it.code })
            assertEquals(listOf(url), fast.calls.map { it.url })
        }
    }

    @Test fun shortLivedFailureRetriesOnceKeepingSizeAndFilename() = runBlocking {
        for (status in listOf(408, 502, 503, 504)) {
            val fast = FakeClient { if (it == 1) status else 200 }
            val client = PosterNetworkClient(FakeClient(), fast)
            var delivered = 0
            assertEquals(200, client.executeRequest(NetworkRequest(url)) { delivered++; it.code })
            assertEquals(1, delivered)
            assertEquals(listOf(url, alternate + path), fast.calls.map { it.url })
        }
        val down = FakeClient { throw SocketTimeoutException() }
        assertThrows(SocketTimeoutException::class.java) {
            runBlocking { PosterNetworkClient(FakeClient(), down).executeRequest(NetworkRequest(alternate + path)) { it.code } }
        }
        assertEquals(listOf(alternate + path, url), down.calls.map { it.url })
    }

    @Test fun builtInProxyMissingThumbnailFallsBackWithoutForwardingReferer() = runBlocking {
        val fast = FakeClient { if (it == 1) 404 else 200 }
        val headers = NetworkHeaders.Builder().set("Referer", "https://img.nastool.org/").build()
        val request = NetworkRequest("https://img.nastool.org/t/p$path", headers = headers)
        val client = PosterNetworkClient(FakeClient(), fast)
        assertEquals(200, client.executeRequest(request) { it.code })
        assertEquals(url, fast.calls.last().url)
        assertEquals(null, fast.calls.last().headers["Referer"])
    }

    @Test fun privateOrNonstandardRequestsUseOriginalTransportUnchanged() = runBlocking {
        val normal = FakeClient { 503 }
        val fast = FakeClient()
        val client = PosterNetworkClient(normal, fast)
        val requests = listOf(
            NetworkRequest("$url?token=test"), NetworkRequest("$url#fragment"), NetworkRequest(url, method = "POST"),
            NetworkRequest("https://image.tmdb.org.example/t/p$path"), NetworkRequest("https://custom.example/t/p$path"),
            NetworkRequest("$base/original/a.jpg"), NetworkRequest("$base/w1280/a.jpg"), NetworkRequest("$base/w342/../a.jpg"),
        ) + listOf("Cookie", "Authorization", "Referer", "X-Custom", "Cache-Control").map {
            NetworkRequest(url, headers = NetworkHeaders.Builder().set(it, "private").build())
        }
        for (request in requests) {
            assertEquals(503, client.executeRequest(request) { it.code })
            assertSame(request, normal.calls.last())
        }
        assertEquals(requests.size, normal.calls.size)
        assertEquals(0, fast.calls.size)
    }

    @Test fun cancellationAndTlsErrorsNeverSwitchHosts() {
        for (error in listOf(CancellationException(), SSLHandshakeException("test"))) {
            val fast = FakeClient { throw error }
            assertThrows(error.javaClass) {
                runBlocking { PosterNetworkClient(FakeClient(), fast).executeRequest(NetworkRequest(url)) { it.code } }
            }
            assertEquals(1, fast.calls.size)
        }
    }
}
