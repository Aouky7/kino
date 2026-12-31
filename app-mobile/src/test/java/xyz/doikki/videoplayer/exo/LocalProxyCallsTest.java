package xyz.doikki.videoplayer.exo;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertSame;
import static org.junit.Assert.assertThrows;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InterruptedIOException;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Queue;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

import okhttp3.Headers;
import okhttp3.Interceptor;
import okhttp3.OkHttpClient;
import okhttp3.Protocol;
import okhttp3.Request;
import okhttp3.RequestBody;
import okhttp3.Response;
import okhttp3.ResponseBody;
import okio.Okio;

/** Real OkHttp application chains, with the last interceptor replacing all network I/O. */
public final class LocalProxyCallsTest {
    private static final String PROXY = "http://127.0.0.1:18321/proxy?do=play&id=1";
    private static final String MEDIA = "https://media.invalid/video?signature=first";
    private static final Request START = new Request.Builder().url(PROXY).build();
    private static final Request SEEK = START.newBuilder().header("Range", "bytes=7-").build();

    private long nanos;
    private final Queue<Interceptor> replies = new ArrayDeque<>();
    private final List<Request> requests = new ArrayList<>();
    private final List<Integer> timeouts = new ArrayList<>();
    private final OkHttpClient injected = new OkHttpClient.Builder().readTimeout(20, TimeUnit.SECONDS)
            .addInterceptor(chain -> {
                requests.add(chain.request());
                timeouts.add(chain.readTimeoutMillis());
                return replies.remove().intercept(chain);
            }).build();
    private final LocalProxyCalls calls = new LocalProxyCalls(injected, () -> nanos);

    @Test public void onlyLocalProxyGetsUseLongerReadTimeout() throws IOException {
        for (Request request : Arrays.asList(
                START.newBuilder().head().build(),
                START.newBuilder().post(RequestBody.create(null, new byte[0])).build(),
                START.newBuilder().url("https://127.0.0.1/proxy?do=play").build(),
                START.newBuilder().url("http://127.0.0.1.invalid/proxy?do=play").build(),
                START.newBuilder().url("http://127.0.0.1/proxy?go=live").build(),
                START.newBuilder().url("http://127.0.0.1/proxy?do=").build(),
                START.newBuilder().url("http://127.0.0.1/proxy/other?do=play").build())) {
            enqueue(200);
            open(request, 200);
            assertSame(request, requests.get(requests.size() - 1));
            assertEquals(20000, (int) timeouts.get(timeouts.size() - 1));
        }
        enqueue(200);
        open(START, 200);
        assertEquals(25000, (int) timeouts.get(timeouts.size() - 1));
        assertEquals(20000, injected.readTimeoutMillis());
        assertTrue(injected.followRedirects());
        assertEquals(1, injected.interceptors().size());
    }

    @Test public void crossOriginFiltersCredentialsOnFirstHopAndEverySeek() throws IOException {
        Request start = START.newBuilder().header("User-Agent", "fixture").header("Referer", "https://source.invalid/")
                .header("X-Requested-With", "XMLHttpRequest")
                .header("Origin", "https://source.invalid").header("Icy-MetaData", "1").header("Accept-Encoding", "identity")
                .header("Cookie", "private").header("AuThOrIzAtIoN", "private").header("X-Api-Key", "private")
                .header("Proxy-Authorization", "private").header("Host", "127.0.0.1:18321").build();
        enqueue(302, "Location", "/resolve");
        enqueue(307, "Location", "http://127.0.0.1:18322/other");
        enqueue(302, "Location", MEDIA);
        replies.add(chain -> reply(chain.request().newBuilder().removeHeader("Origin").build(), 200, "Accept-Ranges", "bytes"));
        open(start, 200);
        enqueue(206, "Content-Range", "bytes 7-9/10", "ETag", "\"one\"");
        open(start.newBuilder().header("Range", "bytes=7-").header("If-Range", "\"one\"").build(), 206);
        enqueue(206, "Content-Range", "bytes 2-4/10");
        open(start.newBuilder().header("Range", "bytes=2-4").build(), 206);

        assertEquals(Arrays.asList(25000, 20000, 20000, 20000, 20000, 20000), timeouts);
        assertEquals("private", requests.get(1).header("Cookie"));
        assertEquals("private", requests.get(1).header("Authorization"));
        for (Request request : requests.subList(2, 6)) {
            for (String name : Arrays.asList("Cookie", "Authorization", "X-Api-Key", "Proxy-Authorization", "Host")) {
                assertNull(name, request.header(name));
            }
            assertEquals("fixture", request.header("User-Agent"));
            assertEquals("XMLHttpRequest", request.header("X-Requested-With"));
            assertEquals("https://source.invalid/", request.header("Referer"));
            assertEquals("identity", request.header("Accept-Encoding"));
            assertEquals("1", request.header("Icy-MetaData"));
        }
        assertEquals(MEDIA, url(4));
        assertNull(requests.get(4).header("Origin"));
        assertEquals("\"one\"", requests.get(4).header("If-Range"));
        assertEquals("bytes=2-4", requests.get(5).header("Range"));
        assertNull(requests.get(5).header("If-Range"));
    }

    @Test public void invalidDirectResponseIsClosedAndReresolvedOnlyOnce() throws IOException {
        Request seek = SEEK.newBuilder().header("If-Range", "\"one\"").build();
        for (int code : new int[] {403, 416, 200, 302, 206}) {
            seed();
            int index = requests.size();
            AtomicBoolean closed = new AtomicBoolean();
            replies.add(chain -> reply(chain.request(), code, "Location", "https://login.invalid/", "Content-Range", "bytes 8-9/10")
                    .newBuilder().body(ResponseBody.create(null, 0, Okio.buffer(Okio.source(new ByteArrayInputStream(new byte[0]) {
                        @Override public void close() { closed.set(true); }
                    })))).build());
            enqueue(302, "Location", "https://fresh.invalid/media");
            enqueue(206, "Content-Range", "bytes 7-9/10");
            open(seek, 206);
            assertTrue(closed.get());
            assertEquals(MEDIA, url(index));
            assertEquals(PROXY, url(index + 1));
            assertEquals("https://fresh.invalid/media", url(index + 2));
            assertEquals("\"one\"", requests.get(index + 2).header("If-Range"));
            enqueue(206, "Content-Range", "bytes 7-9/10");
            open(seek, 206);
            assertEquals("https://fresh.invalid/media", url(index + 3));
        }
    }

    @Test public void conflictingEntityOrTransportFailureFallsBackButInterruptionDoesNot() throws IOException {
        seed();
        enqueue(206, "Content-Range", "bytes 7-9/10", "ETag", "\"other\"");
        enqueue(403);
        open(SEEK.newBuilder().header("If-Range", "\"expected\"").build(), 403);
        assertEquals(PROXY, url(3));
        seed();
        replies.add(chain -> { throw new IOException("stale connection"); });
        enqueue(503);
        open(SEEK, 503);
        assertEquals(PROXY, url(7));
        seed();
        replies.add(chain -> { throw new InterruptedIOException(); });
        assertThrows(InterruptedIOException.class, () -> open(SEEK, 206));
        enqueue(403);
        open(SEEK, 403);
        assertEquals(PROXY, url(11));
    }

    @Test public void reuseRequiresSameResourceHeadersAndSingleRange() throws IOException {
        for (Request request : Arrays.asList(START, SEEK.newBuilder().url(PROXY + "2").build(),
                SEEK.newBuilder().header("Authorization", "changed").build(),
                SEEK.newBuilder().addHeader("range", "bytes=2-").build(),
                SEEK.newBuilder().header("Range", "bytes=0-2,7-9").build(),
                SEEK.newBuilder().url("https://elsewhere.invalid/").build())) {
            seed();
            enqueue(200);
            open(request, 200);
            assertEquals(request.url().toString(), url(requests.size() - 1));
            enqueue(403);
            open(SEEK, 403);
            assertEquals(PROXY, url(requests.size() - 1));
        }
    }

    @Test public void redirectIsPerSourceAndItsLifetimeDoesNotSlide() throws IOException {
        seed();
        enqueue(403);
        new LocalProxyCalls(injected, () -> nanos).newCall(SEEK).execute().close();
        assertEquals(PROXY, url(2));
        nanos = TimeUnit.SECONDS.toNanos(59);
        enqueue(206, "Content-Range", "bytes 7-9/10");
        open(SEEK, 206);
        assertEquals(MEDIA, url(3));
        nanos = TimeUnit.SECONDS.toNanos(60);
        enqueue(403);
        open(SEEK, 403);
        assertEquals(PROXY, url(4));
        seed();
        calls.invalidate();
        enqueue(403);
        open(SEEK, 403);
        assertEquals(PROXY, url(7));
    }

    @Test public void notEverySuccessfulHopIsReusable() throws IOException {
        enqueue(302, "Location", MEDIA, "Cache-Control", "no-store");
        enqueue(200, "Accept-Ranges", "bytes");
        open(START, 200);
        enqueue(302, "Location", MEDIA);
        enqueue(200);
        open(SEEK, 200);
        enqueue(302, "Location", "/local-file");
        enqueue(206, "Content-Range", "bytes 7-9/10");
        open(SEEK, 206);
        enqueue(403);
        open(SEEK, 403);
        for (int index : new int[] {0, 2, 4, 6}) assertEquals(PROXY, url(index));
    }

    @Test public void shortOrInconsistentSeekMustResolveThroughTheProxy() throws IOException {
        for (String contentRange : Arrays.asList("bytes 7-8/10", "bytes 7-9/10")) {
            seed();
            replies.add(chain -> reply(chain.request(), 206, "Content-Range", contentRange).newBuilder()
                    .body(ResponseBody.create(null, new byte[2])).build());
            enqueue(403);
            open(SEEK, 403);
            assertEquals(PROXY, url(requests.size() - 1));
        }
    }

    @Test public void everyRedirectMustPermitReuseAcrossRanges() throws IOException {
        for (String[] policy : new String[][] {{"Cache-Control", "no-cache"}, {"Cache-Control", "max-age=0"},
                {"Vary", "Accept, Range"}, {"Vary", "if-range"}, {"Vary", "*"}}) {
            enqueue(302, "Location", MEDIA, policy[0], policy[1]);
            enqueue(200, "Accept-Ranges", "bytes");
            open(START, 200);
            enqueue(403);
            open(SEEK, 403);
            assertEquals(PROXY, url(requests.size() - 1));
        }
        enqueue(302, "Location", MEDIA, "Cache-Control", "max-age=2");
        enqueue(200, "Accept-Ranges", "bytes");
        open(START, 200);
        nanos = TimeUnit.SECONDS.toNanos(2);
        enqueue(403);
        open(SEEK, 403);
        assertEquals(PROXY, url(requests.size() - 1));
    }

    @Test public void clientRedirectPolicyIsRespected() throws IOException {
        for (OkHttpClient client : Arrays.asList(injected.newBuilder().followRedirects(false).build(),
                injected.newBuilder().followSslRedirects(false).build())) {
            enqueue(302, "Location", MEDIA);
            try (Response result = new LocalProxyCalls(client, () -> nanos).newCall(START).execute()) {
                assertEquals(302, result.code());
            }
        }
        assertEquals(Arrays.asList(25000, 25000), timeouts);
    }

    private void seed() throws IOException {
        enqueue(302, "Location", MEDIA);
        enqueue(200, "Accept-Ranges", "bytes");
        open(START, 200);
    }

    private String url(int index) {
        return requests.get(index).url().toString();
    }

    private void enqueue(int code, String... headers) {
        replies.add(chain -> reply(chain.request(), code, headers));
    }

    private static Response reply(Request request, int code, String... headers) {
        return new Response.Builder().request(request).protocol(Protocol.HTTP_1_1).code(code).message("fixture")
                .headers(Headers.of(headers)).body(ResponseBody.create(null, new byte[code == 206 ? 3 : 0])).build();
    }

    private void open(Request request, int code) throws IOException {
        try (Response response = calls.newCall(request).execute()) {
            assertEquals(code, response.code());
        }
    }
}
