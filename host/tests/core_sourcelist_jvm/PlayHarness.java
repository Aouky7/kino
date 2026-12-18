import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.Movie;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.viewmodel.SourceViewModel;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.gson.JsonPrimitive;
import core.sourcelist.fixture.ListBridge;
import java.lang.reflect.Field;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.regex.Pattern;

/**
 * Dual-DEX JVM replay of the SourceViewModel B3 playback / push-URL seam.
 *
 * <p>One side at a time runs {@code SourceViewModel} and its {@code $21}, {@code $21$1},
 * {@code $22}, {@code $23}, {@code $24} and {@code $PushUrl} classes from the side's own
 * converted jar; Android, LiveData, OkGo, Spider, ApiConfig, Hawk and the Gson libraries are
 * doubles. Both sides are driven by the same fixture bytes, so byte-identical observations
 * prove that the Java take-over of the B3 bodies did not change what callers can see.
 *
 * <p>Every observable is a pure function of the fixture except the wall-clock values the bodies
 * themselves print ({@code elapsedMs=<digits>}), which are normalised to {@code elapsedMs=*}.
 * The request sequence number {@code playRequestSeq} starts at zero for every case (a fresh
 * view-model per case), so the traces it carries stay comparable.
 *
 * <p>Events are split by thread role: the replay driver ({@code events.main}) and every pool
 * thread the bodies hand work to ({@code events.pool}). The {@code $21} spider worker runs on
 * {@code spThreadPool} and posts its result back through {@code mainHandler}, so the arrival
 * order of the two groups is a genuine race while each group's own order is not. Observations
 * carry both groups and never a flat list, and the recorded OkGo traffic is split the same way.
 */
public final class PlayHarness {
    private PlayHarness() { }

    private static final String VM = "com.github.tvbox.osc.viewmodel.";
    private static final String[] TARGET_CLASSES = {
        VM + "SourceViewModel",
        VM + "SourceViewModel$21",
        VM + "SourceViewModel$21$1",
        VM + "SourceViewModel$22",
        VM + "SourceViewModel$23",
        VM + "SourceViewModel$24",
        VM + "SourceViewModel$PushUrl",
        "com.github.tvbox.osc.util.DefaultConfig",
        "com.github.tvbox.osc.bean.AbsXml",
        "com.github.tvbox.osc.bean.Movie",
        "com.github.tvbox.osc.bean.Movie$Video",
        "com.github.tvbox.osc.bean.Movie$Video$UrlBean",
        "com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo",
        "com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo$InfoBean",
        "com.github.tvbox.osc.bean.SourceBean",
    };
    private static final String[] LIBRARY_CLASSES = {
        "com.google.gson.Gson",
    };
    /** Out-of-seam providers the harness supplies itself; they must NOT come from either jar. */
    private static final String[] SHADOWED_CLASSES = {
        "com.github.tvbox.osc.util.thunder.Thunder",
        "com.github.tvbox.osc.util.thunder.Thunder$ThunderCallback",
        "com.github.catvod.net.OkHttp",
        "android.net.Uri",
        "com.github.tvbox.osc.api.ApiConfig",
        "com.github.tvbox.osc.util.LOG",
        "com.github.catvod.crawler.Spider",
    };

    private static final Pattern ELAPSED = Pattern.compile("elapsedMs=\\d+");

    private static final String JSON_VIDEO = "{\"url\":\"https://cdn.invalid/v.mp4\"}";
    private static final String JSON_PARSE = "{\"parse\":1,\"url\":\"https://cdn.invalid/v.m3u8\"}";
    private static final String JSON_ARRAY_URL = "{\"url\":\"[\\\"video://https://cdn.invalid/a\\\","
            + "\\\"https://cdn.invalid/b\\\"]\"}";

    public static void main(String[] args) throws Exception {
        if (args.length == 2 && "--emit-fixtures".equals(args[0])) {
            Files.write(Paths.get(args[1]), fixtures().toString().getBytes(StandardCharsets.UTF_8));
            System.exit(0);
        }
        if (args.length < 4) {
            throw new IllegalArgumentException(
                    "usage: PlayHarness <fixtures.json> <observations.json> <source.jar>"
                            + " <libraries.jar> [origins.json]");
        }
        String fixturePath = args[0];
        String outputPath = args[1];
        JsonObject origins = verifyOrigins(Paths.get(args[2]).toRealPath(),
                Paths.get(args[3]).toRealPath());
        if (args.length > 4) {
            Files.write(Paths.get(args[4]), origins.toString().getBytes(StandardCharsets.UTF_8));
        }
        String raw = new String(Files.readAllBytes(Paths.get(fixturePath)), StandardCharsets.UTF_8);
        JsonArray cases = JsonParser.parseString(raw).getAsJsonArray();
        JsonArray out = new JsonArray();
        List<String> failures = new ArrayList<String>();
        for (JsonElement element : cases) {
            JsonObject testCase = element.getAsJsonObject();
            JsonObject observation = runCase(testCase);
            out.add(observation);
            verifyExpectations(testCase, observation, failures);
        }
        Files.write(Paths.get(outputPath), out.toString().getBytes(StandardCharsets.UTF_8));
        for (String line : failures) System.err.println("FAIL " + line);
        System.err.println("cases=" + out.size() + " failures=" + failures.size());
        System.exit(failures.isEmpty() ? 0 : 1);
    }

    // ---- origin proof ----

    private static JsonObject verifyOrigins(Path expectedSource, Path expectedLibrary) throws Exception {
        ClassLoader loader = PlayHarness.class.getClassLoader();
        JsonObject origins = new JsonObject();
        for (String name : TARGET_CLASSES) checkOrigin(name, expectedSource, loader, origins);
        for (String name : LIBRARY_CLASSES) checkOrigin(name, expectedLibrary, loader, origins);
        JsonObject harnessOrigins = new JsonObject();
        for (String name : SHADOWED_CLASSES) {
            Path location = codeSource(name, loader);
            if (location.equals(expectedSource) || location.equals(expectedLibrary)) {
                throw new AssertionError("Out-of-seam double shadowed away for " + name + ": " + location);
            }
            if (!Files.isDirectory(location)) {
                throw new AssertionError("Out-of-seam double is not a harness class: " + name
                        + " -> " + location);
            }
            harnessOrigins.addProperty(name, location.toString());
        }
        JsonObject report = new JsonObject();
        report.addProperty("targetOriginsVerified", true);
        report.addProperty("libraryOriginVerified", true);
        report.addProperty("harnessOriginVerified", true);
        report.addProperty("expectedSourceJar", expectedSource.toString());
        report.addProperty("expectedLibraryJar", expectedLibrary.toString());
        report.add("origins", origins);
        report.add("harnessOrigins", harnessOrigins);
        return report;
    }

    private static void checkOrigin(String name, Path expected, ClassLoader loader, JsonObject origins)
            throws Exception {
        Path actual = codeSource(name, loader);
        if (!expected.equals(actual)) {
            throw new AssertionError("Wrong CodeSource for " + name + ": " + actual + " expected " + expected);
        }
        origins.addProperty(name, actual.toString());
    }

    private static Path codeSource(String name, ClassLoader loader) throws Exception {
        Class<?> type = Class.forName(name, false, loader);
        if (type.getClassLoader() != loader) {
            throw new AssertionError("Unexpected class loader for " + name);
        }
        if (type.getProtectionDomain() == null || type.getProtectionDomain().getCodeSource() == null) {
            throw new AssertionError("Missing CodeSource for " + name);
        }
        URL location = type.getProtectionDomain().getCodeSource().getLocation();
        return Paths.get(location.toURI()).toRealPath();
    }

    // ---- one case ----

    private static JsonObject runCase(JsonObject testCase) {
        ListBridge.reset();
        ListBridge.beginCase();
        JsonObject observation = new JsonObject();
        observation.addProperty("name", string(testCase, "name"));
        observation.addProperty("entry", string(testCase, "entry"));
        Object held = null;
        boolean quiesced = false;
        SourceViewModel model = null;
        try {
            if (!awaitQuiescence()) harnessFailure(observation, "pools not drained before the case");
            clearStaticCaches();
            configure(testCase);
            model = new SourceViewModel();
            if (testCase.has("resolvePushDetails") && !testCase.get("resolvePushDetails").isJsonNull()) {
                model.setResolvePushDetails(bool(testCase, "resolvePushDetails"));
            }
            held = invoke(model, testCase);
        } catch (Throwable failure) {
            observation.addProperty("exception", describe(failure));
        }
        try {
            quiesced = awaitQuiescence();
            if (!quiesced) harnessFailure(observation, "pools not drained after the case");
        } catch (Throwable failure) {
            observation.addProperty("quiescenceFailure", describe(failure));
        }
        observation.add("ret", dumpValue(held));
        observation.add("playResult",
                model == null ? JsonNull.INSTANCE : dumpJson(model.playResult.getValue()));
        JsonArray mainEvents = new JsonArray();
        JsonArray poolEvents = new JsonArray();
        int posts = 0;
        for (String item : ListBridge.EVENTS_MAIN) {
            if (item.startsWith("setValue:") || item.startsWith("postValue:")) posts++;
            mainEvents.add(normalise(item));
        }
        for (String item : ListBridge.EVENTS_POOL) {
            if (item.startsWith("setValue:") || item.startsWith("postValue:")) posts++;
            poolEvents.add(normalise(item));
        }
        observation.add("events.main", mainEvents);
        observation.add("events.pool", poolEvents);
        JsonArray mainRequests = new JsonArray();
        JsonArray poolRequests = new JsonArray();
        for (String item : ListBridge.REQUESTS_MAIN) mainRequests.add(item);
        for (String item : ListBridge.REQUESTS_POOL) poolRequests.add(item);
        observation.add("requestsMain", mainRequests);
        observation.add("requestsPool", poolRequests);
        observation.addProperty("postValueCount", posts);
        observation.addProperty("quiesced", quiesced);
        return observation;
    }

    private static Object invoke(SourceViewModel model, JsonObject testCase) throws Exception {
        String entry = string(testCase, "entry");
        String value = nullableString(testCase, "value");
        if ("getPlay".equals(entry)) {
            model.getPlay(nullableString(testCase, "sourceKey"), nullableString(testCase, "playFlag"),
                    nullableString(testCase, "proKey"), nullableString(testCase, "url"),
                    nullableString(testCase, "subtKey"));
            return null;
        }
        if ("decodePushUrl".equals(entry)) return model.decodePushUrl(value);
        if ("parsePushUrl".equals(entry)) return model.parsePushUrl(value);
        if ("createPushUrl".equals(entry)) return model.createPushUrl(value);
        if ("parseMarkedHeaders".equals(entry)) {
            SourceViewModel.PushUrl pushUrl = model.createPushUrl(value);
            boolean parsed = model.parseMarkedHeaders(pushUrl);
            JsonObject out = new JsonObject();
            out.addProperty("parsed", parsed);
            out.add("pushUrl", dumpPushUrl(pushUrl));
            return out;
        }
        if ("createPushDetail".equals(entry)) {
            return model.createPushDetail(value, nullableString(testCase, "sourceKey"));
        }
        if ("normalizePlayerResult".equals(entry)) {
            return model.normalizePlayerResult(new org.json.JSONObject(value));
        }
        if ("getFixUrl".equals(entry)) return model.getFixUrl(value);
        if ("getFixUrlTimed".equals(entry)) {
            return model.getFixUrl(value, longValue(testCase, "timeout", 20L));
        }
        if ("getFixUrlDirect".equals(entry)) return model.getFixUrlDirect(value);
        if ("containsHttpPushUrl".equals(entry)) return model.containsHttpPushUrl(value);
        if ("isHttpPushUrl".equals(entry)) return model.isHttpPushUrl(value);
        if ("isCastPushUrl".equals(entry)) return model.isCastPushUrl(value);
        if ("isDirectPushVideo".equals(entry)) return model.isDirectPushVideo(value);
        if ("shouldSniffPushUrl".equals(entry)) return model.shouldSniffPushUrl(value);
        if ("shouldDirectPlay".equals(entry)) {
            return model.shouldDirectPlay(ListBridge.SOURCES.get(string(testCase, "sourceKey")), value);
        }
        if ("isPushFallback".equals(entry)) {
            return model.isPushFallback(value,
                    ListBridge.SOURCES.get(nullableString(testCase, "sourceKey")));
        }
        throw new IllegalArgumentException("unknown entry " + entry);
    }

    private static String describe(Throwable failure) {
        return failure.getClass().getName() + ": " + failure.getMessage();
    }

    private static String normalise(String event) {
        return ELAPSED.matcher(event).replaceAll("elapsedMs=*");
    }

    // ---- deterministic quiescence ----

    private static boolean awaitQuiescence() throws Exception {
        boolean spider = awaitPool("spThreadPool", staticField("spThreadPool"));
        boolean prepare = awaitPool("httpPrepareThreadPool", staticField("httpPrepareThreadPool"));
        return spider && prepare;
    }

    private static boolean poolDrained(ExecutorService pool) throws Exception {
        long deadline = System.currentTimeMillis() + 60000L;
        while (System.currentTimeMillis() < deadline) {
            ThreadPoolExecutor executor = behindDelegation(pool);
            if (executor == null
                    || (executor.getActiveCount() == 0 && executor.getQueue().isEmpty())) break;
            Thread.sleep(10L);
        }
        for (int handshake = 0; handshake < 3; handshake++) {
            CountDownLatch latch = new CountDownLatch(1);
            pool.execute(new Barrier(latch));
            long remaining = deadline - System.currentTimeMillis();
            if (remaining <= 0L || !latch.await(remaining, TimeUnit.MILLISECONDS)) return false;
        }
        return true;
    }

    private static boolean awaitPool(String name, Object poolObject) throws Exception {
        long startedAt = System.currentTimeMillis();
        boolean drained = poolDrained((ExecutorService) poolObject);
        if (Boolean.getBoolean("harness.timing")) {
            System.err.println("pool " + name + " drained=" + drained + " "
                    + (System.currentTimeMillis() - startedAt) + " ms");
        }
        return drained;
    }

    private static ThreadPoolExecutor behindDelegation(Object pool) {
        Object current = pool;
        for (int depth = 0; depth < 4 && current != null; depth++) {
            if (current instanceof ThreadPoolExecutor) return (ThreadPoolExecutor) current;
            Field field = fieldNamed(current.getClass(), "e");
            if (field == null) return null;
            try {
                field.setAccessible(true);
                current = field.get(current);
            } catch (Exception failure) {
                return null;
            }
        }
        return null;
    }

    private static Field fieldNamed(Class<?> type, String name) {
        for (Class<?> current = type; current != null; current = current.getSuperclass()) {
            try {
                return current.getDeclaredField(name);
            } catch (NoSuchFieldException missing) {
                // keep walking up
            }
        }
        return null;
    }

    private static final class Barrier implements Runnable {
        private final CountDownLatch latch;

        Barrier(CountDownLatch latch) { this.latch = latch; }

        public void run() {
            Thread.interrupted();
            latch.countDown();
        }
    }

    // ---- fixture configuration ----

    private static void clearStaticCaches() throws Exception {
        ((Map) staticField("extendCache")).clear();
    }

    private static Object staticField(String name) throws Exception {
        Field field = SourceViewModel.class.getDeclaredField(name);
        field.setAccessible(true);
        return field.get(null);
    }

    private static void configure(JsonObject testCase) throws Exception {
        if (testCase.has("sources")) {
            for (JsonElement element : testCase.getAsJsonArray("sources")) {
                JsonObject spec = element.getAsJsonObject();
                SourceBean bean = new SourceBean();
                bean.setKey(nullableString(spec, "key"));
                bean.setName(nullableString(spec, "name"));
                bean.setType(spec.has("type") ? spec.get("type").getAsInt() : 0);
                bean.setApi(nullableString(spec, "api"));
                bean.setExt(nullableString(spec, "ext"));
                bean.setPush(spec.has("push") ? spec.get("push").getAsInt() : 0);
                bean.setPlayerUrl(nullableString(spec, "playerUrl"));
                ListBridge.SOURCES.put(bean.getKey(), bean);
            }
        }
        ListBridge.httpBody = nullableString(testCase, "httpBody");
        ListBridge.httpCode = intValue(testCase, "httpCode", 200);
        ListBridge.httpThrows = bool(testCase, "httpThrows");
        ListBridge.spiderPlay = nullableString(testCase, "spiderPlay");
        ListBridge.spiderPlayThrows = bool(testCase, "spiderPlayThrows");
        ListBridge.vipParseFlags = nullableString(testCase, "vipParseFlags");
        if (ListBridge.vipParseFlags == null) ListBridge.vipParseFlags = "";
        ListBridge.okHttpBody = nullableString(testCase, "okHttpBody");
        ListBridge.okHttpHoldMs = testCase.has("okHttpHoldMs")
                ? testCase.get("okHttpHoldMs").getAsLong() : 0L;
        ListBridge.armOkHttpHold();
        ListBridge.okHttpThrows = bool(testCase, "okHttpThrows");
        if (testCase.has("extendCache")) {
            JsonObject warm = testCase.getAsJsonObject("extendCache");
            Map cache = (Map) staticField("extendCache");
            cache.put(extendCacheKey(warm.get("url").getAsString()),
                    warm.get("body").getAsString());
        }
    }

    private static String extendCacheKey(String url) throws Exception {
        Class<?> md5 = Class.forName("com.github.tvbox.osc.util.MD5");
        return (String) md5.getMethod("string2MD5", String.class).invoke(null, url);
    }

    private static void harnessFailure(JsonObject observation, String text) {
        JsonArray failures = observation.getAsJsonArray("harnessFailures");
        if (failures == null) {
            failures = new JsonArray();
            observation.add("harnessFailures", failures);
        }
        failures.add(text);
    }

    // ---- observables ----

    private static JsonElement dumpValue(Object value) {
        if (value == null) return JsonNull.INSTANCE;
        if (value instanceof JsonElement) return (JsonElement) value;
        if (value instanceof org.json.JSONObject || value instanceof org.json.JSONArray) {
            return JsonParser.parseString(value.toString());
        }
        if (value instanceof AbsXml) return dumpAbsXml((AbsXml) value);
        if (value instanceof SourceViewModel.PushUrl) return dumpPushUrl(value);
        if (value instanceof Boolean) return new JsonPrimitive((Boolean) value);
        if (value instanceof Number) return new JsonPrimitive((Number) value);
        return new JsonPrimitive(String.valueOf(value));
    }

    private static JsonElement dumpJson(Object value) {
        if (value == null) return JsonNull.INSTANCE;
        if (value instanceof org.json.JSONObject || value instanceof org.json.JSONArray) {
            return JsonParser.parseString(value.toString());
        }
        return new JsonPrimitive(String.valueOf(value));
    }

    private static JsonElement dumpPushUrl(Object pushUrl) {
        if (pushUrl == null) return JsonNull.INSTANCE;
        SourceViewModel.PushUrl url = (SourceViewModel.PushUrl) pushUrl;
        JsonObject out = new JsonObject();
        out.addProperty("url", url.url);
        List<String> keys = new ArrayList<String>();
        for (Object key : url.headers.keySet()) keys.add(String.valueOf(key));
        Collections.sort(keys);
        StringBuilder builder = new StringBuilder();
        for (String key : keys) {
            if (builder.length() > 0) builder.append(';');
            builder.append(key).append('=').append(String.valueOf(url.headers.get(key)));
        }
        out.addProperty("headers", builder.toString());
        return out;
    }

    private static JsonElement dumpAbsXml(AbsXml xml) {
        if (xml == null) return JsonNull.INSTANCE;
        JsonObject out = new JsonObject();
        out.addProperty("sourceKey", xml.sourceKey);
        out.addProperty("searchToken", xml.searchToken);
        out.addProperty("msg", xml.msg);
        Movie movie = xml.movie;
        out.addProperty("movieNull", movie == null);
        if (movie != null) {
            out.addProperty("page", movie.page);
            out.addProperty("pagecount", movie.pagecount);
            out.addProperty("pagesize", movie.pagesize);
            out.addProperty("recordcount", movie.recordcount);
            List videos = movie.videoList;
            out.addProperty("videoListNull", videos == null);
            out.addProperty("videoCount", videos == null ? -1 : videos.size());
            JsonArray rows = new JsonArray();
            if (videos != null) {
                for (Object item : videos) rows.add(dumpVideo((Movie.Video) item));
            }
            out.add("videos", rows);
        }
        return out;
    }

    private static JsonElement dumpVideo(Movie.Video video) {
        if (video == null) return JsonNull.INSTANCE;
        JsonObject out = new JsonObject();
        out.addProperty("id", video.id);
        out.addProperty("name", video.name);
        out.addProperty("type", video.type);
        out.addProperty("sourceKey", video.sourceKey);
        out.addProperty("action", video.action);
        out.addProperty("note", video.note);
        Movie.Video.UrlBean urlBean = video.urlBean;
        out.addProperty("urlBeanNull", urlBean == null);
        List infoList = urlBean == null ? null : urlBean.infoList;
        out.addProperty("urlInfoCount", infoList == null ? -1 : infoList.size());
        JsonArray infos = new JsonArray();
        if (infoList != null) {
            for (Object item : infoList) infos.add(dumpUrlInfo((Movie.Video.UrlBean.UrlInfo) item));
        }
        out.add("infoList", infos);
        return out;
    }

    private static JsonElement dumpUrlInfo(Movie.Video.UrlBean.UrlInfo urlInfo) {
        if (urlInfo == null) return JsonNull.INSTANCE;
        JsonObject out = new JsonObject();
        out.addProperty("flag", urlInfo.flag);
        out.addProperty("urls", urlInfo.urls);
        List beans = urlInfo.beanList;
        out.addProperty("beanCount", beans == null ? -1 : beans.size());
        JsonArray rows = new JsonArray();
        if (beans != null) {
            for (Object item : beans) {
                Movie.Video.UrlBean.UrlInfo.InfoBean bean =
                        (Movie.Video.UrlBean.UrlInfo.InfoBean) item;
                if (bean == null) {
                    rows.add(JsonNull.INSTANCE);
                    continue;
                }
                JsonObject row = new JsonObject();
                row.addProperty("name", bean.name);
                row.addProperty("url", bean.url);
                rows.add(row);
            }
        }
        out.add("beanList", rows);
        return out;
    }

    // ---- assertions ----

    private static void verifyExpectations(JsonObject testCase, JsonObject observation,
                                           List<String> failures) {
        String name = string(testCase, "name");
        JsonArray harnessFailures = observation.getAsJsonArray("harnessFailures");
        if (harnessFailures != null) {
            for (JsonElement item : harnessFailures) {
                failures.add(name + " harness: " + item.getAsString());
            }
        }
        if (testCase.has("expect")) {
            for (Map.Entry<String, JsonElement> entry : testCase.getAsJsonObject("expect").entrySet()) {
                JsonElement actual = path(observation, entry.getKey());
                if (!entry.getValue().equals(actual)) {
                    failures.add(name + " " + entry.getKey() + " expected " + entry.getValue()
                            + " but was " + actual);
                }
            }
        }
        List<String> events = new ArrayList<String>();
        for (String group : new String[] {"events.main", "events.pool"}) {
            JsonArray recorded = observation.getAsJsonArray(group);
            if (recorded == null) continue;
            for (JsonElement item : recorded) events.add(item.getAsString());
        }
        if (testCase.has("eventsContain")) {
            for (JsonElement wanted : testCase.getAsJsonArray("eventsContain")) {
                if (!events.contains(wanted.getAsString())) {
                    failures.add(name + " missing event " + wanted.getAsString());
                }
            }
        }
        if (testCase.has("eventsExclude")) {
            for (JsonElement unwanted : testCase.getAsJsonArray("eventsExclude")) {
                for (String event : events) {
                    if (event.contains(unwanted.getAsString())) {
                        failures.add(name + " unexpected event " + unwanted.getAsString());
                        break;
                    }
                }
            }
        }
        List<String> traffic = new ArrayList<String>();
        for (String group : new String[] {"requestsMain", "requestsPool"}) {
            JsonArray recorded = observation.getAsJsonArray(group);
            if (recorded == null) continue;
            for (JsonElement item : recorded) traffic.add(item.getAsString());
        }
        if (testCase.has("requestsContain")) {
            for (JsonElement wanted : testCase.getAsJsonArray("requestsContain")) {
                if (!traffic.contains(wanted.getAsString())) {
                    failures.add(name + " missing request " + wanted.getAsString());
                }
            }
        }
    }

    private static JsonElement path(JsonObject observation, String dotted) {
        JsonElement current = observation;
        for (String part : dotted.split("\\.")) {
            if (current == null) return JsonNull.INSTANCE;
            if (current.isJsonArray()) {
                int index;
                try {
                    index = Integer.parseInt(part);
                } catch (NumberFormatException failure) {
                    return JsonNull.INSTANCE;
                }
                JsonArray array = current.getAsJsonArray();
                if (index < 0 || index >= array.size()) return JsonNull.INSTANCE;
                current = array.get(index);
            } else if (current.isJsonObject()) {
                current = current.getAsJsonObject().get(part);
            } else {
                return JsonNull.INSTANCE;
            }
        }
        return current == null ? JsonNull.INSTANCE : current;
    }

    // ---- fixtures ----

    private static JsonArray fixtures() {
        JsonArray cases = new JsonArray();
        pushDirect(cases);
        pushFallback(cases);
        missingSource(cases);
        typeZeroOne(cases);
        typeFour(cases);
        spider(cases);
        pushUrlParsing(cases);
        pushDetail(cases);
        fixUrl(cases);
        judgements(cases);
        return cases;
    }

    // Small helpers shared by the case builders.
    static JsonObject row(String name, String entry) {
        JsonObject row = new JsonObject();
        row.addProperty("name", name);
        row.addProperty("entry", entry);
        return row;
    }

    static void expect(JsonObject row, String path, JsonElement value) {
        JsonObject expect = row.has("expect") ? row.getAsJsonObject("expect") : new JsonObject();
        expect.add(path, value);
        row.add("expect", expect);
    }

    static void expectText(JsonObject row, String path, String value) {
        expect(row, path, new JsonPrimitive(value));
    }

    static void expectNull(JsonObject row, String path) {
        expect(row, path, JsonNull.INSTANCE);
    }

    static void expectCount(JsonObject row, String path, int value) {
        expect(row, path, new JsonPrimitive(Integer.valueOf(value)));
    }

    static void expectFlag(JsonObject row, String path, boolean value) {
        expect(row, path, new JsonPrimitive(Boolean.valueOf(value)));
    }

    static void eventsContain(JsonObject row, String... items) {
        JsonArray values = new JsonArray();
        for (String item : items) values.add(item);
        row.add("eventsContain", values);
    }

    static void eventsExclude(JsonObject row, String... items) {
        JsonArray values = new JsonArray();
        for (String item : items) values.add(item);
        row.add("eventsExclude", values);
    }

    static void requestsContain(JsonObject row, String... items) {
        JsonArray values = new JsonArray();
        for (String item : items) values.add(item);
        row.add("requestsContain", values);
    }

    static void sources(JsonObject row, JsonObject... beans) {
        JsonArray list = new JsonArray();
        for (JsonObject bean : beans) list.add(bean);
        row.add("sources", list);
    }

    static JsonObject bean(String key, String name, int type, String api, String ext) {
        JsonObject bean = new JsonObject();
        bean.addProperty("key", key);
        bean.addProperty("name", name);
        bean.addProperty("type", type);
        bean.addProperty("api", api);
        bean.addProperty("ext", ext);
        return bean;
    }

    // ---- case builders ----

    private static void pushDirect(JsonArray cases) {
        JsonObject row = row("play-direct-push-disabled", "getPlay");
        row.addProperty("resolvePushDetails", false);
        row.addProperty("playFlag", "\u76f4\u8fde");
        row.addProperty("proKey", "p1");
        row.addProperty("subtKey", "s1");
        row.addProperty("url", "push://https://cdn.invalid/v.mp4");
        expectText(row, "playResult.url", "push://https://cdn.invalid/v.mp4");
        expectCount(row, "playResult.parse", 0);
        expectText(row, "playResult.flag", "\u76f4\u8fde");
        expectCount(row, "postValueCount", 1);
        eventsContain(row, "handler.post", "setValue:org.json.JSONObject");
        eventsExclude(row, "apiConfig.getSource");
        cases.add(row);
    }

    private static void pushFallback(JsonArray cases) {
        JsonObject sniff = row("play-push-fallback-sniff", "getPlay");
        sniff.addProperty("sourceKey", "push_fallback");
        sniff.addProperty("playFlag", "\u55c5\u63a2");
        sniff.addProperty("proKey", "p2");
        sniff.addProperty("subtKey", "s2");
        sniff.addProperty("url", "https://cdn.invalid/a.html@Headers=%7B%22A%22%3A%22b%22%7D@");
        expectText(sniff, "playResult.url", "https://cdn.invalid/a.html");
        expectCount(sniff, "playResult.parse", 1);
        expectText(sniff, "playResult.header.A", "b");
        expectText(sniff, "playResult.proKey", "p2");
        expectText(sniff, "playResult.subtKey", "s2");
        expectText(sniff, "playResult.key",
                "https://cdn.invalid/a.html@Headers=%7B%22A%22%3A%22b%22%7D@");
        eventsContain(sniff, "log.trace:play|null|null|\u7ed3\u675f|"
                + "push-fallback elapsedMs=*");
        cases.add(sniff);

        JsonObject direct = row("play-push-fallback-direct-flag", "getPlay");
        direct.addProperty("sourceKey", "push_fallback");
        direct.addProperty("playFlag", "\u76f4\u8fde");
        direct.addProperty("url", "https://cdn.invalid/v.mp4");
        expectCount(direct, "playResult.parse", 0);
        cases.add(direct);

        // Direct flag wins over a sniffable URL: same URL as the default-parse case
        // but with flag=直连, so parse stays 0 instead of 1.
        JsonObject directSniff = row("play-push-fallback-direct-flag-sniffable", "getPlay");
        directSniff.addProperty("sourceKey", "push_fallback");
        directSniff.addProperty("playFlag", "\u76f4\u8fde");
        directSniff.addProperty("url", "https://cdn.invalid/page.html");
        expectCount(directSniff, "playResult.parse", 0);
        expectText(directSniff, "playResult.flag", "\u76f4\u8fde");
        expectText(directSniff, "playResult.url", "https://cdn.invalid/page.html");
        cases.add(directSniff);

        JsonObject defaultParse = row("play-push-fallback-default-parse", "getPlay");
        defaultParse.addProperty("sourceKey", "push_fallback");
        defaultParse.addProperty("playFlag", "");
        defaultParse.addProperty("url", "https://cdn.invalid/page.html");
        expectCount(defaultParse, "playResult.parse", 1);
        cases.add(defaultParse);

        JsonObject videoNoSniff = row("play-push-fallback-video-no-sniff", "getPlay");
        videoNoSniff.addProperty("sourceKey", "push_fallback");
        videoNoSniff.addProperty("playFlag", "");
        videoNoSniff.addProperty("url", "https://cdn.invalid/v.m3u8");
        expectCount(videoNoSniff, "playResult.parse", 0);
        cases.add(videoNoSniff);
    }

    private static void missingSource(JsonArray cases) {
        JsonObject row = row("play-missing-source", "getPlay");
        row.addProperty("sourceKey", "nope");
        row.addProperty("url", "https://cdn.invalid/x.html");
        expectNull(row, "playResult");
        expectCount(row, "postValueCount", 1);
        eventsContain(row, "apiConfig.getSource:nope", "handler.post", "setValue:null");
        cases.add(row);
    }

    private static void typeZeroOne(JsonArray cases) {
        JsonObject video = row("play-type0-video-empty-player", "getPlay");
        sources(video, bean("src0", "S0", 0, "https://api.invalid/", ""));
        video.addProperty("sourceKey", "src0");
        video.addProperty("playFlag", "\u76f4\u8fde");
        video.addProperty("url", "https://cdn.invalid/v.mp4");
        expectCount(video, "playResult.parse", 0);
        expectText(video, "playResult.url", "https://cdn.invalid/v.mp4");
        expectText(video, "playResult.playUrl", "");
        cases.add(video);

        JsonObject page = row("play-type0-page-with-player", "getPlay");
        sources(page, bean("src0", "S0", 0, "https://api.invalid/", ""));
        page.addProperty("sourceKey", "src0");
        page.addProperty("url", "https://cdn.invalid/watch?id=3");
        expectCount(page, "playResult.parse", 1);
        expectText(page, "playResult.playUrl", "");
        cases.add(page);

        JsonObject playerUrl = row("play-type1-player-url", "getPlay");
        JsonObject bean = bean("src1", "S1", 1, "https://api.invalid/", "");
        bean.addProperty("playerUrl", "https://p.invalid/play?url=");
        sources(playerUrl, bean);
        playerUrl.addProperty("sourceKey", "src1");
        playerUrl.addProperty("url", "https://cdn.invalid/v.m3u8");
        expectCount(playerUrl, "playResult.parse", 1);
        expectText(playerUrl, "playResult.playUrl", "https://p.invalid/play?url=");
        cases.add(playerUrl);
    }

    private static void typeFour(JsonArray cases) {
        JsonObject success = row("play-type4-okgo-success", "getPlay");
        sources(success, bean("src4", "S4", 4, "https://api.invalid/json4", ""));
        success.addProperty("sourceKey", "src4");
        success.addProperty("playFlag", "\u76f4\u8fde");
        success.addProperty("proKey", "p4");
        success.addProperty("subtKey", "s4");
        success.addProperty("url", "https://cdn.invalid/v.m3u8");
        success.addProperty("httpBody", JSON_PARSE);
        expectCount(success, "playResult.parse", 1);
        expectText(success, "playResult.url", "https://cdn.invalid/v.m3u8");
        expectText(success, "playResult.flag", "\u76f4\u8fde");
        eventsContain(success, "log.trace:play|src4|S4|\u539f\u59cb\u8fd4\u56de"
                + " playerContent|{\"parse\":1,\"url\":\"https://cdn.invalid/v.m3u8\"}");
        cases.add(success);

        JsonObject failure = row("play-type4-okgo-error", "getPlay");
        sources(failure, bean("src4", "S4", 4, "https://api.invalid/json4", ""));
        failure.addProperty("sourceKey", "src4");
        failure.addProperty("url", "https://cdn.invalid/v.m3u8");
        failure.addProperty("httpCode", 500);
        expectNull(failure, "playResult");
        eventsContain(failure, "log.trace:play|src4|S4|\u5f02\u5e38|http=500"
                + " elapsedMs=*");
        cases.add(failure);

        JsonObject extend = row("play-type4-ext-fetch", "getPlay");
        sources(extend, bean("src4", "S4", 4, "https://api.invalid/json4",
                "https://e.invalid/ext.json"));
        extend.addProperty("sourceKey", "src4");
        extend.addProperty("url", "https://cdn.invalid/v.m3u8");
        extend.addProperty("httpBody", JSON_PARSE);
        extend.addProperty("okHttpBody", "{ \"a\" : 1 }");
        expectCount(extend, "playResult.parse", 1);
        eventsContain(extend, "okHttp.string:https://e.invalid/ext.json");
        requestsContain(extend, "params:extend={\"a\":1}");
        cases.add(extend);
    }

    private static void spider(JsonArray cases) {
        JsonObject success = row("play-spider-success", "getPlay");
        JsonObject bean = bean("sp3", "SP3", 3, "/spider/sp3.js", "");
        bean.addProperty("push", 1);
        sources(success, bean);
        success.addProperty("sourceKey", "sp3");
        success.addProperty("playFlag", "\u55c5\u63a2");
        success.addProperty("url", "https://cdn.invalid/v.mp4");
        success.addProperty("spiderPlay", JSON_VIDEO);
        success.addProperty("vipParseFlags", "youku,qq");
        expectCount(success, "playResult.parse", 0);
        expectText(success, "playResult.url", "https://cdn.invalid/v.mp4");
        expectText(success, "playResult.flag", "\u55c5\u63a2");
        eventsContain(success, "apiConfig.getCSP:sp3",
                "spider.playerContent:sp3:\u55c5\u63a2:https://cdn.invalid/v.mp4:[youku, qq]",
                "handler.post", "setValue:org.json.JSONObject");
        cases.add(success);

        JsonObject empty = row("play-spider-empty-falls-back", "getPlay");
        JsonObject pushBean = bean("sp3", "SP3", 3, "/spider/sp3.js", "");
        pushBean.addProperty("push", 1);
        sources(empty, pushBean);
        empty.addProperty("sourceKey", "sp3");
        empty.addProperty("url", "https://cdn.invalid/v.mp4");
        empty.addProperty("spiderPlay", "");
        expectCount(empty, "playResult.parse", 0);
        expectCount(empty, "playResult.jx", 0);
        expectText(empty, "playResult.url", "https://cdn.invalid/v.mp4");
        cases.add(empty);

        JsonObject thrown = row("play-spider-throws", "getPlay");
        JsonObject throwBean = bean("sp3", "SP3", 3, "/spider/sp3.js", "");
        sources(thrown, throwBean);
        thrown.addProperty("sourceKey", "sp3");
        thrown.addProperty("url", "https://cdn.invalid/v.mp4");
        thrown.addProperty("spiderPlayThrows", true);
        expectNull(thrown, "playResult");
        eventsContain(thrown, "log.i:echo--getPlay--error: fixture-playerContent-failure");
        cases.add(thrown);

        JsonObject arrayUrl = row("play-spider-array-url", "getPlay");
        JsonObject arrayBean = bean("sp3", "SP3", 3, "/spider/sp3.js", "");
        sources(arrayUrl, arrayBean);
        arrayUrl.addProperty("sourceKey", "sp3");
        arrayUrl.addProperty("url", "https://cdn.invalid/v.mp4");
        arrayUrl.addProperty("spiderPlay", JSON_ARRAY_URL);
        expectCount(arrayUrl, "playResult.parse", 0);
        expectText(arrayUrl, "playResult.url",
                "[\"https://cdn.invalid/a\",\"https://cdn.invalid/b\"]");
        cases.add(arrayUrl);
    }

    private static void pushUrlParsing(JsonArray cases) {
        JsonObject scheme = row("decode-push-url-scheme", "decodePushUrl");
        scheme.addProperty("value", "push://https://h.invalid/x");
        expectText(scheme, "ret", "https://h.invalid/x");
        cases.add(scheme);

        JsonObject b64 = row("decode-push-url-base64", "decodePushUrl");
        b64.addProperty("value", "push://b64:aHR0cHM6Ly9oLmludmFsaWQveA==");
        expectText(b64, "ret", "https://h.invalid/x");
        cases.add(b64);

        JsonObject percent = row("decode-push-url-percent", "decodePushUrl");
        percent.addProperty("value", "push://https%3A%2F%2Fh.invalid%2Fx");
        expectText(percent, "ret", "https://h.invalid/x");
        cases.add(percent);

        JsonObject parsed = row("parse-marked-headers", "parseMarkedHeaders");
        parsed.addProperty("value",
                "https://cdn.invalid/a.html@Headers=%7B%22A%22%3A%22b%22%7D@");
        expectFlag(parsed, "ret.parsed", true);
        expectText(parsed, "ret.pushUrl.url", "https://cdn.invalid/a.html");
        expectText(parsed, "ret.pushUrl.headers", "A=b");
        cases.add(parsed);

        JsonObject malformed = row("parse-marked-headers-malformed", "parseMarkedHeaders");
        malformed.addProperty("value", "https://cdn.invalid/a.html@Headers=notjson@");
        expectFlag(malformed, "ret.parsed", false);
        expectText(malformed, "ret.pushUrl.url", "https://cdn.invalid/a.html@Headers=notjson@");
        cases.add(malformed);

        JsonObject unterminated = row("parse-marked-headers-no-delimiter", "parseMarkedHeaders");
        unterminated.addProperty("value",
                "https://cdn.invalid/a.html@Headers=%7B%22A%22%3A%22b%22%7D");
        expectFlag(unterminated, "ret.parsed", false);
        expectText(unterminated, "ret.pushUrl.url",
                "https://cdn.invalid/a.html@Headers=%7B%22A%22%3A%22b%22%7D");
        expectText(unterminated, "ret.pushUrl.headers", "");
        cases.add(unterminated);

        JsonObject create = row("create-push-url-plain", "createPushUrl");
        create.addProperty("value", "https://cdn.invalid/v.mp4");
        expectText(create, "ret.url", "https://cdn.invalid/v.mp4");
        expectText(create, "ret.headers", "");
        cases.add(create);

        JsonObject createNull = row("create-push-url-null", "createPushUrl");
        createNull.add("value", JsonNull.INSTANCE);
        expectText(createNull, "ret.url", "");
        cases.add(createNull);

        JsonObject sniff = row("should-sniff-html", "shouldSniffPushUrl");
        sniff.addProperty("value", "https://cdn.invalid/a.html");
        expectFlag(sniff, "ret", true);
        cases.add(sniff);

        JsonObject noSniff = row("should-sniff-video", "shouldSniffPushUrl");
        noSniff.addProperty("value", "https://cdn.invalid/v.mp4");
        expectFlag(noSniff, "ret", false);
        cases.add(noSniff);

        JsonObject cast = row("is-cast-push-url", "isCastPushUrl");
        cast.addProperty("value", "https://cdn.invalid/a.html@Headers=token");
        expectFlag(cast, "ret", true);
        cases.add(cast);

        JsonObject contains = row("contains-http-push-url", "containsHttpPushUrl");
        contains.addProperty("value", "text https://cdn.invalid/a.html tail");
        expectFlag(contains, "ret", true);
        cases.add(contains);

        JsonObject notContains = row("contains-http-push-url-none", "containsHttpPushUrl");
        notContains.addProperty("value", "plain text");
        expectFlag(notContains, "ret", false);
        cases.add(notContains);

        JsonObject http = row("is-http-push-url", "isHttpPushUrl");
        http.addProperty("value", "https://cdn.invalid/a");
        expectFlag(http, "ret", true);
        cases.add(http);

        JsonObject nullHttp = row("is-http-push-url-null", "isHttpPushUrl");
        nullHttp.add("value", JsonNull.INSTANCE);
        expectFlag(nullHttp, "ret", false);
        cases.add(nullHttp);

        JsonObject directVideo = row("is-direct-push-video", "isDirectPushVideo");
        directVideo.addProperty("value", "https://cdn.invalid/v.mp4");
        expectFlag(directVideo, "ret", true);
        cases.add(directVideo);
    }

    private static void pushDetail(JsonArray cases) {
        JsonObject multi = row("create-push-detail-multi-line", "createPushDetail");
        multi.addProperty("value", "\u7b2c\u4e00\u96c6$https://cdn.invalid/ep1.m3u8\n"
                + "https://cdn.invalid/ep2.mp4");
        multi.addProperty("sourceKey", "push_fallback");
        expectCount(multi, "ret.videoCount", 1);
        expectText(multi, "ret.videos.0.name", "\u7b2c\u4e00\u96c6");
        expectText(multi, "ret.videos.0.sourceKey", "push_fallback");
        expectCount(multi, "ret.videos.0.urlInfoCount", 2);
        expectText(multi, "ret.videos.0.infoList.0.flag", "\u76f4\u8fde");
        expectText(multi, "ret.videos.0.infoList.1.flag", "\u55c5\u63a2");
        expectText(multi, "ret.videos.0.infoList.0.urls",
                "\u7b2c\u4e00\u96c6$https://cdn.invalid/ep1.m3u8#"
                        + "\u64ad\u653e 2$https://cdn.invalid/ep2.mp4");
        cases.add(multi);

        JsonObject unrecognised = row("create-push-detail-unrecognised", "createPushDetail");
        unrecognised.addProperty("value", "hello");
        unrecognised.addProperty("sourceKey", "push_fallback");
        expectText(unrecognised, "ret.msg",
                "\u672a\u8bc6\u522b\u53ef\u64ad\u653e\u5730\u5740\uff0c\u8bf7\u68c0\u67e5\u94fe"
                        + "\u63a5\u6216\u5206\u4eab\u5185\u5bb9");
        expectCount(unrecognised, "ret.videoCount", 0);
        cases.add(unrecognised);

        JsonObject sniffFirst = row("create-push-detail-sniff-first", "createPushDetail");
        sniffFirst.addProperty("value", "https://cdn.invalid/page.html");
        sniffFirst.addProperty("sourceKey", "push_fallback");
        expectText(sniffFirst, "ret.videos.0.infoList.0.flag", "\u55c5\u63a2");
        expectText(sniffFirst, "ret.videos.0.infoList.1.flag", "\u76f4\u8fde");
        cases.add(sniffFirst);
    }

    private static void fixUrl(JsonArray cases) {
        JsonObject fetch = row("fix-url-fetch", "getFixUrl");
        fetch.addProperty("value", "https://e.invalid/x.json");
        fetch.addProperty("okHttpBody", "{ \"a\" : 1 }");
        expectText(fetch, "ret", "{\"a\":1}");
        eventsContain(fetch, "okHttp.string:https://e.invalid/x.json");
        cases.add(fetch);

        JsonObject timed = row("fix-url-timed", "getFixUrlTimed");
        timed.addProperty("value", "https://e.invalid/x.json");
        timed.addProperty("timeout", 20);
        timed.addProperty("okHttpBody", "{\"c\":3}");
        expectText(timed, "ret", "{\"c\":3}");
        cases.add(timed);

        JsonObject warm = row("fix-url-warm-cache", "getFixUrl");
        warm.addProperty("value", "https://e.invalid/w.json");
        JsonObject cache = new JsonObject();
        cache.addProperty("url", "https://e.invalid/w.json");
        cache.addProperty("body", "warm-body");
        warm.add("extendCache", cache);
        expectText(warm, "ret", "warm-body");
        eventsExclude(warm, "okHttp.string");
        cases.add(warm);

        JsonObject direct = row("fix-url-direct-fetch", "getFixUrlDirect");
        direct.addProperty("value", "https://e.invalid/y.json");
        direct.addProperty("okHttpBody", "{\"b\":2}");
        expectText(direct, "ret", "{\"b\":2}");
        cases.add(direct);

        StringBuilder longBody = new StringBuilder();
        for (int index = 0; index < 2600; index++) longBody.append('a');
        JsonObject tooLong = row("fix-url-direct-too-long", "getFixUrlDirect");
        tooLong.addProperty("value", "https://e.invalid/z.json");
        tooLong.addProperty("okHttpBody", longBody.toString());
        expectText(tooLong, "ret", "https://e.invalid/z.json");
        cases.add(tooLong);
    }

    private static void judgements(JsonArray cases) {
        JsonObject directPlay = row("should-direct-play", "shouldDirectPlay");
        sources(directPlay, bean("src0", "S0", 0, "https://api.invalid/", ""));
        directPlay.addProperty("sourceKey", "src0");
        directPlay.addProperty("value", "https://cdn.invalid/v.mp4");
        expectFlag(directPlay, "ret", true);
        cases.add(directPlay);

        JsonObject noSource = row("should-direct-play-null-bean", "shouldDirectPlay");
        noSource.addProperty("sourceKey", "absent");
        noSource.addProperty("value", "https://cdn.invalid/v.mp4");
        expectFlag(noSource, "ret", false);
        cases.add(noSource);

        JsonObject fallbackKey = row("is-push-fallback-key", "isPushFallback");
        fallbackKey.addProperty("value", "push_fallback");
        expectFlag(fallbackKey, "ret", true);
        cases.add(fallbackKey);

        JsonObject fallbackBean = row("is-push-fallback-agent", "isPushFallback");
        sources(fallbackBean, bean("push_agent", "PA", -1, "https://api.invalid/", ""));
        fallbackBean.addProperty("sourceKey", "push_agent");
        fallbackBean.addProperty("value", "push_agent");
        expectFlag(fallbackBean, "ret", true);
        cases.add(fallbackBean);

        JsonObject notFallback = row("is-push-fallback-plain", "isPushFallback");
        sources(notFallback, bean("src0", "S0", 0, "https://api.invalid/", ""));
        notFallback.addProperty("sourceKey", "src0");
        notFallback.addProperty("value", "src0");
        expectFlag(notFallback, "ret", false);
        cases.add(notFallback);
    }

    // ---- text/minor helpers ----

    private static String string(JsonObject object, String key) {
        JsonElement value = object.get(key);
        return value == null || value.isJsonNull() ? null : value.getAsString();
    }

    private static String nullableString(JsonObject object, String key) {
        JsonElement value = object.get(key);
        return value == null || value.isJsonNull() ? null : value.getAsString();
    }

    private static boolean bool(JsonObject object, String key) {
        JsonElement value = object.get(key);
        return value != null && !value.isJsonNull() && value.getAsBoolean();
    }

    private static int intValue(JsonObject object, String key, int fallback) {
        JsonElement value = object.get(key);
        return value == null || value.isJsonNull() ? fallback : value.getAsInt();
    }

    private static long longValue(JsonObject object, String key, long fallback) {
        JsonElement value = object.get(key);
        return value == null || value.isJsonNull() ? fallback : value.getAsLong();
    }
}
