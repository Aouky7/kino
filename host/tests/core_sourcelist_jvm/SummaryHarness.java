import com.github.tvbox.osc.bean.AbsSortXml;
import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.Movie;
import com.github.tvbox.osc.bean.MovieSort;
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
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Drives the SourceViewModel B1b summary/judgement/initialiser seam against doubles. */
public final class SummaryHarness {
    private SummaryHarness() { }

    private static final String[] TARGET_CLASSES = {
        "com.github.tvbox.osc.viewmodel.SourceViewModel",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$1",
        "com.github.tvbox.osc.bean.AbsSortXml",
        "com.github.tvbox.osc.bean.MovieSort",
        "com.github.tvbox.osc.bean.MovieSort$SortData",
        "com.github.tvbox.osc.bean.Movie",
        "com.github.tvbox.osc.bean.Movie$Video",
        "com.github.tvbox.osc.bean.AbsXml",
        "com.github.tvbox.osc.bean.SourceBean",
    };
    private static final String[] LIBRARY_CLASSES = {"com.google.gson.Gson"};

    public static void main(String[] args) throws Exception {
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
        for (JsonElement element : cases) out.add(runCase(element.getAsJsonObject()));
        Files.write(Paths.get(outputPath), out.toString().getBytes(StandardCharsets.UTF_8));
        System.exit(0);
    }

    private static JsonObject verifyOrigins(Path expectedSource, Path expectedLibrary) throws Exception {
        ClassLoader loader = SummaryHarness.class.getClassLoader();
        JsonObject origins = new JsonObject();
        for (String name : TARGET_CLASSES) checkOrigin(name, expectedSource, loader, origins);
        for (String name : LIBRARY_CLASSES) checkOrigin(name, expectedLibrary, loader, origins);
        JsonObject report = new JsonObject();
        report.addProperty("targetOriginsVerified", true);
        report.addProperty("libraryOriginVerified", true);
        report.addProperty("expectedSourceJar", expectedSource.toString());
        report.addProperty("expectedLibraryJar", expectedLibrary.toString());
        report.add("origins", origins);
        return report;
    }

    private static void checkOrigin(String name, Path expected, ClassLoader loader, JsonObject origins)
            throws Exception {
        Class<?> type = Class.forName(name, false, loader);
        if (type.getClassLoader() != loader) {
            throw new AssertionError("Unexpected class loader for " + name);
        }
        if (type.getProtectionDomain() == null || type.getProtectionDomain().getCodeSource() == null) {
            throw new AssertionError("Missing CodeSource for " + name);
        }
        URL location = type.getProtectionDomain().getCodeSource().getLocation();
        Path actual = Paths.get(location.toURI()).toRealPath();
        if (!expected.equals(actual)) {
            throw new AssertionError("Wrong CodeSource for " + name + ": " + actual + " expected " + expected);
        }
        origins.addProperty(name, actual.toString());
    }

    private static JsonObject runCase(JsonObject testCase) {
        ListBridge.reset();
        JsonObject observation = new JsonObject();
        observation.addProperty("name", string(testCase, "name"));
        JsonElement ret = JsonNull.INSTANCE;
        try {
            configure(testCase);
            String entry = string(testCase, "entry");
            if ("summarizeSort".equals(entry)) {
                ret = text(SourceViewModel.summarizeSort(buildSortXml(testCase.get("sortXml"))));
            } else if ("summarizeXml".equals(entry)) {
                ret = text(SourceViewModel.summarizeXml(buildAbsXml(testCase.get("absXml"))));
            } else if ("appendVideoSummary".equals(entry)) {
                StringBuilder builder = new StringBuilder(string(testCase, "prefix"));
                SourceViewModel.appendVideoSummary(builder, videos(testCase.get("videos")));
                ret = text(builder.toString());
            } else if ("safe".equals(entry)) {
                ret = text(SourceViewModel.safe(nullableString(testCase, "value")));
            } else if ("sourceName".equals(entry)) {
                ret = text(SourceViewModel.sourceName(bean(testCase.get("source"))));
            } else if ("containsDouban".equals(entry)) {
                ret = bool(SourceViewModel.containsDouban(nullableString(testCase, "value")));
            } else if ("isDoubanSource".equals(entry)) {
                ret = bool(SourceViewModel.isDoubanSource(bean(testCase.get("source"))));
            } else if ("isFirstSource".equals(entry)) {
                ret = bool(SourceViewModel.isFirstSource(nullableString(testCase, "sourceKey")));
            } else if ("hasActionVideo".equals(entry)) {
                ret = bool(SourceViewModel.hasActionVideo(videos(testCase.get("videos"))));
            } else if ("hasActionSort".equals(entry)) {
                ret = bool(SourceViewModel.hasActionSort(buildSortXml(testCase.get("sortXml"))));
            } else if ("hasHomeRecVideos".equals(entry)) {
                ret = bool(SourceViewModel.hasHomeRecVideos(buildSortXml(testCase.get("sortXml"))));
            } else if ("shouldBypassSortCache".equals(entry)) {
                ret = bool(SourceViewModel.shouldBypassSortCache(
                        nullableString(testCase, "sourceKey"), bean(testCase.get("source"))));
            } else if ("usesSpider".equals(entry)) {
                ret = bool(SourceViewModel.usesSpider(bean(testCase.get("source"))));
            } else if ("trace".equals(entry)) {
                SourceViewModel.trace(str(testCase, "step"), bean(testCase.get("source")),
                        str(testCase, "stage"), str(testCase, "detail"));
            } else if ("setResolvePushDetails".equals(entry)) {
                SourceViewModel model = new SourceViewModel();
                model.setResolvePushDetails(boolValue(testCase, "value"));
                ret = bool(readBoolean(model, "resolvePushDetails"));
            } else if ("lifecycle".equals(entry)) {
                ret = lifecycle();
            } else if ("sortCacheLru".equals(entry)) {
                ret = sortCacheLru(testCase);
            } else if ("onCleared".equals(entry)) {
                androidx.lifecycle.ViewModel.onClearedCalls = 0;
                SourceViewModel model = new SourceViewModel();
                model.onCleared();
                JsonObject payload = new JsonObject();
                payload.addProperty("superCalls", androidx.lifecycle.ViewModel.onClearedCalls);
                ret = payload;
            } else {
                throw new IllegalArgumentException("unknown entry " + entry);
            }
        } catch (Throwable failure) {
            observation.addProperty("exception", failure.getClass().getName() + ": " + failure.getMessage());
        }
        observation.add("ret", ret);
        JsonArray events = new JsonArray();
        for (String item : ListBridge.EVENTS) events.add(item);
        observation.add("events", events);
        return observation;
    }

    /** Static and instance field state right after construction: proves <clinit> and <init>. */
    private static JsonObject lifecycle() throws Exception {
        SourceViewModel model = new SourceViewModel();
        JsonObject out = new JsonObject();
        String[] liveData = {"actionResult", "detailFallbackSearchResult", "detailResult",
                "listResult", "playResult", "quickSearchResult", "searchResult", "sortResult"};
        JsonArray names = new JsonArray();
        int distinct = 0;
        java.util.Set<Object> seen = new java.util.HashSet<Object>();
        for (String name : liveData) {
            Object value = readField(model, name);
            names.add(value == null ? "null" : value.getClass().getSimpleName());
            if (value != null && seen.add(value)) distinct++;
        }
        out.add("liveData", names);
        out.addProperty("distinctLiveData", distinct);
        out.addProperty("gsonNull", readField(model, "gson") == null);
        out.addProperty("mainHandlerNull", readField(model, "mainHandler") == null);
        out.addProperty("playRequestSeq", String.valueOf(readField(model, "playRequestSeq")));
        out.addProperty("resolvePushDetails", String.valueOf(readField(model, "resolvePushDetails")));
        out.addProperty("listTasksEmpty", isEmptyMap(readField(model, "listTasks")));
        out.addProperty("sortTasksEmpty", isEmptyMap(readField(model, "sortTasks")));
        out.addProperty("sortCacheClass", staticField("sortCache").getClass().getName());
        out.addProperty("sortCacheEmpty", isEmptyMap(staticField("sortCache")));
        out.addProperty("extendCacheClass", staticField("extendCache").getClass().getName());
        out.addProperty("extendCacheEmpty", isEmptyMap(staticField("extendCache")));
        out.addProperty("spThreadPoolNull", staticField("spThreadPool") == null);
        out.addProperty("httpPrepareThreadPoolNull", staticField("httpPrepareThreadPool") == null);
        return out;
    }

    /** sortCache is an access-ordered 5-entry LRU; six inserts must evict the eldest. */
    private static JsonObject sortCacheLru(JsonObject testCase) throws Exception {
        Map cache = (Map) staticField("sortCache");
        cache.clear();
        JsonObject out = new JsonObject();
        for (JsonElement element : testCase.getAsJsonArray("insert")) {
            String key = element.getAsString();
            AbsSortXml value = new AbsSortXml();
            value.sourceKey = key;
            cache.put(key, value);
        }
        out.add("keysAfterInsert", keys(cache));
        if (testCase.has("touch")) {
            for (JsonElement element : testCase.getAsJsonArray("touch")) {
                cache.get(element.getAsString());
            }
            out.add("keysAfterTouch", keys(cache));
            for (JsonElement element : testCase.getAsJsonArray("insertAfterTouch")) {
                String key = element.getAsString();
                AbsSortXml value = new AbsSortXml();
                value.sourceKey = key;
                cache.put(key, value);
            }
            out.add("keysAfterInsert2", keys(cache));
        }
        cache.clear();
        return out;
    }

    private static JsonArray keys(Map cache) {
        JsonArray keys = new JsonArray();
        for (Object key : cache.keySet()) keys.add(String.valueOf(key));
        return keys;
    }

    private static boolean isEmptyMap(Object value) {
        return value instanceof Map && ((Map) value).isEmpty();
    }

    private static Object staticField(String name) throws Exception {
        Field field = SourceViewModel.class.getDeclaredField(name);
        field.setAccessible(true);
        return field.get(null);
    }

    private static Object readField(Object target, String name) throws Exception {
        Field field = SourceViewModel.class.getDeclaredField(name);
        field.setAccessible(true);
        return field.get(target);
    }

    private static boolean readBoolean(Object target, String name) throws Exception {
        return Boolean.TRUE.equals(readField(target, name));
    }

    private static void configure(JsonObject testCase) {
        if (testCase.has("sources")) {
            for (JsonElement element : testCase.getAsJsonArray("sources")) {
                JsonElement item = element;
                if (item.isJsonNull()) {
                    ListBridge.SOURCES.put("__null__" + ListBridge.SOURCES.size(), null);
                    continue;
                }
                JsonObject spec = item.getAsJsonObject();
                SourceBean bean = new SourceBean();
                bean.setKey(nullableString(spec, "key"));
                bean.setName(nullableString(spec, "name"));
                bean.setType(spec.has("type") ? spec.get("type").getAsInt() : 0);
                bean.setApi(nullableString(spec, "api"));
                bean.setExt(nullableString(spec, "ext"));
                ListBridge.SOURCES.put(bean.getKey(), bean);
            }
        }
        if (testCase.has("firstNullSource")) {
            Map<String, SourceBean> ordered = new LinkedHashMap<String, SourceBean>();
            ordered.putAll(ListBridge.SOURCES);
            ListBridge.SOURCES.clear();
            ListBridge.SOURCES.put("__first__", null);
            for (Map.Entry<String, SourceBean> entry : ordered.entrySet()) {
                ListBridge.SOURCES.put(entry.getKey(), entry.getValue());
            }
        }
    }

    private static SourceBean bean(JsonElement element) {
        if (element == null || element.isJsonNull()) return null;
        JsonObject spec = element.getAsJsonObject();
        SourceBean bean = new SourceBean();
        bean.setKey(nullableString(spec, "key"));
        bean.setName(nullableString(spec, "name"));
        bean.setType(spec.has("type") ? spec.get("type").getAsInt() : 0);
        bean.setApi(nullableString(spec, "api"));
        bean.setExt(nullableString(spec, "ext"));
        if (spec.has("keyNull")) bean.key = null;
        if (spec.has("nameNull")) bean.name = null;
        if (spec.has("apiNull")) bean.api = null;
        if (spec.has("extNull")) bean.ext = null;
        return bean;
    }

    private static AbsSortXml buildSortXml(JsonElement element) {
        if (element == null || element.isJsonNull()) return null;
        JsonObject spec = element.getAsJsonObject();
        AbsSortXml xml = new AbsSortXml();
        xml.sourceKey = nullableString(spec, "sourceKey");
        if (spec.has("sortListNull")) {
            xml.classes = null;
        } else if (spec.has("sortList")) {
            MovieSort classes = new MovieSort();
            classes.sortList = new ArrayList();
            for (JsonElement item : spec.getAsJsonArray("sortList")) {
                JsonObject row = item.getAsJsonObject();
                MovieSort.SortData data = new MovieSort.SortData();
                data.id = nullableString(row, "id");
                data.name = nullableString(row, "name");
                data.style = nullableString(row, "style");
                data.flag = nullableString(row, "flag");
                classes.sortList.add(data);
            }
            xml.classes = classes;
        }
        if (spec.has("listVideos")) {
            xml.list = movie(spec.get("listVideos"));
        }
        if (spec.has("videoList")) {
            xml.videoList = videos(spec.get("videoList"));
        }
        return xml;
    }

    private static AbsXml buildAbsXml(JsonElement element) {
        if (element == null || element.isJsonNull()) return null;
        JsonObject spec = element.getAsJsonObject();
        AbsXml xml = new AbsXml();
        xml.sourceKey = nullableString(spec, "sourceKey");
        xml.msg = nullableString(spec, "msg");
        if (spec.has("movieVideos")) xml.movie = movie(spec.get("movieVideos"));
        if (spec.has("movieNullVideos")) {
            Movie value = new Movie();
            value.videoList = null;
            xml.movie = value;
        }
        return xml;
    }

    private static Movie movie(JsonElement element) {
        if (element == null || element.isJsonNull()) return null;
        Movie movie = new Movie();
        movie.videoList = videos(element);
        return movie;
    }

    private static List<Movie.Video> videos(JsonElement element) {
        if (element == null || element.isJsonNull()) return null;
        List<Movie.Video> result = new ArrayList<Movie.Video>();
        for (JsonElement item : element.getAsJsonArray()) {
            if (item.isJsonNull()) {
                result.add(null);
                continue;
            }
            JsonObject row = item.getAsJsonObject();
            Movie.Video video = new Movie.Video();
            video.action = nullableString(row, "action");
            video.id = nullableString(row, "id");
            video.name = nullableString(row, "name");
            video.note = nullableString(row, "note");
            video.state = nullableString(row, "state");
            video.tag = nullableString(row, "tag");
            video.yearText = nullableString(row, "yearText");
            if (row.has("year")) video.year = row.get("year").getAsInt();
            video.style = nullableString(row, "style");
            result.add(video);
        }
        return result;
    }

    private static JsonElement text(String value) {
        return value == null ? JsonNull.INSTANCE : new com.google.gson.JsonPrimitive(value);
    }

    private static JsonElement bool(boolean value) {
        return new com.google.gson.JsonPrimitive(value);
    }

    private static String string(JsonObject object, String key) {
        return object.has(key) && !object.get(key).isJsonNull() ? object.get(key).getAsString() : "";
    }

    private static String str(JsonObject object, String key) {
        return string(object, key);
    }

    private static String nullableString(JsonObject object, String key) {
        return object.has(key) && !object.get(key).isJsonNull() ? object.get(key).getAsString() : null;
    }

    private static boolean boolValue(JsonObject object, String key) {
        return object.has(key) && !object.get(key).isJsonNull() && object.get(key).getAsBoolean();
    }
}
