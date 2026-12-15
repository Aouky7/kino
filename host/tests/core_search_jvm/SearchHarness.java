import androidx.lifecycle.MutableLiveData;
import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.Movie;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.viewmodel.SourceViewModel;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import core.search.fixture.SearchBridge;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;

/** Drives SourceViewModel search entries against test doubles; no Android, no network. */
public final class SearchHarness {
    private SearchHarness() { }

    private static final String[] TARGET_CLASSES = {
        "com.github.tvbox.osc.viewmodel.SourceViewModel",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$17",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$18",
        "com.github.tvbox.osc.viewmodel.SourceViewModel$18$1",
    };

    public static void main(String[] args) throws Exception {
        String fixturePath = args[0];
        String outputPath = args[1];
        if (args.length > 2) {
            JsonObject origins = verifyTargetOrigins(Paths.get(args[2]).toRealPath());
            if (args.length > 3) {
                Files.write(Paths.get(args[3]), origins.toString().getBytes(StandardCharsets.UTF_8));
            }
        }
        String raw = new String(Files.readAllBytes(Paths.get(fixturePath)), StandardCharsets.UTF_8);
        JsonArray cases = JsonParser.parseString(raw).getAsJsonArray();
        JsonArray out = new JsonArray();
        for (JsonElement element : cases) {
            out.add(runCase(element.getAsJsonObject()));
        }
        Files.write(Paths.get(outputPath), out.toString().getBytes(StandardCharsets.UTF_8));
        // The core DEX static initializer creates a non-daemon http executor; the replay is done.
        System.exit(0);
    }

    /** Every search target must be loaded from the side's own converted JAR. */
    private static JsonObject verifyTargetOrigins(Path expectedJar) throws Exception {
        JsonObject origins = new JsonObject();
        ClassLoader loader = SearchHarness.class.getClassLoader();
        for (String name : TARGET_CLASSES) {
            Class<?> type = Class.forName(name, false, loader);
            if (type.getClassLoader() != loader) {
                throw new AssertionError("Unexpected class loader for " + name);
            }
            if (type.getProtectionDomain() == null
                    || type.getProtectionDomain().getCodeSource() == null) {
                throw new AssertionError("Missing CodeSource for " + name);
            }
            URL location = type.getProtectionDomain().getCodeSource().getLocation();
            if (location == null) {
                throw new AssertionError("Missing CodeSource location for " + name);
            }
            Path actual = Paths.get(location.toURI()).toRealPath();
            if (!expectedJar.equals(actual)) {
                throw new AssertionError("Wrong CodeSource for " + name + ": " + actual
                        + " expected " + expectedJar);
            }
            origins.addProperty(name, actual.toString());
        }
        JsonObject report = new JsonObject();
        report.addProperty("targetOriginsVerified", true);
        report.addProperty("expectedJar", expectedJar.toString());
        report.add("origins", origins);
        return report;
    }

    private static JsonObject runCase(JsonObject testCase) {
        SearchBridge.reset();
        JsonObject observation = new JsonObject();
        observation.addProperty("name", string(testCase, "name"));
        try {
            configureSources(testCase);
            SearchBridge.httpBody = nullableString(testCase, "httpBody");
            SearchBridge.httpCode = testCase.has("httpCode") ? testCase.get("httpCode").getAsInt() : 200;
            SearchBridge.httpThrows = bool(testCase, "httpThrows");
            SearchBridge.spiderResult = nullableString(testCase, "spiderResult");
            SearchBridge.spiderThrows = bool(testCase, "spiderThrows");

            SourceViewModel model = new SourceViewModel();
            String targetMode = string(testCase, "target");
            MutableLiveData target;
            if ("searchResult".equals(targetMode)) {
                target = model.searchResult;
            } else if ("quickSearchResult".equals(targetMode)) {
                target = model.quickSearchResult;
            } else if ("detailFallbackSearchResult".equals(targetMode)) {
                target = model.detailFallbackSearchResult;
            } else if ("detailResult".equals(targetMode)) {
                target = model.detailResult;
            } else if ("null".equals(targetMode)) {
                target = null;
            } else {
                target = new MutableLiveData();
            }
            observation.addProperty("targetMode", targetMode);

            String key = string(testCase, "sourceKey");
            String word = string(testCase, "word");
            String tag = string(testCase, "requestTag");
            String token = string(testCase, "searchToken");
            String entry = string(testCase, "entry");
            if ("getDetailFallbackSearch".equals(entry)) {
                observation.addProperty("targetIsFallback", target == model.detailFallbackSearchResult);
                model.getDetailFallbackSearch(key, word, token);
            } else if ("getSearch".equals(entry)) {
                model.getSearch(key, word, token, target, tag);
            } else {
                runDirect(model, entry, testCase, target, observation);
            }

            awaitQuiet(bool(testCase, "awaitAsync"));
            observation.add("events", toArray(SearchBridge.EVENTS));
            observation.add("requests", toArray(SearchBridge.REQUESTS));
            Object value = target == null ? null : target.getValue();
            if (!(value instanceof AbsXml) && SearchBridge.lastResult != null) {
                observation.addProperty("resultChannel", "event");
                value = SearchBridge.lastResult;
            } else {
                observation.addProperty("resultChannel", "livedata");
            }
            if (value == null) {
                observation.addProperty("resultClass", "null");
            } else if (value instanceof AbsXml) {
                AbsXml xml = (AbsXml) value;
                JsonObject result = new JsonObject();
                result.addProperty("class", "AbsXml");
                result.addProperty("sourceKey", xml.sourceKey);
                result.addProperty("searchToken", xml.searchToken);
                result.addProperty("msg", xml.msg);
                Movie movie = xml.movie;
                result.addProperty("movieNull", movie == null);
                List<?> videos = movie == null ? null : movie.videoList;
                result.addProperty("videoCount", videos == null ? -1 : videos.size());
                observation.add("result", result);
            } else {
                observation.addProperty("resultClass", value.getClass().getName());
            }
        } catch (Throwable failure) {
            observation.addProperty("exception", failure.getClass().getName() + ": " + failure.getMessage());
        }
        observation.add("eventsAfter", toArray(SearchBridge.EVENTS));
        observation.add("requestsAfter", toArray(SearchBridge.REQUESTS));
        return observation;
    }

    /** Drives one parse/发布 seam directly: json/xml/absXml/tryMinifyJson/post*Result. */
    private static void runDirect(SourceViewModel model, String entry, JsonObject testCase,
                                  MutableLiveData target, JsonObject observation) {
        String key = string(testCase, "sourceKey");
        String token = string(testCase, "searchToken");
        String body = nullableString(testCase, "body");
        if ("json3".equals(entry) || "json4".equals(entry)) {
            AbsXml parsed = "json3".equals(entry)
                    ? model.json(target, body, key) : model.json(target, body, key, token);
            observation.addProperty("retClass", parsed == null ? "null" : "AbsXml");
            if (bool(testCase, "dumpStructure")) observation.add("structure", structure(parsed));
            return;
        }
        if ("xml3".equals(entry) || "xml4".equals(entry)) {
            AbsXml parsed = "xml3".equals(entry)
                    ? model.xml(target, body, key) : model.xml(target, body, key, token);
            observation.addProperty("retClass", parsed == null ? "null" : "AbsXml");
            if (bool(testCase, "dumpStructure")) observation.add("structure", structure(parsed));
            return;
        }
        if ("absXml".equals(entry)) {
            AbsXml fixture = buildAbsXml(testCase);
            model.absXml(fixture, key, token);
            observation.add("structure", structure(fixture));
            return;
        }
        if ("tryMinifyJson".equals(entry)) {
            observation.addProperty("ret", model.tryMinifyJson(body));
            return;
        }
        if ("postSearchResult".equals(entry)) {
            AbsXml fixture = bool(testCase, "nullResult") ? null : buildAbsXml(testCase);
            model.postSearchResult(target, fixture);
            if (fixture != null) SearchBridge.lastResult = fixture;
            return;
        }
        if ("postEmptySearchResult".equals(entry)) {
            model.postEmptySearchResult(target, key, token);
            return;
        }
        throw new IllegalArgumentException("unknown entry " + entry);
    }

    /** Fixture AbsXml built from the case's video specs; never parsed from a body. */
    private static AbsXml buildAbsXml(JsonObject testCase) {
        AbsXml xml = new AbsXml();
        xml.sourceKey = nullableString(testCase, "fixtureSourceKey");
        Movie movie = new Movie();
        List<Movie.Video> videos = new ArrayList<Movie.Video>();
        if (testCase.has("videos")) {
            for (JsonElement element : testCase.getAsJsonArray("videos")) {
                JsonObject spec = element.getAsJsonObject();
                Movie.Video video = new Movie.Video();
                video.name = nullableString(spec, "name");
                Movie.Video.UrlBean urlBean = new Movie.Video.UrlBean();
                List<Movie.Video.UrlBean.UrlInfo> infos = new ArrayList<Movie.Video.UrlBean.UrlInfo>();
                if (spec.has("urls")) {
                    for (JsonElement url : spec.getAsJsonArray("urls")) {
                        Movie.Video.UrlBean.UrlInfo info = new Movie.Video.UrlBean.UrlInfo();
                        info.urls = url.isJsonNull() ? null : url.getAsString();
                        infos.add(info);
                    }
                }
                urlBean.infoList = infos;
                video.urlBean = urlBean;
                videos.add(video);
            }
        }
        movie.videoList = videos;
        xml.movie = movie;
        return xml;
    }

    /** Field-level dump of an AbsXml so the seam's structural effects are compared, not guessed. */
    private static JsonElement structure(AbsXml xml) {
        JsonObject out = new JsonObject();
        if (xml == null) {
            out.addProperty("present", false);
            return out;
        }
        out.addProperty("present", true);
        out.addProperty("sourceKey", xml.sourceKey);
        out.addProperty("searchToken", xml.searchToken);
        Movie movie = xml.movie;
        out.addProperty("movieNull", movie == null);
        JsonArray videos = new JsonArray();
        List<Movie.Video> list = movie == null ? null : movie.videoList;
        out.addProperty("videoListNull", list == null);
        if (list != null) {
            for (Movie.Video video : list) {
                JsonObject row = new JsonObject();
                row.addProperty("name", video.name);
                row.addProperty("sourceKey", video.sourceKey);
                Movie.Video.UrlBean urlBean = video.urlBean;
                row.addProperty("urlBeanNull", urlBean == null);
                JsonArray infos = new JsonArray();
                List<Movie.Video.UrlBean.UrlInfo> infoList = urlBean == null ? null : urlBean.infoList;
                if (infoList != null) {
                    for (Movie.Video.UrlBean.UrlInfo info : infoList) {
                        JsonObject infoRow = new JsonObject();
                        infoRow.addProperty("urls", info.urls);
                        JsonArray pairs = new JsonArray();
                        List<Movie.Video.UrlBean.UrlInfo.InfoBean> beans = info.beanList;
                        infoRow.addProperty("beanListNull", beans == null);
                        if (beans != null) {
                            for (Movie.Video.UrlBean.UrlInfo.InfoBean bean : beans) {
                                JsonArray pair = new JsonArray();
                                pair.add(bean.name);
                                pair.add(bean.url);
                                pairs.add(pair);
                            }
                        }
                        infoRow.add("beans", pairs);
                        infos.add(infoRow);
                    }
                }
                row.add("infoList", infos);
                videos.add(row);
            }
        }
        out.add("videos", videos);
        return out;
    }

    /** Type 4 dispatches onto the real http executor; wait for the replay to go quiet. */
    private static void awaitQuiet(boolean async) {
        if (!async) return;
        int previous = -1;
        long deadline = System.currentTimeMillis() + 4000L;
        while (System.currentTimeMillis() < deadline) {
            int now = SearchBridge.EVENTS.size() + SearchBridge.REQUESTS.size();
            if (now == previous) return;
            previous = now;
            try {
                Thread.sleep(20L);
            } catch (InterruptedException interrupted) {
                Thread.currentThread().interrupt();
                return;
            }
        }
    }

    private static void configureSources(JsonObject testCase) {
        if (!testCase.has("sources")) return;
        for (JsonElement element : testCase.getAsJsonArray("sources")) {
            JsonObject spec = element.getAsJsonObject();
            SourceBean bean = new SourceBean();
            bean.setKey(string(spec, "key"));
            bean.setName(string(spec, "name"));
            bean.setType(spec.has("type") ? spec.get("type").getAsInt() : 0);
            if (spec.has("api")) bean.setApi(nullableString(spec, "api"));
            if (spec.has("ext")) bean.setExt(nullableString(spec, "ext"));
            if (spec.has("searchable")) bean.setSearchable(spec.get("searchable").getAsInt());
            if (spec.has("hide")) bean.setHide(spec.get("hide").getAsInt());
            SearchBridge.SOURCES.put(bean.getKey(), bean);
        }
    }

    private static JsonArray toArray(List<String> values) {
        JsonArray array = new JsonArray();
        for (String value : values) array.add(value);
        return array;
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
}
