package xyz.doikki.videoplayer.exo;

import java.io.IOException;
import java.io.InterruptedIOException;
import java.net.ProtocolException;
import java.net.SocketTimeoutException;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import okhttp3.CacheControl;
import okhttp3.Call;
import okhttp3.Headers;
import okhttp3.HttpUrl;
import okhttp3.Interceptor;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.Response;

/** One redirect per data source, retained across close/open for adjacent progressive reads only. */
final class LocalProxyCalls implements Call.Factory {
    private static final long MAX_AGE_NS = TimeUnit.SECONDS.toNanos(60);
    private static final Pattern RANGE = Pattern.compile("bytes=(\\d+)-(\\d*)");
    private static final Pattern CONTENT_RANGE = Pattern.compile("bytes (\\d+)-(\\d+)/(\\d+|\\*)", Pattern.CASE_INSENSITIVE);

    interface Clock {
        long nanoTime();
    }

    private final Call.Factory base;
    private final Clock clock;
    private OkHttpClient localClient;
    private Request proxyKey;
    private Request target;
    private long resolvedAt;
    private long lifetimeNs;

    LocalProxyCalls(Call.Factory base, Clock clock) {
        this.base = base;
        this.clock = clock;
    }

    void invalidate() {
        proxyKey = null;
        target = null;
    }

    private static boolean isLocalProxy(Request request) {
        HttpUrl url = request.url();
        if (!"GET".equals(request.method()) || !"http".equals(url.scheme())
                || !"127.0.0.1".equals(url.host()) || !"/proxy".equals(url.encodedPath())) return false;
        String action = url.queryParameter("do");
        return action != null && !action.trim().isEmpty();
    }

    @Override
    public Call newCall(Request request) {
        if (!(base instanceof OkHttpClient) || !isLocalProxy(request)) {
            invalidate();
            return base.newCall(request);
        }
        if (localClient == null) {
            // Derive from the actual injected client, sharing its pool, DNS and proxy configuration.
            OkHttpClient.Builder builder = ((OkHttpClient) base).newBuilder().followRedirects(false);
            builder.interceptors().add(0, this::open);
            localClient = builder.build();
        }
        return localClient.newCall(request);
    }

    private Response open(Interceptor.Chain chain) throws IOException {
        Request proxy = chain.request();
        Request key = proxy.newBuilder().removeHeader("Range").removeHeader("If-Range").build();
        String range = proxy.header("Range");
        Request cached = target;
        boolean reuse = cached != null && range != null && RANGE.matcher(range).matches()
                && proxy.headers("Range").size() == 1 && proxy.headers("If-Range").size() <= 1
                && key.url().equals(proxyKey.url()) && key.headers().equals(proxyKey.headers())
                && clock.nanoTime() - resolvedAt < lifetimeNs;
        invalidate();
        if (reuse) {
            Request.Builder seek = cached.newBuilder().header("Range", range).removeHeader("If-Range");
            String validator = proxy.header("If-Range");
            if (validator != null) seek.header("If-Range", validator);
            try {
                Response direct = chain.proceed(seek.build());
                if (cached.url().equals(direct.request().url()) && validPartial(direct, range, validator)) {
                    // A successful seek must not extend the lifetime of a signed URL.
                    lifetimeNs = Math.min(lifetimeNs, reuseLifetime(direct));
                    remember(key, direct);
                    return direct;
                }
                direct.close();
            } catch (IOException error) {
                if (chain.call().isCanceled() || Thread.currentThread().isInterrupted()
                        || (error instanceof InterruptedIOException && !(error instanceof SocketTimeoutException))) {
                    throw error;
                }
            }
            // Expired signatures, ignored ranges and failed direct connections get one fresh resolution.
        }

        OkHttpClient original = (OkHttpClient) base;
        Request request = proxy;
        resolvedAt = clock.nanoTime();
        lifetimeNs = maxAge(proxy.cacheControl());
        for (int redirects = 0; ; redirects++) {
            Interceptor.Chain hop = isLocalProxy(request) ? chain.withReadTimeout(25, TimeUnit.SECONDS) : chain;
            Response response = hop.proceed(request);
            Request sent = response.request();
            lifetimeNs = Math.min(lifetimeNs, reuseLifetime(response));
            String location = response.isRedirect() ? response.header("Location") : null;
            HttpUrl next = location == null ? null : sent.url().resolve(location);
            if (next == null || !original.followRedirects() || !"GET".equals(sent.method())
                    || (!original.followSslRedirects() && !sent.url().scheme().equals(next.scheme()))) {
                if (lifetimeNs > 0 && redirects > 0 && !proxy.url().host().equals(sent.url().host())
                        && ((range == null && response.code() == 200 && "bytes".equalsIgnoreCase(response.header("Accept-Ranges")))
                        || validPartial(response, range == null ? "bytes=0-" : range, proxy.header("If-Range")))) {
                    remember(key, response);
                }
                return response;
            }
            response.close();
            if (redirects >= 20) throw new ProtocolException("Too many local proxy redirects");
            request = sameOrigin(sent.url(), next) ? sent.newBuilder().url(next).build() : playbackRequest(sent, next);
        }
    }

    private static long maxAge(CacheControl control) {
        if (control.noCache() || control.noStore()) return 0;
        int seconds = control.maxAgeSeconds();
        return seconds < 0 ? MAX_AGE_NS : Math.min(MAX_AGE_NS, TimeUnit.SECONDS.toNanos(seconds));
    }

    private static long reuseLifetime(Response response) {
        // The lookup key deliberately omits the range; never reuse a redirect varying on it.
        for (String line : response.headers("Vary")) {
            for (String value : line.split(",")) {
                String name = value.trim();
                if ("*".equals(name) || "Range".equalsIgnoreCase(name) || "If-Range".equalsIgnoreCase(name)) return 0;
            }
        }
        if (response.header("Expires") != null || response.header("Age") != null) return 0;
        return maxAge(response.cacheControl());
    }

    private void remember(Request key, Response response) {
        Request sent = response.request();
        if (!"GET".equals(sent.method()) || lifetimeNs <= 0) return;
        proxyKey = key;
        target = playbackRequest(sent, sent.url());
    }

    private static boolean sameOrigin(HttpUrl from, HttpUrl to) {
        return from.scheme().equals(to.scheme()) && from.host().equals(to.host()) && from.port() == to.port();
    }

    // OkHttp 3 strips Authorization on an origin change but forwards explicit Cookie, Host and
    // arbitrary custom credentials. Start from the last effective request, never the original map.
    private static Request playbackRequest(Request sent, HttpUrl url) {
        Request.Builder builder = new Request.Builder().url(url);
        Headers headers = sent.headers();
        for (int i = 0; i < headers.size(); i++) {
            String name = headers.name(i);
            if ("Range".equalsIgnoreCase(name) || "If-Range".equalsIgnoreCase(name)
                    || "User-Agent".equalsIgnoreCase(name) || "Referer".equalsIgnoreCase(name)
                    || "Origin".equalsIgnoreCase(name) || "Icy-MetaData".equalsIgnoreCase(name)
                    || "X-Requested-With".equalsIgnoreCase(name)
                    || "Accept".equalsIgnoreCase(name) || "Accept-Encoding".equalsIgnoreCase(name)
                    || "Accept-Language".equalsIgnoreCase(name) || "Cache-Control".equalsIgnoreCase(name)
                    || "Pragma".equalsIgnoreCase(name)) builder.addHeader(name, headers.value(i));
        }
        return builder.build();
    }

    private static boolean validPartial(Response response, String range, String validator) {
        if (response.code() != 206) return false;
        String etag = response.header("ETag");
        if (validator != null && validator.startsWith("\"") && etag != null && !validator.equals(etag)) return false;
        Matcher wanted = RANGE.matcher(range);
        Matcher actual = CONTENT_RANGE.matcher(response.header("Content-Range", ""));
        if (!wanted.matches() || !actual.matches() || !wanted.group(1).equals(actual.group(1))) return false;
        try {
            long first = Long.parseLong(actual.group(1));
            long last = Long.parseLong(actual.group(2));
            long total = "*".equals(actual.group(3)) ? -1 : Long.parseLong(actual.group(3));
            long expectedLast = wanted.group(2).isEmpty() ? total - 1 : Long.parseLong(wanted.group(2));
            if (last != expectedLast || last < first || (total >= 0 && last >= total)) return false;
            long length = response.body() == null ? -1 : response.body().contentLength();
            return length < 0 || length == last - first + 1;
        } catch (NumberFormatException invalidRange) {
            return false;
        }
    }
}
