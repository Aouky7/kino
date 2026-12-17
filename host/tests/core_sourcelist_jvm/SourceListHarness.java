import androidx.lifecycle.MutableLiveData;
import com.github.tvbox.osc.bean.AbsSortJson;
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
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

/** Drives SourceViewModel B1a list/sort/home-rec entries against test doubles; no Android, no network. */
public final class SourceListHarness {
    private SourceListHarness() { }

    private static final String[] TARGET_CLASSES = {
        "com.github.tvbox.osc.viewmodel.SourceViewModel",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$1",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$2",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$2$1",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$2$2",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$3",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$3$1",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$4",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$5",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$6",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$6$1",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$7",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$8",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$9",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$9$1",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$10",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$11",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$12",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$12$1",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$13",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$25",
        "com.github.tvbox.osc.bean.AbsSortXml",
        "com.github.tvbox.osc.bean.AbsSortJson",
        "com.github.tvbox.osc.bean.MovieSort",
        "com.github.tvbox.osc.bean.MovieSort$SortData",
        "com.github.tvbox.osc.bean.MovieSort$SortFilter",
        "com.github.tvbox.osc.bean.Movie",
        "com.github.tvbox.osc.bean.Movie$Video",
    };
    private static final String[] LIBRARY_CLASSES = {
        "com.google.gson.Gson",
        "com.google.gson.JsonParser",
        "com.thoughtworks.xstream.XStream",
    };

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
        // The core DEX static initializer creates non-daemon executors; the replay is done.
        System.exit(0);
    }

    /** Every target class must be loaded from the side's own converted JAR, libraries from the APK JAR. */
    private static JsonObject verifyOrigins(Path expectedSource, Path expectedLibrary) throws Exception {
        ClassLoader loader = SourceListHarness.class.getClassLoader();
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
        List<String> futureCancels = new ArrayList<String>();
        JsonObject callback = new JsonObject();
        callback.addProperty("done", false);
        callback.addProperty("nullList", false);
        callback.add("videos", new JsonArray());
        JsonElement ret = JsonNull.INSTANCE;
        try {
            configure(testCase);
            SourceViewModel model = new SourceViewModel();
            seed(model, testCase, futureCancels);
            String entry = string(testCase, "entry");
            String wait = string(testCase, "wait");
            if ("getSort".equals(entry)) {
                model.getSort(nullableString(testCase, "sourceKey"));
                if ("sortResult".equals(wait)) awaitNonNull(model.sortResult);
            } else if ("getListSort".equals(entry)) {
                MovieSort.SortData data = testCase.has("sortData")
                        ? buildSortData(testCase.getAsJsonObject("sortData")) : null;
                model.getList(data, intValue(testCase, "page", 1));
                if ("listResult".equals(wait)) awaitNonNull(model.listResult);
            } else if ("getListStrPage".equals(entry)) {
                model.getList(nullableString(testCase, "sourceKey"), nullableString(testCase, "sortId"),
                        intValue(testCase, "page", 1), filters(testCase.get("filters")));
                if ("listResult".equals(wait)) awaitNonNull(model.listResult);
            } else if ("getListStr".equals(entry)) {
                model.getList(nullableString(testCase, "sourceKey"), nullableString(testCase, "sortId"));
                if ("listResult".equals(wait)) awaitNonNull(model.listResult);
            } else if ("getHomeRecList".equals(entry)) {
                final boolean[] done = {false};
                final List<String> videos = new ArrayList<String>();
                final boolean[] nullList = {false};
                SourceViewModel.HomeRecCallback cb = new SourceViewModel.HomeRecCallback() {
                    public void done(List list) {
                        done[0] = true;
                        if (list == null) {
                            nullList[0] = true;
                            return;
                        }
                        for (Object item : list) {
                            Movie.Video video = (Movie.Video) item;
                            videos.add((video == null ? "null" : video.id) + "|"
                                    + (video == null ? "null" : video.name));
                        }
                    }
                };
                SourceBean source = listValue(testCase, "sourceKey");
                ArrayList ids = strings(testCase.get("ids"));
                model.getHomeRecList(source, ids, cb);
                if ("callback".equals(wait)) {
                    long deadline = System.currentTimeMillis() + 5000L;
                    while (!done[0] && System.currentTimeMillis() < deadline) Thread.sleep(10L);
                }
                callback.addProperty("done", done[0]);
                callback.addProperty("nullList", nullList[0]);
                JsonArray videoArray = new JsonArray();
                for (String value : videos) videoArray.add(value);
                callback.add("videos", videoArray);
            } else if ("getSortFilter".equals(entry)) {
                JsonObject json = JsonParser.parseString(string(testCase, "filterJson")).getAsJsonObject();
                MovieSort.SortFilter filter = model.getSortFilter(json);
                ret = summarizeFilter(filter);
            } else if ("sortJson".equals(entry)) {
                ret = summarizeSort(model.sortJson(model.sortResult, nullableString(testCase, "body")));
            } else if ("sortXml".equals(entry)) {
                ret = summarizeSort(model.sortXml(model.sortResult, nullableString(testCase, "body")));
            } else if ("postSortResult".equals(entry)) {
                model.postSortResult(nullableString(testCase, "sourceKey"), buildSortXml(testCase.get("sortXml")));
            } else if ("attachSortSource".equals(entry)) {
                ret = summarizeSort(SourceViewModel.attachSortSource(
                        nullableString(testCase, "sourceKey"), buildSortXml(testCase.get("sortXml"))));
            } else if ("cacheSort".equals(entry)) {
                SourceViewModel.cacheSort(nullableString(testCase, "sourceKey"), buildSortXml(testCase.get("sortXml")));
            } else if ("clearSortCache".equals(entry)) {
                SourceViewModel.clearSortCache(nullableString(testCase, "sourceKey"));
            } else if ("clearRuntimeCache".equals(entry)) {
                SourceViewModel.clearRuntimeCache();
            } else if ("cancelSort".equals(entry)) {
                model.cancelSort(nullableString(testCase, "sourceKey"));
            } else if ("cancelList".equals(entry)) {
                model.cancelList(nullableString(testCase, "sourceKey"));
            } else if ("cancelHomeRequests".equals(entry)) {
                model.cancelHomeRequests(nullableString(testCase, "sourceKey"));
            } else {
                throw new IllegalArgumentException("unknown entry " + entry);
            }
            observation.add("sortResult", value(model.sortResult.getValue()));
            observation.add("listResult", value(model.listResult.getValue()));
            observation.add("callback", callback);
            observation.add("sortCache", cacheSummary());
            JsonArray extendKeys = new JsonArray();
            for (Object key : sorted(staticMap("extendCache").keySet())) extendKeys.add(String.valueOf(key));
            observation.add("extendCacheKeys", extendKeys);
            JsonArray sortTasks = new JsonArray();
            for (Object key : sorted(model.sortTasks.keySet())) sortTasks.add(String.valueOf(key));
            observation.add("sortTasks", sortTasks);
            JsonArray listTasks = new JsonArray();
            for (Object key : sorted(model.listTasks.keySet())) listTasks.add(String.valueOf(key));
            observation.add("listTasks", listTasks);
        } catch (Throwable failure) {
            observation.addProperty("exception", failure.getClass().getName() + ": " + failure.getMessage());
        }
        observation.add("ret", ret);
        JsonArray events = new JsonArray();
        for (String item : ListBridge.EVENTS) events.add(item);
        observation.add("events", events);
        JsonArray requests = new JsonArray();
        for (String item : ListBridge.REQUESTS) requests.add(item);
        observation.add("requests", requests);
        JsonArray cancels = new JsonArray();
        for (String item : futureCancels) cancels.add(item);
        observation.add("futureCancels", cancels);
        return observation;
    }

    private static void configure(JsonObject testCase) throws Exception {
        if (testCase.has("sources")) {
            for (JsonElement element : testCase.getAsJsonArray("sources")) {
                JsonObject spec = element.getAsJsonObject();
                SourceBean bean = new SourceBean();
                bean.setKey(string(spec, "key"));
                bean.setName(string(spec, "name"));
                bean.setType(spec.has("type") ? spec.get("type").getAsInt() : 0);
                bean.setApi(nullableString(spec, "api"));
                bean.setExt(nullableString(spec, "ext"));
                if (spec.has("searchable")) bean.setSearchable(spec.get("searchable").getAsInt());
                ListBridge.SOURCES.put(bean.getKey(), bean);
            }
        }
        ListBridge.homeSourceKey = nullableString(testCase, "homeSourceKey");
        ListBridge.httpBody = nullableString(testCase, "httpBody");
        ListBridge.httpCode = intValue(testCase, "httpCode", 200);
        ListBridge.httpThrows = bool(testCase, "httpThrows");
        ListBridge.spiderHomeContent = nullableString(testCase, "spiderHomeContent");
        ListBridge.spiderHomeContentThrows = bool(testCase, "spiderHomeContentThrows");
        ListBridge.spiderHomeVideo = nullableString(testCase, "spiderHomeVideo");
        ListBridge.spiderHomeVideoThrows = bool(testCase, "spiderHomeVideoThrows");
        ListBridge.spiderCategory = nullableString(testCase, "spiderCategory");
        ListBridge.spiderCategoryThrows = bool(testCase, "spiderCategoryThrows");
        if (testCase.has("hawk")) {
            for (Map.Entry<String, JsonElement> entry : testCase.getAsJsonObject("hawk").entrySet()) {
                JsonElement value = entry.getValue();
                ListBridge.HAWK.put(entry.getKey(), value.isJsonNull() ? null
                        : (Object) Integer.valueOf(value.getAsInt()));
            }
        }
    }

    private static void seed(SourceViewModel model, JsonObject testCase, List<String> futureCancels)
            throws Exception {
        Map sortCache = staticMap("sortCache");
        sortCache.clear();
        Map extendCache = staticMap("extendCache");
        extendCache.clear();
        if (testCase.has("seedSortCache")) {
            for (Map.Entry<String, JsonElement> entry : testCase.getAsJsonObject("seedSortCache").entrySet()) {
                sortCache.put(entry.getKey(), buildSortXml(entry.getValue()));
            }
        }
        if (testCase.has("seedExtendCache")) {
            for (Map.Entry<String, JsonElement> entry : testCase.getAsJsonObject("seedExtendCache").entrySet()) {
                extendCache.put(entry.getKey(), entry.getValue().getAsString());
            }
        }
        if (testCase.has("preloadSortTasks")) {
            for (JsonElement element : testCase.getAsJsonArray("preloadSortTasks")) {
                String key = element.getAsString();
                model.sortTasks.put(key, new RecordingFuture(key, futureCancels));
            }
        }
        if (testCase.has("preloadListTasks")) {
            for (JsonElement element : testCase.getAsJsonArray("preloadListTasks")) {
                String key = element.getAsString();
                model.listTasks.put(key, new RecordingFuture(key, futureCancels));
            }
        }
    }

    private static Map staticMap(String name) throws Exception {
        Field field = SourceViewModel.class.getDeclaredField(name);
        field.setAccessible(true);
        return (Map) field.get(null);
    }

    private static JsonObject cacheSummary() throws Exception {
        Map cache = staticMap("sortCache");
        JsonObject result = new JsonObject();
        List<String> keys = new ArrayList<String>();
        for (Object key : cache.keySet()) keys.add(String.valueOf(key));
        Collections.sort(keys);
        for (String key : keys) {
            Object value = cache.get(key);
            result.add(key, value instanceof AbsSortXml ? summarizeSort((AbsSortXml) value) : JsonNull.INSTANCE);
        }
        return result;
    }

    private static List<String> sorted(java.util.Set keys) {
        List<String> result = new ArrayList<String>();
        for (Object key : keys) result.add(String.valueOf(key));
        Collections.sort(result);
        return result;
    }

    private static void awaitNonNull(MutableLiveData liveData) throws InterruptedException {
        long deadline = System.currentTimeMillis() + 5000L;
        while (System.currentTimeMillis() < deadline) {
            if (liveData.getValue() != null) return;
            Thread.sleep(10L);
        }
    }

    private static SourceBean listValue(JsonObject fixture, String key) {
        String value = nullableString(fixture, key);
        return value == null ? null : ListBridge.SOURCES.get(value);
    }

    private static ArrayList strings(JsonElement element) {
        ArrayList result = new ArrayList();
        if (element == null || element.isJsonNull()) return result;
        for (JsonElement item : element.getAsJsonArray()) result.add(item.getAsString());
        return result;
    }

    private static HashMap filters(JsonElement element) {
        if (element == null || element.isJsonNull()) return null;
        HashMap map = new HashMap();
        for (Map.Entry<String, JsonElement> entry : element.getAsJsonObject().entrySet()) {
            map.put(entry.getKey(), entry.getValue().isJsonNull() ? null : entry.getValue().getAsString());
        }
        return map;
    }

    private static MovieSort.SortData buildSortData(JsonObject spec) {
        if (spec == null || spec.isJsonNull()) return null;
        MovieSort.SortData data = new MovieSort.SortData();
        data.id = nullableString(spec, "id");
        data.name = nullableString(spec, "name");
        if (spec.has("filterSelect")) data.filterSelect = filters(spec.get("filterSelect"));
        return data;
    }

    private static AbsSortXml buildSortXml(JsonElement element) {
        if (element == null || element.isJsonNull()) return null;
        JsonObject spec = element.getAsJsonObject();
        AbsSortXml xml = new AbsSortXml();
        xml.sourceKey = nullableString(spec, "sourceKey");
        xml.requestFailed = bool(spec, "requestFailed");
        xml.recommendFailed = bool(spec, "recommendFailed");
        if (spec.has("sortList") && !spec.get("sortList").isJsonNull()) {
            MovieSort classes = new MovieSort();
            classes.sortList = new ArrayList();
            for (JsonElement item : spec.getAsJsonArray("sortList")) {
                JsonObject row = item.getAsJsonObject();
                MovieSort.SortData data = new MovieSort.SortData();
                data.id = nullableString(row, "id");
                data.name = nullableString(row, "name");
                data.style = nullableString(row, "style");
                data.flag = nullableString(row, "flag");
                if (row.has("filters") && !row.get("filters").isJsonNull()) {
                    ArrayList filterList = new ArrayList();
                    for (JsonElement f : row.getAsJsonArray("filters")) {
                        filterList.add(buildFilter(f.getAsJsonObject()));
                    }
                    data.filters = filterList;
                }
                classes.sortList.add(data);
            }
            xml.classes = classes;
        }
        if (spec.has("listVideos") && !spec.get("listVideos").isJsonNull()) {
            xml.list = buildMovie(spec.getAsJsonArray("listVideos"));
        }
        if (spec.has("videoList") && !spec.get("videoList").isJsonNull()) {
            xml.videoList = videos(spec.getAsJsonArray("videoList"));
        }
        return xml;
    }

    private static MovieSort.SortFilter buildFilter(JsonObject spec) {
        MovieSort.SortFilter filter = new MovieSort.SortFilter();
        filter.key = nullableString(spec, "key");
        filter.name = nullableString(spec, "name");
        LinkedHashMap values = new LinkedHashMap();
        if (spec.has("values") && !spec.get("values").isJsonNull()) {
            for (JsonElement item : spec.getAsJsonArray("values")) {
                JsonArray pair = item.getAsJsonArray();
                values.put(pair.get(0).getAsString(), pair.get(1).getAsString());
            }
        }
        filter.values = values;
        return filter;
    }

    private static Movie buildMovie(JsonArray array) {
        Movie movie = new Movie();
        movie.videoList = videos(array);
        return movie;
    }

    private static List<Movie.Video> videos(JsonArray array) {
        List<Movie.Video> result = new ArrayList<Movie.Video>();
        for (JsonElement item : array) {
            JsonObject row = item.getAsJsonObject();
            Movie.Video video = new Movie.Video();
            video.id = nullableString(row, "id");
            video.name = nullableString(row, "name");
            video.action = nullableString(row, "action");
            result.add(video);
        }
        return result;
    }

    private static JsonElement value(Object value) {
        if (value == null) return JsonNull.INSTANCE;
        if (value instanceof AbsSortXml) return summarizeSort((AbsSortXml) value);
        if (value instanceof AbsXml) return summarizeXml((AbsXml) value);
        JsonObject other = new JsonObject();
        other.addProperty("kind", value.getClass().getName());
        return other;
    }

    private static JsonObject summarizeXml(AbsXml xml) {
        JsonObject out = new JsonObject();
        out.addProperty("kind", "xml");
        out.addProperty("sourceKey", xml.sourceKey);
        out.addProperty("searchToken", xml.searchToken);
        Movie movie = xml.movie;
        out.addProperty("movieNull", movie == null);
        List<Movie.Video> list = movie == null ? null : movie.videoList;
        out.addProperty("videoListNull", list == null);
        JsonArray videos = new JsonArray();
        if (list != null) {
            for (Movie.Video video : list) {
                if (video == null) {
                    videos.add(JsonNull.INSTANCE);
                    continue;
                }
                JsonObject row = new JsonObject();
                row.addProperty("id", video.id);
                row.addProperty("name", video.name);
                videos.add(row);
            }
        }
        out.add("videos", videos);
        return out;
    }

    private static JsonObject summarizeSort(AbsSortXml xml) {
        if (xml == null) return null;
        JsonObject out = new JsonObject();
        out.addProperty("kind", "sort");
        out.addProperty("sourceKey", xml.sourceKey);
        out.addProperty("requestFailed", xml.requestFailed);
        out.addProperty("recommendFailed", xml.recommendFailed);
        MovieSort classes = xml.classes;
        out.addProperty("classesNull", classes == null);
        List<MovieSort.SortData> sortList = classes == null ? null : classes.sortList;
        out.addProperty("sortListNull", sortList == null);
        JsonArray items = new JsonArray();
        if (sortList != null) {
            for (MovieSort.SortData data : sortList) {
                JsonObject row = new JsonObject();
                row.addProperty("id", data.id);
                row.addProperty("name", data.name);
                row.addProperty("style", data.style);
                row.addProperty("flag", data.flag);
                row.addProperty("filtersNull", data.filters == null);
                JsonArray filters = new JsonArray();
                if (data.filters != null) {
                    for (Object item : data.filters) filters.add(summarizeFilter((MovieSort.SortFilter) item));
                }
                row.add("filters", filters);
                items.add(row);
            }
        }
        out.add("sortList", items);
        Movie list = xml.list;
        out.addProperty("listNull", list == null);
        List<Movie.Video> listVideos = list == null ? null : list.videoList;
        out.add("listVideos", summarizeVideos(listVideos));
        out.add("videoList", summarizeVideos(xml.videoList));
        return out;
    }

    private static JsonArray summarizeVideos(List list) {
        JsonArray out = new JsonArray();
        if (list == null) return out;
        for (Object item : list) {
            Movie.Video video = (Movie.Video) item;
            if (video == null) {
                out.add(JsonNull.INSTANCE);
                continue;
            }
            JsonObject row = new JsonObject();
            row.addProperty("id", video.id);
            row.addProperty("name", video.name);
            out.add(row);
        }
        return out;
    }

    private static JsonObject summarizeFilter(MovieSort.SortFilter filter) {
        if (filter == null) return null;
        JsonObject out = new JsonObject();
        out.addProperty("key", filter.key);
        out.addProperty("name", filter.name);
        JsonArray values = new JsonArray();
        if (filter.values != null) {
            for (Object key : filter.values.keySet()) {
                JsonArray pair = new JsonArray();
                pair.add(String.valueOf(key));
                Object value = filter.values.get(key);
                pair.add(value == null ? JsonNull.INSTANCE : new com.google.gson.JsonPrimitive(String.valueOf(value)));
                values.add(pair);
            }
        }
        out.add("values", values);
        return out;
    }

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

    private static final class RecordingFuture implements Future<Object> {
        private final String id;
        private final List<String> cancels;

        RecordingFuture(String id, List<String> cancels) {
            this.id = id;
            this.cancels = cancels;
        }

        public boolean cancel(boolean mayInterruptIfRunning) {
            cancels.add(id);
            return true;
        }

        public boolean isCancelled() { return false; }
        public boolean isDone() { return false; }
        public Object get() { return null; }
        public Object get(long timeout, TimeUnit unit) { return null; }
    }
}
