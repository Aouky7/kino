// B10 harness: replay the AbsJson$AbsJsonVod detail-JSON mapping against one Core JAR.
//
// Every class under test (AbsJson, AbsJson$AbsJsonVod, the Movie bean family) is loaded
// from the side JAR passed on the command line, and that origin is proven for every class
// before a single case runs.  Gson comes from the pinned APK library JAR.  The fixtures
// are frozen inside this file, so both the reference and the candidate DEX are judged by
// the same contract; the Python gate additionally requires every observation to be
// identical between the two builds.  Nothing here runs Android, a network, a player or
// any plugin code: the bodies under test are pure JSON-to-bean mapping.
import com.github.tvbox.osc.bean.AbsJson;
import com.github.tvbox.osc.bean.Movie;
import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.gson.JsonPrimitive;
import java.lang.reflect.Field;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public final class AbsJsonHarness {
    private static final String BEAN = "com.github.tvbox.osc.bean.";
    private static final String[] TARGET_CLASSES = {
            BEAN + "AbsJson",
            BEAN + "AbsJson$AbsJsonVod",
            BEAN + "Movie",
            BEAN + "Movie$Video",
            BEAN + "Movie$Video$UrlBean",
            BEAN + "Movie$Video$UrlBean$UrlInfo",
            BEAN + "Movie$Video$UrlBean$UrlInfo$InfoBean",
    };
    private static final String[] LIBRARY_CLASSES = {
            "com.google.gson.Gson",
            "com.google.gson.JsonParser",
            "com.google.gson.JsonObject",
    };
    // No doubles: every non-JDK class the bodies touch is the bean family above.
    private static final String[] SHADOWED_CLASSES = {};

    public static void main(String[] args) throws Exception {
        if (args.length == 2 && "--emit-fixtures".equals(args[0])) {
            Files.write(Paths.get(args[1]), fixtures().toString().getBytes(StandardCharsets.UTF_8));
            System.exit(0);
        }
        if (args.length < 4) {
            throw new IllegalArgumentException(
                    "usage: AbsJsonHarness <fixtures.json> <observations.json> <source.jar>"
                            + " <libraries.jar> [origins.json]");
        }
        Path fixturePath = Paths.get(args[0]);
        Path outputPath = Paths.get(args[1]);
        JsonObject origins = verifyOrigins(Paths.get(args[2]).toRealPath(),
                Paths.get(args[3]).toRealPath());
        if (args.length > 4) {
            Files.write(Paths.get(args[4]), origins.toString().getBytes(StandardCharsets.UTF_8));
        }
        String raw = new String(Files.readAllBytes(fixturePath), StandardCharsets.UTF_8);
        JsonArray cases = JsonParser.parseString(raw).getAsJsonArray();
        JsonArray out = new JsonArray();
        List<String> failures = new ArrayList<String>();
        for (JsonElement element : cases) {
            JsonObject testCase = element.getAsJsonObject();
            JsonObject observation = runCase(testCase);
            out.add(observation);
            verifyExpectations(testCase, observation, failures);
        }
        Files.write(outputPath, out.toString().getBytes(StandardCharsets.UTF_8));
        for (String line : failures) System.err.println("FAIL " + line);
        System.err.println("cases=" + out.size() + " failures=" + failures.size());
        System.exit(failures.isEmpty() ? 0 : 1);
    }

    // ---- origin proof ----

    private static JsonObject verifyOrigins(Path expectedSource, Path expectedLibrary)
            throws Exception {
        ClassLoader loader = AbsJsonHarness.class.getClassLoader();
        JsonObject origins = new JsonObject();
        for (String name : TARGET_CLASSES) checkOrigin(name, expectedSource, loader, origins);
        for (String name : LIBRARY_CLASSES) checkOrigin(name, expectedLibrary, loader, origins);
        JsonObject harnessOrigins = new JsonObject();
        for (String name : SHADOWED_CLASSES) {
            Path location = codeSource(name, loader);
            if (location.equals(expectedSource) || location.equals(expectedLibrary)) {
                throw new AssertionError("Out-of-seam double shadowed away for " + name + ": "
                        + location);
            }
            harnessOrigins.addProperty(name, location.toString());
        }
        Path harnessHome = codeSource(AbsJsonHarness.class.getName(), loader);
        if (!Files.isDirectory(harnessHome)) {
            throw new AssertionError("Harness classes do not load from a directory: " + harnessHome);
        }
        if (harnessHome.equals(expectedSource) || harnessHome.equals(expectedLibrary)) {
            throw new AssertionError("Harness classes resolve into a side JAR");
        }
        JsonObject report = new JsonObject();
        report.addProperty("targetOriginsVerified", true);
        report.addProperty("libraryOriginVerified", true);
        report.addProperty("harnessOriginVerified", true);
        report.addProperty("expectedSourceJar", expectedSource.toString());
        report.addProperty("expectedLibraryJar", expectedLibrary.toString());
        report.addProperty("harnessClassDir", harnessHome.toString());
        report.add("origins", origins);
        report.add("harnessOrigins", harnessOrigins);
        return report;
    }

    private static void checkOrigin(String name, Path expected, ClassLoader loader,
                                    JsonObject origins) throws Exception {
        Path actual = codeSource(name, loader);
        if (!expected.equals(actual)) {
            throw new AssertionError("Wrong CodeSource for " + name + ": " + actual
                    + " expected " + expected);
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
        JsonObject observation = new JsonObject();
        observation.addProperty("name", string(testCase, "name"));
        observation.addProperty("entry", string(testCase, "entry"));
        try {
            dispatch(testCase, string(testCase, "entry"), observation);
        } catch (Throwable failure) {
            observation.addProperty("exception", describe(failure));
        }
        return observation;
    }

    private static void dispatch(JsonObject testCase, String entry, JsonObject observation)
            throws Exception {
        AbsJson owner = new AbsJson();
        AbsJson.AbsJsonVod vod = owner.new AbsJsonVod();
        if (testCase.has("vod") && testCase.get("vod").isJsonObject()) {
            hydrate(vod, testCase.getAsJsonObject("vod"));
        }
        if ("toXmlVideo".equals(entry)) {
            observation.add("video", dumpVideo(vod.toXmlVideo()));
            return;
        }
        if ("firstPresent".equals(entry)) {
            List<Object> args = values(nullableArray(testCase, "args"));
            Object[] array = args == null ? null : args.toArray();
            observation.add("ret", dumpTyped(vod.firstPresent(array)));
            return;
        }
        if ("firstNonBlank".equals(entry)) {
            List<Object> args = values(nullableArray(testCase, "args"));
            String[] array = null;
            if (args != null) {
                array = new String[args.size()];
                for (int index = 0; index < array.length; index++) {
                    array[index] = (String) args.get(index);
                }
            }
            observation.addProperty("ret", vod.firstNonBlank(array));
            return;
        }
        if ("nonNumericYearText".equals(entry)) {
            observation.addProperty("ret", vod.nonNumericYearText());
            return;
        }
        if ("articleJson".equals(entry)) {
            observation.addProperty("ret", vod.articleJson());
            return;
        }
        if ("jsonText".equals(entry)) {
            observation.addProperty("ret", vod.jsonText(value(testCase.get("value"))));
            return;
        }
        if ("rawText".equals(entry)) {
            observation.addProperty("ret", vod.rawText(value(testCase.get("value"))));
            return;
        }
        if ("firstArray".equals(entry) || "firstString".equals(entry)) {
            JsonObject object = JsonParser.parseString(testCase.get("object").getAsString())
                    .getAsJsonObject();
            String[] names = strings(testCase.getAsJsonArray("names"));
            if ("firstArray".equals(entry)) {
                observation.add("ret", dumpArray(vod.firstArray(object, names)));
            } else {
                observation.addProperty("ret", vod.firstString(object, names));
            }
            return;
        }
        if ("applyPlayDetailTargets".equals(entry)) {
            Movie.Video video = video(testCase.get("video"));
            vod.applyPlayDetailTargets(video, value(testCase.get("detail")));
            observation.add("video", dumpVideo(video));
            return;
        }
        if ("applyVodFlagEpisodes".equals(entry)) {
            Movie.Video video = video(testCase.get("video"));
            vod.applyVodFlagEpisodes(video, value(testCase.get("flags")));
            observation.add("video", dumpVideo(video));
            return;
        }
        throw new IllegalArgumentException("unknown entry " + entry);
    }

    private static String describe(Throwable failure) {
        String message = failure.getMessage();
        return failure.getClass().getName() + (message == null ? "" : ": " + message);
    }

    // ---- fixture hydration ----

    private static void hydrate(AbsJson.AbsJsonVod vod, JsonObject spec) throws Exception {
        for (Map.Entry<String, JsonElement> item : spec.entrySet()) {
            Field field = AbsJson.AbsJsonVod.class.getDeclaredField(item.getKey());
            field.setAccessible(true);
            Object value = value(item.getValue());
            if (field.getType() == int.class) {
                field.setInt(vod, ((Number) value).intValue());
            } else {
                field.set(vod, value);
            }
        }
    }

    /** A fixture token: {"k":"s|i|j|l|m|n", "v":...} decoded into a Java value. */
    private static Object value(JsonElement token) {
        if (token == null || token.isJsonNull()) return null;
        JsonObject object = token.getAsJsonObject();
        String kind = object.get("k").getAsString();
        if ("n".equals(kind)) return null;
        if ("s".equals(kind)) return object.get("v").getAsString();
        if ("i".equals(kind)) return Integer.valueOf(object.get("v").getAsInt());
        if ("j".equals(kind)) return JsonParser.parseString(object.get("v").getAsString());
        if ("l".equals(kind)) {
            List<Object> list = new ArrayList<Object>();
            for (JsonElement element : object.getAsJsonArray("v")) {
                list.add(element.isJsonNull() ? null : element.getAsString());
            }
            return list;
        }
        if ("m".equals(kind)) {
            Map<String, Object> map = new LinkedHashMap<String, Object>();
            for (Map.Entry<String, JsonElement> entry : object.getAsJsonObject("v").entrySet()) {
                map.put(entry.getKey(),
                        entry.getValue().isJsonNull() ? null : entry.getValue().getAsString());
            }
            return map;
        }
        throw new IllegalArgumentException("unknown fixture token " + kind);
    }

    private static List<Object> values(JsonArray tokens) {
        if (tokens == null) return null;
        List<Object> out = new ArrayList<Object>();
        for (JsonElement token : tokens) out.add(value(token));
        return out;
    }

    private static String[] strings(JsonArray items) {
        String[] out = new String[items.size()];
        for (int index = 0; index < out.length; index++) {
            JsonElement item = items.get(index);
            out[index] = item == null || item.isJsonNull() ? null : item.getAsString();
        }
        return out;
    }

    private static JsonArray nullableArray(JsonObject testCase, String key) {
        JsonElement element = testCase.get(key);
        return element == null || element.isJsonNull() ? null : element.getAsJsonArray();
    }

    private static String string(JsonObject object, String key) {
        JsonElement element = object.get(key);
        return element == null || element.isJsonNull() ? null : element.getAsString();
    }

    /** Builds the Video the two apply* bodies receive; null means "no video". */
    private static Movie.Video video(JsonElement spec) {
        if (spec == null || spec.isJsonNull()) return null;
        Movie.Video video = new Movie.Video();
        JsonObject object = spec.getAsJsonObject();
        if (!object.has("urlBean") || object.get("urlBean").isJsonNull()) return video;
        JsonObject beanSpec = object.getAsJsonObject("urlBean");
        Movie.Video.UrlBean bean = new Movie.Video.UrlBean();
        if (beanSpec.has("infoList") && !beanSpec.get("infoList").isJsonNull()) {
            List<Movie.Video.UrlBean.UrlInfo> infoList =
                    new ArrayList<Movie.Video.UrlBean.UrlInfo>();
            for (JsonElement item : beanSpec.getAsJsonArray("infoList")) {
                if (item.isJsonNull()) {
                    infoList.add(null);
                    continue;
                }
                JsonObject infoSpec = item.getAsJsonObject();
                Movie.Video.UrlBean.UrlInfo info = new Movie.Video.UrlBean.UrlInfo();
                info.flag = string(infoSpec, "flag");
                info.urls = string(infoSpec, "urls");
                info.linkedDetailId = string(infoSpec, "linkedDetailId");
                infoList.add(info);
            }
            bean.infoList = infoList;
        }
        video.urlBean = bean;
        return video;
    }

    // ---- observables ----

    private static JsonElement dumpVideo(Movie.Video video) {
        if (video == null) return JsonNull.INSTANCE;
        JsonObject out = new JsonObject();
        out.addProperty("tag", video.tag);
        out.addProperty("yearText", video.yearText);
        out.addProperty("action", video.action);
        out.addProperty("last", video.last);
        out.addProperty("id", video.id);
        out.addProperty("tid", video.tid);
        out.addProperty("name", video.name);
        out.addProperty("type", video.type);
        out.addProperty("pic", video.pic);
        out.addProperty("lang", video.lang);
        out.addProperty("area", video.area);
        out.addProperty("year", video.year);
        out.addProperty("state", video.state);
        out.addProperty("note", video.note);
        out.addProperty("actor", video.actor);
        out.addProperty("director", video.director);
        out.addProperty("des", video.des);
        out.addProperty("contentJson", video.contentJson);
        out.addProperty("style", video.style);
        out.addProperty("episodeMetaJson", video.episodeMetaJson);
        out.addProperty("playDetailJson", video.playDetailJson);
        out.add("urlBean", dumpUrlBean(video.urlBean));
        return out;
    }

    private static JsonElement dumpUrlBean(Movie.Video.UrlBean bean) {
        if (bean == null) return JsonNull.INSTANCE;
        JsonObject out = new JsonObject();
        List infoList = bean.infoList;
        out.addProperty("infoListNull", infoList == null);
        out.addProperty("infoCount", infoList == null ? -1 : infoList.size());
        if (infoList == null) return out;
        JsonArray rows = new JsonArray();
        for (Object item : infoList) rows.add(dumpUrlInfo((Movie.Video.UrlBean.UrlInfo) item));
        out.add("infoList", rows);
        return out;
    }

    private static JsonElement dumpUrlInfo(Movie.Video.UrlBean.UrlInfo info) {
        if (info == null) return JsonNull.INSTANCE;
        JsonObject out = new JsonObject();
        out.addProperty("flag", info.flag);
        out.addProperty("urls", info.urls);
        out.addProperty("linkedDetailId", info.linkedDetailId);
        List beans = info.beanList;
        out.addProperty("beanListNull", beans == null);
        out.addProperty("beanCount", beans == null ? -1 : beans.size());
        if (beans == null) return out;
        JsonArray rows = new JsonArray();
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
            row.addProperty("subtitle", bean.subtitle);
            row.addProperty("desc", bean.desc);
            row.addProperty("pic", bean.pic);
            row.addProperty("cover", bean.cover);
            rows.add(row);
        }
        out.add("beanList", rows);
        return out;
    }

    private static JsonElement dumpArray(JsonArray array) {
        if (array == null) return JsonNull.INSTANCE;
        JsonObject out = new JsonObject();
        out.addProperty("count", array.size());
        JsonArray items = new JsonArray();
        for (JsonElement item : array) items.add(item.toString());
        out.add("items", items);
        return out;
    }

    private static JsonElement dumpTyped(Object value) {
        JsonObject out = new JsonObject();
        if (value == null) {
            out.addProperty("kind", "null");
            return out;
        }
        if (value instanceof JsonElement) {
            out.addProperty("kind", "json");
            out.add("value", (JsonElement) value);
            return out;
        }
        if (value instanceof String) {
            out.addProperty("kind", "string");
            out.addProperty("value", (String) value);
            return out;
        }
        if (value instanceof Number) {
            out.addProperty("kind", "number");
            out.addProperty("value", (Number) value);
            return out;
        }
        if (value instanceof Collection) {
            out.addProperty("kind", "list");
            JsonArray rows = new JsonArray();
            for (Object item : (Collection) value) {
                rows.add(item == null ? JsonNull.INSTANCE : new JsonPrimitive(String.valueOf(item)));
            }
            out.add("value", rows);
            return out;
        }
        if (value instanceof Map) {
            out.addProperty("kind", "map");
            JsonObject rows = new JsonObject();
            for (Object key : ((Map) value).keySet()) {
                Object item = ((Map) value).get(key);
                rows.add(String.valueOf(key),
                        item == null ? JsonNull.INSTANCE : new JsonPrimitive(String.valueOf(item)));
            }
            out.add("value", rows);
            return out;
        }
        out.addProperty("kind", "other");
        out.addProperty("value", String.valueOf(value));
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
        if (!testCase.has("expect")) return;
        for (Map.Entry<String, JsonElement> entry
                : testCase.getAsJsonObject("expect").entrySet()) {
            JsonElement actual = path(observation, entry.getKey());
            if (!entry.getValue().equals(actual)) {
                failures.add(name + " " + entry.getKey() + " expected " + entry.getValue()
                        + " but was " + actual);
            }
        }
    }

    private static JsonElement path(JsonObject observation, String dotted) {
        JsonElement current = observation;
        for (String part : dotted.split("\\.")) {
            if (current == null || current.isJsonNull()) return JsonNull.INSTANCE;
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

    // ---- fixture builders ----

    static JsonObject row(String name, String entry) {
        JsonObject row = new JsonObject();
        row.addProperty("name", name);
        row.addProperty("entry", entry);
        return row;
    }

    static JsonObject s(String value) {
        JsonObject token = new JsonObject();
        token.addProperty("k", "s");
        token.addProperty("v", value);
        return token;
    }

    static JsonObject i(int value) {
        JsonObject token = new JsonObject();
        token.addProperty("k", "i");
        token.addProperty("v", Integer.valueOf(value));
        return token;
    }

    static JsonObject n() {
        JsonObject token = new JsonObject();
        token.addProperty("k", "n");
        return token;
    }

    static JsonObject j(String text) {
        JsonObject token = new JsonObject();
        token.addProperty("k", "j");
        token.addProperty("v", text);
        return token;
    }

    static JsonObject l(String... values) {
        JsonObject token = new JsonObject();
        token.addProperty("k", "l");
        JsonArray items = new JsonArray();
        for (String value : values) {
            if (value == null) {
                items.add(JsonNull.INSTANCE);
            } else {
                items.add(value);
            }
        }
        token.add("v", items);
        return token;
    }

    static JsonObject m(String... pairs) {
        JsonObject token = new JsonObject();
        token.addProperty("k", "m");
        JsonObject values = new JsonObject();
        for (int index = 0; index + 1 < pairs.length; index += 2) {
            values.addProperty(pairs[index], pairs[index + 1]);
        }
        token.add("v", values);
        return token;
    }

    static void vod(JsonObject row, String field, JsonObject token) {
        JsonObject spec = row.has("vod") ? row.getAsJsonObject("vod") : new JsonObject();
        spec.add(field, token);
        row.add("vod", spec);
    }

    static void expect(JsonObject row, String path, JsonElement value) {
        JsonObject expectations = row.has("expect") ? row.getAsJsonObject("expect")
                : new JsonObject();
        expectations.add(path, value);
        row.add("expect", expectations);
    }

    static void expectText(JsonObject row, String path, String value) {
        expect(row, path, new JsonPrimitive(value));
    }

    static void expectNum(JsonObject row, String path, int value) {
        expect(row, path, new JsonPrimitive(Integer.valueOf(value)));
    }

    static void expectNull(JsonObject row, String path) {
        expect(row, path, JsonNull.INSTANCE);
    }

    static void expectBool(JsonObject row, String path, boolean value) {
        expect(row, path, new JsonPrimitive(Boolean.valueOf(value)));
    }

    static void expectJson(JsonObject row, String path, String text) {
        expect(row, path, JsonParser.parseString(text));
    }

    // ---- cases ----

    static JsonArray fixtures() {
        JsonArray cases = new JsonArray();
        toXmlVideo(cases);
        yearText(cases);
        playList(cases);
        detailTargets(cases);
        vodFlags(cases);
        helpers(cases);
        return cases;
    }

    private static void toXmlVideo(JsonArray cases) {
        JsonObject full = row("xml-full", "toXmlVideo");
        vod(full, "vod_id", s("1001"));
        vod(full, "vod_name", s("片名"));
        vod(full, "type_id", s("7"));
        vod(full, "type_name", s("剧情"));
        vod(full, "vod_pic", s("p.jpg"));
        vod(full, "vod_lang", s("国语"));
        vod(full, "vod_area", s("大陆"));
        vod(full, "vod_year", s("2021"));
        vod(full, "vod_state", s("完结"));
        vod(full, "vod_remarks", s(" 备注 "));
        vod(full, "vod_actor", s("演员"));
        vod(full, "vod_director", s("导演"));
        vod(full, "vod_time", s("2021-01-01"));
        vod(full, "vod_tag", s("tag1"));
        vod(full, "action", s("action1"));
        vod(full, "vod_play_from", s("A$$$B$$$C"));
        vod(full, "vod_play_url", s("u1$$$u2$$$u3"));
        vod(full, "vod_flags", j("{\"sources\":[{\"flag\":\"A\",\"episodes\":"
                + "[{\"name\":\"e1\",\"url\":\"x1\"},{\"url\":\"x2\"}]}]}"));
        vod(full, "vod_play_detail", s("d1$$$d2$$$d3"));
        vod(full, "vod_content", s("简介"));
        vod(full, "vod_content_json", s("  {\"a\":1}  "));
        vod(full, "style", s("  s1  "));
        expectText(full, "video.tag", "tag1");
        expectText(full, "video.yearText", "");
        expectText(full, "video.action", "action1");
        expectText(full, "video.last", "2021-01-01");
        expectText(full, "video.id", "1001");
        expectNum(full, "video.tid", 7);
        expectText(full, "video.name", "片名");
        expectText(full, "video.type", "剧情");
        expectText(full, "video.pic", "p.jpg");
        expectText(full, "video.lang", "国语");
        expectText(full, "video.area", "大陆");
        expectNum(full, "video.year", 2021);
        expectText(full, "video.state", "完结");
        expectText(full, "video.note", "备注");
        expectText(full, "video.actor", "演员");
        expectText(full, "video.director", "导演");
        expectText(full, "video.des", "简介");
        expectText(full, "video.contentJson", "{\"a\":1}");
        expectText(full, "video.style", "s1");
        expectNum(full, "video.urlBean.infoCount", 3);
        expectText(full, "video.urlBean.infoList.0.flag", "A");
        expectText(full, "video.urlBean.infoList.0.urls", "u1");
        expectText(full, "video.urlBean.infoList.0.linkedDetailId", "d1");
        expectText(full, "video.urlBean.infoList.0.beanList.0.name", "e1");
        expectText(full, "video.urlBean.infoList.0.beanList.0.url", "x1");
        expectText(full, "video.urlBean.infoList.0.beanList.1.name", "2");
        expectText(full, "video.urlBean.infoList.0.beanList.1.url", "x2");
        expectText(full, "video.urlBean.infoList.1.flag", "B");
        expectText(full, "video.urlBean.infoList.1.linkedDetailId", "d2");
        expectText(full, "video.urlBean.infoList.2.flag", "C");
        expectText(full, "video.urlBean.infoList.2.linkedDetailId", "d3");
        expectText(full, "video.episodeMetaJson", "{\"sources\":[{\"flag\":\"A\","
                + "\"episodes\":[{\"name\":\"e1\",\"url\":\"x1\"},{\"url\":\"x2\"}]}]}");
        expectText(full, "video.playDetailJson", "d1$$$d2$$$d3");
        cases.add(full);

        JsonObject defaults = row("xml-defaults", "toXmlVideo");
        expectNull(defaults, "video.id");
        expectNull(defaults, "video.tag");
        expectText(defaults, "video.yearText", "");
        expectNum(defaults, "video.tid", 0);
        expectNum(defaults, "video.year", 0);
        expectText(defaults, "video.note", "");
        expectText(defaults, "video.contentJson", "");
        expectText(defaults, "video.style", "");
        expectText(defaults, "video.episodeMetaJson", "");
        expectText(defaults, "video.playDetailJson", "");
        expectBool(defaults, "video.urlBean.infoListNull", true);
        cases.add(defaults);
    }

    private static void yearText(JsonArray cases) {
        JsonObject numeric = row("year-numeric", "toXmlVideo");
        vod(numeric, "vod_year", s("2020"));
        expectText(numeric, "video.yearText", "");
        expectNum(numeric, "video.year", 2020);
        cases.add(numeric);

        JsonObject alt = row("year-alt", "toXmlVideo");
        vod(alt, "year", s("2019"));
        expectText(alt, "video.yearText", "");
        expectNum(alt, "video.year", 2019);
        cases.add(alt);

        JsonObject nonNumeric = row("year-non-numeric", "toXmlVideo");
        vod(nonNumeric, "vod_year", s("第三季"));
        vod(nonNumeric, "year", s("2019"));
        expectText(nonNumeric, "video.yearText", "第三季");
        expectNum(nonNumeric, "video.year", 0);
        cases.add(nonNumeric);

        JsonObject suffix = row("year-vodYear-suffix", "toXmlVideo");
        vod(suffix, "vodYear", s("2022"));
        expectText(suffix, "video.yearText", "");
        expectNum(suffix, "video.year", 2022);
        cases.add(suffix);

        JsonObject blank = row("year-all-blank", "toXmlVideo");
        vod(blank, "vod_year", s("   "));
        vod(blank, "year", n());
        expectText(blank, "video.yearText", "");
        expectNum(blank, "video.year", 0);
        cases.add(blank);

        JsonObject note = row("note-priority", "toXmlVideo");
        vod(note, "vod_remarks", s(""));
        vod(note, "remarks", s("  r  "));
        vod(note, "note", s("n"));
        expectText(note, "video.note", "r");
        cases.add(note);

        JsonObject tid = row("tid-invalid", "toXmlVideo");
        vod(tid, "type_id", s("abc"));
        expectNum(tid, "video.tid", 0);
        cases.add(tid);

        JsonObject blankTid = row("tid-blank", "toXmlVideo");
        vod(blankTid, "type_id", s(""));
        expectNum(blankTid, "video.tid", 0);
        cases.add(blankTid);
    }

    private static void playList(JsonArray cases) {
        JsonObject blankParts = row("play-blank-parts", "toXmlVideo");
        vod(blankParts, "vod_play_from", s(" A $$$ $$$C"));
        vod(blankParts, "vod_play_url", s("u1$$$$$$u3"));
        expectNum(blankParts, "video.urlBean.infoCount", 2);
        expectText(blankParts, "video.urlBean.infoList.0.flag", "A");
        expectText(blankParts, "video.urlBean.infoList.0.urls", "u1");
        expectText(blankParts, "video.urlBean.infoList.1.flag", "C");
        expectText(blankParts, "video.urlBean.infoList.1.urls", "u3");
        cases.add(blankParts);

        JsonObject mismatch = row("play-length-mismatch", "toXmlVideo");
        vod(mismatch, "vod_play_from", s("A$$$B"));
        vod(mismatch, "vod_play_url", s("u1"));
        expectNum(mismatch, "video.urlBean.infoCount", 1);
        expectText(mismatch, "video.urlBean.infoList.0.flag", "A");
        cases.add(mismatch);

        JsonObject nullFrom = row("play-null-from", "toXmlVideo");
        vod(nullFrom, "vod_play_url", s("u1"));
        expectBool(nullFrom, "video.urlBean.infoListNull", true);
        cases.add(nullFrom);

        JsonObject trimmed = row("play-trimmed", "toXmlVideo");
        vod(trimmed, "vod_play_from", s("  A  $$$  B  "));
        vod(trimmed, "vod_play_url", s(" u1 $$$ u2 "));
        expectText(trimmed, "video.urlBean.infoList.0.flag", "A");
        expectText(trimmed, "video.urlBean.infoList.1.flag", "B");
        expectText(trimmed, "video.urlBean.infoList.1.urls", " u2 ");
        cases.add(trimmed);
    }

    private static void detailTargets(JsonArray cases) {
        JsonObject full = row("detail-full", "toXmlVideo");
        vod(full, "vod_play_from", s("A$$$B$$$C"));
        vod(full, "vod_play_url", s("u1$$$u2$$$u3"));
        vod(full, "vod_play_detail", s("d1$$$d2$$$d3"));
        expectText(full, "video.urlBean.infoList.0.linkedDetailId", "d1");
        expectText(full, "video.urlBean.infoList.1.linkedDetailId", "d2");
        expectText(full, "video.urlBean.infoList.2.linkedDetailId", "d3");
        cases.add(full);

        JsonObject jsonNulls = row("detail-json-nulls", "toXmlVideo");
        vod(jsonNulls, "vod_play_from", s("A$$$B$$$C"));
        vod(jsonNulls, "vod_play_url", s("u1$$$u2$$$u3"));
        vod(jsonNulls, "vod_play_detail", j("[\" d1 \",null,\"\"]"));
        expectText(jsonNulls, "video.urlBean.infoList.0.linkedDetailId", "d1");
        expectNull(jsonNulls, "video.urlBean.infoList.1.linkedDetailId");
        expectNull(jsonNulls, "video.urlBean.infoList.2.linkedDetailId");
        cases.add(jsonNulls);

        JsonObject preferNew = row("detail-prefer-new-alias", "toXmlVideo");
        vod(preferNew, "vod_play_from", s("A"));
        vod(preferNew, "vod_play_url", s("u1"));
        vod(preferNew, "vod_play_detail", n());
        vod(preferNew, "vodPlayDetail", s("pd1"));
        expectText(preferNew, "video.urlBean.infoList.0.linkedDetailId", "pd1");
        cases.add(preferNew);

        JsonObject preferFirst = row("detail-first-alias-wins", "toXmlVideo");
        vod(preferFirst, "vod_play_from", s("A"));
        vod(preferFirst, "vod_play_url", s("u1"));
        vod(preferFirst, "vod_play_detail", s("  "));
        vod(preferFirst, "vodPlayDetail", s("pd1"));
        expectText(preferFirst, "video.urlBean.infoList.0.linkedDetailId", "pd1");
        cases.add(preferFirst);

        JsonObject existing = row("detail-existing-kept", "applyPlayDetailTargets");
        existing.add("video", beanVideo(new String[]{"A", "B"}, new String[]{null, "keep"}));
        existing.add("detail", s("new1$$$new2"));
        expectText(existing, "video.urlBean.infoList.0.linkedDetailId", "new1");
        expectText(existing, "video.urlBean.infoList.1.linkedDetailId", "keep");
        cases.add(existing);

        JsonObject noBean = row("detail-no-urlbean", "applyPlayDetailTargets");
        noBean.add("video", new JsonObject());
        noBean.add("detail", s("d1"));
        expectNull(noBean, "video.urlBean");
        cases.add(noBean);

        JsonObject invalid = row("detail-invalid-json-string", "applyPlayDetailTargets");
        invalid.add("video", beanVideo(new String[]{"A"}, new String[]{null}));
        invalid.add("detail", s("[not json"));
        expectNull(invalid, "video.urlBean.infoList.0.linkedDetailId");
        cases.add(invalid);

        JsonObject shortList = row("detail-targets-beyond-info", "applyPlayDetailTargets");
        shortList.add("video", beanVideo(new String[]{"A"}, new String[]{null}));
        shortList.add("detail", s("d1$$$d2"));
        expectText(shortList, "video.urlBean.infoList.0.linkedDetailId", "d1");
        expectNum(shortList, "video.urlBean.infoCount", 1);
        cases.add(shortList);

        JsonObject blank = row("detail-blank-then-value", "applyPlayDetailTargets");
        blank.add("video", beanVideo(new String[]{"A", "B"}, new String[]{null, null}));
        blank.add("detail", s("  $$$x"));
        expectNull(blank, "video.urlBean.infoList.0.linkedDetailId");
        expectText(blank, "video.urlBean.infoList.1.linkedDetailId", "x");
        cases.add(blank);
    }

    private static void vodFlags(JsonArray cases) {
        JsonObject array = row("flags-array", "applyVodFlagEpisodes");
        array.add("video", new JsonObject());
        array.add("flags", j("[{\"flag\":\"A\",\"episodes\":[{\"name\":\"e1\",\"url\":\"x1\"}]}]"));
        expectText(array, "video.urlBean.infoList.0.flag", "A");
        expectText(array, "video.urlBean.infoList.0.beanList.0.name", "e1");
        expectText(array, "video.urlBean.infoList.0.beanList.0.url", "x1");
        cases.add(array);

        JsonObject sources = row("flags-sources", "applyVodFlagEpisodes");
        sources.add("video", new JsonObject());
        sources.add("flags", j("{\"sources\":[{\"flag\":\"S\",\"episodes\":[{\"url\":\"u\"}]}]}"));
        expectText(sources, "video.urlBean.infoList.0.flag", "S");
        expectText(sources, "video.urlBean.infoList.0.beanList.0.name", "1");
        expectText(sources, "video.urlBean.infoList.0.beanList.0.url", "u");
        cases.add(sources);

        JsonObject playSources = row("flags-playSources", "applyVodFlagEpisodes");
        playSources.add("video", new JsonObject());
        playSources.add("flags", j("{\"playSources\":[{\"show\":\"P\",\"items\":"
                + "[{\"title\":\"t\",\"play\":\"p\"}]}]}"));
        expectText(playSources, "video.urlBean.infoList.0.flag", "P");
        expectText(playSources, "video.urlBean.infoList.0.beanList.0.name", "t");
        expectText(playSources, "video.urlBean.infoList.0.beanList.0.url", "p");
        cases.add(playSources);

        JsonObject vodFlags = row("flags-vodFlags", "applyVodFlagEpisodes");
        vodFlags.add("video", new JsonObject());
        vodFlags.add("flags", j("{\"vodFlags\":[{\"name\":\"N\",\"episodes\":"
                + "[{\"play_url\":\"q\"}]}]}"));
        expectText(vodFlags, "video.urlBean.infoList.0.flag", "N");
        expectText(vodFlags, "video.urlBean.infoList.0.beanList.0.url", "q");
        cases.add(vodFlags);

        JsonObject underscore = row("flags-vod_flags", "applyVodFlagEpisodes");
        underscore.add("video", new JsonObject());
        underscore.add("flags", j("{\"vod_flags\":[{\"flag\":\"F\",\"episodes\":"
                + "[{\"url\":\"w\"}]}]}"));
        expectText(underscore, "video.urlBean.infoList.0.flag", "F");
        cases.add(underscore);

        JsonObject none = row("flags-none", "applyVodFlagEpisodes");
        none.add("video", new JsonObject());
        none.add("flags", j("{\"other\":[]}"));
        expectNull(none, "video.urlBean");
        cases.add(none);

        JsonObject scalar = row("flags-scalar", "applyVodFlagEpisodes");
        scalar.add("video", new JsonObject());
        scalar.add("flags", j("\"text\""));
        expectNull(scalar, "video.urlBean");
        cases.add(scalar);

        JsonObject missing = row("flags-missing-name", "applyVodFlagEpisodes");
        missing.add("video", beanVideo(new String[]{"A"}, new String[]{null}));
        missing.add("flags", j("[{\"episodes\":[{\"url\":\"x\"}]}]"));
        expectText(missing, "video.urlBean.infoList.0.flag", "A");
        expectText(missing, "video.urlBean.infoList.0.beanList.0.name", "1");
        cases.add(missing);

        JsonObject merge = row("flags-merge-existing", "applyVodFlagEpisodes");
        merge.add("video", beanVideo(new String[]{"A"}, new String[]{null}));
        merge.add("flags", j("[{\"flag\":\"A\",\"episodes\":[{\"url\":\"y\"}]}]"));
        expectNum(merge, "video.urlBean.infoCount", 1);
        expectNum(merge, "video.urlBean.infoList.0.beanCount", 1);
        expectText(merge, "video.urlBean.infoList.0.beanList.0.url", "y");
        cases.add(merge);

        JsonObject fields = row("flags-episode-fields", "applyVodFlagEpisodes");
        fields.add("video", new JsonObject());
        fields.add("flags", j("[{\"flag\":\"A\",\"episodes\":[{\"name\":\"n\","
                + "\"url\":\"u\",\"subtitle\":\"sub\",\"desc\":\"de\",\"pic\":\"pi\","
                + "\"cover\":\"co\"}]}]"));
        expectText(fields, "video.urlBean.infoList.0.beanList.0.name", "n");
        expectText(fields, "video.urlBean.infoList.0.beanList.0.subtitle", "sub");
        expectText(fields, "video.urlBean.infoList.0.beanList.0.desc", "de");
        expectText(fields, "video.urlBean.infoList.0.beanList.0.pic", "pi");
        expectText(fields, "video.urlBean.infoList.0.beanList.0.cover", "co");
        cases.add(fields);

        JsonObject skip = row("flags-skip-url-less", "applyVodFlagEpisodes");
        skip.add("video", new JsonObject());
        skip.add("flags", j("[{\"flag\":\"A\",\"episodes\":[{\"name\":\"no-url\"},"
                + "{\"url\":\"u2\"}]}]"));
        expectNum(skip, "video.urlBean.infoList.0.beanCount", 1);
        expectText(skip, "video.urlBean.infoList.0.beanList.0.name", "1");
        expectText(skip, "video.urlBean.infoList.0.beanList.0.url", "u2");
        cases.add(skip);

        JsonObject nonObject = row("flags-skip-non-objects", "applyVodFlagEpisodes");
        nonObject.add("video", new JsonObject());
        nonObject.add("flags", j("[1,{\"flag\":\"B\",\"episodes\":[{\"url\":\"u\"}]}]"));
        expectText(nonObject, "video.urlBean.infoList.0.flag", "B");
        cases.add(nonObject);

        JsonObject invalid = row("flags-invalid-json", "applyVodFlagEpisodes");
        invalid.add("video", new JsonObject());
        invalid.add("flags", s("not json"));
        expectNull(invalid, "video.urlBean");
        cases.add(invalid);

        JsonObject missingInfoList = row("flags-infoList-null", "applyVodFlagEpisodes");
        JsonObject videoSpec = new JsonObject();
        videoSpec.add("urlBean", new JsonObject());
        missingInfoList.add("video", videoSpec);
        missingInfoList.add("flags", j("[{\"flag\":\"A\",\"episodes\":[{\"url\":\"u\"}]}]"));
        expectText(missingInfoList, "video.urlBean.infoList.0.flag", "A");
        cases.add(missingInfoList);
    }

    private static void helpers(JsonArray cases) {
        JsonObject presentNull = row("present-null-array", "firstPresent");
        presentNull.add("args", JsonNull.INSTANCE);
        expectText(presentNull, "ret.kind", "null");
        cases.add(presentNull);

        JsonObject presentEmpty = row("present-skips-empty", "firstPresent");
        JsonArray emptyArgs = new JsonArray();
        emptyArgs.add(n());
        emptyArgs.add(s(""));
        emptyArgs.add(l());
        emptyArgs.add(m());
        presentEmpty.add("args", emptyArgs);
        expectText(presentEmpty, "ret.kind", "null");
        cases.add(presentEmpty);

        JsonObject presentOrder = row("present-order", "firstPresent");
        JsonArray orderArgs = new JsonArray();
        orderArgs.add(n());
        orderArgs.add(s(" "));
        orderArgs.add(l());
        orderArgs.add(m());
        orderArgs.add(s("winner"));
        orderArgs.add(s("later"));
        presentOrder.add("args", orderArgs);
        expectText(presentOrder, "ret.kind", "string");
        expectText(presentOrder, "ret.value", "winner");
        cases.add(presentOrder);

        JsonObject presentNumber = row("present-keeps-number", "firstPresent");
        JsonArray numberArgs = new JsonArray();
        numberArgs.add(n());
        numberArgs.add(i(0));
        presentNumber.add("args", numberArgs);
        expectText(presentNumber, "ret.kind", "number");
        expectNum(presentNumber, "ret.value", 0);
        cases.add(presentNumber);

        JsonObject presentJson = row("present-keeps-json", "firstPresent");
        JsonArray jsonArgs = new JsonArray();
        jsonArgs.add(s(""));
        jsonArgs.add(j("{\"a\":[]}"));
        presentJson.add("args", jsonArgs);
        expectText(presentJson, "ret.kind", "json");
        expectJson(presentJson, "ret.value", "{\"a\":[]}");
        cases.add(presentJson);

        JsonObject blankNull = row("nonblank-null-array", "firstNonBlank");
        blankNull.add("args", JsonNull.INSTANCE);
        expectText(blankNull, "ret", "");
        cases.add(blankNull);

        JsonObject blankAll = row("nonblank-all-empty", "firstNonBlank");
        JsonArray blanks = new JsonArray();
        blanks.add(n());
        blanks.add(s(""));
        blanks.add(s(" "));
        blankAll.add("args", blanks);
        expectText(blankAll, "ret", "");
        cases.add(blankAll);

        JsonObject blankTrim = row("nonblank-trim", "firstNonBlank");
        JsonArray trims = new JsonArray();
        trims.add(s("  "));
        trims.add(s("  x  "));
        blankTrim.add("args", trims);
        expectText(blankTrim, "ret", "x");
        cases.add(blankTrim);

        JsonObject textNull = row("jsonText-null", "jsonText");
        textNull.add("value", n());
        expectText(textNull, "ret", "");
        cases.add(textNull);

        JsonObject textString = row("jsonText-string", "jsonText");
        textString.add("value", s("  a  "));
        expectText(textString, "ret", "a");
        cases.add(textString);

        JsonObject textJson = row("jsonText-json", "jsonText");
        textJson.add("value", j("{\"b\":2}"));
        expectText(textJson, "ret", "{\"b\":2}");
        cases.add(textJson);

        JsonObject rawString = row("rawText-string", "rawText");
        rawString.add("value", s("  r  "));
        expectText(rawString, "ret", "r");
        cases.add(rawString);

        JsonObject rawNull = row("rawText-null", "rawText");
        rawNull.add("value", n());
        expectText(rawNull, "ret", "");
        cases.add(rawNull);

        JsonObject rawJson = row("rawText-json", "rawText");
        rawJson.add("value", j("[1,2]"));
        expectText(rawJson, "ret", "[1,2]");
        cases.add(rawJson);

        JsonObject articleNull = row("article-null", "articleJson");
        expectText(articleNull, "ret", "");
        cases.add(articleNull);

        JsonObject articleString = row("article-string", "articleJson");
        vod(articleString, "vod_content_json", s("  x  "));
        expectText(articleString, "ret", "x");
        cases.add(articleString);

        JsonObject articlePriority = row("article-priority", "articleJson");
        vod(articlePriority, "vod_content_json", n());
        vod(articlePriority, "vodContentJson", s("mid"));
        vod(articlePriority, "vod_article", s("last"));
        expectText(articlePriority, "ret", "mid");
        cases.add(articlePriority);

        JsonObject articleFallback = row("article-fallback", "articleJson");
        vod(articleFallback, "vodContentJson", n());
        vod(articleFallback, "vod_article", j("{\"c\":3}"));
        expectText(articleFallback, "ret", "{\"c\":3}");
        cases.add(articleFallback);

        JsonObject yearNumeric = row("nonNumericYearText-numeric", "nonNumericYearText");
        vod(yearNumeric, "vod_year", s("2020"));
        expectText(yearNumeric, "ret", "");
        cases.add(yearNumeric);

        JsonObject yearText = row("nonNumericYearText-text", "nonNumericYearText");
        vod(yearText, "vod_year", s("第二季"));
        expectText(yearText, "ret", "第二季");
        cases.add(yearText);

        JsonObject arraySecond = row("firstArray-second-name", "firstArray");
        arraySecond.addProperty("object", "{\"a\":1,\"b\":[1,2]}");
        JsonArray arrayNames = new JsonArray();
        arrayNames.add("a");
        arrayNames.add("b");
        arraySecond.add("names", arrayNames);
        expectNum(arraySecond, "ret.count", 2);
        expectText(arraySecond, "ret.items.1", "2");
        cases.add(arraySecond);

        JsonObject arrayNone = row("firstArray-none", "firstArray");
        arrayNone.addProperty("object", "{\"a\":1}");
        JsonArray noneNames = new JsonArray();
        noneNames.add("a");
        arrayNone.add("names", noneNames);
        expectNull(arrayNone, "ret");
        cases.add(arrayNone);

        JsonObject stringSecond = row("firstString-second-name", "firstString");
        stringSecond.addProperty("object", "{\"a\":null,\"b\":\"  v  \",\"c\":\"  \"}");
        JsonArray stringNames = new JsonArray();
        stringNames.add("a");
        stringNames.add("b");
        stringNames.add("c");
        stringSecond.add("names", stringNames);
        expectText(stringSecond, "ret", "v");
        cases.add(stringSecond);

        JsonObject stringEmpty = row("firstString-empty", "firstString");
        stringEmpty.addProperty("object", "{\"a\":\"\"}");
        JsonArray emptyNames = new JsonArray();
        emptyNames.add("a");
        stringEmpty.add("names", emptyNames);
        expectText(stringEmpty, "ret", "");
        cases.add(stringEmpty);
    }

    /** Video spec with one UrlInfo per flag; null linked ids stay null. */
    static JsonObject beanVideo(String[] flags, String[] linkedIds) {
        JsonObject video = new JsonObject();
        JsonObject bean = new JsonObject();
        JsonArray infoList = new JsonArray();
        for (int index = 0; index < flags.length; index++) {
            JsonObject info = new JsonObject();
            info.addProperty("flag", flags[index]);
            info.addProperty("urls", "u" + (index + 1));
            if (linkedIds[index] != null) info.addProperty("linkedDetailId", linkedIds[index]);
            infoList.add(info);
        }
        bean.add("infoList", infoList);
        video.add("urlBean", bean);
        return video;
    }
}