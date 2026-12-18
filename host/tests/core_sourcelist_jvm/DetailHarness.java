import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.Movie;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.viewmodel.SourceViewModel;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import core.sourcelist.fixture.ListBridge;
import java.lang.reflect.Field;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.regex.Pattern;

/**
 * Dual-DEX JVM replay of the SourceViewModel B2 detail / push / Thunder chain.
 *
 * <p>One side at a time is replayed: {@code SourceViewModel}, its {@code $14}, {@code $14$1},
 * {@code $15} and {@code $26} inner classes and the detail beans execute from the side's own
 * converted jar, while Android, LiveData, OkGo, Spider, Hawk and the Gson/XStream libraries are
 * doubles. Exactly the same fixture bytes drive both sides, so byte-identical observations prove
 * that taking the B2 methods over from Java did not change observable behaviour.
 *
 * <p>Determinism rules (deliberate, documented):
 * <ul>
 *   <li>Every recorded event is normalised: only {@code elapsedMs=<digits>} (a wall-clock
 *       measurement inside the exercised bodies) is rewritten to {@code elapsedMs=*}. Nothing is
 *       dropped and no group is sorted.</li>
 *   <li>Events are recorded per thread role: the case's driver thread (the replay's own thread)
 *       and every pool thread that the bodies hand work to. Concretely, {@code getDetail}'s OkGo
 *       callback runs on the driver and logs {@code 解析完成}, while the lambda that
 *       {@code postDetailResponse} submits runs on {@code spThreadPool} and logs the Thunder
 *       checks and the {@code postValue}. Which one runs first is a genuine race, so arrival
 *       order differs between runs; each thread's own order does not. Observations therefore
 *       carry {@code events.main} and {@code events.pool}, compared group by group, and the flat
 *       arrival list is never compared.</li>
 *   <li>After the action the two fixed thread pools are drained by a barrier handshake: each pool
 *       is a single thread executor, so a task submitted at that point runs only after every task
 *       the case submitted, and three such barriers leave each group complete before the
 *       observation is written. Polling {@code getActiveCount()} is only used to avoid waiting out
 *       a slow task; it is not treated as proof of completion, because a worker that has dequeued
 *       a task but not started it yet looks idle and would then leak the task into the next case.
 *       The barriers also clear a leaked interrupt flag before the next case. The same drain runs
 *       again before a case clears its caches, so no late write can land in a case that has
 *       already started, and an overrun is reported as a fixture failure, never tolerated.</li>
 *   <li>The recorded HTTP traffic is split along the same seam, into {@code requestsMain} and
 *       {@code requestsPool}. {@code getDetail}'s OkGo call runs on the driver, while
 *       {@code resolvePushDetail} (reached from {@code checkPush} and from
 *       {@code postDetailResponse}) issues its OkGo call on {@code spThreadPool}. Each group is
 *       an exact ordered list because one thread produces it, and both are asserted exactly;
 *       there is no flat list left to compare across the race.</li>
 *   <li>The B2 statics ({@code sortCache}, {@code extendCache}) are cleared before every case so a
 *       case cannot inherit a cached value from the previous one, and a case that needs a warm
 *       entry puts it there explicitly.</li>
 *   <li>No case decides its verdict by racing the wall clock. A resolving fetch is held for
 *       300 ms, far inside the 20 s window, and the expiry case is held until the caller cancels
 *       it, so its window always expires first however long the machine took to reach the case.
 *       A hold measured from case start would be the other way round: a frozen JVM resumes past
 *       the deadline, answers at once, and the case reads as "the fetch won".</li>
 * </ul>
 *
 * <p>Documented behaviour of the http {@code ext} (not a defect, and not a race): {@code
 * getDetail} resolves it synchronously through {@code getFixUrl} and uses the returned value in
 * the request. A warm {@code extendCache} returns the stored payload without any fetch; a fetch
 * that finishes inside the window returns the payload; the fetch window is 20 s by default and
 * 6 s when {@code fallback} is set, and when it expires the raw extension URL is what the request
 * carries, with nothing retried for that call. The first detail request for a slow extension
 * source therefore reaches the server with the URL and later ones with the cached payload.
 *
 * <p>Set {@code -Dharness.timing=true} to print one {@code case <name> <ms>} line per case on
 * stderr; it never touches the observation files.
 *
 * <p>Two provider classes are not part of the migrated seam and are shadowed from this harness
 * source tree (they precede the DEX jar on the classpath): {@code Thunder}, which needs a device
 * player, and {@code OkHttp}, which would open a socket. They are listed in
 * {@link #SHADOWED_CLASSES}, are proven to load from the harness classes rather than from either
 * jar, and are excluded from the target-class origin check on purpose.
 */
public final class DetailHarness {
    private DetailHarness() { }

    private static final String[] TARGET_CLASSES = {
        "com.github.tvbox.osc.viewmodel.SourceViewModel",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$14",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$14$1",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$15",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$26",
        "com.github.tvbox.osc.viewmodel.$$ExternalSynthetic$kp$79f61f8f3ec496a323c07c17a1e6f3e0",
        "com.github.tvbox.osc.viewmodel.$$ExternalSynthetic$kp$8355ecb3942a8f1c4f5ccb9d7f0f36b5",
        "com.github.tvbox.osc.bean.AbsXml",
        "com.github.tvbox.osc.bean.AbsJson",
        "com.github.tvbox.osc.bean.AbsJson$AbsJsonVod",
        "com.github.tvbox.osc.bean.Movie",
        "com.github.tvbox.osc.bean.Movie$Video",
        "com.github.tvbox.osc.bean.Movie$Video$UrlBean",
        "com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo",
        "com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo$InfoBean",
        "com.github.tvbox.osc.bean.SourceBean",
    };
    private static final String[] LIBRARY_CLASSES = {
        "com.google.gson.Gson",
        "com.thoughtworks.xstream.XStream",
    };
    /** Out-of-seam providers the harness supplies itself; they must NOT come from either jar. */
    private static final String[] SHADOWED_CLASSES = {
        "com.github.tvbox.osc.util.thunder.Thunder",
        "com.github.tvbox.osc.util.thunder.Thunder$ThunderCallback",
        "com.github.catvod.net.OkHttp",
        "android.net.Uri",
    };

    private static final Pattern ELAPSED = Pattern.compile("elapsedMs=\\d+");
    private static final String JSON_PLAYABLE = "{\"code\":1,\"page\":1,\"pagecount\":1,\"limit\":\"20\","
            + "\"total\":2,\"list\":[{\"vod_id\":\"1\",\"vod_name\":\"\u7247\u4e00\","
            + "\"vod_play_from\":\"\u7ebf\u8def\u4e00\","
            + "\"vod_play_url\":\"\u7b2c1\u96c6$https://cdn.invalid/ep1.m3u8#"
            + "\u7b2c2\u96c6$https://cdn.invalid/ep2.m3u8\"}]}";
    private static final String JSON_EMPTY = "{\"code\":0,\"msg\":\"empty\",\"list\":[]}";
    private static final String JSON_NONPLAYABLE =
            "{\"code\":1,\"list\":[{\"vod_id\":\"9\",\"vod_name\":\"\u7a7a\u7247\"}]}";
    private static final String JSON_PUSH_BEAN = "{\"code\":1,\"list\":[{\"vod_id\":\"1\","
            + "\"vod_name\":\"\u7247\u4e00\",\"vod_play_from\":\"\u7ebf\u8def\u4e00\","
            + "\"vod_play_url\":\"\u7b2c1\u96c6$push://https://cdn.invalid/p\"}]}";
    private static final String XML_PLAYABLE = "<com.github.tvbox.osc.bean.AbsXml><list><video>"
            + "<id>7</id><name>\u7247\u4e03</name><dl><dd flag=\"\u7ebf\u8def\u4e00\">"
            + "<urls>\u7b2c1\u96c6$https://cdn.invalid/ep1.m3u8</urls>"
            + "</dd></dl></video></list></com.github.tvbox.osc.bean.AbsXml>";

    public static void main(String[] args) throws Exception {
        if (args.length == 2 && "--emit-fixtures".equals(args[0])) {
            Files.write(Paths.get(args[1]), fixtures().toString().getBytes(StandardCharsets.UTF_8));
            // The replay never runs; the DEX statics create non-daemon executors on first touch.
            System.exit(0);
        }
        if (args.length < 4) {
            throw new IllegalArgumentException(
                    "usage: DetailHarness <fixtures.json> <observations.json> <source.jar>"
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
        // The core DEX static initializer creates non-daemon executors; the replay is finished.
        System.exit(failures.isEmpty() ? 0 : 1);
    }

    /** Every target class must be loaded from the side's own converted JAR, libraries from the APK JAR. */
    private static JsonObject verifyOrigins(Path expectedSource, Path expectedLibrary) throws Exception {
        ClassLoader loader = DetailHarness.class.getClassLoader();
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

    private static JsonObject runCase(JsonObject testCase) {
        long caseStartedAt = System.currentTimeMillis();
        ListBridge.reset();
        ListBridge.beginCase();
        JsonObject observation = new JsonObject();
        observation.addProperty("name", string(testCase, "name"));
        observation.addProperty("entry", string(testCase, "entry"));
        AbsXml held = null;
        boolean quiesced = false;
        boolean introspected = false;
        SourceViewModel model = null;
        try {
            // The previous case's work has to be over before the caches are cleared: a task that
            // is still running can write extendCache after the clear and poison this case.  The
            // drain that closes the previous case normally guarantees this, so a failure here is
            // a harness fault, and it is reported as one instead of being tolerated.
            if (!awaitQuiescence()) harnessFailure(observation, "pools not drained before the case");
            clearStaticCaches();
            configure(testCase);
            requireExtendCache(testCase, observation);
            model = new SourceViewModel();
            if (testCase.has("resolvePushDetails") && !testCase.get("resolvePushDetails").isJsonNull()) {
                model.setResolvePushDetails(bool(testCase, "resolvePushDetails"));
            }
            String entry = string(testCase, "entry");
            if ("getDetail".equals(entry)) {
                model.getDetail(nullableString(testCase, "sourceKey"), nullableString(testCase, "id"),
                        bool(testCase, "fallback"));
            } else if ("postDetailResponse".equals(entry)) {
                SourceBean source = ListBridge.SOURCES.get(string(testCase, "sourceKey"));
                model.postDetailResponse(nullableString(testCase, "body"), source,
                        nullableString(testCase, "id"), bool(testCase, "useXml"));
            } else if ("resolvePushDetail".equals(entry)) {
                held = model.resolvePushDetail(nullableString(testCase, "url"),
                        nullableString(testCase, "sourceKey"));
            } else if ("checkPush".equals(entry)) {
                held = buildAbsXml(testCase.get("absXml"));
                held = model.checkPush(held);
            } else if ("checkThunder".equals(entry)) {
                held = buildAbsXml(testCase.get("absXml"));
                model.checkThunder(held, intValue(testCase, "position", 0));
            } else {
                throw new IllegalArgumentException("unknown entry " + entry);
            }
        } catch (Throwable failure) {
            observation.addProperty("exception", describe(failure));
        }
        long entryDoneAt = System.currentTimeMillis();
        try {
            introspected = introspectable(staticField("spThreadPool"));
            quiesced = awaitQuiescence();
            if (!quiesced) harnessFailure(observation, "pools not drained after the case");
        } catch (Throwable failure) {
            observation.addProperty("quiescenceFailure", describe(failure));
        }
        long drainDoneAt = System.currentTimeMillis();
        observation.add("ret", dump(held));
        Object detail = model == null ? null : model.detailResult.getValue();
        observation.add("detailResult", dump(detail instanceof AbsXml ? (AbsXml) detail : null));
        JsonArray mainEvents = new JsonArray();
        JsonArray poolEvents = new JsonArray();
        int posts = 0;
        for (String item : ListBridge.EVENTS_MAIN) {
            if (item.startsWith("postValue:")) posts++;
            mainEvents.add(normalise(item));
        }
        for (String item : ListBridge.EVENTS_POOL) {
            if (item.startsWith("postValue:")) posts++;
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
        observation.addProperty("executorIntrospected", introspected);
        observation.addProperty("quiesced", quiesced);
        if (Boolean.getBoolean("harness.timing")) {
            System.err.println("case " + observation.get("name").getAsString() + " "
                    + (System.currentTimeMillis() - caseStartedAt) + " ms"
                    + " (entry " + (entryDoneAt - caseStartedAt)
                    + " ms, drain " + (drainDoneAt - entryDoneAt) + " ms)");
        }
        return observation;
    }

    private static String describe(Throwable failure) {
        return failure.getClass().getName() + ": " + failure.getMessage();
    }

    /**
     * Names inside wall-clock traces are the only time dependent values the B2 bodies emit.
     * They are rewritten, never removed, so both sides must agree on the surrounding text.
     */
    private static String normalise(String event) {
        return ELAPSED.matcher(event).replaceAll("elapsedMs=*");
    }

    // ---- deterministic quiescence ----

    /**
     * {@code Executors.newSingleThreadExecutor()} hands back a delegating wrapper. Unwrap it so the
     * pool can be observed directly; without that the harness would have to guess when the tasks a
     * task submits have finished, which a barrier runnable alone cannot see.
     */
    private static boolean introspectable(Object pool) {
        return behindDelegation(pool) != null;
    }

    private static boolean awaitQuiescence() throws Exception {
        boolean prepare = awaitPool("httpPrepareThreadPool", staticField("httpPrepareThreadPool"));
        boolean spider = awaitPool("spThreadPool", staticField("spThreadPool"));
        // Both pools are drained even when the first one overruns: the second one is where the
        // leftover work would otherwise surface, one case later.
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
        ((Map) staticField("sortCache")).clear();
        ((Map) staticField("extendCache")).clear();
    }

    private static Object staticField(String name) throws Exception {
        Field field = SourceViewModel.class.getDeclaredField(name);
        field.setAccessible(true);
        return field.get(null);
    }

    private static void configure(JsonObject testCase) throws Exception {
        ListBridge.pushSourceKey = nullableString(testCase, "pushSourceKey");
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
                ListBridge.SOURCES.put(bean.getKey(), bean);
            }
        }
        ListBridge.httpBody = nullableString(testCase, "httpBody");
        ListBridge.httpCode = intValue(testCase, "httpCode", 200);
        ListBridge.httpThrows = bool(testCase, "httpThrows");
        ListBridge.spiderDetail = nullableString(testCase, "spiderDetail");
        ListBridge.spiderDetailThrows = bool(testCase, "spiderDetailThrows");
        if (testCase.has("thunderSupport") && !testCase.get("thunderSupport").isJsonNull()) {
            ListBridge.thunderSupport = Boolean.valueOf(testCase.get("thunderSupport").getAsBoolean());
        }
        ListBridge.thunderParseThrows = bool(testCase, "thunderParseThrows");
        ListBridge.thunderCallback = testCase.has("thunderCallback")
                ? testCase.get("thunderCallback").getAsString() : "none";
        ListBridge.thunderListSpec = nullableString(testCase, "thunderListSpec");
        ListBridge.thunderStatusCode = intValue(testCase, "thunderStatusCode", 0);
        ListBridge.thunderStatusMessage = nullableString(testCase, "thunderStatusMessage");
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

    /**
     * The cache key the exercised code itself computes: {@code MD5.string2MD5(url)}.
     *
     * <p>Resolved reflectively because the MD5 helper ships in the side JAR under replay, not in
     * the harness; a warm-cache case must key the map exactly as the code looks it up, or it would
     * silently stay cold.
     */
    private static String extendCacheKey(String url) throws Exception {
        Class<?> md5 = Class.forName("com.github.tvbox.osc.util.MD5");
        return (String) md5.getMethod("string2MD5", String.class).invoke(null, url);
    }

    /**
     * Records a fixture-side fault, never a verdict about the exercised code: the replay did not
     * produce a trustworthy observation, so the case fails and names the fault instead of leaving
     * a diff in some later assertion to be interpreted.
     */
    private static void harnessFailure(JsonObject observation, String text) {
        JsonArray failures = observation.getAsJsonArray("harnessFailures");
        if (failures == null) {
            failures = new JsonArray();
            observation.add("harnessFailures", failures);
        }
        failures.add(text);
    }

    /**
     * Requires {@code extendCache} to hold exactly what this case seeded: nothing for a cold case,
     * the case's own entry for a warm one. A leftover entry would otherwise surface later as a
     * request value no assertion can explain.
     */
    private static void requireExtendCache(JsonObject testCase, JsonObject observation)
            throws Exception {
        Map cache = (Map) staticField("extendCache");
        if (!testCase.has("extendCache")) {
            if (!cache.isEmpty()) {
                harnessFailure(observation, "extendCache not empty: " + cache.keySet());
            }
            return;
        }
        JsonObject warm = testCase.getAsJsonObject("extendCache");
        String expected = extendCacheKey(warm.get("url").getAsString());
        if (cache.size() != 1 || !cache.containsKey(expected)) {
            harnessFailure(observation, "extendCache is not the seeded entry: " + cache.keySet());
        }
    }

    // ---- scenario observables ----

    private static JsonElement dump(AbsXml xml) {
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

    /** Builds an AbsXml from the fixture shape used by checkPush/checkThunder. */
    private static AbsXml buildAbsXml(JsonElement element) {
        if (element == null || element.isJsonNull()) return null;
        JsonObject spec = element.getAsJsonObject();
        AbsXml xml = new AbsXml();
        xml.sourceKey = nullableString(spec, "sourceKey");
        xml.msg = nullableString(spec, "msg");
        if (spec.has("movieNull") && spec.get("movieNull").getAsBoolean()) return xml;
        JsonObject movieSpec = spec.has("movie") ? spec.getAsJsonObject("movie") : null;
        Movie movie = new Movie();
        if (movieSpec != null && movieSpec.has("videoListNull")
                && movieSpec.get("videoListNull").getAsBoolean()) {
            movie.videoList = null;
            xml.movie = movie;
            return xml;
        }
        List<Movie.Video> videos = new ArrayList<Movie.Video>();
        if (movieSpec != null && movieSpec.has("videos")) {
            for (JsonElement item : movieSpec.getAsJsonArray("videos")) {
                videos.add(buildVideo(item));
            }
        }
        movie.videoList = videos;
        xml.movie = movie;
        return xml;
    }

    private static Movie.Video buildVideo(JsonElement element) {
        if (element == null || element.isJsonNull()) return null;
        JsonObject spec = element.getAsJsonObject();
        if (spec.has("null") && spec.get("null").getAsBoolean()) return null;
        Movie.Video video = new Movie.Video();
        video.id = nullableString(spec, "id");
        video.name = nullableString(spec, "name");
        video.sourceKey = nullableString(spec, "sourceKey");
        if (spec.has("urlBeanNull") && spec.get("urlBeanNull").getAsBoolean()) return video;
        Movie.Video.UrlBean urlBean = new Movie.Video.UrlBean();
        JsonObject beanSpec = spec.has("urlBean") ? spec.getAsJsonObject("urlBean") : null;
        if (beanSpec != null && beanSpec.has("infoListNull")
                && beanSpec.get("infoListNull").getAsBoolean()) {
            video.urlBean = urlBean;
            return video;
        }
        List<Movie.Video.UrlBean.UrlInfo> infoList = new ArrayList<Movie.Video.UrlBean.UrlInfo>();
        if (beanSpec != null && beanSpec.has("infoList")) {
            for (JsonElement item : beanSpec.getAsJsonArray("infoList")) {
                if (item.isJsonNull()) {
                    infoList.add(null);
                    continue;
                }
                JsonObject infoSpec = item.getAsJsonObject();
                Movie.Video.UrlBean.UrlInfo urlInfo = new Movie.Video.UrlBean.UrlInfo();
                urlInfo.flag = nullableString(infoSpec, "flag");
                urlInfo.urls = nullableString(infoSpec, "urls");
                List<Movie.Video.UrlBean.UrlInfo.InfoBean> beans =
                        new ArrayList<Movie.Video.UrlBean.UrlInfo.InfoBean>();
                if (infoSpec.has("beanListNull")
                        && infoSpec.get("beanListNull").getAsBoolean()) {
                    urlInfo.beanList = null;
                    infoList.add(urlInfo);
                    continue;
                }
                if (infoSpec.has("beanList")) {
                    for (JsonElement beanElement : infoSpec.getAsJsonArray("beanList")) {
                        if (beanElement.isJsonNull()) {
                            beans.add(null);
                            continue;
                        }
                        JsonObject beanSpecRow = beanElement.getAsJsonObject();
                        beans.add(new Movie.Video.UrlBean.UrlInfo.InfoBean(
                                nullableString(beanSpecRow, "name"), nullableString(beanSpecRow, "url")));
                    }
                }
                urlInfo.beanList = beans;
                infoList.add(urlInfo);
            }
        }
        urlBean.infoList = infoList;
        video.urlBean = urlBean;
        return video;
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
                if (events.contains(unwanted.getAsString())) {
                    failures.add(name + " unexpected event " + unwanted.getAsString());
                }
            }
        }
    }

    private static JsonElement path(JsonObject root, String dotted) {
        JsonElement current = root;
        for (String segment : dotted.split("\\.")) {
            if (current == null || current.isJsonNull()) return JsonNull.INSTANCE;
            if (current.isJsonArray()) {
                int index = Integer.parseInt(segment);
                JsonArray array = current.getAsJsonArray();
                current = index >= 0 && index < array.size() ? array.get(index) : null;
            } else if (current.isJsonObject()) {
                current = current.getAsJsonObject().has(segment)
                        ? current.getAsJsonObject().get(segment) : null;
            } else {
                return JsonNull.INSTANCE;
            }
        }
        return current == null ? JsonNull.INSTANCE : current;
    }

    // ---- fixture emitter ----

    private static JsonObject row(String name, String entry) {
        JsonObject row = new JsonObject();
        row.addProperty("name", name);
        row.addProperty("entry", entry);
        return row;
    }

    private static JsonObject source(String key, String name, int type, String api, String ext, int push) {
        JsonObject bean = new JsonObject();
        bean.addProperty("key", key);
        bean.addProperty("name", name);
        bean.addProperty("type", type);
        bean.addProperty("api", api);
        bean.addProperty("ext", ext);
        bean.addProperty("push", push);
        return bean;
    }

    private static JsonObject bean(String key, String name, int type, String api, String ext) {
        return source(key, name, type, api, ext, 0);
    }

    private static JsonObject pushBean(String key, String name, int type, String api, String ext) {
        return source(key, name, type, api, ext, 1);
    }

    private static JsonArray sources(JsonObject... extra) {
        JsonArray array = new JsonArray();
        array.add(bean("src0", "\u6e90\u96f6", 1, "https://fixture.invalid/src0", ""));
        array.add(bean("src-ext", "\u6e90\u6269\u5c55", 1, "https://fixture.invalid/src-ext",
                "https://fixture.invalid/extend.json"));
        array.add(bean("src-xml", "\u6e90XML", 0, "https://fixture.invalid/xml", ""));
        array.add(bean("spider", "\u6e90\u866b", 3, "https://fixture.invalid/spider", ""));
        array.add(bean("src-unknown", "\u672a\u77e5\u6e90", 9, "https://fixture.invalid/unknown", ""));
        array.add(pushBean("push_fallback", "\u63a8\u9001\u515c\u5e95", -1,
                "https://fixture.invalid/push-fallback", ""));
        array.add(pushBean("push_http", "\u63a8\u9001HTTP", 1,
                "https://fixture.invalid/push-http", ""));
        for (JsonObject item : extra) array.add(item);
        return array;
    }

    private static void withSources(JsonObject row, JsonObject... extra) {
        row.add("sources", sources(extra));
    }

    private static JsonObject expect(JsonObject row) {
        if (!row.has("expect")) row.add("expect", new JsonObject());
        return row.getAsJsonObject("expect");
    }

    private static void expectText(JsonObject row, String path, String value) {
        expect(row).addProperty(path, value);
    }

    private static void expectFlag(JsonObject row, String path, boolean value) {
        expect(row).addProperty(path, value);
    }

    private static void expectCount(JsonObject row, String path, int value) {
        expect(row).addProperty(path, value);
    }

    private static void expectNull(JsonObject row, String path) {
        expect(row).add(path, JsonNull.INSTANCE);
    }

    /** OkGo traffic issued on the driver thread (getDetail's own request). */
    private static void expectRequests(JsonObject row, String... requests) {
        requestList(row, "requestsMain", requests);
        requestList(row, "requestsPool");
    }

    /** OkGo traffic issued from spThreadPool (resolvePushDetail's request). */
    private static void expectPoolRequests(JsonObject row, String... requests) {
        requestList(row, "requestsPool", requests);
        requestList(row, "requestsMain");
    }

    private static void requestList(JsonObject row, String field, String... requests) {
        JsonArray array = new JsonArray();
        for (String item : requests) array.add(item);
        expect(row).add(field, array);
    }

    private static void eventsContain(JsonObject row, String... events) {
        JsonArray array = new JsonArray();
        for (String item : events) array.add(item);
        row.add("eventsContain", array);
    }

    private static void eventsExclude(JsonObject row, String... events) {
        JsonArray array = new JsonArray();
        for (String item : events) array.add(item);
        row.add("eventsExclude", array);
    }

    private static JsonArray fixtures() {
        JsonArray cases = new JsonArray();

        // 1-2: empty or missing detail id is rejected before any source is resolved.
        JsonObject emptyId = row("detail-empty-id", "getDetail");
        withSources(emptyId);
        emptyId.addProperty("sourceKey", "src0");
        emptyId.addProperty("id", "");
        expectText(emptyId, "detailResult.sourceKey", "src0");
        expectText(emptyId, "detailResult.msg", "\u63a8\u9001\u6216\u8be6\u60c5\u5730\u5740\u4e3a\u7a7a");
        expectFlag(emptyId, "detailResult.movieNull", true);
        expectCount(emptyId, "postValueCount", 1);
        expectRequests(emptyId);
        cases.add(emptyId);

        JsonObject nullId = row("detail-null-id", "getDetail");
        withSources(nullId);
        nullId.addProperty("sourceKey", "src0");
        nullId.add("id", JsonNull.INSTANCE);
        expectText(nullId, "detailResult.sourceKey", "src0");
        expectText(nullId, "detailResult.msg", "\u63a8\u9001\u6216\u8be6\u60c5\u5730\u5740\u4e3a\u7a7a");
        expectCount(nullId, "postValueCount", 1);
        expectRequests(nullId);
        cases.add(nullId);

        // 3: a valid push:// id whose key is unknown resolves through the configured push source.
        JsonObject pushValid = row("detail-push-valid-bean", "getDetail");
        withSources(pushValid);
        pushValid.addProperty("pushSourceKey", "push_fallback");
        pushValid.addProperty("sourceKey", "push");
        pushValid.addProperty("id", "push://https://cdn.invalid/v.m3u8");
        expectText(pushValid, "detailResult.sourceKey", "push_fallback");
        expectText(pushValid, "detailResult.videos.0.id", "https://cdn.invalid/v.m3u8");
        expectText(pushValid, "detailResult.videos.0.name", "\u63a8\u9001\u64ad\u653e");
        expectText(pushValid, "detailResult.videos.0.type", "\u63a8\u9001");
        expectText(pushValid, "detailResult.videos.0.sourceKey", "push_fallback");
        expectCount(pushValid, "detailResult.videos.0.urlInfoCount", 2);
        expectText(pushValid, "detailResult.videos.0.infoList.0.flag", "\u76f4\u8fde");
        expectText(pushValid, "detailResult.videos.0.infoList.0.urls",
                "\u64ad\u653e 1$https://cdn.invalid/v.m3u8");
        expectText(pushValid, "detailResult.videos.0.infoList.0.beanList.0.name", "\u64ad\u653e 1");
        expectCount(pushValid, "detailResult.videos.0.infoList.0.beanCount", 1);
        expectText(pushValid, "detailResult.videos.0.infoList.1.flag", "\u55c5\u63a2");
        expectCount(pushValid, "postValueCount", 1);
        eventsContain(pushValid, "apiConfig.getSource:push",
                "apiConfig.getPushSourceBean:push_fallback",
                "apiConfig.getSource:push_fallback");
        cases.add(pushValid);

        // 4: an undecodable push body is rejected with the encoding message.
        JsonObject pushBadEncoding = row("detail-push-invalid-encoding", "getDetail");
        withSources(pushBadEncoding);
        pushBadEncoding.addProperty("pushSourceKey", "push_fallback");
        pushBadEncoding.addProperty("sourceKey", "src0");
        pushBadEncoding.addProperty("id", "push://%zz");
        expectText(pushBadEncoding, "detailResult.sourceKey", "src0");
        expectText(pushBadEncoding, "detailResult.msg", "\u63a8\u9001\u5730\u5740\u7f16\u7801\u65e0\u6548");
        expectCount(pushBadEncoding, "postValueCount", 1);
        cases.add(pushBadEncoding);

        // 5: a push:// body that carries @Headers= is a cast url: target key becomes push_fallback.
        JsonObject pushCast = row("detail-push-cast-url", "getDetail");
        withSources(pushCast);
        pushCast.addProperty("pushSourceKey", "push_http");
        pushCast.addProperty("sourceKey", "src0");
        pushCast.addProperty("id", "push://https://cdn.invalid/v.m3u8@Headers=token");
        expectText(pushCast, "detailResult.sourceKey", "push_fallback");
        expectText(pushCast, "detailResult.videos.0.id",
                "https://cdn.invalid/v.m3u8@Headers=token");
        expectText(pushCast, "detailResult.videos.0.name", "\u63a8\u9001\u64ad\u653e");
        eventsContain(pushCast, "apiConfig.getSource:push_fallback");
        eventsExclude(pushCast, "apiConfig.getPushSourceBean:push_http");
        cases.add(pushCast);

        // 6: push_agent plus a cast id is redirected to the fallback source without decoding.
        JsonObject agentCast = row("detail-push-agent-cast", "getDetail");
        withSources(agentCast);
        agentCast.addProperty("pushSourceKey", "push_http");
        agentCast.addProperty("sourceKey", "push_agent");
        agentCast.addProperty("id", "https://cdn.invalid/cast@Headers=token");
        expectText(agentCast, "detailResult.sourceKey", "push_fallback");
        expectText(agentCast, "detailResult.videos.0.id", "https://cdn.invalid/cast@Headers=token");
        expectCount(agentCast, "postValueCount", 1);
        cases.add(agentCast);

        // 7: a decoded push id whose resolved key has no source reports the stale-config message.
        JsonObject sourceMissing = row("detail-source-missing", "getDetail");
        withSources(sourceMissing);
        sourceMissing.addProperty("sourceKey", "missing");
        sourceMissing.addProperty("id", "https://cdn.invalid/v.m3u8");
        expectText(sourceMissing, "detailResult.sourceKey", "missing");
        expectText(sourceMissing, "detailResult.msg",
                "\u63a8\u9001\u7ad9\u70b9\u5df2\u5931\u6548\uff0c\u8bf7\u68c0\u67e5\u63a5\u53e3"
                        + "\u914d\u7f6e\u540e\u91cd\u8bd5");
        expectCount(sourceMissing, "postValueCount", 1);
        cases.add(sourceMissing);

        // 8: push:// with nothing after the scheme decodes to an empty detail id.
        JsonObject pushEmptyDetail = row("detail-push-empty-detail", "getDetail");
        withSources(pushEmptyDetail);
        pushEmptyDetail.addProperty("pushSourceKey", "push_fallback");
        pushEmptyDetail.addProperty("sourceKey", "src0");
        pushEmptyDetail.addProperty("id", "push://");
        expectText(pushEmptyDetail, "detailResult.sourceKey", "push_fallback");
        expectText(pushEmptyDetail, "detailResult.msg", "\u63a8\u9001\u5730\u5740\u4e3a\u7a7a");
        expectCount(pushEmptyDetail, "postValueCount", 1);
        cases.add(pushEmptyDetail);

        // 9-10: spider sources run $14/$14$1 on the pool and post the parsed result.
        JsonObject spiderDetail = row("detail-spider", "getDetail");
        withSources(spiderDetail);
        spiderDetail.addProperty("sourceKey", "spider");
        spiderDetail.addProperty("id", "detail-1");
        spiderDetail.addProperty("spiderDetail", JSON_PLAYABLE);
        expectText(spiderDetail, "detailResult.sourceKey", "spider");
        expectText(spiderDetail, "detailResult.videos.0.id", "1");
        expectText(spiderDetail, "detailResult.videos.0.name", "\u7247\u4e00");
        expectText(spiderDetail, "detailResult.videos.0.sourceKey", "spider");
        expectCount(spiderDetail, "detailResult.videos.0.infoList.0.beanCount", 2);
        expectCount(spiderDetail, "postValueCount", 1);
        expectFlag(spiderDetail, "quiesced", true);
        eventsContain(spiderDetail, "apiConfig.getCSP:spider",
                "spider.detailContent:spider:detail-1",
                "log.trace:detail|spider|\u6e90\u866b|\u8bf7\u6c42 detailContent|ids=detail-1");
        cases.add(spiderDetail);

        JsonObject spiderFailure = row("detail-spider-detail-throws", "getDetail");
        withSources(spiderFailure);
        spiderFailure.addProperty("sourceKey", "spider");
        spiderFailure.addProperty("id", "detail-2");
        spiderFailure.addProperty("spiderDetailThrows", true);
        expectText(spiderFailure, "detailResult.sourceKey", "spider");
        expectFlag(spiderFailure, "detailResult.movieNull", true);
        expectCount(spiderFailure, "postValueCount", 1);
        eventsContain(spiderFailure,
                "log.i:echo--getDetail--error: fixture-detailContent-failure");
        cases.add(spiderFailure);

        // 11: type 0 detail over HTTP asks for videolist and parses an XML body.
        JsonObject xmlDetail = row("detail-http-type0-xml", "getDetail");
        withSources(xmlDetail);
        xmlDetail.addProperty("sourceKey", "src-xml");
        xmlDetail.addProperty("id", "42");
        xmlDetail.addProperty("httpBody", XML_PLAYABLE);
        xmlDetail.addProperty("httpCode", 200);
        expectText(xmlDetail, "detailResult.sourceKey", "src-xml");
        expectText(xmlDetail, "detailResult.videos.0.id", "7");
        expectText(xmlDetail, "detailResult.videos.0.name", "\u7247\u4e03");
        expectText(xmlDetail, "detailResult.videos.0.sourceKey", "src-xml");
        expectCount(xmlDetail, "detailResult.videos.0.infoList.0.beanCount", 1);
        expectRequests(xmlDetail,
                "GET:https://fixture.invalid/xml",
                "tag:detail",
                "params:ac=videolist",
                "params:ids=42",
                "execute:https://fixture.invalid/xml");
        expectCount(xmlDetail, "postValueCount", 1);
        cases.add(xmlDetail);

        // 12: type 1 detail over HTTP asks for detail and parses a JSON body.
        JsonObject jsonDetail = row("detail-http-type1-json", "getDetail");
        withSources(jsonDetail);
        jsonDetail.addProperty("sourceKey", "src0");
        jsonDetail.addProperty("id", "77");
        jsonDetail.addProperty("httpBody", JSON_PLAYABLE);
        expectText(jsonDetail, "detailResult.sourceKey", "src0");
        expectText(jsonDetail, "detailResult.videos.0.id", "1");
        expectCount(jsonDetail, "detailResult.videos.0.infoList.0.beanCount", 2);
        expectRequests(jsonDetail,
                "GET:https://fixture.invalid/src0",
                "tag:detail",
                "params:ac=detail",
                "params:ids=77",
                "execute:https://fixture.invalid/src0");
        expectCount(jsonDetail, "postValueCount", 1);
        cases.add(jsonDetail);

        // 13: an HTTP error answer reaches $15.onError and posts an empty result.
        JsonObject httpError = row("detail-http-error", "getDetail");
        withSources(httpError);
        httpError.addProperty("sourceKey", "src0");
        httpError.addProperty("id", "5");
        httpError.addProperty("httpBody", JSON_PLAYABLE);
        httpError.addProperty("httpCode", 503);
        expectText(httpError, "detailResult.sourceKey", "src0");
        expectFlag(httpError, "detailResult.movieNull", true);
        expectCount(httpError, "postValueCount", 1);
        eventsContain(httpError,
                "log.trace:detail|src0|\u6e90\u96f6|\u5f02\u5e38|http=503 elapsedMs=*");
        cases.add(httpError);

        // 14: a successful answer with no body makes $15.convertResponse fail before onSuccess.
        JsonObject nullBody = row("detail-http-null-body", "getDetail");
        withSources(nullBody);
        nullBody.addProperty("sourceKey", "src0");
        nullBody.addProperty("id", "6");
        nullBody.add("httpBody", JsonNull.INSTANCE);
        expectText(nullBody, "detailResult.sourceKey", "src0");
        expectFlag(nullBody, "detailResult.movieNull", true);
        expectCount(nullBody, "postValueCount", 1);
        eventsContain(nullBody,
                "log.trace:detail|src0|\u6e90\u96f6|\u5f02\u5e38|http=200 elapsedMs=*");
        cases.add(nullBody);

        // 15: a source type outside 0/1/4 gets an empty detail for the target key.
        JsonObject unsupported = row("detail-unsupported-type", "getDetail");
        withSources(unsupported);
        unsupported.addProperty("sourceKey", "src-unknown");
        unsupported.addProperty("id", "anything");
        expectText(unsupported, "detailResult.sourceKey", "src-unknown");
        expectFlag(unsupported, "detailResult.movieNull", true);
        expectCount(unsupported, "postValueCount", 1);
        expectRequests(unsupported);
        cases.add(unsupported);

        // 16-21: how the http ext is resolved.  getDetail calls getFixUrl synchronously and puts
        // its return value into the request, so the case set pins every observable outcome of that
        // call: fetch resolves (payload), fetch still pending when the window expires (raw URL),
        // and a warm extendCache (payload, no fetch at all).
        //
        // The timeout direction is pinned without a wall-clock race: the pending fetch is held
        // until the caller cancels it, so "the window expired first" is true no matter how long
        // the machine took to run the case.  A hold of a few seconds measured from case start
        // would instead let a frozen JVM resume past the armed deadline and answer at once, which
        // reads as "the fetch won" and flips the case.  The resolve direction keeps a short hold
        // (300 ms) for the same reason: it can never be stretched into a timeout by scheduling.
        JsonObject extendFast = row("detail-extend-default-fast", "getDetail");
        withSources(extendFast);
        extendFast.addProperty("sourceKey", "src-ext");
        extendFast.addProperty("id", "8");
        extendFast.addProperty("httpBody", JSON_PLAYABLE);
        extendFast.addProperty("okHttpBody", "extend-payload");
        expectRequests(extendFast,
                "GET:https://fixture.invalid/src-ext",
                "tag:detail",
                "params:ac=detail",
                "params:ids=8",
                "params:extend=\"extend-payload\"",
                "execute:https://fixture.invalid/src-ext");
        eventsContain(extendFast, "okHttp.string:https://fixture.invalid/extend.json");
        cases.add(extendFast);

        JsonObject extendFallbackFast = row("detail-extend-fallback-fast", "getDetail");
        withSources(extendFallbackFast);
        extendFallbackFast.addProperty("sourceKey", "src-ext");
        extendFallbackFast.addProperty("id", "8");
        extendFallbackFast.addProperty("fallback", true);
        extendFallbackFast.addProperty("httpBody", JSON_PLAYABLE);
        extendFallbackFast.addProperty("okHttpBody", "extend-payload");
        expectRequests(extendFallbackFast,
                "GET:https://fixture.invalid/src-ext",
                "tag:detail",
                "params:ac=detail",
                "params:ids=8",
                "params:extend=\"extend-payload\"",
                "execute:https://fixture.invalid/src-ext");
        cases.add(extendFallbackFast);

        // 18: a warm extendCache short-circuits the prefetch: no OkHttp traffic, cached payload.
        JsonObject extendCacheHit = row("detail-extend-cache-hit", "getDetail");
        withSources(extendCacheHit);
        extendCacheHit.addProperty("sourceKey", "src-ext");
        extendCacheHit.addProperty("id", "8");
        extendCacheHit.addProperty("httpBody", JSON_PLAYABLE);
        extendCacheHit.addProperty("okHttpBody", "extend-payload");
        JsonObject warm = new JsonObject();
        warm.addProperty("url", "https://fixture.invalid/extend.json");
        // Stored in the shape a real fetch would leave there: the minified JSON text, which is what
        // getFixUrl returns and getDetail puts into the request.
        warm.addProperty("body", "{\"k\":1}");
        extendCacheHit.add("extendCache", warm);
        expectRequests(extendCacheHit,
                "GET:https://fixture.invalid/src-ext",
                "tag:detail",
                "params:ac=detail",
                "params:ids=8",
                "params:extend={\"k\":1}",
                "execute:https://fixture.invalid/src-ext");
        eventsExclude(extendCacheHit, "okHttp.string:https://fixture.invalid/extend.json");
        cases.add(extendCacheHit);

        JsonObject extendSlowDefault = row("detail-extend-default-pending", "getDetail");
        withSources(extendSlowDefault);
        extendSlowDefault.addProperty("sourceKey", "src-ext");
        extendSlowDefault.addProperty("id", "8");
        extendSlowDefault.addProperty("httpBody", JSON_PLAYABLE);
        extendSlowDefault.addProperty("okHttpBody", "extend-payload");
        // The fetch is not instant, but it is far inside the 20 s default window, so the default
        // path must still carry the payload.
        extendSlowDefault.addProperty("okHttpHoldMs", 300L);
        expectRequests(extendSlowDefault,
                "GET:https://fixture.invalid/src-ext",
                "tag:detail",
                "params:ac=detail",
                "params:ids=8",
                "params:extend=\"extend-payload\"",
                "execute:https://fixture.invalid/src-ext");
        cases.add(extendSlowDefault);

        JsonObject extendSlowFallback = row("detail-extend-fallback-timeout", "getDetail");
        withSources(extendSlowFallback);
        extendSlowFallback.addProperty("sourceKey", "src-ext");
        extendSlowFallback.addProperty("id", "8");
        extendSlowFallback.addProperty("fallback", true);
        extendSlowFallback.addProperty("httpBody", JSON_PLAYABLE);
        extendSlowFallback.addProperty("okHttpBody", "extend-payload");
        // Held for an hour: the 6 s fallback window always expires first, and the fetched payload
        // never reaches the request no matter how delayed the case starts.  The caller cancels the
        // future on timeout, which interrupts the hold.
        extendSlowFallback.addProperty("okHttpHoldMs", 3600000L);
        expectRequests(extendSlowFallback,
                "GET:https://fixture.invalid/src-ext",
                "tag:detail",
                "params:ac=detail",
                "params:ids=8",
                "params:extend=https://fixture.invalid/extend.json",
                "execute:https://fixture.invalid/src-ext");
        cases.add(extendSlowFallback);

        // 20-23: postDetailResponse parses both bodies and rewrites the first video id only for push.
        JsonObject postJsonPlain = row("post-detail-json-nonpush", "postDetailResponse");
        withSources(postJsonPlain);
        postJsonPlain.addProperty("sourceKey", "src0");
        postJsonPlain.addProperty("body", JSON_PLAYABLE);
        postJsonPlain.addProperty("id", "https://cdn.invalid/request-id");
        expectText(postJsonPlain, "detailResult.sourceKey", "src0");
        expectText(postJsonPlain, "detailResult.videos.0.id", "1");
        expectCount(postJsonPlain, "detailResult.videos.0.infoList.0.beanCount", 2);
        expectCount(postJsonPlain, "postValueCount", 1);
        cases.add(postJsonPlain);

        JsonObject postJsonPush = row("post-detail-json-push", "postDetailResponse");
        withSources(postJsonPush);
        postJsonPush.addProperty("sourceKey", "push_fallback");
        postJsonPush.addProperty("body", JSON_PLAYABLE);
        postJsonPush.addProperty("id", "https://cdn.invalid/request-id");
        expectText(postJsonPush, "detailResult.sourceKey", "push_fallback");
        expectText(postJsonPush, "detailResult.videos.0.id", "https://cdn.invalid/request-id");
        expectCount(postJsonPush, "postValueCount", 1);
        cases.add(postJsonPush);

        JsonObject postXmlPush = row("post-detail-xml-push", "postDetailResponse");
        withSources(postXmlPush);
        postXmlPush.addProperty("sourceKey", "push_fallback");
        postXmlPush.addProperty("body", XML_PLAYABLE);
        postXmlPush.addProperty("id", "https://cdn.invalid/xml-request");
        postXmlPush.addProperty("useXml", true);
        expectText(postXmlPush, "detailResult.sourceKey", "push_fallback");
        expectText(postXmlPush, "detailResult.videos.0.id", "https://cdn.invalid/xml-request");
        expectText(postXmlPush, "detailResult.videos.0.name", "\u7247\u4e03");
        expectCount(postXmlPush, "postValueCount", 1);
        cases.add(postXmlPush);

        JsonObject postPushNonPlayable = row("post-detail-push-nonplayable-http-id",
                "postDetailResponse");
        withSources(postPushNonPlayable);
        postPushNonPlayable.addProperty("sourceKey", "push_fallback");
        postPushNonPlayable.addProperty("body", JSON_NONPLAYABLE);
        postPushNonPlayable.addProperty("id", "https://cdn.invalid/share/1");
        expectText(postPushNonPlayable, "detailResult.sourceKey", "push_fallback");
        expectText(postPushNonPlayable, "detailResult.videos.0.name", "\u63a8\u9001\u64ad\u653e");
        expectText(postPushNonPlayable, "detailResult.videos.0.id", "https://cdn.invalid/share/1");
        expectText(postPushNonPlayable, "detailResult.videos.0.infoList.0.flag", "\u55c5\u63a2");
        expectText(postPushNonPlayable, "detailResult.videos.0.infoList.1.flag", "\u76f4\u8fde");
        expectCount(postPushNonPlayable, "postValueCount", 1);
        cases.add(postPushNonPlayable);

        // 24: resolvePushDetails=false keeps the raw push:// url info untouched.
        JsonObject resolveOff = row("post-detail-resolve-off", "postDetailResponse");
        withSources(resolveOff);
        resolveOff.addProperty("sourceKey", "src0");
        resolveOff.addProperty("body", JSON_PUSH_BEAN);
        resolveOff.addProperty("id", "https://cdn.invalid/request-id");
        resolveOff.addProperty("resolvePushDetails", false);
        expectFlag(resolveOff, "detailResult.videos.0.urlBeanNull", false);
        expectText(resolveOff, "detailResult.videos.0.infoList.0.beanList.0.url",
                "push://https://cdn.invalid/p");
        eventsExclude(resolveOff, "okHttp.string:https://fixture.invalid/push-http");
        cases.add(resolveOff);

        // The same body with resolution enabled replaces the push info with the resolved one.
        JsonObject resolveOn = row("post-detail-resolve-on", "postDetailResponse");
        withSources(resolveOn);
        resolveOn.addProperty("sourceKey", "src0");
        resolveOn.addProperty("pushSourceKey", "push_http");
        resolveOn.addProperty("body", JSON_PUSH_BEAN);
        resolveOn.addProperty("id", "https://cdn.invalid/request-id");
        resolveOn.addProperty("httpBody", JSON_PLAYABLE);
        expectText(resolveOn, "detailResult.videos.0.id", "https://cdn.invalid/p");
        expectCount(resolveOn, "detailResult.videos.0.infoList.0.beanCount", 2);
        expectPoolRequests(resolveOn,
                "GET:https://fixture.invalid/push-http",
                "params:ac=detail",
                "params:ids=https://cdn.invalid/p");
        cases.add(resolveOn);

        // 25-27: checkPush merges resolved info lists; single vs multi bean removal differs.
        JsonObject checkSingle = row("check-push-single-bean", "checkPush");
        withSources(checkSingle);
        checkSingle.addProperty("pushSourceKey", "push_http");
        checkSingle.add("absXml", absXmlSpec("src0", onePushInfo("\u539f\u59cb", "push://https://cdn.invalid/p")));
        checkSingle.addProperty("httpBody", JSON_PLAYABLE);
        expectText(checkSingle, "ret.sourceKey", "src0");
        expectText(checkSingle, "ret.videos.0.sourceKey", "push_http");
        expectText(checkSingle, "ret.videos.0.id", "https://cdn.invalid/p");
        expectCount(checkSingle, "ret.videos.0.urlInfoCount", 1);
        expectText(checkSingle, "ret.videos.0.infoList.0.flag", "\u7ebf\u8def\u4e00");
        expectCount(checkSingle, "ret.videos.0.infoList.0.beanCount", 2);
        expectPoolRequests(checkSingle,
                "GET:https://fixture.invalid/push-http",
                "params:ac=detail",
                "params:ids=https://cdn.invalid/p");
        cases.add(checkSingle);

        JsonObject checkMulti = row("check-push-multi-bean", "checkPush");
        withSources(checkMulti);
        checkMulti.addProperty("pushSourceKey", "push_http");
        JsonObject multiInfo = new JsonObject();
        multiInfo.addProperty("flag", "\u7ebf\u8def\u4e00");
        JsonArray multiBeans = new JsonArray();
        multiBeans.add(beanRow("\u539f\u59cbA", "push://https://cdn.invalid/p"));
        multiBeans.add(beanRow("\u539f\u59cbB", "https://cdn.invalid/plain"));
        multiInfo.add("beanList", multiBeans);
        JsonArray multiInfos = new JsonArray();
        multiInfos.add(multiInfo);
        checkMulti.add("absXml", absXmlWith("src0", multiInfos));
        checkMulti.addProperty("httpBody", JSON_PLAYABLE);
        expectText(checkMulti, "ret.sourceKey", "src0");
        expectText(checkMulti, "ret.videos.0.id", "https://cdn.invalid/p");
        expectText(checkMulti, "ret.videos.0.sourceKey", "push_http");
        expectCount(checkMulti, "ret.videos.0.urlInfoCount", 2);
        expectCount(checkMulti, "ret.videos.0.infoList.0.beanCount", 1);
        expectText(checkMulti, "ret.videos.0.infoList.0.beanList.0.name", "\u539f\u59cbB");
        expectText(checkMulti, "ret.videos.0.infoList.1.flag", "\u7ebf\u8def\u4e00");
        cases.add(checkMulti);

        JsonObject checkUnresolved = row("check-push-unresolved-prefix", "checkPush");
        withSources(checkUnresolved);
        checkUnresolved.addProperty("pushSourceKey", "push_http");
        checkUnresolved.add("absXml",
                absXmlSpec("src0", onePushInfo("\u539f\u59cb", "push://x")));
        checkUnresolved.addProperty("httpBody", JSON_EMPTY);
        expectText(checkUnresolved, "ret.videos.0.infoList.0.beanList.0.name",
                "\u89e3\u6790\u5931\u8d25 >>> \u539f\u59cb");
        expectText(checkUnresolved, "ret.videos.0.infoList.0.beanList.0.url", "push://x");
        expectText(checkUnresolved, "ret.videos.0.id", "v1");
        expectCount(checkUnresolved, "ret.videos.0.urlInfoCount", 1);
        cases.add(checkUnresolved);

        // 28-31: checkPush early returns for no movie / empty video list / no urlBean / no infoList.
        JsonObject noMovie = row("check-push-early-no-movie", "checkPush");
        withSources(noMovie);
        noMovie.add("absXml", absXmlMovieNull("src0"));
        expectText(noMovie, "ret.sourceKey", "src0");
        expectFlag(noMovie, "ret.movieNull", true);
        expectCount(noMovie, "postValueCount", 0);
        cases.add(noMovie);

        JsonObject emptyVideos = row("check-push-early-empty-videos", "checkPush");
        withSources(emptyVideos);
        emptyVideos.add("absXml", absXmlEmptyVideos("src0"));
        expectText(emptyVideos, "ret.sourceKey", "src0");
        expectCount(emptyVideos, "ret.videoCount", 0);
        cases.add(emptyVideos);

        JsonObject noUrlBean = row("check-push-early-no-urlbean", "checkPush");
        withSources(noUrlBean);
        noUrlBean.add("absXml", absXmlVideoNoUrlBean("src0"));
        expectFlag(noUrlBean, "ret.videos.0.urlBeanNull", true);
        expectCount(noUrlBean, "postValueCount", 0);
        cases.add(noUrlBean);

        JsonObject noInfoList = row("check-push-early-no-infolist", "checkPush");
        withSources(noInfoList);
        noInfoList.add("absXml", absXmlVideoInfoListNull("\u6e90\u96f6"));
        expectFlag(noInfoList, "ret.videos.0.urlBeanNull", false);
        expectCount(noInfoList, "ret.videos.0.urlInfoCount", -1);
        expectCount(noInfoList, "postValueCount", 0);
        cases.add(noInfoList);

        // 32-38: checkThunder: unsupported urls post only at position 0, supported urls callback.
        JsonObject thunderOff = row("check-thunder-unsupported-position0", "checkThunder");
        withSources(thunderOff);
        thunderOff.add("absXml", absXmlWith("src0", onePlayableInfo()));
        thunderOff.addProperty("thunderSupport", false);
        thunderOff.addProperty("position", 0);
        expectText(thunderOff, "ret.sourceKey", "src0");
        expectCount(thunderOff, "postValueCount", 1);
        eventsContain(thunderOff, "thunder.isSupportUrl:https://cdn.invalid/ep1.m3u8");
        cases.add(thunderOff);

        JsonObject thunderOffLater = row("check-thunder-unsupported-position1", "checkThunder");
        withSources(thunderOffLater);
        thunderOffLater.add("absXml", absXmlWith("src0", onePlayableInfo()));
        thunderOffLater.addProperty("thunderSupport", false);
        thunderOffLater.addProperty("position", 1);
        expectCount(thunderOffLater, "postValueCount", 0);
        cases.add(thunderOffLater);

        JsonObject thunderList = row("check-thunder-supported-list", "checkThunder");
        withSources(thunderList);
        thunderList.add("absXml", absXmlWith("src0", onePlayableInfo()));
        thunderList.addProperty("thunderSupport", true);
        thunderList.addProperty("thunderCallback", "list");
        thunderList.addProperty("thunderListSpec",
                "0=\u7b2c1\u96c6$https://cdn.invalid/t1.m3u8#\u7b2c2\u96c6$https://cdn.invalid/t2.m3u8");
        thunderList.addProperty("position", 0);
        expectCount(thunderList, "postValueCount", 1);
        expectText(thunderList, "ret.videos.0.infoList.0.urls",
                "\u7b2c1\u96c6$https://cdn.invalid/t1.m3u8#\u7b2c2\u96c6$https://cdn.invalid/t2.m3u8");
        expectCount(thunderList, "ret.videos.0.infoList.0.beanCount", 2);
        expectText(thunderList, "ret.videos.0.infoList.0.beanList.0.name", "\u7b2c1\u96c6");
        expectText(thunderList, "ret.videos.0.infoList.0.beanList.1.url",
                "https://cdn.invalid/t2.m3u8");
        eventsContain(thunderList, "thunder.parse:1");
        cases.add(thunderList);

        JsonObject thunderStatusFail = row("check-thunder-status-failure", "checkThunder");
        withSources(thunderStatusFail);
        thunderStatusFail.add("absXml", absXmlWith("src0", onePlayableInfo()));
        thunderStatusFail.addProperty("thunderSupport", true);
        thunderStatusFail.addProperty("thunderCallback", "status");
        thunderStatusFail.addProperty("thunderStatusCode", -1);
        thunderStatusFail.addProperty("thunderStatusMessage", "\u89e3\u6790\u5931\u8d25");
        thunderStatusFail.addProperty("position", 3);
        expectCount(thunderStatusFail, "postValueCount", 1);
        expectText(thunderStatusFail, "ret.videos.0.infoList.0.beanList.0.name",
                "\u89e3\u6790\u5931\u8d25");
        cases.add(thunderStatusFail);

        JsonObject thunderStatusOk = row("check-thunder-status-ok", "checkThunder");
        withSources(thunderStatusOk);
        thunderStatusOk.add("absXml", absXmlWith("src0", onePlayableInfo()));
        thunderStatusOk.addProperty("thunderSupport", true);
        thunderStatusOk.addProperty("thunderCallback", "status");
        thunderStatusOk.addProperty("thunderStatusCode", 5);
        thunderStatusOk.addProperty("thunderStatusMessage", "\u89e3\u6790\u4e2d");
        thunderStatusOk.addProperty("position", 0);
        expectCount(thunderStatusOk, "postValueCount", 0);
        expectText(thunderStatusOk, "ret.videos.0.infoList.0.beanList.0.name", "\u7b2c1\u96c6");
        eventsContain(thunderStatusOk, "log.i:\u89e3\u6790\u4e2d");
        cases.add(thunderStatusOk);

        JsonObject thunderMulti = row("check-thunder-multi-video", "checkThunder");
        withSources(thunderMulti);
        thunderMulti.add("absXml", absXmlTwoVideos("\u6e90\u96f6"));
        thunderMulti.addProperty("thunderSupport", true);
        thunderMulti.addProperty("position", 0);
        expectCount(thunderMulti, "postValueCount", 1);
        eventsExclude(thunderMulti, "thunder.parse:1");
        cases.add(thunderMulti);

        JsonObject thunderNoUrlBean = row("check-thunder-no-urlbean", "checkThunder");
        withSources(thunderNoUrlBean);
        thunderNoUrlBean.add("absXml", absXmlVideoNoUrlBean("src0"));
        thunderNoUrlBean.addProperty("thunderSupport", true);
        thunderNoUrlBean.addProperty("position", 0);
        expectCount(thunderNoUrlBean, "postValueCount", 1);
        expectFlag(thunderNoUrlBean, "ret.videos.0.urlBeanNull", true);
        cases.add(thunderNoUrlBean);

        JsonObject thunderThrows = row("check-thunder-parse-throws", "checkThunder");
        withSources(thunderThrows);
        thunderThrows.add("absXml", absXmlWith("src0", onePlayableInfo()));
        thunderThrows.addProperty("thunderSupport", true);
        thunderThrows.addProperty("thunderParseThrows", true);
        thunderThrows.addProperty("position", 0);
        expectText(thunderThrows, "exception",
                "java.lang.IllegalStateException: fixture-thunder-parse-failure");
        expectCount(thunderThrows, "postValueCount", 0);
        cases.add(thunderThrows);

        // 39-47: resolvePushDetail: empty, cast, spider, http by type, errors and fallbacks.
        JsonObject resolveEmpty = row("resolve-push-empty-url", "resolvePushDetail");
        withSources(resolveEmpty);
        resolveEmpty.addProperty("url", "");
        resolveEmpty.addProperty("sourceKey", "src0");
        expectNull(resolveEmpty, "ret");
        expectRequests(resolveEmpty);
        cases.add(resolveEmpty);

        JsonObject resolveNull = row("resolve-push-null-url", "resolvePushDetail");
        withSources(resolveNull);
        resolveNull.add("url", JsonNull.INSTANCE);
        resolveNull.addProperty("sourceKey", "src0");
        expectNull(resolveNull, "ret");
        cases.add(resolveNull);

        JsonObject resolveCast = row("resolve-push-cast-url", "resolvePushDetail");
        withSources(resolveCast);
        resolveCast.addProperty("url", "https://cdn.invalid/cast@Headers=token");
        resolveCast.addProperty("sourceKey", "src0");
        expectText(resolveCast, "ret.sourceKey", "push_fallback");
        expectNull(resolveCast, "ret.msg");
        expectCount(resolveCast, "ret.videoCount", 1);
        expectText(resolveCast, "ret.videos.0.id", "https://cdn.invalid/cast@Headers=token");
        expectText(resolveCast, "ret.videos.0.infoList.0.flag", "\u76f4\u8fde");
        expectText(resolveCast, "ret.videos.0.infoList.1.flag", "\u55c5\u63a2");
        cases.add(resolveCast);

        // A cast marker with no address at all is the only path that reports the
        // "no playable address recognised" message, with a movie holding one empty video.
        JsonObject resolveUnrecognised = row("resolve-push-unrecognised-url", "resolvePushDetail");
        withSources(resolveUnrecognised);
        resolveUnrecognised.addProperty("url", "cast@Headers=token");
        resolveUnrecognised.addProperty("sourceKey", "src0");
        expectText(resolveUnrecognised, "ret.sourceKey", "push_fallback");
        expectText(resolveUnrecognised, "ret.msg",
                "\u672a\u8bc6\u522b\u53ef\u64ad\u653e\u5730\u5740\uff0c\u8bf7\u68c0\u67e5\u94fe"
                        + "\u63a5\u6216\u5206\u4eab\u5185\u5bb9");
        expectFlag(resolveUnrecognised, "ret.movieNull", false);
        expectCount(resolveUnrecognised, "ret.videoCount", 0);
        cases.add(resolveUnrecognised);

        JsonObject resolveSpider = row("resolve-push-spider", "resolvePushDetail");
        withSources(resolveSpider, pushBean("push_spider", "\u63a8\u9001\u866b", 3,
                "https://fixture.invalid/spider-push", ""));
        resolveSpider.addProperty("url", "https://cdn.invalid/p");
        resolveSpider.addProperty("sourceKey", "push_spider");
        resolveSpider.addProperty("spiderDetail", JSON_PLAYABLE);
        expectText(resolveSpider, "ret.sourceKey", "push_spider");
        expectText(resolveSpider, "ret.videos.0.id", "1");
        eventsContain(resolveSpider, "apiConfig.getCSP:push_spider",
                "spider.detailContent:push_spider:https://cdn.invalid/p");
        cases.add(resolveSpider);

        JsonObject resolveHttpXml = row("resolve-push-http-type0", "resolvePushDetail");
        withSources(resolveHttpXml, pushBean("push_xml", "\u63a8\u9001XML", 0,
                "https://fixture.invalid/push-xml", ""));
        resolveHttpXml.addProperty("url", "https://cdn.invalid/p");
        resolveHttpXml.addProperty("sourceKey", "push_xml");
        resolveHttpXml.addProperty("httpBody", XML_PLAYABLE);
        expectText(resolveHttpXml, "ret.sourceKey", "push_xml");
        expectText(resolveHttpXml, "ret.videos.0.id", "7");
        expectRequests(resolveHttpXml,
                "GET:https://fixture.invalid/push-xml",
                "params:ac=videolist",
                "params:ids=https://cdn.invalid/p");
        cases.add(resolveHttpXml);

        JsonObject resolveHttpJson = row("resolve-push-http-type1", "resolvePushDetail");
        withSources(resolveHttpJson);
        resolveHttpJson.addProperty("url", "https://cdn.invalid/p");
        resolveHttpJson.addProperty("sourceKey", "push_http");
        resolveHttpJson.addProperty("httpBody", JSON_PLAYABLE);
        expectText(resolveHttpJson, "ret.sourceKey", "push_http");
        expectText(resolveHttpJson, "ret.videos.0.id", "1");
        expectRequests(resolveHttpJson,
                "GET:https://fixture.invalid/push-http",
                "params:ac=detail",
                "params:ids=https://cdn.invalid/p");
        cases.add(resolveHttpJson);

        JsonObject resolveHttpExt = row("resolve-push-http-extend", "resolvePushDetail");
        withSources(resolveHttpExt, pushBean("push_json4", "\u63a8\u9001JSON4", 4,
                "https://fixture.invalid/push-json4", "https://fixture.invalid/ext4.json"));
        resolveHttpExt.addProperty("url", "https://cdn.invalid/p");
        resolveHttpExt.addProperty("sourceKey", "push_json4");
        resolveHttpExt.addProperty("httpBody", JSON_PLAYABLE);
        resolveHttpExt.addProperty("okHttpBody", "ext-payload");
        expectText(resolveHttpExt, "ret.sourceKey", "push_json4");
        expectRequests(resolveHttpExt,
                "GET:https://fixture.invalid/push-json4",
                "params:ac=detail",
                "params:ids=https://cdn.invalid/p",
                "params:extend=\"ext-payload\"");
        eventsContain(resolveHttpExt, "okHttp.string:https://fixture.invalid/ext4.json");
        cases.add(resolveHttpExt);

        JsonObject resolveThrows = row("resolve-push-exception-rethrows", "resolvePushDetail");
        withSources(resolveThrows);
        resolveThrows.addProperty("url", "abc");
        resolveThrows.addProperty("sourceKey", "push_http");
        resolveThrows.addProperty("httpBody", JSON_PLAYABLE);
        resolveThrows.addProperty("httpThrows", true);
        expectText(resolveThrows, "exception", "java.io.IOException: fixture-body-failure");
        expectNull(resolveThrows, "ret");
        expectCount(resolveThrows, "postValueCount", 0);
        cases.add(resolveThrows);

        JsonObject resolveFallsBack = row("resolve-push-exception-fallback", "resolvePushDetail");
        withSources(resolveFallsBack);
        resolveFallsBack.addProperty("url", "https://cdn.invalid/p");
        resolveFallsBack.addProperty("sourceKey", "push_http");
        resolveFallsBack.addProperty("httpBody", JSON_PLAYABLE);
        resolveFallsBack.addProperty("httpThrows", true);
        expectText(resolveFallsBack, "ret.sourceKey", "push_fallback");
        expectText(resolveFallsBack, "ret.videos.0.id", "https://cdn.invalid/p");
        expectCount(resolveFallsBack, "ret.videos.0.urlInfoCount", 2);
        cases.add(resolveFallsBack);

        JsonObject resolveNonPlayable = row("resolve-push-nonplayable-fallback",
                "resolvePushDetail");
        withSources(resolveNonPlayable);
        resolveNonPlayable.addProperty("url", "https://cdn.invalid/p");
        resolveNonPlayable.addProperty("sourceKey", "push_http");
        resolveNonPlayable.addProperty("httpBody", JSON_EMPTY);
        expectText(resolveNonPlayable, "ret.sourceKey", "push_fallback");
        expectText(resolveNonPlayable, "ret.videos.0.id", "https://cdn.invalid/p");
        cases.add(resolveNonPlayable);

        return cases;
    }

    // ---- small fixture helpers for the checkPush/checkThunder scenarios ----

    private static JsonObject beanRow(String name, String url) {
        JsonObject bean = new JsonObject();
        bean.addProperty("name", name);
        bean.addProperty("url", url);
        return bean;
    }

    private static JsonArray onePushInfo(String name, String url) {
        JsonObject info = new JsonObject();
        info.addProperty("flag", "\u7ebf\u8def\u4e00");
        JsonArray beans = new JsonArray();
        beans.add(beanRow(name, url));
        info.add("beanList", beans);
        JsonArray infos = new JsonArray();
        infos.add(info);
        return infos;
    }

    private static JsonArray onePlayableInfo() {
        JsonObject info = new JsonObject();
        info.addProperty("flag", "\u7ebf\u8def\u4e00");
        info.addProperty("urls", "\u7b2c1\u96c6$https://cdn.invalid/ep1.m3u8");
        JsonArray beans = new JsonArray();
        beans.add(beanRow("\u7b2c1\u96c6", "https://cdn.invalid/ep1.m3u8"));
        info.add("beanList", beans);
        JsonArray infos = new JsonArray();
        infos.add(info);
        return infos;
    }

    private static JsonObject video(String id, String name, String sourceKey, JsonArray infoList) {
        JsonObject video = new JsonObject();
        video.addProperty("id", id);
        video.addProperty("name", name);
        video.addProperty("sourceKey", sourceKey);
        if (infoList != null) {
            JsonObject urlBean = new JsonObject();
            urlBean.add("infoList", infoList);
            video.add("urlBean", urlBean);
        }
        return video;
    }

    private static JsonObject absXmlWith(String sourceKey, JsonArray infoList) {
        JsonObject xml = new JsonObject();
        xml.addProperty("sourceKey", sourceKey);
        JsonObject movie = new JsonObject();
        JsonArray videos = new JsonArray();
        videos.add(video("v1", "\u7247\u4e00", sourceKey, infoList));
        movie.add("videos", videos);
        xml.add("movie", movie);
        return xml;
    }

    private static JsonObject absXmlSpec(String sourceKey, JsonArray infos) {
        JsonObject xml = new JsonObject();
        xml.addProperty("sourceKey", sourceKey);
        JsonObject movie = new JsonObject();
        JsonArray videos = new JsonArray();
        videos.add(video("v1", "\u7247\u4e00", sourceKey, infos));
        movie.add("videos", videos);
        xml.add("movie", movie);
        return xml;
    }

    private static JsonObject absXmlMovieNull(String sourceKey) {
        JsonObject xml = new JsonObject();
        xml.addProperty("sourceKey", sourceKey);
        xml.addProperty("movieNull", true);
        return xml;
    }

    private static JsonObject absXmlEmptyVideos(String sourceKey) {
        JsonObject xml = new JsonObject();
        xml.addProperty("sourceKey", sourceKey);
        JsonObject movie = new JsonObject();
        movie.add("videos", new JsonArray());
        xml.add("movie", movie);
        return xml;
    }

    private static JsonObject absXmlVideoNoUrlBean(String sourceKey) {
        JsonObject xml = new JsonObject();
        xml.addProperty("sourceKey", sourceKey);
        JsonObject movie = new JsonObject();
        JsonArray videos = new JsonArray();
        JsonObject video = video("v1", "\u7247\u4e00", sourceKey, null);
        video.addProperty("urlBeanNull", true);
        videos.add(video);
        movie.add("videos", videos);
        xml.add("movie", movie);
        return xml;
    }

    private static JsonObject absXmlVideoInfoListNull(String sourceKey) {
        JsonObject xml = new JsonObject();
        xml.addProperty("sourceKey", sourceKey);
        JsonObject movie = new JsonObject();
        JsonArray videos = new JsonArray();
        JsonObject video = video("v1", "\u7247\u4e00", sourceKey, null);
        JsonObject urlBean = new JsonObject();
        urlBean.addProperty("infoListNull", true);
        video.add("urlBean", urlBean);
        videos.add(video);
        movie.add("videos", videos);
        xml.add("movie", movie);
        return xml;
    }

    private static JsonObject absXmlTwoVideos(String sourceKey) {
        JsonObject xml = new JsonObject();
        xml.addProperty("sourceKey", sourceKey);
        JsonObject movie = new JsonObject();
        JsonArray videos = new JsonArray();
        videos.add(video("v1", "\u7247\u4e00", sourceKey, onePlayableInfo()));
        videos.add(video("v2", "\u7247\u4e8c", sourceKey, onePlayableInfo()));
        movie.add("videos", videos);
        xml.add("movie", movie);
        return xml;
    }

    // ---- fixture field readers ----

    private static String string(JsonObject object, String key) {
        return object.has(key) && !object.get(key).isJsonNull() ? object.get(key).getAsString() : "";
    }

    private static String nullableString(JsonObject object, String key) {
        return object.has(key) && !object.get(key).isJsonNull() ? object.get(key).getAsString() : null;
    }

    private static boolean bool(JsonObject object, String key) {
        return object.has(key) && !object.get(key).isJsonNull() && object.get(key).getAsBoolean();
    }

    private static int intValue(JsonObject object, String key, int fallback) {
        return object.has(key) && !object.get(key).isJsonNull() ? object.get(key).getAsInt() : fallback;
    }
}
